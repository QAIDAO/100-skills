"""C07 入门：自由基对自旋化学连续反应通道与 3/5 量子比特读出方差对比。

做四件事，仅依赖 numpy 与 scipy，约 4 秒在笔记本 CPU 上完成：
1. 下载并校验 arXiv:2211.15427v1 官方 e-print 源包的 SHA-256，核验内含论文 TeX 源码；
2. 经典基线：构建 10 态（8 个三自旋自由基态 + S/T 两个反应产物架态）的 100×100 Liouvillian 超算符 L，
   用矩阵指数 expm(L·t) 精确传播，并与 8 维本征谱连续积分效应算符 Q_S(t), Q_T(t) 交叉核验全通道精度；
3. 量子端：在同一总 Born 测量预算 B = (8n + 1) M（M=8192，冻结随机种子 2026104901/02/03）下对比三种开放量子读出：
   （a）17 分支 5 比特 Sz.-Nagy 收缩酉扩张（完整 10 态物理通道重构）；
   （b）5 比特三结果等距扩张 POVM（QR 酉补全 V = [√Q_S; √Q_T; √s U; 0]）；
   （c）3 比特 Q_S 本征基旋转加权测量（利用等复合率 Q_T = (1 − s) I − Q_S 压缩比特数与单次测量方差）；
4. 逐项验证方差不等式 Var(Ŷ_3q) ≤ Var(Ŷ_POVM)，并对照 12 组冻结的采样中位误差。

运行：python starters/C07/run.py [--all] [--out results.json]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tarfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
for _env_key in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    os.environ.setdefault(_env_key, "1")

import numpy as np
from scipy.linalg import expm, qr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import check, fetch_inputs  # noqa: E402

SPIN_CONVENTIONS = ("Pauli", "half")
HBAR_VALUES = (1.05457e-32, 1.054571817e-34)
HBAR_TAGS = ("hbar32", "hbar34")
ANGLES_OVER_PI = (0.0, 0.25, 0.5, 0.75, 1.0)
GAMMA_J_PER_T = 9.27e-24
HYPERFINE_T = (1e-4, 1e-4, 2e-4)
GEOMAG_B_T = 5e-5
KD_S_INV = 1e4
DELTA_S = 5e-5
N_STEPS = 15
SAMPLE_STEPS = (1, 5, 15)
SEEDS = (2026104901, 2026104902, 2026104903)
ARMS = ("full17", "povm", "spectral")
ARM_SHORT = {"full17": "17b", "povm": "povm", "spectral": "3q"}


def phase_fix(v: np.ndarray) -> np.ndarray:
    """选定列相位约定；简并子空间内的基仍不唯一。"""
    out = v.copy()
    for j in range(out.shape[1]):
        pivot = int(np.argmax(np.abs(out[:, j])))
        z = out[pivot, j]
        if abs(z) > 0.0:
            out[:, j] *= z.conjugate() / abs(z)
    return out


def build_radical_pair_model(
    spin_conv: str,
    hbar: float,
    theta: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """构建 10 态自由基对哈密顿量、初态与 100×100 Lindblad–Liouvillian 超算符（列优先向量化）。"""
    eye2 = np.eye(2, dtype=np.complex128)
    sx = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
    sy = np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=np.complex128)
    sz = np.diag([1.0, -1.0]).astype(np.complex128)

    def kron3(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
        return np.kron(np.kron(a, b), c)

    factor = 1.0 if spin_conv == "Pauli" else 0.5
    h8 = np.zeros((8, 8), dtype=np.complex128)
    for pauli, a_val in zip((sx, sy, sz), HYPERFINE_T):
        h8 += (factor**2) * a_val * kron3(pauli, eye2, pauli)
    b_vec = (GEOMAG_B_T * math.sin(theta), 0.0, GEOMAG_B_T * math.cos(theta))
    for pauli, b_comp in zip((sx, sy, sz), b_vec):
        h8 += factor * b_comp * (kron3(pauli, eye2, eye2) + kron3(eye2, pauli, eye2))
    h10 = np.zeros((10, 10), dtype=np.complex128)
    h10[:8, :8] = GAMMA_J_PER_T * h8

    singlet = np.array([0.0, 1.0, -1.0, 0.0], dtype=np.complex128) / math.sqrt(2.0)
    triplets = (
        np.array([0.0, 1.0, 1.0, 0.0], dtype=np.complex128) / math.sqrt(2.0),
        np.array([1.0, 0.0, 0.0, 0.0], dtype=np.complex128),
        np.array([0.0, 0.0, 0.0, 1.0], dtype=np.complex128),
    )
    psi8 = np.kron(singlet, np.array([1.0, -1.0], dtype=np.complex128) / math.sqrt(2.0))
    psi10 = np.pad(psi8, (0, 2))

    jumps = []
    p_jumps = []
    rate_amp = math.sqrt(KD_S_INV)
    for nuc in (np.array([1.0, 0.0], dtype=np.complex128), np.array([0.0, 1.0], dtype=np.complex128)):
        for elec, shelf in [(singlet, 8)] + [(tr, 9) for tr in triplets]:
            p_op = np.zeros((10, 10), dtype=np.complex128)
            p_op[shelf, :8] = np.kron(elec, nuc).conj()
            p_jumps.append(p_op)
            jumps.append(rate_amp * p_op)

    spin_s = (p_jumps[0].conj().T @ p_jumps[0] + p_jumps[4].conj().T @ p_jumps[4])[:8, :8]

    eye10 = np.eye(10, dtype=np.complex128)
    hf = h10 / hbar
    liouv = -1j * (np.kron(eye10, hf) - np.kron(hf.T, eye10))
    for j_op in jumps:
        gram = j_op.conj().T @ j_op
        liouv += np.kron(j_op.conj(), j_op) - 0.5 * (np.kron(eye10, gram) + np.kron(gram.T, eye10))
    return hf, psi10, np.outer(psi10, psi10.conj()), liouv, spin_s


def sz_nagy_dilate_probs(k_op: np.ndarray, psi10: np.ndarray) -> np.ndarray:
    """将 10×10 收缩算符嵌入 16×16 并构造 32×32（5 比特）Sz.-Nagy 酉扩张输出 Born 概率。"""
    w16 = np.zeros((16, 16), dtype=np.complex128)
    w16[:10, :10] = k_op
    w16[10:, 10:] = np.eye(6)
    u, s, vh = np.linalg.svd(w16)
    defect = np.sqrt(np.maximum(0.0, 1.0 - s * s))
    dl = (u * defect) @ u.conj().T
    dr = (vh.conj().T * defect) @ vh
    u32 = np.block([[w16, dl], [dr, -w16.conj().T]])
    x32 = np.zeros(32, dtype=np.complex128)
    x32[:10] = psi10
    raw = np.abs(u32 @ x32) ** 2
    return raw / raw.sum()


def main() -> None:
    parser = argparse.ArgumentParser(description="C07 自由基对连续反应通道与 3/5 比特读出方差基准")
    parser.add_argument("--all", action="store_true", help="同时运行 M=1024 与 M=8192 全量 283,668,480 次采样")
    parser.add_argument("--out", type=Path, default=HERE / "results.json", help="结果 JSON 输出路径")
    args = parser.parse_args()

    t_start = time.time()
    tar_path = fetch_inputs(HERE)["C07-arxiv-2211.15427v1.tar.gz"]
    with tarfile.open(tar_path, "r:gz") as tf:
        names = tf.getnames()
    assert any(n.endswith(".tex") for n in names), "arXiv 源包内未找到 TeX 源文件"

    eye8 = np.eye(8, dtype=np.complex128)
    eye10 = np.eye(10, dtype=np.complex128)
    budgets_m = (1024, 8192) if args.all else (8192,)

    max_full100_diff = 0.0
    max_tp_err = 0.0
    variance_advantage_holds = True
    total_shots = 0

    group_seed_errors: dict[tuple[str, int, int], dict[int, list[float]]] = {
        (arm, si, hi): {seed: [] for seed in SEEDS}
        for arm in ARMS
        for si in range(len(SPIN_CONVENTIONS))
        for hi in range(len(HBAR_VALUES))
    }

    for si, spin_conv in enumerate(SPIN_CONVENTIONS):
        for hi, hbar in enumerate(HBAR_VALUES):
            for ai, a_pi in enumerate(ANGLES_OVER_PI):
                theta = float(a_pi * math.pi)
                hf, psi10, rho0, liouv, spin_s = build_radical_pair_model(spin_conv, hbar, theta)
                spin_t = eye8 - spin_s

                eval_h, v_h = np.linalg.eigh(hf[:8, :8])
                v_h = phase_fix(v_h)
                pse = v_h.conj().T @ spin_s @ v_h
                pte = v_h.conj().T @ spin_t @ v_h
                omega = eval_h[:, None] - eval_h[None, :]

                step_mat = expm(DELTA_S * liouv)
                e_power = np.eye(100, dtype=np.complex128)

                exact_yields = np.zeros((N_STEPS + 1, 3), dtype=np.float64)
                exact_yields[0] = [0.0, 0.0, 1.0]
                full17_probs_by_n: list[list[np.ndarray]] = []
                povm_probs_by_n: list[np.ndarray] = []
                spectral_probs_by_n: list[np.ndarray] = []
                lam_s_by_n: list[np.ndarray] = []
                surv_by_n: list[float] = []

                for n in range(1, N_STEPS + 1):
                    t_sec = n * DELTA_S
                    surv = math.exp(-KD_S_INV * t_sec)
                    surv_by_n.append(surv)

                    kernel = KD_S_INV * (-np.expm1((-KD_S_INV + 1j * omega) * t_sec)) / (KD_S_INV - 1j * omega)
                    raw_q = (v_h @ (pse * kernel) @ v_h.conj().T, v_h @ (pte * kernel) @ v_h.conj().T)

                    u8 = (v_h * np.exp(-1j * eval_h * t_sec)) @ v_h.conj().T
                    k0 = np.zeros((10, 10), dtype=np.complex128)
                    k0[:8, :8] = math.sqrt(surv) * u8
                    k0[8:, 8:] = np.eye(2)
                    kraus = [k0]
                    q_roots = []
                    q_vecs = []
                    q_used = []
                    for branch in range(2):
                        lam, vec = np.linalg.eigh(raw_q[branch])
                        vec = phase_fix(vec)
                        used = np.clip(lam, 0.0, 1.0)
                        q_used.append(used)
                        q_vecs.append(vec)
                        q_roots.append((vec * np.sqrt(used)) @ vec.conj().T)
                        for j in range(8):
                            w = np.zeros((10, 10), dtype=np.complex128)
                            w[8 + branch, :8] = math.sqrt(float(used[j])) * vec[:, j].conj()
                            kraus.append(w)

                    tp_err = float(np.max(np.abs(sum(k.conj().T @ k for k in kraus) - eye10)))
                    max_tp_err = max(max_tp_err, tp_err)
                    chan_kraus = sum(np.kron(k.conj(), k) for k in kraus)
                    e_power = step_mat @ e_power
                    max_full100_diff = max(max_full100_diff, float(np.max(np.abs(chan_kraus - e_power))))

                    rho_t = (e_power @ rho0.reshape(100, order="F")).reshape((10, 10), order="F")
                    y_s, y_t, y_surv = float(rho_t[8, 8].real), float(rho_t[9, 9].real), float(np.trace(rho_t[:8, :8]).real)
                    exact_yields[n] = [y_s, y_t, y_surv]

                    full17_probs_by_n.append([sz_nagy_dilate_probs(k, psi10) for k in kraus])

                    v_iso = np.vstack([q_roots[0], q_roots[1], math.sqrt(surv) * u8, np.zeros((8, 8), dtype=np.complex128)])
                    q_full, _ = qr(v_iso, mode="full")
                    u_povm = np.column_stack([v_iso, phase_fix(q_full[:, 8:])])
                    init32 = np.zeros(32, dtype=np.complex128)
                    init32[:8] = psi10[:8]
                    raw_povm = np.abs(u_povm @ init32) ** 2
                    povm_probs_by_n.append(raw_povm / raw_povm.sum())

                    v_s = q_vecs[0]
                    lam_s = q_used[0]
                    raw_spec = np.abs(v_s.conj().T @ psi10[:8]) ** 2
                    spectral_probs_by_n.append(raw_spec / raw_spec.sum())
                    lam_s_by_n.append(lam_s)

                    var_3q = float(np.dot(raw_spec, lam_s * lam_s) - float(np.dot(raw_spec, lam_s)) ** 2)
                    if var_3q > y_s * (1.0 - y_s) + 1e-12 or var_3q > y_t * (1.0 - y_t) + 1e-12:
                        variance_advantage_holds = False

                for arm_tag, arm in enumerate(ARMS):
                    for m_unit in budgets_m:
                        for seed in SEEDS:
                            for n in SAMPLE_STEPS:
                                budget_b = (8 * n + 1) * m_unit
                                rng = np.random.default_rng(
                                    np.random.SeedSequence([seed, si, hi, ai, m_unit, n, arm_tag])
                                )
                                ix = n - 1
                                if arm == "full17":
                                    base, rem = divmod(budget_b, 17)
                                    alloc = [base + int(j < rem) for j in range(17)]
                                    # 合并非产物结果保留 S/T 计数的联合分布；各分支独立用种，
                                    # 使一个分支的浮点尾数不能改变下一支使用的随机数。
                                    counts = []
                                    for shots, p, child in zip(alloc, full17_probs_by_n[ix], rng.spawn(17)):
                                        ps, pt = p[8:10]
                                        counts.append(child.multinomial(shots, [ps, pt, 1 - ps - pt]))
                                    est_s = math.fsum(cnt[0] / shots for cnt, shots in zip(counts, alloc))
                                    est_t = math.fsum(cnt[1] / shots for cnt, shots in zip(counts, alloc))
                                elif arm == "povm":
                                    cnt = rng.multinomial(budget_b, povm_probs_by_n[ix]).astype(np.uint32)
                                    est_s = int(cnt[:8].sum(dtype=np.uint64)) / budget_b
                                    est_t = int(cnt[8:16].sum(dtype=np.uint64)) / budget_b
                                else:
                                    cnt = rng.multinomial(budget_b, spectral_probs_by_n[ix]).astype(np.uint32)
                                    lam_s = lam_s_by_n[ix]
                                    est_s = math.fsum(float(lam_s[j]) * int(cnt[j]) / budget_b for j in range(8))
                                    est_t = (1.0 - surv_by_n[ix]) - est_s
                                total_shots += budget_b
                                err_st = max(abs(est_s - exact_yields[n, 0]), abs(est_t - exact_yields[n, 1]))
                                if m_unit == 8192:
                                    group_seed_errors[(arm, si, hi)][seed].append(float(err_st))

    assert variance_advantage_holds, "存在违反 3q 加权本征测量方差不等式的样本点"

    results: dict[str, float | int] = {
        "full100_liouvillian_max_diff": max_full100_diff,
        "kraus_trace_preserving_max_err": max_tp_err,
    }
    print(f"100×100 连续通道与精确 Liouvillian 最大元素差 = {max_full100_diff:.3e}（≤ 1e-10）\n")
    print(f"{'自旋约定':>8} {'ħ / J·s':>16} {'17分支(5q)':>14} {'三结果POVM(5q)':>16} {'本征加权(3q)':>14}")
    for si, spin_conv in enumerate(SPIN_CONVENTIONS):
        for hi, (hbar, htag) in enumerate(zip(HBAR_VALUES, HBAR_TAGS)):
            row_vals = {}
            for arm in ARMS:
                seed_maxima = [max(group_seed_errors[(arm, si, hi)][s]) for s in SEEDS]
                med = float(np.median(seed_maxima))
                short = ARM_SHORT[arm]
                results[f"err_{short}_{spin_conv}_{htag}"] = med
                row_vals[arm] = med
            print(
                f"{spin_conv:>8} {hbar:16.8e} {row_vals['full17']:14.8f}"
                f" {row_vals['povm']:16.8f} {row_vals['spectral']:14.8f}"
            )
    print(f"\n总模拟 Born 抽样数 = {total_shots:,}，总耗时 {time.time() - t_start:.2f}s")
    if args.all:
        results["total_simulated_shots"] = total_shots

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    sys.exit(0 if check(results, HERE / "expected.json", "full" if args.all else "quick") else 1)


if __name__ == "__main__":
    main()
