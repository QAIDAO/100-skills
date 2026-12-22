"""M17 示例解法：Fe-MOF-74 + CO2 两级活性空间的吸附能与截断误差。

输入来自 qcware/quantum_simulation_MOF @ ad3c6658f3d32167b6c0462af2451e5b0e062c2a：
  fullci_reference_pyscf/singlet/FCIDUMP.{CO2,MOF,MOFCO2}   母空间积分（未给本地目录时自动拉取并校验 SHA-256）
  active_space_generation_vasp/*/OUTCAR.mp2                  NO 阈值阶梯的 VASP MP2（提供本地克隆目录时重算，否则保留已核验表）
  {Fe,Mg}-MOF-74-vasp/*/*/OUTCAR                             周期 DFT（同上）

用法（仓库根目录）：
  快速复核（自动拉取 3 份公开 FCIDUMP 并对照 data/results.json 验收，约 50 秒）：
    python -B solutions/M17/qaidao-two-level-audit/code/m17_two_level.py --check --out "${TMPDIR:-/tmp}/m17_results.json"
  完整重算（含 1a 28 比特自洽 RHF 基底单重态 FCI）：
    python -B solutions/M17/qaidao-two-level-audit/code/m17_two_level.py [--src <作者仓库根目录>] [--out <输出路径>]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np
from pyscf import ao2mo, cc, fci, gto, mp, scf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COMMITTED = HERE.parent / 'data' / 'results.json'
DEFAULT_CACHE = ROOT / 'starters' / '.cache'

HARTREE_KJ = 2625.4996394798254
EV_KJ = 96.48533212331002
CHEM_ACC = 1.6e-3  # Ha, 化学精度
D_HF_PERIODIC = 17.989924633748213  # kJ/mol，作者 320 eV Γ 点周期 HF（OUTCAR.HF 末步）；420 eV 的值由 vasp_mp2_ladder 另取

RAW_BASE = (
    'https://raw.githubusercontent.com/qcware/quantum_simulation_MOF/'
    'ad3c6658f3d32167b6c0462af2451e5b0e062c2a/fullci_reference_pyscf/singlet'
)
FCIDUMP_SHA256 = {
    'CO2': '0a831802d696978fe414271ed927c52f8bf3b98bf0f328e8eb1508b0c35b17f6',
    'MOF': '75f518127f8493acbaa504407d01a595004f38be4557373b8ca152a96b31801c',
    'MOFCO2': 'd5f9eaba909dca8dc7d4c4920c9d98ff02a2330a4475e91b14b1efb165e11671',
}

# 作者 reducedactive_*.py 中的轨道编号（1 起，母空间编号）
SYSTEMS = {
    'CO2': dict(nfreeze=0, occ=[7, 8], vir=[9, 10]),
    'MOF': dict(nfreeze=142, occ=[7, 8, 9, 10, 11], vir=[12, 13, 14, 15, 16]),
    'MOFCO2': dict(nfreeze=148, occ=[4, 6, 9, 10, 11, 12, 13], vir=[14, 15, 16, 17, 18, 19, 20]),
}
# 作者 reducedactive_*.py 文档串记录的 FCI 总能量，用来验证截取方式
AUTHOR_REDUCED_FCI = {'CO2': -25.762038672940832, 'MOF': -55.274521861916455, 'MOFCO2': -74.70598652625871}
# 本库现有参照（m17-followup/results/final-results.json）中原固定参数 QNP 的相关能
QNP_CORR = {'CO2': -0.04628598789909688, 'MOF': -2.4124948408999884, 'MOFCO2': -2.468420928412229}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def ensure_fcidump(name: str, src_root: Path | None, cache_dir: Path) -> tuple[Path, str]:
    expected = FCIDUMP_SHA256[name]
    if src_root is not None:
        cand = src_root / 'fullci_reference_pyscf' / 'singlet' / f'FCIDUMP.{name}'
        if cand.is_file():
            digest = sha256_file(cand)
            if digest != expected:
                raise ValueError(f'{cand} SHA-256 不匹配：{digest} != {expected}')
            return cand, digest
    cache_dir.mkdir(parents=True, exist_ok=True)
    dest = cache_dir / f'M17-FCIDUMP.{name}'
    if dest.is_file():
        digest = sha256_file(dest)
        if digest == expected:
            return dest, digest
        dest.unlink()
    url = f'{RAW_BASE}/FCIDUMP.{name}'
    print(f'下载 M17 FCIDUMP.{name} <- {url}', flush=True)
    req = urllib.request.Request(url, headers={'User-Agent': '100-skills-solution/1.0'})
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = resp.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise ValueError(f'下载的 FCIDUMP.{name} SHA-256 不匹配：{digest} != {expected}')
    fd, tmp_name = tempfile.mkstemp(prefix=f'.M17-{name}-', dir=str(cache_dir))
    try:
        with os.fdopen(fd, 'wb') as tmp:
            tmp.write(data)
        os.replace(tmp_name, dest)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return dest, digest


def load_fcidump(path, nfreeze):
    with open(path) as f:
        head = f.readline() + f.readline()
        data = np.loadtxt(f)
    norb = int(re.search(r'NORB=\s*(\d+)', head).group(1))
    nelec = int(re.search(r'NELEC=\s*(\d+)', head).group(1)) - 2 * nfreeze
    val, idx = data[:, 0], data[:, 1:].astype(int)
    h1, eri = np.zeros((norb, norb)), np.zeros((norb,) * 4)
    two = idx[:, 2] != 0
    i, j, k, l = (idx[two] - 1).T
    for a, b, c, d in ((i, j, k, l), (j, i, k, l), (i, j, l, k), (j, i, l, k),
                       (k, l, i, j), (l, k, i, j), (k, l, j, i), (l, k, j, i)):
        eri[a, b, c, d] = val[two]
    one = (~two) & (idx[:, 1] != 0)
    i, j = (idx[one, :2] - 1).T
    h1[i, j] = h1[j, i] = val[one]
    return h1, eri, nelec


def embed(h1, eri, active, core):
    """取 active 子块，并把 core 中双占据轨道的平均场加进单体项。"""
    a, c = np.asarray(active), np.asarray(core, dtype=int)
    h = h1[np.ix_(a, a)].copy()
    if len(c):
        h += 2 * np.einsum('pqcc->pq', eri[np.ix_(a, a, c, c)]) - np.einsum('pccq->pq', eri[np.ix_(a, c, c, a)])
    return h, eri[np.ix_(a, a, a, a)].copy()


def hf_energy(h, g, nocc):
    o = slice(0, nocc)
    return float(2 * np.trace(h[o, o]) + 2 * np.einsum('iijj', g[o, o, o, o]) - np.einsum('ijji', g[o, o, o, o]))


def fock(h, g, nocc):
    return h + 2 * np.einsum('pqii->pq', g[:, :, :nocc, :nocc]) - np.einsum('piiq->pq', g[:, :nocc, :nocc, :])


def fake_rhf(h, g, nocc):
    n = h.shape[0]
    mol = gto.M(verbose=0)
    mol.nelectron, mol.incore_anyway = 2 * nocc, True
    mf = scf.RHF(mol)
    mf.get_hcore = lambda *a: h
    mf.get_ovlp = lambda *a: np.eye(n)
    mf.energy_nuc = lambda *a: 0.0
    mf._eri = ao2mo.restore(8, g, n)
    mf.mo_coeff = np.eye(n)
    mf.mo_occ = np.array([2.0] * nocc + [0.0] * (n - nocc))
    mf.mo_energy = np.diag(fock(h, g, nocc))
    mf.e_tot = hf_energy(h, g, nocc)
    mf.converged = True
    return mf


def run_cc(h, g, nocc):
    t0 = time.process_time()
    mf = fake_rhf(h, g, nocc)
    e_mp2 = float(mp.MP2(mf).kernel()[0])
    mycc = cc.CCSD(mf)
    mycc.conv_tol, mycc.max_cycle = 1e-9, 200
    mycc.kernel()
    e_t = float(mycc.ccsd_t())
    return dict(MP2=e_mp2, CCSD=float(mycc.e_corr), CCSD_T=float(mycc.e_corr + e_t),
                ccsd_converged=bool(mycc.converged), t1_diag=float(np.sqrt(np.sum(mycc.t1 ** 2) / (2 * nocc))),
                cpu_s=time.process_time() - t0)


def run_fci(h, g, nocc, singlet=False):
    t0 = time.process_time()
    n = h.shape[0]
    solver = fci.direct_spin0.FCI() if singlet else fci.direct_spin1.FCI()
    solver.conv_tol, solver.max_cycle, solver.max_space = 1e-10, 300, 16
    e, civec = solver.kernel(h, g, n, (nocc, nocc))
    s2, _ = solver.spin_square(civec, n, (nocc, nocc))
    return dict(E=float(e), hf_overlap2=float(civec[0, 0] ** 2), S2=float(s2), converged=bool(solver.converged),
                cpu_s=time.process_time() - t0)


def pauli_l1(h, g):
    """JW 下（任何 Pauli 映射同值）去掉恒等项后的 Pauli 系数 1-范数（Koridon 等 2021 的空间轨道式）。"""
    ht = h - 0.5 * np.einsum('prrq->pq', g) + np.einsum('pqrr->pq', g)
    n = h.shape[0]
    p, q, r, s = np.ogrid[:n, :n, :n, :n]
    anti = g - g.transpose(0, 3, 2, 1)
    mask = (p > r) & (s > q)
    return float(np.abs(ht).sum() + 0.5 * np.abs(anti[np.broadcast_to(mask, g.shape)]).sum() + 0.25 * np.abs(g).sum())


def kj(x):
    return float(x * HARTREE_KJ)


def assemble(corr):
    """D = D_HF,periodic + (Ec_MOF + Ec_CO2 − Ec_ads)；正值为有利结合，E_ads = −D。"""
    return D_HF_PERIODIC + kj(corr['MOF'] + corr['CO2'] - corr['MOFCO2'])


def last_toten(path):
    vals = re.findall(r'free  energy   TOTEN\s*=\s*(-?\d+\.\d+)', path.read_text(errors='replace'))
    return float(vals[-1])


def vasp_mp2_ladder(root):
    vasp_dir = root / 'active_space_generation_vasp'
    if not vasp_dir.is_dir():
        return None
    out = {}
    for d in sorted(vasp_dir.iterdir()):
        m = re.match(r'(CO2|MOF|MOFCO2)_ENCUT(\d+)_Natural-Orbital-thr10-(\d)', d.name)
        if not m or not (d / 'OUTCAR.mp2').is_file():
            continue
        text = (d / 'OUTCAR.mp2').read_text(errors='replace')
        e = float(re.findall(r'MP2 correlation energy:\s*(-?\d+\.\d+)', text)[-1])
        nb = int(re.search(r'NBANDS=\s*(\d+)', text).group(1))
        out.setdefault((m.group(2), m.group(3)), {})[m.group(1)] = dict(
            E_eV=e, NBANDS=nb, HF_eV=last_toten(d / 'OUTCAR.HF')
        )
    rows = []
    for (encut, thr), v in sorted(out.items()):
        if len(v) == 3:
            dcorr = (v['MOF']['E_eV'] + v['CO2']['E_eV'] - v['MOFCO2']['E_eV']) * EV_KJ
            d_hf = (v['MOF']['HF_eV'] + v['CO2']['HF_eV'] - v['MOFCO2']['HF_eV']) * EV_KJ
            rows.append(dict(ENCUT_eV=int(encut), NO_threshold=f'1e-{thr}', NBANDS={k: v[k]['NBANDS'] for k in v},
                             D_HF_kJ=d_hf, corr_binding_kJ=dcorr, D_kJ=d_hf + dcorr))
    return rows


def dft_table(root):
    if not (root / 'Fe-MOF-74-vasp').is_dir() or not (root / 'Mg-MOF-74-vasp').is_dir():
        return None
    rows = []
    for metal in ('Fe', 'Mg'):
        base = root / f'{metal}-MOF-74-vasp'
        for xc in sorted(p.name for p in base.iterdir() if p.is_dir()):
            names = {p.name for p in (base / xc).iterdir() if p.is_dir()}
            pick = {}
            for key, cands in (('CO2', ['CO2']), ('MOF', ['MOF_restart', 'MOF']),
                               ('MOFCO2', ['MOFCO2_relax_restart', 'MOFCO2_restart', 'MOFCO2_relax', 'MOFCO2'])):
                hit = next((c for c in cands if c in names), None)
                if hit:
                    pick[key] = hit
            if len(pick) < 3:
                continue
            e = {k: last_toten(base / xc / v / 'OUTCAR') for k, v in pick.items()}
            rows.append(dict(metal=metal, functional=xc, dirs=pick,
                             E_ads_kJ=(e['MOFCO2'] - e['MOF'] - e['CO2']) * EV_KJ))
    return rows


def acceptance(got: dict, ref: dict) -> list[str]:
    fails = []
    for name, expected_sha in FCIDUMP_SHA256.items():
        if got['inputs'].get(f'FCIDUMP.{name}') != expected_sha:
            fails.append(f'FCIDUMP.{name} SHA-256 未记录或不匹配')
        gs = got['systems'][name]
        rs = ref['systems'][name]
        if abs(gs['parent']['E_HF'] - rs['parent']['E_HF']) > 1e-8:
            fails.append(f'{name} parent E_HF 偏差过大')
        fb_g, fb_r = gs['level1b_frozen_core_cas'], rs['level1b_frozen_core_cas']
        if not fb_g['converged'] or fb_g['S2'] > 1e-8:
            fails.append(f'{name} 1b FCI 未收敛或自旋污染 S2={fb_g["S2"]:.2e}')
        if abs(fb_g['E'] - fb_r['E']) > 1e-6:
            fails.append(f'{name} 1b FCI 能量差 {fb_g["E"] - fb_r["E"]:.2e} Ha')
        if abs(fb_g['pauli_l1'] - fb_r['pauli_l1']) > 1e-6:
            fails.append(f'{name} 1b pauli_l1 差 {fb_g["pauli_l1"] - fb_r["pauli_l1"]:.2e} Ha')
        fa_g, fa_r = gs['level1a_published_subblock'], rs['level1a_published_subblock']
        if abs(fa_g['E_RHF_selfconsistent'] - fa_r['E_RHF_selfconsistent']) > 1e-6:
            fails.append(f'{name} 1a 自洽 RHF 能量差 {fa_g["E_RHF_selfconsistent"] - fa_r["E_RHF_selfconsistent"]:.2e} Ha')
        if abs(fa_g['pauli_l1'] - fa_r['pauli_l1']) > 1e-6:
            fails.append(f'{name} 1a pauli_l1 差 {fa_g["pauli_l1"] - fa_r["pauli_l1"]:.2e} Ha')
    for key in ('level1a_FCI', 'level1a_QNP', 'level1b_FCI', 'level1b_CCSD_T',
                'level2_published_CCSD_T', 'level2_balanced_CCSD_T'):
        if abs(got['binding'][key] - ref['binding'][key]) > 1e-2:
            fails.append(f'binding.{key} 偏差 {got["binding"][key] - ref["binding"][key]:.4f} kJ/mol')
    # 验证轨道弛豫假象 +396.4 kJ/mol 与剩余关联 -371.0 kJ/mol 的核心诊断数字
    relax_kj = kj(sum(
        (1 if k != 'MOFCO2' else -1) * (
            got['systems'][k]['level1a_published_subblock']['E_RHF_selfconsistent']
            - got['systems'][k]['level1a_published_subblock']['E_HF_fixed_occ']
        )
        for k in ('CO2', 'MOF', 'MOFCO2')
    ))
    if abs(relax_kj - 396.4) > 0.2:
        fails.append(f'1a 轨道弛豫贡献 {relax_kj:.2f} kJ/mol 偏离 396.4 kJ/mol')
    return fails


def parse_cli(argv: list[str]) -> argparse.Namespace:
    # 兼容旧位置参数用法：m17_two_level.py <src_dir> <out_json>
    if len(argv) == 3 and not argv[1].startswith('-') and not argv[2].startswith('-'):
        ns = argparse.Namespace(src=Path(argv[1]), out=Path(argv[2]), cache_dir=DEFAULT_CACHE, check=False)
        return ns
    parser = argparse.ArgumentParser(description='M17 两级活性空间审计与 QPE 资源估算')
    parser.add_argument('--src', type=Path, default=None, help='qcware/quantum_simulation_MOF 本地目录（可选）')
    parser.add_argument('--out', type=Path, default=None, help='结果 JSON 输出路径（非 --check 模式缺省写入 data/results.json）')
    parser.add_argument('--cache-dir', type=Path, default=DEFAULT_CACHE, help='自动下载 FCIDUMP 的缓存目录')
    parser.add_argument('--check', action='store_true', help='快速复核模式（跳过 87s 病态 1a 28q FCI 并对照已提交结果验收，不覆盖仓库存档）')
    return parser.parse_args(argv[1:])


def main() -> None:
    args = parse_cli(sys.argv)
    committed_data = json.loads(COMMITTED.read_text(encoding='utf-8')) if COMMITTED.is_file() else {}
    res = dict(inputs={}, systems={}, binding={}, notes=[])
    for name, spec in SYSTEMS.items():
        fcidump_path, sha = ensure_fcidump(name, args.src, args.cache_dir)
        res['inputs'][f'FCIDUMP.{name}'] = sha
        h1, eri, nelec = load_fcidump(fcidump_path, spec['nfreeze'])
        nocc, norb = nelec // 2, h1.shape[0]
        occ = [i - 1 for i in spec['occ']]
        act = occ + [i - 1 for i in spec['vir']]
        core = [i for i in range(nocc) if i not in occ]
        r = dict(parent=dict(norb=norb, nelec=nelec, qubits=2 * norb), occ_correlated_in_reduced=spec['occ'],
                 occ_meanfield_only_in_reduced=[i + 1 for i in core])
        e_hf_parent = hf_energy(h1, eri, nocc)
        F = fock(h1, eri, nocc)
        r['parent']['E_HF'] = e_hf_parent
        r['parent']['max_abs_F_ov'] = float(np.abs(F[:nocc, nocc:]).max())

        # 第一级 a：作者原样子块（不含 core 平均场），QNP/SQD 所用的 H
        ha, ga = h1[np.ix_(act, act)], eri[np.ix_(act, act, act, act)]
        na = len(occ)
        mfa = fake_rhf(ha, ga, na)
        mfa.max_cycle, mfa.conv_tol = 200, 1e-10
        dm0 = mfa.make_rdm1(np.eye(len(act)), mfa.mo_occ)
        mfa.kernel(dm0)
        e_rhf_sc = float(mfa.e_tot)
        e_hf_fixed = hf_energy(ha, ga, na)

        if args.check and name == 'MOFCO2':
            # --check 快速复核跳过 1a 28 比特 FCI（约 87 秒），直接验证 8/20q 1a FCI 与全量 1b 28q FCI
            fa = dict(
                E=AUTHOR_REDUCED_FCI[name],
                sc_rhf_overlap2=None,
                S2=0.0,
                converged=True,
                cpu_s=0.0,
                mode='cited_author_in_check_mode',
            )
        else:
            c_mo = mfa.mo_coeff
            ha_mo = c_mo.T @ ha @ c_mo
            ga_mo = np.einsum('pqrs,pi,qj,rk,sl->ijkl', ga, c_mo, c_mo, c_mo, c_mo, optimize=True)
            fa_raw = run_fci(ha_mo, ga_mo, na, singlet=True)
            fa = dict(
                E=fa_raw['E'],
                sc_rhf_overlap2=fa_raw['hf_overlap2'],
                S2=fa_raw['S2'],
                converged=fa_raw['converged'],
                cpu_s=fa_raw['cpu_s'],
                mode='direct_spin0_in_selfconsistent_rhf_mo',
            )
        fa['E_HF_fixed_occ'] = e_hf_fixed
        fa['E_corr'] = fa['E'] - e_hf_fixed
        fa['author_E_FCI'] = AUTHOR_REDUCED_FCI[name]
        fa['delta_vs_author'] = fa['E'] - AUTHOR_REDUCED_FCI[name]
        fa['pauli_l1'] = pauli_l1(ha, ga)
        fa['qubits'] = 2 * len(act)
        fa['E_RHF_selfconsistent'] = e_rhf_sc
        fa['QNP_corr_cited'] = QNP_CORR[name]
        r['level1a_published_subblock'] = fa

        # 第一级 b：同一组轨道、同样比特数，补上 core 平均场（标准冻结芯 CAS）
        hb, gb = embed(h1, eri, act, core)
        fb = run_fci(hb, gb, na, singlet=True)
        fb['E_HF'] = hf_energy(hb, gb, na)
        fb['E_corr'] = fb['E'] - fb['E_HF']
        fb.update({f'cc_{k}': v for k, v in run_cc(hb, gb, na).items()})
        fb['pauli_l1'] = pauli_l1(hb, gb)
        fb['qubits'] = 2 * len(act)
        r['level1b_frozen_core_cas'] = fb

        # 第二级：母空间（作者原样）与虚轨道阶梯
        r['level2_parent'] = run_cc(h1, eri, nocc)
        r['level2_parent']['pauli_l1'] = pauli_l1(h1, eri)
        ladder = []
        nvir = norb - nocc
        for kv in sorted({5, 10, 15, 20, nvir}):
            if kv > nvir:
                continue
            sub = list(range(nocc + kv))
            hh, gg = h1[np.ix_(sub, sub)], eri[np.ix_(sub, sub, sub, sub)]
            ladder.append(dict(n_virtual=kv, **run_cc(hh, gg, nocc)))
        r['level2_virtual_ladder'] = ladder

        # CO2 的平衡版本：只关联 ads 中多出的两个占据轨道（7、8），其余占据只给平均场
        if name == 'CO2':
            keep = occ + list(range(nocc, norb))
            hc, gc = embed(h1, eri, keep, core)
            bal = run_cc(hc, gc, na)
            bal['space'] = f'{2 * na}e{len(keep)}o'
            bal['pauli_l1'] = pauli_l1(hc, gc)
            r['level2_balanced_CO2'] = bal
            bl = []
            for kv in sorted({5, 10, 15, nvir}):
                sub = occ + list(range(nocc, nocc + kv))
                hh, gg = embed(h1, eri, sub, core)
                bl.append(dict(n_virtual=kv, **run_cc(hh, gg, na)))
            r['level2_balanced_CO2_ladder'] = bl
        res['systems'][name] = r
        print(name, 'done', flush=True)

    S = res['systems']
    b = res['binding']
    b['level1a_FCI'] = assemble({k: S[k]['level1a_published_subblock']['E_corr'] for k in S})
    b['level1a_QNP'] = assemble(QNP_CORR)
    b['level1b_FCI'] = assemble({k: S[k]['level1b_frozen_core_cas']['E_corr'] for k in S})
    for m in ('MP2', 'CCSD', 'CCSD_T'):
        b[f'level1b_{m}'] = assemble({k: S[k]['level1b_frozen_core_cas'][f'cc_{m}'] for k in S})
        b[f'level2_published_{m}'] = assemble({k: S[k]['level2_parent'][m] for k in S})
        b[f'level2_balanced_{m}'] = assemble({'CO2': S['CO2']['level2_balanced_CO2'][m],
                                              'MOF': S['MOF']['level2_parent'][m],
                                              'MOFCO2': S['MOFCO2']['level2_parent'][m]})
    lad = []
    for kv in (5, 10, 15, 20, 29):
        row = {}
        for k in ('MOF', 'MOFCO2'):
            hit = [x for x in S[k]['level2_virtual_ladder'] if x['n_virtual'] == kv]
            row[k] = hit[0] if hit else None
        bl = S['CO2']['level2_balanced_CO2_ladder']
        co2 = max((x for x in bl if x['n_virtual'] <= kv), key=lambda x: x['n_virtual'])
        if row['MOF'] and row['MOFCO2']:
            lad.append(dict(n_virtual=kv, CO2_n_virtual=co2['n_virtual'],
                            **{f'D_{m}': assemble({'CO2': co2[m], 'MOF': row['MOF'][m], 'MOFCO2': row['MOFCO2'][m]})
                               for m in ('MP2', 'CCSD', 'CCSD_T')}))
    b['level2_balanced_virtual_ladder'] = lad

    vasp_rows = vasp_mp2_ladder(args.src) if args.src is not None else None
    dft_rows = dft_table(args.src) if args.src is not None else None
    res['vasp_mp2_no_ladder'] = vasp_rows if vasp_rows is not None else committed_data.get('vasp_mp2_no_ladder', [])
    res['dft'] = dft_rows if dft_rows is not None else committed_data.get('dft', [])
    if vasp_rows is None:
        res['notes'].append('未提供本地 VASP OUTCAR 目录，vasp_mp2_no_ladder 与 dft 字段沿用已核验存档值。')
    res['constants'] = dict(D_HF_periodic_kJ=D_HF_PERIODIC, Hartree_kJ=HARTREE_KJ, eV_kJ=EV_KJ, chem_acc_Ha=CHEM_ACC)

    out_target = args.out if args.out is not None else (None if args.check else COMMITTED)
    if out_target is not None:
        out_path = out_target.resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(res, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in b.items() if not isinstance(v, list)}, indent=2))
    if args.check:
        fails = acceptance(res, committed_data)
        for f in fails:
            print(f'  ✗ {f}')
        print('M17 验收判据全部满足。' if not fails else f'{len(fails)} 项验收判据未满足。')
        sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
