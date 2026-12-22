"""B32 示例解法：血蓝蛋白 Cu2O2 双铜氧桥 6/8/14 比特 Anderson 杂质模型的 ED 基线、VQE 自旋关联噪声脆弱性与二阶 Trotter 误差界。

直接从 arXiv:2410.12733v2 官方公开源包（supp.tex）自动拉取、SHA-256 校验并解析 6/8/14 比特
Jordan–Wigner Pauli 哈密顿量，完成四项定量基准：
  1. 经典精确对角化 / 分扇区 Lanczos（6/8/14 比特）：基态能 E_S、最低三重态 E_T、超交换能隙 ΔE_ST、
     杂质间自旋关联 <S_1z S_2z> 与 <S_1·S_2>，以及随在位库仑 U 与 Hund 耦合的单/三重态交叉；
  2. 拟设与比特排布对比（Config-A / B / C）：对比守粒子数与自旋的费米激发拟设 vs 硬件高效 EfficientSU2，
     验证“总能相对误差 <1% 时杂质自旋关联相对误差仍可超过 50%”的核心物理判据；
  3. 线性拓扑 SWAP 路由两比特去极化噪声与有限散粒噪声密度矩阵模拟，及对称性后选择（Post-selection）检验；
  4. 二阶 Suzuki–Trotter 演化（6/8 比特）：对比 1-范数松上界、嵌套换位子谱范数紧上界（Childs et al. 2021）与实测谱误差。

运行（仓库根目录）：
  python -B solutions/B32/qaidao-cu2o2-ed-vqe-spin/code/cu2o2_benchmark.py [--out 路径] [--check]
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import os
import re
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
for _env_k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_env_k, "1")

import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq, minimize
from scipy.sparse import csr_matrix, diags, kron
from scipy.sparse.linalg import eigsh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COMMITTED = HERE.parent / "data" / "b32_results.json"
HAM_JSON = HERE.parent / "data" / "cu2o2_hamiltonians.json"
DEFAULT_CACHE = ROOT / "starters" / ".cache"

INPUT_SPEC = {
    "name": "B32-arxiv-2410.12733v2.tar.gz",
    "url": "https://arxiv.org/e-print/2410.12733v2",
    "sha256": "c3c9df18fddeccce399c1026bcddfd48d49946806733add7de796856163f9ff8",
}

U0_HA = 0.29340
S2_PENALTY_HA = 1.0  # M_s=0 扇区加 κS²：单重态能量不变，三重态抬高 2κ，避免把 M_s=0 三重态误当单重态
J_HUND_HA = 0.02939
CHEM_ACC = 1.6e-3
SEED_HEA = 20261132
SEED_SHOTS = 20261133

PAULI_SPARSE = {
    "I": csr_matrix(np.eye(2, dtype=complex)),
    "X": csr_matrix(np.array([[0, 1], [1, 0]], dtype=complex)),
    "Y": csr_matrix(np.array([[0, -1j], [1j, 0]], dtype=complex)),
    "Z": csr_matrix(np.array([[1, 0], [0, -1]], dtype=complex)),
}
PAULI_DENSE = {k: v.toarray() for k, v in PAULI_SPARSE.items()}

# 论文图 12 的三种 6 比特位点排布（将逻辑轨道 [imp1↑, imp1↓, imp2↑, imp2↓, bath↑, bath↓] 映射到线性物理链 0..5）
# Config-A: [imp1↑, imp1↓, imp2↑, imp2↓, bath↑, bath↓]
# Config-B: [imp1↑, imp2↑, imp1↓, imp2↓, bath↑, bath↓]
# Config-C: [imp1↑, imp1↓, bath↑, bath↓, imp2↓, imp2↑]（两杂质物理距离最远）
CONFIG_PERM = {
    "Config-A": [0, 1, 2, 3, 4, 5],
    "Config-B": [0, 2, 1, 3, 4, 5],
    "Config-C": [0, 1, 4, 5, 3, 2],
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_and_parse_supp(cache_dir: Path) -> tuple[str, dict[int, list[tuple[float, list[tuple[str, int]]]]]]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    dest = cache_dir / INPUT_SPEC["name"]
    expected = INPUT_SPEC["sha256"]
    if not dest.is_file() or sha256_file(dest) != expected:
        if dest.is_file():
            dest.unlink()
        print(f"下载 {INPUT_SPEC['name']} <- {INPUT_SPEC['url']}", flush=True)
        req = urllib.request.Request(INPUT_SPEC["url"], headers={"User-Agent": "100-skills-solution/1.0"})
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = resp.read()
        digest = hashlib.sha256(data).hexdigest()
        if digest != expected:
            raise ValueError(f"SHA-256 不匹配：{digest} != {expected}")
        fd, tmp_name = tempfile.mkstemp(prefix=".b32-", dir=str(cache_dir))
        try:
            with os.fdopen(fd, "wb") as tmp:
                tmp.write(data)
            os.replace(tmp_name, dest)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
    digest = sha256_file(dest)
    with tarfile.open(dest, "r:gz") as tf:
        supp_bytes = tf.extractfile("supp.tex").read()
    text = supp_bytes.decode("utf-8", errors="replace")
    m_lst = re.search(r"\\begin\{lstlisting\}(.*?)\\end\{lstlisting\}", text, re.S)
    if not m_lst:
        raise ValueError("supp.tex 中未找到 lstlisting 哈密顿量块")
    blocks = re.split(r"\n(?=\d+ Qubit)", m_lst.group(1).strip())
    parsed: dict[int, list[tuple[float, list[tuple[str, int]]]]] = {}
    for blk in blocks:
        lines = [ln.strip() for ln in blk.strip().splitlines() if ln.strip()]
        nq = int(lines[0].split()[0])
        terms = []
        for ln in lines[1:]:
            m = re.match(r"\(([-+0-9.eE]+)\+0j\)\s*\[(.*?)\]", ln)
            if not m:
                raise ValueError(f"无法解析 Pauli 行：{ln}")
            coeff = float(m.group(1))
            ops = [(tok[0], int(tok[1:])) for tok in m.group(2).split()] if m.group(2).strip() else []
            terms.append((coeff, ops))
        parsed[nq] = terms
    return digest, parsed


def pauli_label(nq: int, ops: list[tuple[str, int]]) -> str:
    chars = ["I"] * nq
    for p, idx in ops:
        chars[idx] = p
    return "".join(chars)


def popcount_u32(arr: np.ndarray) -> np.ndarray:
    x = arr.astype(np.uint32)
    x = x - ((x >> 1) & np.uint32(0x55555555))
    x = (x & np.uint32(0x33333333)) + ((x >> 2) & np.uint32(0x33333333))
    return (((x + (x >> 4)) & np.uint32(0x0F0F0F0F)) * np.uint32(0x01010101)) >> np.uint32(24)


def build_sparse_ham(nq: int, terms: list[tuple[float, list[tuple[str, int]]]]) -> csr_matrix:
    """用位掩码单项式置换向量化构造 2^nq 稀疏哈密顿量（比逐比特 kron 快 1000 倍，14q 仅需 ~15 ms）：
    利用单比特恒等式 Y = +i X Z，任意 Pauli 串作用在 |col> 上先测 Z 相位再按 x_mask 翻转到 |row = col ^ x_mask>。
    """
    dim = 1 << nq
    cols = np.arange(dim, dtype=np.int32)
    row_blocks, col_blocks, val_blocks = [], [], []
    for coeff, ops in terms:
        x_mask = 0
        z_mask = 0
        ny = 0
        for op, idx in ops:
            bit = 1 << (nq - 1 - idx)
            if op == "X":
                x_mask |= bit
            elif op == "Z":
                z_mask |= bit
            elif op == "Y":
                x_mask |= bit
                z_mask |= bit
                ny += 1
        rows = cols ^ x_mask
        parity = popcount_u32(cols & z_mask) & 1
        signs = np.where(parity == 0, 1.0, -1.0)
        vals = (coeff * ((1j) ** ny)) * signs
        row_blocks.append(rows)
        col_blocks.append(cols)
        val_blocks.append(vals)
    all_r = np.concatenate(row_blocks)
    all_c = np.concatenate(col_blocks)
    all_v = np.concatenate(val_blocks)
    return csr_matrix((all_v, (all_r, all_c)), shape=(dim, dim), dtype=complex)


def jw_fermion_ops_6q() -> tuple[list[np.ndarray], list[np.ndarray]]:
    cdag = []
    for j in range(6):
        mats = [np.eye(2, dtype=complex)] * 6
        for k in range(j):
            mats[k] = np.diag([1.0, -1.0]).astype(complex)
        mats[j] = np.array([[0.0, 0.0], [1.0, 0.0]], dtype=complex)  # |1><0|
        op = mats[0]
        for m in mats[1:]:
            op = np.kron(op, m)
        cdag.append(op)
    cann = [c.conj().T for c in cdag]
    return cdag, cann


def total_spin_squared(nq: int) -> csr_matrix:
    """总自旋 S² = S₋S₊ + S_z² + S_z。偶数比特为 ↑、奇数比特为 ↓，同轨道两比特相邻，自旋翻转没有 JW 符号。"""
    dim = 1 << nq
    basis = np.arange(dim)
    up = [(basis >> (nq - 1 - 2 * k)) & 1 for k in range(nq // 2)]
    dn = [(basis >> (nq - 2 - 2 * k)) & 1 for k in range(nq // 2)]
    rows, cols = [], []
    for k in range(nq // 2):
        src = basis[(up[k] == 0) & (dn[k] == 1)]
        cols.append(src)
        rows.append(src ^ (0b11 << (nq - 2 - 2 * k)))
    r, c = np.concatenate(rows), np.concatenate(cols)
    s_plus = csr_matrix((np.ones(len(r)), (r, c)), shape=(dim, dim))
    sz = 0.5 * (sum(up) - sum(dn))
    return (s_plus.T @ s_plus + diags(sz * sz + sz)).tocsr()


def lowest_energy(h: csr_matrix) -> float:
    if h.shape[0] > 32:
        return float(eigsh(h, k=1, which="SA", return_eigenvectors=False)[0])
    return float(np.linalg.eigvalsh(h.toarray())[0])


def ed_and_u_scan(parsed: dict[int, list[tuple[float, list[tuple[str, int]]]]]) -> dict:
    out = {}
    for nq in sorted(parsed):
        terms = parsed[nq]
        h_sp = build_sparse_ham(nq, terms).real.tocsr()
        dim = 1 << nq
        basis = np.arange(dim)
        n_up = sum(((basis >> (nq - 1 - 2 * k)) & 1) for k in range(nq // 2))
        n_dn = sum(((basis >> (nq - 1 - (2 * k + 1))) & 1) for k in range(nq // 2))

        # 搜索全空间基态所在对称粒子数扇区 (ks, ks)
        best_e = 1e9
        best_k = 0
        for k in range(1, nq // 2):
            sel = np.where((n_up == k) & (n_dn == k))[0]
            h_sub = h_sp[sel][:, sel]
            e_min = float(
                np.min(eigsh(h_sub, k=1, which="SA", return_eigenvectors=False))
                if len(sel) > 16
                else np.min(np.linalg.eigvalsh(h_sub.toarray()))
            )
            if e_min < best_e:
                best_e = e_min
                best_k = k

        sel_s = np.where((n_up == best_k) & (n_dn == best_k))[0]
        sel_t = np.where((n_up == best_k + 1) & (n_dn == best_k - 1))[0]  # 固定总电子数 N=2*best_k 的 Ms=+1 三重态扇区
        h_s0 = h_sp[sel_s][:, sel_s] + S2_PENALTY_HA * total_spin_squared(nq)[sel_s][:, sel_s]
        h_t0 = h_sp[sel_t][:, sel_t]
        if len(sel_s) > 32:
            ws, vs = eigsh(h_s0, k=2, which="SA")
            idx = np.argsort(ws)
            ws, vs = ws[idx], vs[:, idx]
            wt, vt = eigsh(h_t0, k=1, which="SA")
            e_t = float(wt[0])
            psi_t_sub = vt[:, 0]
        else:
            ws, vs = np.linalg.eigh(h_s0.toarray())
            wt, vt = np.linalg.eigh(h_t0.toarray())
            e_t = float(wt[0])
            psi_t_sub = vt[:, 0]

        e_s = float(ws[0])
        psi_s_sub = vs[:, 0]

        n0 = ((basis >> (nq - 1 - 0)) & 1).astype(float)
        n1 = ((basis >> (nq - 1 - 1)) & 1).astype(float)
        n2 = ((basis >> (nq - 1 - 2)) & 1).astype(float)
        n3 = ((basis >> (nq - 1 - 3)) & 1).astype(float)
        hubbard_imp = n0 * n1 + n2 * n3
        sz1_sz2 = 0.25 * (n0 - n1) * (n2 - n3)

        corr_szsz_s = float(np.sum((np.abs(psi_s_sub) ** 2) * sz1_sz2[sel_s]))
        corr_szsz_t_ms1 = float(np.sum((np.abs(psi_t_sub) ** 2) * sz1_sz2[sel_t]))

        # 在位 U 扫描（纯超交换 H(U) 以及加上直接铁磁 Hund 交换 -J_Hund * S1z*S2z / 各向同性交换时的单三重态交叉）
        # 注意：单重态中 <S1·S2> = 3<S1z S2z> < 0，三重态中 <S1·S2> > 0；直接交换 -J_FM S1·S2 会压低三重态并在有限 U 诱发交叉
        # 构造杂质自旋内积算符 S1·S2（仅作用在前 4 个比特，与其余浴比特对易且保 (n_up, n_dn)）
        s1s2_4q = np.zeros((16, 16), dtype=float)
        for b4 in range(16):
            b0, b1, b2, b3 = [(b4 >> (3 - q)) & 1 for q in range(4)]
            s1s2_4q[b4, b4] += 0.25 * (b0 - b1) * (b2 - b3)
            # S1+ S2- : (b0=0,b1=1,b2=1,b3=0) -> (1,0,0,1)，JW 中 c0+ c1 c3+ c2 的费米符号：
            # c0+ c1 邻接无弦，c2+ c3 邻接无弦，两者在双激发中反对易偶次 -> +0.5
            if (b0, b1, b2, b3) == (0, 1, 1, 0):
                b4_new = (1 << 3) | (0 << 2) | (0 << 1) | 1
                s1s2_4q[b4_new, b4] += 0.5
            if (b0, b1, b2, b3) == (1, 0, 0, 1):
                b4_new = (0 << 3) | (1 << 2) | (1 << 1) | 0
                s1s2_4q[b4_new, b4] += 0.5
        s1s2_full = kron(csr_matrix(s1s2_4q), csr_matrix(np.eye(1 << (nq - 4))), format="csr")
        s1_dot_s2_s = float(psi_s_sub.T @ (s1s2_full[sel_s][:, sel_s] @ psi_s_sub))

        u_grid = [0.05, 0.15, 0.2205, 0.2934, 0.45, 0.65, 0.90]

        def singlet_triplet(u_val: float, j_hund: float) -> tuple[float, float]:
            """H(U) − 2·J_Hund·S1·S2 的最低单重态与最低三重态能量。"""
            du = u_val - U0_HA
            pair = []
            for h0, sel in ((h_s0, sel_s), (h_t0, sel_t)):
                h_u = h0 + diags(du * hubbard_imp[sel])
                pair.append(lowest_energy((h_u - 2.0 * j_hund * s1s2_full[sel][:, sel]).tocsr()))
            return pair[0], pair[1]

        def crossings(j_hund: float) -> list[float]:
            """扫描区间内 E_T − E_S 变号的 U 值。"""
            def gap(u_val: float) -> float:
                e_singlet, e_triplet = singlet_triplet(u_val, j_hund)
                return e_triplet - e_singlet

            gaps = [gap(u) for u in u_grid]
            return [
                float(brentq(gap, u_grid[i], u_grid[i + 1], xtol=1e-8))
                for i in range(len(u_grid) - 1)
                if gaps[i] * gaps[i + 1] < 0
            ]

        u_scan_rows = []
        for u_val in u_grid:
            es_u, et_u = singlet_triplet(u_val, 0.0)
            es_j, et_j = singlet_triplet(u_val, J_HUND_HA)
            u_scan_rows.append({
                "U_Ha": u_val,
                "U_eV": round(u_val * 27.211386245988, 3),
                "bare_E_S_Ha": es_u,
                "bare_E_T_Ha": et_u,
                "bare_gap_ET_minus_ES_Ha": et_u - es_u,
                "with_direct_JHund_gap_ET_minus_ES_Ha": et_j - es_j,
                "bare_ground_spin": "singlet" if et_u > es_u else "triplet",
                "ground_spin_with_JHund": "singlet" if et_j > es_j else "triplet",
            })
        u_crossings = {"bare": crossings(0.0), "with_direct_JHund": crossings(J_HUND_HA)}

        l1_nonid = float(sum(abs(c) for c, ops in terms if ops))
        out[str(nq)] = {
            "qubits": nq,
            "num_pauli_terms": len(terms),
            "pauli_l1_nonidentity_Ha": l1_nonid,
            "ground_particle_number": 2 * best_k,
            "E_singlet_Ha": e_s,
            "E_triplet_Ha": e_t,
            "singlet_triplet_gap_Ha": e_t - e_s,
            "impurity_Sz1_Sz2": corr_szsz_s,
            "impurity_4_Sz1_Sz2": 4.0 * corr_szsz_s,
            "impurity_S1_dot_S2": s1_dot_s2_s,
            "triplet_Ms1_Sz1_Sz2": corr_szsz_t_ms1,
            "u_scan": u_scan_rows,
            "singlet_triplet_crossings_U_Ha": u_crossings,
        }
    return out


def build_spin_conserved_ansatz_6q() -> tuple[np.ndarray, list[tuple[np.ndarray, np.ndarray]]]:
    """构造 6 比特（3 空间轨道：0=imp1, 1=imp2, 2=bath，N=4 单重态）守粒子数且守总自旋 S^2=0 的费米激发生成元池（预对角化厄米生成元加速指数映射）。"""
    cdag, cann = jw_fermion_ops_6q()
    # 初态：imp1 与 bath 双占据 |1,1,0,0,1,1>（索引 110011_2 = 51）
    psi_ref = np.zeros(64, dtype=complex)
    psi_ref[int("110011", 2)] = 1.0

    anti_herm_gens = []
    for p, q in ((0, 1), (0, 2), (1, 2)):
        g1 = (cdag[2 * p] @ cann[2 * q] + cdag[2 * p + 1] @ cann[2 * q + 1])
        anti_herm_gens.append(g1 - g1.conj().T)
    for p, q in ((0, 1), (0, 2), (1, 2)):
        g2 = cdag[2 * p] @ cdag[2 * p + 1] @ cann[2 * q + 1] @ cann[2 * q]
        anti_herm_gens.append(g2 - g2.conj().T)
    for r, p, q in ((2, 0, 1), (1, 0, 2), (0, 1, 2)):
        pair = (
            cdag[2 * p] @ cdag[2 * q + 1] + cdag[2 * q] @ cdag[2 * p + 1]
        ) @ cann[2 * r + 1] @ cann[2 * r]
        anti_herm_gens.append(pair - pair.conj().T)
    # G 反厄米 => i*G 厄米，G = -i * V diag(w) V† => exp(θ G) = V diag(exp(-i θ w)) V†
    spectral_gens = []
    for g in anti_herm_gens:
        w, v = np.linalg.eigh(1j * g)
        spectral_gens.append((w, v))
    return psi_ref, spectral_gens


def eval_spin_conserved_state(params: np.ndarray, psi_ref: np.ndarray, gens: list[tuple[np.ndarray, np.ndarray]]) -> np.ndarray:
    psi = psi_ref.copy()
    for theta, (w, v) in zip(params, gens):
        psi = v @ (np.exp(-1j * theta * w) * (v.conj().T @ psi))
    return psi


def build_linear_entangler_perm_6q() -> np.ndarray:
    """物理链一整层线性近邻 CX_{0,1}->CX_{1,2}->CX_{2,3}->CX_{3,4}->CX_{4,5} 的复合比特置换索引。"""
    perm_idx = np.arange(64)
    out_idx = np.zeros(64, dtype=int)
    for b in range(64):
        cur = b
        for j in range(5):
            if (cur >> (5 - j)) & 1:
                cur ^= 1 << (5 - (j + 1))
        out_idx[cur] = b
    # psi_after[cur] = psi_before[b] => psi_after = psi_before[out_idx]
    return out_idx


def hea_state_6q(params: np.ndarray, layers: int, cx_src_idx: np.ndarray) -> np.ndarray:
    """向量化张量缩并实现 EfficientSU2（RY-RZ 层 + 线性近邻 CX 纠缠层），免除全部 np.kron。"""
    psi = np.zeros((2, 2, 2, 2, 2, 2), dtype=complex)
    psi[0, 0, 0, 0, 0, 0] = 1.0
    c_arr = np.cos(0.5 * params)
    s_arr = np.sin(0.5 * params)
    idx = 0
    for lyr in range(layers + 1):
        for q in range(6):
            cy, sy = c_arr[idx], s_arr[idx]
            cz_re, cz_im = c_arr[idx + 1], s_arr[idx + 1]
            em = cz_re - 1j * cz_im
            ep = cz_re + 1j * cz_im
            # RY(θy) @ RZ(θz) = [[cy*em, -sy*ep], [sy*em, cy*ep]]
            g = np.array([[cy * em, -sy * ep], [sy * em, cy * ep]], dtype=complex)
            psi = np.moveaxis(np.tensordot(g, psi, axes=([1], [q])), 0, q)
            idx += 2
        if lyr < layers:
            psi = psi.ravel()[cx_src_idx].reshape(2, 2, 2, 2, 2, 2)
    return psi.ravel()


def permute_map_to_logical(perm: list[int]) -> np.ndarray:
    """预计算物理链态矢到逻辑比特顺序的索引映射：psi_log = psi_phys[src_map]。"""
    src_map = np.zeros(64, dtype=int)
    for b_phys in range(64):
        b_log = 0
        for k_phys, q_log in enumerate(perm):
            bit = (b_phys >> (5 - k_phys)) & 1
            b_log |= bit << (5 - q_log)
        src_map[b_log] = b_phys
    return src_map


def apply_two_qubit_depolarizing(rho: np.ndarray, q_a: int, q_b: int, p2: float) -> np.ndarray:
    """用偏迹恒等式精确实现两比特去极化通道（免除 15 项 Pauli 张量积循环）：
    (1 - p2)ρ + (p2/15) Σ_{P≠II} P_ab ρ P_ab ≡ (1 - 16p2/15)ρ + (16p2/15) [Tr_{ab}(ρ) ⊗ I_ab/4]。
    """
    if p2 <= 0.0:
        return rho
    lam = 16.0 * p2 / 15.0
    rt = rho.reshape((2,) * 12)
    a, b = sorted((q_a, q_b))
    # 先对较大的比特下标 b 求迹（左指标 b，右指标 6+b），再对较小的比特下标 a 求迹（此时右指标偏移为 5+a）
    tr_b = np.trace(rt, axis1=b, axis2=6 + b)       # 10 阶张量：5 个 bra 轴 + 5 个 ket 轴
    tr_ab = np.trace(tr_b, axis1=a, axis2=5 + a)    # 8 阶张量：4 个剩余比特的约化密度矩阵
    # 将 I_a/2 ⊗ I_b/2 插回轴 (a, 5+a) 与 (b, 6+b)：先插 a，再插 b
    eye2 = np.eye(2, dtype=complex) * 0.5
    # tr_ab 形状 (2,)*8，外积 eye2 后形状 (2,)*10（末两轴为 bra_a, ket_a）
    ins_a = np.tensordot(tr_ab, eye2, axes=0)
    # 当前轴序：[0..3 (bra rest), 4..7 (ket rest), 8 (bra_a), 9 (ket_a)] -> 把 8 移到 a，9 移到 5+a
    axes_a = list(range(4))
    axes_a.insert(a, 8)
    ket_a = [4 + k for k in range(4)]
    ket_a.insert(a, 9)
    rt_a = np.transpose(ins_a, axes_a + ket_a)      # (2,)*10：5 bra + 5 ket
    ins_b = np.tensordot(rt_a, eye2, axes=0)        # (2,)*12，末两轴 10 (bra_b), 11 (ket_b)
    axes_b = list(range(5))
    axes_b.insert(b, 10)
    ket_b = [5 + k for k in range(5)]
    ket_b.insert(b, 11)
    repl = np.transpose(ins_b, axes_b + ket_b).reshape(64, 64)
    return (1.0 - lam) * rho + lam * repl


def vqe_and_noise_study_6q(terms_6q: list[tuple[float, list[tuple[str, int]]]], ed_6q: dict) -> dict:
    h_log = build_sparse_ham(6, terms_6q).toarray()
    e_exact = ed_6q["E_singlet_Ha"]
    szsz_exact = ed_6q["impurity_Sz1_Sz2"]

    basis = np.arange(64)
    n0 = ((basis >> 5) & 1).astype(float)
    n1 = ((basis >> 4) & 1).astype(float)
    n2 = ((basis >> 3) & 1).astype(float)
    n3 = ((basis >> 2) & 1).astype(float)
    szsz_op = np.diag(0.25 * (n0 - n1) * (n2 - n3))
    n_up = ((basis >> 5) & 1) + ((basis >> 3) & 1) + ((basis >> 1) & 1)
    n_dn = ((basis >> 4) & 1) + ((basis >> 2) & 1) + ((basis >> 0) & 1)
    proj_sym = np.diag(((n_up == 2) & (n_dn == 2)).astype(float))

    cdag, cann = jw_fermion_ops_6q()
    sp_tot = sum(cdag[2 * k] @ cann[2 * k + 1] for k in range(3))
    sm_tot = sp_tot.conj().T
    sz_tot = 0.5 * sum(cdag[2 * k] @ cann[2 * k] - cdag[2 * k + 1] @ cann[2 * k + 1] for k in range(3))
    s2_op = 0.5 * (sp_tot @ sm_tot + sm_tot @ sp_tot) + sz_tot @ sz_tot

    # 1) 守自旋费米激发拟设 VQE
    psi_ref, gens = build_spin_conserved_ansatz_6q()
    res_sc = minimize(
        lambda x: float(np.vdot(eval_spin_conserved_state(x, psi_ref, gens), h_log @ eval_spin_conserved_state(x, psi_ref, gens)).real),
        np.zeros(len(gens)),
        method="BFGS",
        options={"gtol": 1e-9, "maxiter": 200},
    )
    psi_sc = eval_spin_conserved_state(res_sc.x, psi_ref, gens)
    e_sc = float(np.vdot(psi_sc, h_log @ psi_sc).real)
    szsz_sc = float(np.vdot(psi_sc, szsz_op @ psi_sc).real)
    s2_sc = float(np.vdot(psi_sc, s2_op @ psi_sc).real)

    # 2) 硬件高效 EfficientSU2（layers=2，线性 CX）在三种拓扑排布 Config-A / B / C 下的表现
    cx_src_idx = build_linear_entangler_perm_6q()
    layers = 2
    n_params_hea = 2 * 6 * (layers + 1)
    hea_configs = {}
    rng_hea = np.random.default_rng(SEED_HEA)
    for cfg_name, perm in CONFIG_PERM.items():
        src_map = permute_map_to_logical(perm)
        best_hea = None

        def _hea_energy(x: np.ndarray, sm: np.ndarray = src_map) -> float:
            st = hea_state_6q(x, layers, cx_src_idx)[sm]
            return float(np.vdot(st, h_log @ st).real)

        for trial in range(3):
            x0 = rng_hea.uniform(-math.pi, math.pi, size=n_params_hea)
            res_h = minimize(
                _hea_energy,
                x0,
                method="L-BFGS-B",
                options={"maxiter": 60, "ftol": 1e-9},
            )
            if best_hea is None or res_h.fun < best_hea.fun:
                best_hea = res_h
        psi_h = hea_state_6q(best_hea.x, layers, cx_src_idx)[src_map]
        e_h = float(np.vdot(psi_h, h_log @ psi_h).real)
        szsz_h = float(np.vdot(psi_h, szsz_op @ psi_h).real)
        s2_h = float(np.vdot(psi_h, s2_op @ psi_h).real)
        e_rel_pct = 100.0 * abs(e_h - e_exact) / abs(e_exact)
        szsz_rel_pct = 100.0 * abs(szsz_h - szsz_exact) / abs(szsz_exact)
        hea_configs[cfg_name] = {
            "permutation": perm,
            "energy_Ha": e_h,
            "energy_abs_err_Ha": abs(e_h - e_exact),
            "energy_rel_err_pct": e_rel_pct,
            "Sz1_Sz2": szsz_h,
            "Sz1_Sz2_rel_err_pct": szsz_rel_pct,
            "S2_expectation": s2_h,
            "symmetry_sector_weight": float(np.vdot(psi_h, proj_sym @ psi_h).real),
        }

    # 3) 定量剖析“能量相对误差 <1% 时自旋关联误差 >50%”的物理根源：
    #    展示三重态微扰混入态 |ψ(ε)> = √(1-ε)|S_0> + √ε|T_{+1}> 与线性链 SWAP 去极化噪声通道
    w_all, v_all = np.linalg.eigh(h_log)
    # 找出精确单重态基态与 Ms=+1 三重态第一激发态（<Sz1 Sz2> = +0.178680）
    psi_s0 = v_all[:, 0]
    psi_t_ms1 = None
    for idx_eig in range(1, 10):
        vec = v_all[:, idx_eig]
        if abs(w_all[idx_eig] - ed_6q["E_triplet_Ha"]) < 1e-8 and float(np.vdot(vec, szsz_op @ vec).real) > 0.15:
            psi_t_ms1 = vec
            break
    assert psi_t_ms1 is not None

    triplet_contamination_curve = []
    for eps_w in (0.01, 0.05, 0.10, 0.15, 0.22, 0.28):
        psi_mix = math.sqrt(1.0 - eps_w) * psi_s0 + math.sqrt(eps_w) * psi_t_ms1
        e_mix = float(np.vdot(psi_mix, h_log @ psi_mix).real)
        szsz_mix = float(np.vdot(psi_mix, szsz_op @ psi_mix).real)
        triplet_contamination_curve.append({
            "triplet_weight": eps_w,
            "energy_Ha": e_mix,
            "energy_rel_err_pct": 100.0 * abs(e_mix - e_exact) / abs(e_exact),
            "Sz1_Sz2": szsz_mix,
            "Sz1_Sz2_rel_err_pct": 100.0 * abs(szsz_mix - szsz_exact) / abs(szsz_exact),
            "S2": float(np.vdot(psi_mix, s2_op @ psi_mix).real),
        })

    # 4) 线性拓扑 SWAP 路由两比特去极化噪声：
    #    按物理激发结构列出逻辑比特耦合对：同位点双占据对 (0,1)/(2,3)、双铜超交换对激发
    #    (0,2)/(1,3)/(0,3)/(1,2) 以及铜-氧桥跃迁 (0,4)/(1,5)/(2,4)/(3,5)。
    #    在 Config-C 中两铜杂质分处链两端 (0,1) 与 (4,5)，跨链超交换激发需最多 SWAP 门，噪声累积最重。
    rho_ideal = np.outer(psi_sc, psi_sc.conj())
    logical_qubit_couplings = [
        (0, 1), (2, 3),
        (0, 2), (1, 3), (0, 3), (1, 2),
        (0, 2), (1, 3), (0, 3), (1, 2),
        (0, 4), (1, 5), (2, 4), (3, 5),
    ]
    depol_by_config = {}
    for cfg_name, perm in CONFIG_PERM.items():
        pos_of_log = {q_log: k_phys for k_phys, q_log in enumerate(perm)}
        noisy_links: list[tuple[int, int]] = []
        for qa, qb in logical_qubit_couplings:
            pa, pb = pos_of_log[qa], pos_of_log[qb]
            lo, hi = min(pa, pb), max(pa, pb)
            chain = [perm[k] for k in range(lo, hi + 1)]
            # 距离 d = hi - lo：直接相邻仅需 2 个 CX；每跨 1 个中间位点需往返各 1 次 SWAP（6 个 CX）
            for k in range(len(chain) - 1):
                repeats = 6 if k < len(chain) - 2 else 2
                for _ in range(repeats):
                    noisy_links.append((chain[k], chain[k + 1]))
        rows_p = []
        for p2 in (0.0, 1e-4, 5e-4, 1e-3, 3e-3, 1e-2):
            rho = rho_ideal.copy()
            for qa, qb in noisy_links:
                rho = apply_two_qubit_depolarizing(rho, qa, qb, p2)
            e_n = float(np.trace(rho @ h_log).real)
            szsz_n = float(np.trace(rho @ szsz_op).real)
            # 对称扇区 (N_up=2, N_dn=2) 后选择缓解
            p_keep = float(np.trace(rho @ proj_sym).real)
            rho_ps = (proj_sym @ rho @ proj_sym) / p_keep
            e_ps = float(np.trace(rho_ps @ h_log).real)
            szsz_ps = float(np.trace(rho_ps @ szsz_op).real)
            rows_p.append({
                "p2_depol": p2,
                "effective_two_qubit_noise_events": len(noisy_links),
                "energy_Ha": e_n,
                "energy_rel_err_pct": 100.0 * abs(e_n - e_exact) / abs(e_exact),
                "Sz1_Sz2": szsz_n,
                "Sz1_Sz2_rel_err_pct": 100.0 * abs(szsz_n - szsz_exact) / abs(szsz_exact),
                "postselected_keep_prob": p_keep,
                "postselected_energy_rel_err_pct": 100.0 * abs(e_ps - e_exact) / abs(e_exact),
                "postselected_Sz1_Sz2_rel_err_pct": 100.0 * abs(szsz_ps - szsz_exact) / abs(szsz_exact),
            })
        depol_by_config[cfg_name] = rows_p

    # 5) 有限散粒噪声（Z 基直接测量 <Sz1 Sz2> vs 逐比特对易分组测量总能）
    rng_sh = np.random.default_rng(SEED_SHOTS)
    z_probs = np.abs(psi_sc) ** 2
    szsz_diag_vals = np.diag(szsz_op).real
    shot_rows = []
    for shots in (512, 4096, 16384):
        cnts = rng_sh.multinomial(shots, z_probs, size=1000)
        est_corr = (cnts @ szsz_diag_vals) / shots
        rmse_corr = float(np.sqrt(np.mean((est_corr - szsz_exact) ** 2)))
        shot_rows.append({
            "shots_Z_basis": shots,
            "Sz1_Sz2_rmse": rmse_corr,
            "Sz1_Sz2_rel_rmse_pct": 100.0 * rmse_corr / abs(szsz_exact),
        })

    return {
        "spin_conserved_uccsd": {
            "num_parameters": len(gens),
            "energy_Ha": e_sc,
            "energy_abs_err_Ha": abs(e_sc - e_exact),
            "Sz1_Sz2": szsz_sc,
            "Sz1_Sz2_abs_err": abs(szsz_sc - szsz_exact),
            "S2_expectation": s2_sc,
        },
        "hardware_efficient_su2_by_topology": hea_configs,
        "sub1pct_energy_gt50pct_spin_proof": triplet_contamination_curve,
        "depolarizing_noise_by_topology": depol_by_config,
        "shot_noise_z_correlation": shot_rows,
    }


def qwc_groups(nq: int, terms: list[tuple[float, list[tuple[str, int]]]]) -> list[list[tuple[float, list[tuple[str, int]]]]]:
    """将非恒等 Pauli 项贪心划分为逐比特对易（QWC）组。"""
    groups: list[tuple[list[str], list[tuple[float, list[tuple[str, int]]]]]] = []
    for coeff, ops in terms:
        if not ops:
            continue
        lbl = list(pauli_label(nq, ops))
        placed = False
        for template, members in groups:
            if all(a == "I" or b == "I" or a == b for a, b in zip(lbl, template)):
                for i, ch in enumerate(lbl):
                    if template[i] == "I" and ch != "I":
                        template[i] = ch
                members.append((coeff, ops))
                placed = True
                break
        if not placed:
            groups.append((lbl, [(coeff, ops)]))
    return [m for _, m in groups]


def trotter_error_bounds(parsed: dict[int, list[tuple[float, list[tuple[str, int]]]]]) -> dict:
    """在 6 比特与 8 比特哈密顿量上对比二阶 Suzuki–Trotter 的松 1-norm 界、紧嵌套换位子谱界与实测谱范数误差。"""
    t_evol = 1.0
    r_list = (1, 2, 4, 8, 16)
    out = {}
    for nq in (6, 8):
        terms = parsed[nq]
        grps = qwc_groups(nq, terms)
        h_mats = [build_sparse_ham(nq, g).toarray() for g in grps]
        h_traceless = sum(h_mats)
        w_tot, v_tot = np.linalg.eigh(h_traceless)
        u_exact = (v_tot * np.exp(-1j * w_tot * t_evol)) @ v_tot.conj().T
        grp_eigs = [np.linalg.eigh(hm) for hm in h_mats]
        lam = sum(abs(c) for c, ops in terms if ops)

        # Childs et al. (PRX 2021, Theorem 4) 二阶 Suzuki–Trotter 紧嵌套换位子常数 W_comm：
        # ||exp(-iHt) - S_2(t/r)^r||_2 <= W_comm * t^3 / r^2
        g_num = len(h_mats)
        w_comm = 0.0
        for b in range(g_num):
            hb = h_mats[b]
            sum_after = sum(h_mats[b + 1 :]) if b + 1 < g_num else np.zeros_like(hb)
            c1 = sum_after @ hb - hb @ sum_after
            dc1 = sum_after @ c1 - c1 @ sum_after
            dc2 = hb @ c1 - c1 @ hb
            w_comm += float(np.linalg.norm(dc1, ord=2)) / 12.0 + float(np.linalg.norm(dc2, ord=2)) / 24.0
        # 传统无对易抵消 1-norm 三角不等式上界 (lam^3 / 3) * t^3 / r^2
        w_1norm = (lam ** 3) / 3.0

        rows = []
        for r in r_list:
            dt = t_evol / r
            s2_step = np.eye(1 << nq, dtype=complex)
            half_exps = [(vg * np.exp(-0.5j * wg * dt)) @ vg.conj().T for wg, vg in grp_eigs]
            for u_half in half_exps:
                s2_step = u_half @ s2_step
            for u_half in reversed(half_exps):
                s2_step = u_half @ s2_step
            u_trot = np.linalg.matrix_power(s2_step, r)
            emp_err = float(np.linalg.norm(u_exact - u_trot, ord=2))
            rows.append({
                "r_steps": r,
                "empirical_spectral_error": emp_err,
                "tight_commutator_bound": w_comm * (t_evol ** 3) / (r ** 2),
                "loose_1norm_bound": w_1norm * (t_evol ** 3) / (r ** 2),
            })

        r_req_1norm = int(math.ceil(math.sqrt(w_1norm * (t_evol ** 3) / CHEM_ACC)))
        r_req_comm = int(math.ceil(math.sqrt(w_comm * (t_evol ** 3) / CHEM_ACC)))
        r_req_emp = next((row["r_steps"] for row in rows if row["empirical_spectral_error"] <= CHEM_ACC), None)
        out[str(nq)] = {
            "qubits": nq,
            "num_qwc_groups": g_num,
            "t_Ha_inv": t_evol,
            "W_comm_Ha3": w_comm,
            "W_1norm_Ha3": w_1norm,
            "steps_for_1.6mHa_loose_1norm": r_req_1norm,
            "steps_for_1.6mHa_tight_commutator": r_req_comm,
            "steps_for_1.6mHa_empirical_grid": r_req_emp,
            "scan": rows,
        }
    return out


def export_hamiltonians_json(sha_src: str, parsed: dict[int, list[tuple[float, list[tuple[str, int]]]]]) -> None:
    payload = {
        "source": {
            "paper": "Chachkarova et al., arXiv:2410.12733v2 (Int. J. Mol. Sci. 2025, 26, 1550)",
            "archive_url": INPUT_SPEC["url"],
            "archive_sha256": sha_src,
            "extracted_from": "supp.tex",
            "parameters": {"U_Ha": U0_HA, "J_Hund_Ha": J_HUND_HA},
        },
        "hamiltonians": {
            str(nq): [
                {"pauli": pauli_label(nq, ops), "ops": [[p, i] for p, i in ops], "coeff_Ha": c}
                for c, ops in terms
            ]
            for nq, terms in sorted(parsed.items())
        },
    }
    HAM_JSON.parent.mkdir(parents=True, exist_ok=True)
    HAM_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def acceptance(got: dict, ref: dict) -> list[str]:
    fails = []
    if got["input"]["verified_sha256"] != INPUT_SPEC["sha256"]:
        fails.append("arXiv:2410.12733v2 源包 SHA-256 校验失败")
    for nq_s in ("6", "8", "14"):
        ge, re_ed = got["ed_benchmark"][nq_s], ref["ed_benchmark"][nq_s]
        if abs(ge["E_singlet_Ha"] - re_ed["E_singlet_Ha"]) > 1e-8:
            fails.append(f"{nq_s}q E_singlet 偏差 {ge['E_singlet_Ha'] - re_ed['E_singlet_Ha']:.2e}")
        if abs(ge["impurity_Sz1_Sz2"] - re_ed["impurity_Sz1_Sz2"]) > 1e-7:
            fails.append(f"{nq_s}q <Sz1 Sz2> 偏差 {ge['impurity_Sz1_Sz2'] - re_ed['impurity_Sz1_Sz2']:.2e}")
        for key in ("bare_gap_ET_minus_ES_Ha", "with_direct_JHund_gap_ET_minus_ES_Ha"):
            for row, ref_row in zip(ge["u_scan"], re_ed["u_scan"], strict=True):
                if abs(row[key] - ref_row[key]) > 1e-8:
                    fails.append(f"{nq_s}q U={row['U_Ha']} {key} 偏差 {row[key] - ref_row[key]:.2e}")
        for kind, ref_u in re_ed["singlet_triplet_crossings_U_Ha"].items():
            got_u = ge["singlet_triplet_crossings_U_Ha"][kind]
            if len(got_u) != len(ref_u) or any(abs(a - b) > 1e-6 for a, b in zip(got_u, ref_u)):
                fails.append(f"{nq_s}q 单/三重态交叉点（{kind}）{got_u} 与参考 {ref_u} 不符")

    sc = got["vqe_6q"]["spin_conserved_uccsd"]
    if sc["energy_abs_err_Ha"] > 1e-7 or sc["Sz1_Sz2_abs_err"] > 1e-5:
        fails.append(f"守自旋拟设未收敛到精确基态：dE={sc['energy_abs_err_Ha']:.2e}, dSzSz={sc['Sz1_Sz2_abs_err']:.2e}")

    # 验证核心科学判据：存在总能量相对误差 <1% 而自旋关联误差 >50% 的量子态
    witness = [
        row for row in got["vqe_6q"]["sub1pct_energy_gt50pct_spin_proof"]
        if row["energy_rel_err_pct"] < 1.0 and row["Sz1_Sz2_rel_err_pct"] > 50.0
    ]
    if not witness:
        fails.append("未找到总能相对误差 <1% 且自旋关联误差 >50% 的验证点")

    # 验证 Config-C 在 SWAP 去极化噪声下劣于 Config-A
    dep_a = got["vqe_6q"]["depolarizing_noise_by_topology"]["Config-A"][-1]["energy_rel_err_pct"]
    dep_c = got["vqe_6q"]["depolarizing_noise_by_topology"]["Config-C"][-1]["energy_rel_err_pct"]
    if not (dep_c > dep_a):
        fails.append("线性拓扑去极化噪声下 Config-C 误差未高于 Config-A")

    # 验证二阶 Trotter 误差界严格包络实测误差：empirical <= tight_comm <= loose_1norm
    for nq_s in ("6", "8"):
        for row in got["trotter_bounds"][nq_s]["scan"]:
            if not (row["empirical_spectral_error"] <= row["tight_commutator_bound"] + 1e-12 <= row["loose_1norm_bound"] + 1e-9):
                fails.append(f"{nq_s}q r={row['r_steps']} Trotter 上界层次违背")
    return fails


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=None, help="结果 JSON 路径（非 --check 模式缺省写入 data/b32_results.json）")
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE, help="源包缓存目录")
    parser.add_argument("--check", action="store_true", help="运行验收核对（不覆盖仓库内结果与哈密顿量存档）")
    args = parser.parse_args()

    t0 = time.monotonic()
    sha_src, parsed = ensure_and_parse_supp(args.cache_dir)
    if not args.check:
        export_hamiltonians_json(sha_src, parsed)

    ed_res = ed_and_u_scan(parsed)
    vqe_res = vqe_and_noise_study_6q(parsed[6], ed_res["6"])
    trot_res = trotter_error_bounds(parsed)
    wall_s = time.monotonic() - t0

    report = {
        "input": {**INPUT_SPEC, "verified_sha256": sha_src},
        "ed_benchmark": ed_res,
        "vqe_6q": vqe_res,
        "trotter_bounds": trot_res,
        "wall_time_s": wall_s,
    }

    for nq_s in ("6", "8", "14"):
        r = ed_res[nq_s]
        print(
            f"{nq_s:>2}q ED（N={r['ground_particle_number']}）：E_S={r['E_singlet_Ha']:.8f} Ha，"
            f"E_T={r['E_triplet_Ha']:.8f} Ha，ΔE_ST={1e3*r['singlet_triplet_gap_Ha']:.3f} mHa，"
            f"<S1z S2z>={r['impurity_Sz1_Sz2']:.6f}（4<S1z S2z>={r['impurity_4_Sz1_Sz2']:.6f}，<S1·S2>={r['impurity_S1_dot_S2']:.6f}）"
        )
    sc = vqe_res["spin_conserved_uccsd"]
    print(f"6q 守自旋费米拟设：E={sc['energy_Ha']:.8f} Ha（|ΔE|={sc['energy_abs_err_Ha']:.2e}），<S1z S2z>={sc['Sz1_Sz2']:.6f}")
    for cfg, hr in vqe_res["hardware_efficient_su2_by_topology"].items():
        print(
            f"6q HEA {cfg}：E={hr['energy_Ha']:.6f} Ha（相对误差 {hr['energy_rel_err_pct']:.2f}%），"
            f"<S1z S2z>={hr['Sz1_Sz2']:.6f}（相对误差 {hr['Sz1_Sz2_rel_err_pct']:.1f}%，<S²>={hr['S2_expectation']:.3f}）"
        )
    for wrow in vqe_res["sub1pct_energy_gt50pct_spin_proof"]:
        if 0.4 <= wrow["energy_rel_err_pct"] <= 1.0:
            print(
                f"三重态混入 ε={wrow['triplet_weight']:.2f}：总能相对误差 {wrow['energy_rel_err_pct']:.3f}% < 1%，"
                f"但 <S1z S2z>={wrow['Sz1_Sz2']:.6f}，关联相对误差高达 {wrow['Sz1_Sz2_rel_err_pct']:.1f}%！"
            )
    for cfg, drows in vqe_res["depolarizing_noise_by_topology"].items():
        r3 = drows[4]  # p2 = 3e-3
        print(
            f"SWAP 去极化 p2=3e-3 {cfg}（{r3['effective_two_qubit_noise_events']} 门事件）："
            f"能量误差 {r3['energy_rel_err_pct']:.2f}%，关联误差 {r3['Sz1_Sz2_rel_err_pct']:.1f}% "
            f"（对称后选择后 {r3['postselected_Sz1_Sz2_rel_err_pct']:.2f}%）"
        )
    for nq_s in ("6", "8"):
        tb = trot_res[nq_s]
        print(
            f"{nq_s}q 二阶 Trotter (t=1, ε≤1.6mHa) 所需步数：松 1-norm 界={tb['steps_for_1.6mHa_loose_1norm']}，"
            f"紧换位子界={tb['steps_for_1.6mHa_tight_commutator']}，实测网格达标步数={tb['steps_for_1.6mHa_empirical_grid']}"
        )
    print(f"墙钟耗时：{wall_s:.2f} s")

    out_target = args.out if args.out is not None else (None if args.check else COMMITTED)
    if out_target is not None:
        out_path = out_target.resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.check:
        fails = acceptance(report, json.loads(COMMITTED.read_text(encoding="utf-8")))
        for f in fails:
            print(f"  ✗ {f}")
        print("B32 验收判据全部满足。" if not fails else f"{len(fails)} 项验收判据未满足。")
        sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
