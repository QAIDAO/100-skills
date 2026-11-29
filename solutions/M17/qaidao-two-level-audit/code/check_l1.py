"""用显式 8 比特 Jordan–Wigner 展开核对 pauli_l1 公式，并核对子块 FCI 与作者文档串一致（纯 NumPy，无需 Qiskit）。"""

from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import m17_two_level as M  # noqa: E402


def build_annihilators(nq: int) -> list[np.ndarray]:
    i2 = np.eye(2, dtype=float)
    z2 = np.diag([1.0, -1.0])
    sp = np.array([[0.0, 1.0], [0.0, 0.0]])  # |0><1| annihilates |1> -> |0>
    ops = []
    for j in range(nq):
        mats = [i2] * (nq - j - 1) + [sp] + [z2] * j
        op = mats[0]
        for m in mats[1:]:
            op = np.kron(op, m)
        ops.append(op)
    return ops


def jw_matrix(h: np.ndarray, g: np.ndarray) -> np.ndarray:
    n = h.shape[0]
    nq = 2 * n
    dim = 1 << nq
    a = build_annihilators(nq)
    ad = [x.T for x in a]
    so = lambda p, s: 2 * p + s
    H = np.zeros((dim, dim), dtype=float)
    for p in range(n):
        for q in range(n):
            if abs(h[p, q]) > 1e-14:
                for s in range(2):
                    H += h[p, q] * (ad[so(p, s)] @ a[so(q, s)])
    for p in range(n):
        for q in range(n):
            for r in range(n):
                for t in range(n):
                    v = g[p, q, r, t]
                    if abs(v) < 1e-14:
                        continue
                    for s in range(2):
                        for u in range(2):
                            if so(p, s) == so(r, u) or so(q, s) == so(t, u):
                                continue
                            H += 0.5 * v * (ad[so(p, s)] @ ad[so(r, u)] @ a[so(t, u)] @ a[so(q, s)])
    return H


def pauli_coeffs_fwht(H: np.ndarray, nq: int) -> tuple[float, int]:
    """用快速 Walsh–Hadamard 迹分解精确提取全部 4^nq 个实对称/厄米 Pauli 系数。"""
    dim = 1 << nq
    coeffs_l1 = 0.0
    n_terms = 0
    # 按异或掩码 x_mask 逐块做 Z 方向 Walsh–Hadamard 变换（厄米实矩阵只有偶数个 Y，相位由 (-i)^n_y 决定）
    idx = np.arange(dim)
    for x_mask in range(dim):
        diag_slice = H[idx, idx ^ x_mask]  # <i | H | i ^ x_mask>
        # 1D FWHT over nq bits: w[z_mask] = sum_i (-1)^(popcount(i & z_mask)) diag_slice[i]
        w = diag_slice.astype(float).copy()
        step = 1
        while step < dim:
            w = w.reshape(-1, 2 * step)
            u, v = w[:, :step].copy(), w[:, step:].copy()
            w[:, :step] = u + v
            w[:, step:] = u - v
            w = w.ravel()
            step <<= 1
        w /= dim
        for z_mask in range(dim):
            if x_mask == 0 and z_mask == 0:
                continue  # identity
            ny = (x_mask & z_mask).bit_count()
            if ny % 2 == 1:
                continue  # 实对称矩阵上奇个 Y 的迹恒为 0
            c = abs(float(w[z_mask]))
            if c > 1e-12:
                coeffs_l1 += c
                n_terms += 1
    return coeffs_l1, n_terms


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else None
    fcidump_co2, _ = M.ensure_fcidump('CO2', src, M.DEFAULT_CACHE)
    h1, eri, _ = M.load_fcidump(fcidump_co2, 0)
    act = [6, 7, 8, 9]
    for label, (h, g) in {
        'subblock': (h1[np.ix_(act, act)], eri[np.ix_(act, act, act, act)]),
        'embedded': M.embed(h1, eri, act, [0, 1, 2, 3, 4, 5]),
    }.items():
        H = jw_matrix(h, g)
        l1, n_terms = pauli_coeffs_fwht(H, 8)
        formula = M.pauli_l1(h, g)
        diff = abs(l1 - formula)
        print(f'{label}: explicit JW l1={l1:.15f}, formula={formula:.15f}, diff={diff:.2e}, n_terms={n_terms}')
        assert diff < 1e-12, (label, l1, formula)
        w = np.linalg.eigvalsh(H)
        print(f'  lowest eig (all sectors): {w[0]:.12f}')
    f = M.run_fci(h1[np.ix_(act, act)], eri[np.ix_(act, act, act, act)], 2, singlet=True)
    print('subblock FCI', f['E'], 'author', M.AUTHOR_REDUCED_FCI['CO2'])
    assert abs(f['E'] - M.AUTHOR_REDUCED_FCI['CO2']) < 1e-9


if __name__ == '__main__':
    main()
