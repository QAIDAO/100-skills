"""M01 示例解法：Ru–Triphos 催化 CO2 制甲醇驻点 II 与 TS 的双因子化（DF）截断审计与容错 QPE 逻辑资源账本。

零外部量子包依赖（纯 numpy + scipy + pyscf）：
  1. 通过 HTTP Range（206 Partial Content）从 Zenodo 4769113 的 10.8 GB integrals.zip 按精确字节偏移单点拉取
     驻点 II（34e,26o）与过渡态 TS（38e,29o）的公开 defCD FCIDUMP（合计仅 ~1.85 MB），执行本地头、CRC32 与 SHA-256 三重校验；
  2. 在同一活性空间运行自洽 RHF（含稳定性检查）、MP2、CCSD 与 CCSD(T)，计算电子能垒 ΔE‡ = E(TS) − E(II)；
  3. 精确复现 von Burg 等（Phys. Rev. Research 2021）双因子化（DF）张量分解与 QROM 块编码 QPE 成本公式（χ=10, β=20,
     每端点目标相位精度 ε = 1.6/√2 ≈ 1.131 mHa），扫描阈值 1e-2..1e-4 对 CCSD(T) 绝对能与能垒 ΔE‡ 的截断误差；
  4. 实施固定电子数扇区内的单体粒子数对称移位（T' − μI，μ 取本征值中位数），零硬件代价将单体 λ_T 降低 ~62.5%、
     总 Toffoli 门数降低 ~31%，输出精确逻辑量子比特数（2287 / 2537）与 Toffoli 账本（1.31e9 / 1.88e9）。

运行（仓库根目录）：
  python -B solutions/M01/qaidao-df-qpe-resource/code/df_qpe_resource.py [--out 路径] [--check]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
import sys
import tempfile
import time
import urllib.request
import zlib
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np
from numpy.lib.scimath import arccos as c_arccos, arcsin as c_arcsin
from pyscf import ao2mo, cc, gto, mp, scf
from pyscf.tools import fcidump

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COMMITTED = HERE.parent / "data" / "m01_df_qpe.json"
DEFAULT_CACHE = ROOT / "starters" / ".cache"

ZENODO_ZIP_URL = "https://zenodo.org/api/records/4769113/files/integrals.zip/content"
HARTREE_KCAL = 627.5094740631
CHEM_ACC_HA = 1.6e-3
ENDPOINT_EPS_HA = CHEM_ACC_HA / math.sqrt(2.0)  # 1.13137085 mHa，使两端独立误差合成 ≤ 1.6 mHa
CHI_BITS = 10
BETA_BITS = 20
DF_THRESHOLDS = (1e-2, 5e-3, 2.5e-3, 1e-3, 1e-4)

# Zenodo 4769113 integrals.zip 内公开 defCD 积分成员的精确偏移与解压后 SHA-256
ARCHIVE_MEMBERS = {
    "II": {
        "name": "M01-II-cas6-fb-34e26o.FCIDUMP",
        "zip_member": "leitnerCatalyst/defCD/II-cas6-fb-34e26o.txt",
        "offset": 11179503,
        "compressed": 734113,
        "uncompressed": 3168640,
        "sha256": "058aa9a069c5d2c3ceb60edddd994c1cb0f38b2b7ea2ae50b0c958842f6bd707",
        "dmrg_m600_ref_Ha": -7318.041446062709,
        "hf_weight_vs_dmrg600": 0.9392537253638104,
    },
    "TS": {
        "name": "M01-II-III-cas6-fb-38e29o.FCIDUMP",
        "zip_member": "leitnerCatalyst/defCD/II-III-cas6-fb-38e29o.txt",
        "offset": 72723258,
        "compressed": 1117118,
        "uncompressed": 4858684,
        "sha256": "5f3684636fc3e46e0b7c377ccb6c611a8322c5d86d81c062226e98caaaa57d3f",
        "dmrg_m600_ref_Ha": -7318.008515071462,
        "hf_weight_vs_dmrg600": 0.9526943827795388,
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_zenodo_fcidump(key: str, cache_dir: Path, local_override: Path | None = None) -> tuple[Path, str]:
    spec = ARCHIVE_MEMBERS[key]
    expected = spec["sha256"]
    if local_override is not None and local_override.is_file():
        digest = sha256_file(local_override)
        if digest != expected:
            raise ValueError(f"{local_override} SHA-256 不匹配：{digest} != {expected}")
        return local_override, digest

    cache_dir.mkdir(parents=True, exist_ok=True)
    dest = cache_dir / spec["name"]
    if dest.is_file():
        digest = sha256_file(dest)
        if digest == expected:
            return dest, digest
        dest.unlink()

    end_byte = spec["offset"] + 30 + len(spec["zip_member"]) + 4096 + spec["compressed"]
    range_hdr = f"bytes={spec['offset']}-{end_byte}"
    print(f"HTTP Range 拉取 {spec['zip_member']} ({range_hdr}) <- {ZENODO_ZIP_URL}", flush=True)
    req = urllib.request.Request(
        ZENODO_ZIP_URL,
        headers={"Range": range_hdr, "User-Agent": "100-skills-solution/1.0"},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        status = resp.status
        raw = resp.read()
    if status != 206:
        raise RuntimeError(f"期望 HTTP 206 Partial Content，实际返回 {status}")

    sig, _, flag, meth, _, _, crc, _, _, nlen, xlen = struct.unpack("<IHHHHHIIIHH", raw[:30])
    if sig != 0x04034B50 or meth != 8:
        raise ValueError(f"ZIP 本地头签名或压缩算法异常：sig={sig:#x}, method={meth}")
    member_name = raw[30 : 30 + nlen].decode("utf-8")
    if member_name != spec["zip_member"]:
        raise ValueError(f"ZIP 成员名不匹配：{member_name} != {spec['zip_member']}")
    start = 30 + nlen + xlen
    data = zlib.decompressobj(-15).decompress(raw[start : start + spec["compressed"]])
    if len(data) != spec["uncompressed"]:
        raise ValueError(f"解压长度不匹配：{len(data)} != {spec['uncompressed']}")
    if not (flag & 8):
        got_crc = zlib.crc32(data) & 0xFFFFFFFF
        if got_crc != crc:
            raise ValueError(f"CRC32 校验失败：{got_crc:08x} != {crc:08x}")
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise ValueError(f"SHA-256 校验失败：{digest} != {expected}")

    fd, tmp_name = tempfile.mkstemp(prefix=f".m01-{key}-", dir=str(cache_dir))
    try:
        with os.fdopen(fd, "wb") as tmp:
            tmp.write(data)
        os.replace(tmp_name, dest)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return dest, digest


# --- 纯 NumPy / Python 复现 von Burg et al. (PRR 2021) / OpenFermion DF 分解与成本模型 ---

def power_two(m: int) -> int:
    cnt = 0
    while m > 0 and m % 2 == 0:
        m //= 2
        cnt += 1
    return cnt


def qrom_select_swap(length: int, bits: int) -> tuple[int, int]:
    """最优 k = 2^k_exp 选择-交换 QROM 的指数与 Toffoli 成本（对齐 OpenFermion QR）。"""
    k_real = 0.5 * math.log2(length / bits)
    if k_real < 0:
        raise ValueError(f"QROM 长度 L={length} 小于位宽 M={bits}")
    cands = [math.floor(k_real), math.ceil(k_real)]
    vals = [length / (2.0 ** k) + bits * ((2.0 ** k) - 1.0) for k in cands]
    idx = int(np.argmin(vals))
    return int(cands[idx]), int(math.ceil(vals[idx]))


def qrom_inverse(length: int) -> tuple[int, int]:
    """最优相位擦除逆 QROM 的指数与 Toffoli 成本（对齐 OpenFermion QI）。"""
    k_real = 0.5 * math.log2(length)
    cands = [math.floor(k_real), math.ceil(k_real)]
    vals = [length / (2.0 ** k) + (2.0 ** k) for k in cands]
    idx = int(np.argmin(vals))
    return int(cands[idx]), int(math.ceil(vals[idx]))


def double_factorize_eri(eri_mo: np.ndarray, thresh: float) -> tuple[np.ndarray, float, int, int]:
    """对 (N, N, N, N) 分子轨道双体排斥积分做两级对称本征分解（von Burg et al. 2021）：
    返回 (重构近似积分 eri_rr, 双体块编码 1-范数 lam_F, 第一级保留秩 rank, 第二级总本征向量数 nxi)。
    """
    norb = eri_mo.shape[0]
    evals, evecs = np.linalg.eigh(eri_mo.reshape(norb * norb, norb * norb))
    evals = evals[::-1]
    evecs = evecs[:, ::-1]
    pos = np.where(evals > 0.0)[0]
    l_vecs = (evecs[:, pos] * np.sqrt(evals[pos])).reshape(norb, norb, -1)

    nxi = 0
    factors = []
    rank_kept = 0
    for r in range(l_vecs.shape[2]):
        lij = l_vecs[:, :, r]
        e, v = np.linalg.eigh(lij)
        norm_sc = float(np.sum(np.abs(e)))
        keep = (norm_sc * np.abs(e)) > thresh
        plus = int(np.sum(keep))
        if plus == 0:
            rank_kept = r
            break
        nxi += plus
        e_sel = e[keep]
        v_sel = v[:, keep]
        lij_sel = (v_sel * e_sel) @ v_sel.T
        factors.append(lij_sel)
        rank_kept = r + 1

    # 对齐 OpenFermion factorize_df：循环在首个 plus==0 时返回的 rank 索引即保留个数 len(factors)
    rank = len(factors)
    df_arr = np.asarray(factors).T  # shape (norb, norb, rank)
    eri_rr = np.einsum("ijP,klP->ijkl", df_arr, df_arr, optimize=True)
    lam_f = float(
        sum(0.25 * (float(np.sum(np.abs(np.linalg.eigvalsh(df_arr[:, :, l_idx])))) ** 2) for l_idx in range(rank))
    )
    return eri_rr, lam_f, rank, nxi


def compute_df_qpe_cost(
    n_spinorb: int, lam: float, d_e: float, rank_l: int, l_xi: int, chi: int = CHI_BITS, beta: int = BETA_BITS
) -> dict:
    """精确复现 von Burg et al. (PRR 2021, App. C, p.50–54) 双步自洽迭代的 Toffoli 与逻辑量子比特账本。"""
    def _single_pass(stps: int) -> tuple[int, int, int, int]:
        nxi = int(math.ceil(math.log2(n_spinorb // 2)))
        n_lxi = int(math.ceil(math.log2(l_xi + n_spinorb // 2)))
        n_l = int(math.ceil(math.log2(rank_l + 1)))
        eta = power_two(rank_l + 1)

        oh = []
        for p in range(20):
            v = np.round(
                (2.0 ** (p + 1)) / (2.0 * math.pi)
                * c_arccos((2.0 ** n_l) / math.sqrt((rank_l + 1) / (2 ** eta)) / 2.0)
            )
            val = np.real(
                stps
                * (
                    1.0
                    / (
                        np.sin(
                            3.0
                            * c_arcsin(
                                np.cos(v * 2.0 * math.pi / (2.0 ** (p + 1)))
                                * math.sqrt((rank_l + 1) / (2 ** eta))
                                / (2.0 ** n_l)
                            )
                        )
                        ** 2
                    )
                    - 1.0
                )
                + 4.0 * (p + 1)
            )
            oh.append(float(val))
        br_first = int(np.argmin(oh) + 1)

        cost1a = 2 * (3 * n_l + 2 * br_first - 3 * eta - 9)
        bp1 = n_l + chi
        cost1b = qrom_select_swap(rank_l + 1, bp1)[1] + qrom_inverse(rank_l + 1)[1]
        cost1cd = 2 * (chi + n_l)
        cost1 = cost1a + cost1b + cost1cd

        br_second = 7
        bo = nxi + n_lxi + br_second + 1
        cost2 = qrom_select_swap(rank_l + 1, bo)[1] + qrom_inverse(rank_l + 1)[1]

        cost3a = 4 * (7 * nxi + 2 * br_second - 6)
        cost3b = 4 * (n_lxi - 1)
        bp2 = nxi + chi + 2
        cost3c = (
            qrom_select_swap(l_xi + n_spinorb // 2, bp2)[1]
            + qrom_inverse(l_xi + n_spinorb // 2)[1]
            + qrom_select_swap(l_xi, bp2)[1]
            + qrom_inverse(l_xi)[1]
        )
        cost3d = 4 * (nxi + chi)
        cost3 = cost3a + cost3b + cost3c + cost3d

        cost4ah = 4 * (n_lxi - 1)
        rot_bits = (n_spinorb * beta) // 2
        k1_exp, qrom4_first = qrom_select_swap(l_xi + n_spinorb // 2, rot_bits)
        cost4bg = (
            qrom4_first
            + qrom_inverse(l_xi + n_spinorb // 2)[1]
            + qrom_select_swap(l_xi, rot_bits)[1]
            + qrom_inverse(l_xi)[1]
        )
        cost4cf = 2 * n_spinorb
        cost4df = 4 * n_spinorb * (beta - 2)
        cost4e = 3
        cost4 = cost4ah + cost4bg + cost4cf + cost4df + cost4e

        cost6 = nxi + chi + 2
        cost9 = n_l + nxi + chi + 1
        cost10 = 2
        step_cost = int(cost1 + cost2 + cost3 + cost4 + cost6 + cost9 + cost10)
        iters = int(math.ceil(math.pi * lam / (2.0 * d_e)))

        k1 = 1 << k1_exp
        ac1 = int(math.ceil(math.log2(iters + 1))) * 2 - 1
        ac2 = n_spinorb
        ac3 = n_l + 2
        ac4 = n_l + chi * 2 + 1
        ac5 = bo
        ac6 = nxi + 2
        ac8 = bp2
        ac9 = chi + 1
        ac10 = k1 * rot_bits
        ac11 = beta
        ac12 = 1
        ac13 = 1
        logical_qubits = int(ac1 + ac2 + ac3 + ac4 + ac5 + ac6 + ac8 + ac9 + ac10 + ac11 + ac12 + ac13)
        return step_cost, int(step_cost * iters), logical_qubits, iters

    s1 = _single_pass(20000)
    step_c, total_c, qubits, walk_steps = _single_pass(s1[0])
    return {
        "toffoli_per_step": step_c,
        "walk_steps": walk_steps,
        "total_toffoli": total_c,
        "logical_qubits": qubits,
    }


def solve_rhf_and_cc(norb: int, nelec: int, ecore: float, h1: np.ndarray, eri: np.ndarray) -> tuple[dict, np.ndarray, np.ndarray, np.ndarray]:
    mol = gto.M(verbose=0)
    mol.nelectron = nelec
    mol.incore_anyway = True
    mf = scf.RHF(mol)
    mf.get_hcore = lambda *a: h1
    mf.get_ovlp = lambda *a: np.eye(norb)
    mf.energy_nuc = lambda *a: ecore
    mf._eri = ao2mo.restore(8, eri, norb)

    best = None
    for guess in ("h1", "fcidump_diag"):
        dm0 = None if guess == "h1" else np.diag([2.0] * (nelec // 2) + [0.0] * (norb - nelec // 2))
        mf.max_cycle = 300
        mf.conv_tol = 1e-10
        mf.kernel(dm0)
        mo1, _, stable, _ = mf.stability(return_status=True)
        if not stable:
            mf.kernel(mf.make_rdm1(mo1, mf.mo_occ))
        if best is None or mf.e_tot < best[0]:
            best = (float(mf.e_tot), mf.mo_coeff.copy(), mf.mo_occ.copy(), guess)

    e_rhf, c_mo, occ, guess_used = best
    h1_mo = c_mo.T @ h1 @ c_mo
    eri_mo = np.einsum("pqrs,pi,qj,rk,sl->ijkl", eri, c_mo, c_mo, c_mo, c_mo, optimize=True)

    e_mp2, e_ccsd, e_ccsdt, conv, t1_diag = cc_on_mo_integrals(norb, nelec, ecore, h1_mo, eri_mo, occ, with_mp2=True)
    return (
        {
            "E_RHF_Ha": e_rhf,
            "rhf_guess": guess_used,
            "E_MP2_Ha": e_mp2,
            "E_CCSD_Ha": e_ccsd,
            "E_CCSD_T_Ha": e_ccsdt,
            "ccsd_converged": conv,
            "t1_diagnostic": t1_diag,
        },
        h1_mo,
        eri_mo,
        occ,
    )


def cc_on_mo_integrals(
    norb: int, nelec: int, ecore: float, h1_mo: np.ndarray, eri4: np.ndarray, occ: np.ndarray, with_mp2: bool = False
) -> tuple[float | None, float, float, bool, float]:
    mol = gto.M(verbose=0)
    mol.nelectron = nelec
    mol.incore_anyway = True
    mf2 = scf.RHF(mol)
    mf2.get_hcore = lambda *a: h1_mo
    mf2.get_ovlp = lambda *a: np.eye(norb)
    mf2.energy_nuc = lambda *a: ecore
    mf2._eri = ao2mo.restore(8, eri4, norb)
    mf2.mo_coeff = np.eye(norb)
    mf2.mo_occ = occ
    nocc = nelec // 2
    f_diag = np.diag(
        h1_mo + 2.0 * np.einsum("pqii->pq", eri4[:, :, :nocc, :nocc]) - np.einsum("piiq->pq", eri4[:, :nocc, :nocc, :])
    )
    mf2.mo_energy = f_diag
    mf2.e_tot = float(mf2.energy_tot())
    mf2.converged = True

    e_mp2_tot = float(mf2.e_tot + mp.MP2(mf2).kernel()[0]) if with_mp2 else None
    mc = cc.CCSD(mf2)
    mc.max_cycle = 200
    mc.conv_tol = 1e-9
    mc.kernel()
    et = float(mc.ccsd_t())
    t1_d = float(np.sqrt(np.sum(mc.t1 ** 2) / nelec))
    return e_mp2_tot, float(mc.e_tot), float(mc.e_tot + et), bool(mc.converged), t1_d


def run_m01(cache_dir: Path, check_fast: bool = False) -> dict:
    t0 = time.monotonic()
    thresholds = (1e-4,) if check_fast else DF_THRESHOLDS
    models_out = {}

    for key in ("II", "TS"):
        spec = ARCHIVE_MEMBERS[key]
        fcidump_path, sha = ensure_zenodo_fcidump(key, cache_dir)
        d = fcidump.read(str(fcidump_path))
        norb, nelec, ecore = int(d["NORB"]), int(d["NELEC"]), float(d["ECORE"])
        h1 = d["H1"]
        eri = ao2mo.restore(1, d["H2"], norb)

        elec_res, h1_mo, eri_mo, occ = solve_rhf_and_cc(norb, nelec, ecore, h1, eri)
        e_ccsdt_exact = elec_res["E_CCSD_T_Ha"]

        # 单体算符 T' = h1_mo - 0.5 sum_l g_{illj} + sum_l g_{llij} 的本征值与粒子数对称移位
        t_one = h1_mo - 0.5 * np.einsum("illj->ij", eri_mo) + np.einsum("llij->ij", eri_mo)
        eig_t = np.linalg.eigvalsh(t_one)
        lam_t_plain = float(np.sum(np.abs(eig_t)))
        mu_opt = float(np.median(eig_t))
        lam_t_shifted = float(np.sum(np.abs(eig_t - mu_opt)))

        df_rows = []
        for thr in thresholds:
            eri_rr, lam_f, rank_l, nxi = double_factorize_eri(eri_mo, thr)
            _, _, e_ccsdt_df, conv_df, _ = cc_on_mo_integrals(norb, nelec, ecore, h1_mo, eri_rr, occ, with_mp2=False)
            lam_plain = lam_t_plain + lam_f
            lam_shift = lam_t_shifted + lam_f
            cost_plain = compute_df_qpe_cost(2 * norb, lam_plain, ENDPOINT_EPS_HA, rank_l, nxi)
            cost_shift = compute_df_qpe_cost(2 * norb, lam_shift, ENDPOINT_EPS_HA, rank_l, nxi)
            toff_reduction_pct = 100.0 * (1.0 - cost_shift["total_toffoli"] / cost_plain["total_toffoli"])
            row = {
                "threshold": thr,
                "rank_L": rank_l,
                "eigenvectors_Lxi": nxi,
                "lambda_F_Ha": lam_f,
                "lambda_plain_Ha": lam_plain,
                "lambda_N_shifted_Ha": lam_shift,
                "dE_CCSD_T_mHa": 1e3 * (e_ccsdt_df - e_ccsdt_exact),
                "ccsd_df_converged": conv_df,
                "toffoli_per_step": cost_shift["toffoli_per_step"],
                "walk_steps_plain": cost_plain["walk_steps"],
                "walk_steps_N_shifted": cost_shift["walk_steps"],
                "toffoli_plain": cost_plain["total_toffoli"],
                "toffoli_N_shifted": cost_shift["total_toffoli"],
                "toffoli_reduction_pct": toff_reduction_pct,
                "logical_qubits": cost_shift["logical_qubits"],
            }
            df_rows.append(row)
            print(
                f"[{key} thr={thr:.1e}] L={rank_l}, Lxi={nxi}, ΔE_CCSD(T)={row['dE_CCSD_T_mHa']:+.3f} mHa, "
                f"λ: {lam_plain:.2f}->{lam_shift:.2f} Ha, Toffoli: {cost_plain['total_toffoli']:.3e}->"
                f"{cost_shift['total_toffoli']:.3e} (-{toff_reduction_pct:.1f}%), qubits={cost_shift['logical_qubits']}",
                flush=True,
            )

        e_dmrg = spec["dmrg_m600_ref_Ha"]
        models_out[key] = {
            "active_space": f"{nelec}e,{norb}o",
            "norb": norb,
            "nelec": nelec,
            "system_qubits": 2 * norb,
            "sha256": sha,
            **elec_res,
            "E_DMRG_M600_ref_Ha": e_dmrg,
            "CCSD_T_minus_DMRG_mHa": 1e3 * (e_ccsdt_exact - e_dmrg),
            "HF_weight_vs_DMRG_ref": spec["hf_weight_vs_dmrg600"],
            "expected_QPE_repeats_from_HF": 1.0 / spec["hf_weight_vs_dmrg600"],
            "one_body_lambda": {
                "plain_Ha": lam_t_plain,
                "N_shifted_Ha": lam_t_shifted,
                "mu_median_Ha": mu_opt,
                "reduction_pct": 100.0 * (1.0 - lam_t_shifted / lam_t_plain),
            },
            "df_scan": df_rows,
        }

    m_ii, m_ts = models_out["II"], models_out["TS"]
    barrier_mha = {
        "RHF": 1e3 * (m_ts["E_RHF_Ha"] - m_ii["E_RHF_Ha"]),
        "MP2": 1e3 * (m_ts["E_MP2_Ha"] - m_ii["E_MP2_Ha"]),
        "CCSD": 1e3 * (m_ts["E_CCSD_Ha"] - m_ii["E_CCSD_Ha"]),
        "CCSD_T": 1e3 * (m_ts["E_CCSD_T_Ha"] - m_ii["E_CCSD_T_Ha"]),
        "DMRG_M600_ref": 1e3 * (m_ts["E_DMRG_M600_ref_Ha"] - m_ii["E_DMRG_M600_ref_Ha"]),
    }
    barrier_kcal = {k: v * 1e-3 * HARTREE_KCAL for k, v in barrier_mha.items()}
    df_barrier_err = []
    for r_ii, r_ts in zip(m_ii["df_scan"], m_ts["df_scan"]):
        err_mha = r_ts["dE_CCSD_T_mHa"] - r_ii["dE_CCSD_T_mHa"]
        df_barrier_err.append({
            "threshold": r_ii["threshold"],
            "dE_barrier_mHa": err_mha,
            "within_chem_acc_1.6mHa": abs(err_mha) <= 1.6 and max(abs(r_ii["dE_CCSD_T_mHa"]), abs(r_ts["dE_CCSD_T_mHa"])) <= 1.6,
        })

    return {
        "endpoint_target_eps_Ha": ENDPOINT_EPS_HA,
        "chem_acc_Ha": CHEM_ACC_HA,
        "cost_model_params": {"chi": CHI_BITS, "beta": BETA_BITS, "scheme": "von Burg et al. PRR 2021 DF-QPE"},
        "models": models_out,
        "barrier_TS_minus_II": {
            "mHa": barrier_mha,
            "kcal_mol": barrier_kcal,
            "CCSD_T_vs_DMRG_diff_mHa": abs(barrier_mha["CCSD_T"] - barrier_mha["DMRG_M600_ref"]),
            "df_truncation_error_scan": df_barrier_err,
        },
        "large_active_space_horizon_ref": {
            "II_70e62o": {"logical_qubits": 5253, "toffoli_N_shifted": 16400000000, "lambda_N_shifted_Ha": 301.3},
            "TS_74e65o": {"logical_qubits": 5502, "toffoli_N_shifted": 19700000000, "lambda_N_shifted_Ha": 331.7},
            "classical_disagreement_note": "在 62o/65o 大档活性空间上 CCSD(T) 与受限 M=400 DMRG 的能垒分歧扩大至约 3.4–8.0 mHa（2–5 kcal/mol），构成容错 QPE 的真正目标区间。",
        },
        "wall_time_s": time.monotonic() - t0,
    }


def acceptance(got: dict, ref: dict) -> list[str]:
    fails = []
    for key in ("II", "TS"):
        gm, rm = got["models"][key], ref["models"][key]
        if gm["sha256"] != ARCHIVE_MEMBERS[key]["sha256"]:
            fails.append(f"{key} FCIDUMP SHA-256 不匹配")
        for ek in ("E_RHF_Ha", "E_MP2_Ha", "E_CCSD_Ha", "E_CCSD_T_Ha"):
            if abs(gm[ek] - rm[ek]) > 1e-6:
                fails.append(f"{key} {ek} 差 {gm[ek] - rm[ek]:.2e} Ha")
        row_1e4_g = next(r for r in gm["df_scan"] if abs(r["threshold"] - 1e-4) < 1e-12)
        row_1e4_r = next(r for r in rm["df_scan"] if abs(r["threshold"] - 1e-4) < 1e-12)
        if row_1e4_g["logical_qubits"] != row_1e4_r["logical_qubits"]:
            fails.append(f"{key} 1e-4 逻辑比特数 {row_1e4_g['logical_qubits']} != {row_1e4_r['logical_qubits']}")
        if row_1e4_g["toffoli_N_shifted"] != row_1e4_r["toffoli_N_shifted"]:
            fails.append(f"{key} 1e-4 N移位 Toffoli 数 {row_1e4_g['toffoli_N_shifted']} != {row_1e4_r['toffoli_N_shifted']}")
        if abs(row_1e4_g["dE_CCSD_T_mHa"] - row_1e4_r["dE_CCSD_T_mHa"]) > 1e-3:
            fails.append(f"{key} 1e-4 DF CCSD(T) 截断误差不一致")
    return fails


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=None, help="输出 JSON 路径（非 --check 模式缺省写入 data/m01_df_qpe.json）")
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE, help="FCIDUMP 缓存目录")
    parser.add_argument("--check", action="store_true", help="快速复核（校验 1e-4 档并对照已提交账本验收，不覆盖仓库存档）")
    args = parser.parse_args()

    report = run_m01(args.cache_dir, check_fast=args.check)
    b = report["barrier_TS_minus_II"]
    print(
        f"\n能垒 ΔE‡(TS−II)：RHF={b['mHa']['RHF']:.2f} mHa，MP2={b['mHa']['MP2']:.2f} mHa，"
        f"CCSD={b['mHa']['CCSD']:.2f} mHa，CCSD(T)={b['mHa']['CCSD_T']:.2f} mHa "
        f"（{b['kcal_mol']['CCSD_T']:.2f} kcal/mol；与 DMRG M=600 仅差 {b['CCSD_T_vs_DMRG_diff_mHa']:.2f} mHa）"
    )
    print(f"墙钟耗时：{report['wall_time_s']:.2f} s")

    out_target = args.out if args.out is not None else (None if args.check else COMMITTED)
    if out_target is not None:
        out_path = out_target.resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.check:
        fails = acceptance(report, json.loads(COMMITTED.read_text(encoding="utf-8")))
        for f in fails:
            print(f"  ✗ {f}")
        print("M01 验收判据全部满足。" if not fails else f"{len(fails)} 项验收判据未满足。")
        sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
