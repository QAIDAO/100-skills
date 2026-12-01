"""C07 示例解法：三自旋自由基对连续 Liouvillian 精确积分 vs 离散 Kraus 步长偏差与 3 比特本征基加权测量。

在同一公开三自旋等复合率自由基对罗盘模型（Zhang et al., arXiv:2211.15427v1）上完成正反双向基准：
  1. 经典真值：10 态（8 自由基自旋态 + Singlet/Triplet 产物架态）100×100 Liouvillian 精确矩阵指数 expm(tL)，
     并与 8 维本征谱解析连续效应算符 Q_c(t) 交叉核验（最大元素差 ≤ 1e-10）；
  2. 负结果诊断（离散步长 Kraus 酉扩张）：Δt = 50 μs、q = k_d Δt = 0.5 的一步 Kraus 映射与 32 维 Sz.-Nagy
     收缩酉扩张存在最高 0.242912169 的固有产率系统偏差，增加测量 shots 无法消除；辅以 Δt 加密收敛阶扫描；
  3. 正面方法比较（直接连续效应算符读出）：在严格相同总 Born 采样预算 B = (8n+1)M 下对比 17 分支 5 比特酉扩张、
     5 比特三结果等距 POVM 与 3 比特 Q_S 本征基加权测量，验证方差不等式 Var(λ_j) ≤ Var(Y_POVM) 与 5–50 倍误差下降。

运行（仓库根目录）：
  python -B solutions/C07/qaidao-kraus-step-vs-eigenreadout/code/kraus_vs_eigenreadout.py [--out 路径] [--check]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np
from scipy.linalg import expm, qr

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COMMITTED = HERE.parent / "data" / "c07_benchmark.json"
# 由独立的 expm(tL) 效应与逐支二项计数给出；归档的 32 类样本仍在 COMMITTED。
FULL17_BRANCH_MEDIANS = {
    ("Pauli", 1.05457e-32): 0.0109954253753,
    ("Pauli", 1.054571817e-34): 0.0114919216032,
    ("half", 1.05457e-32): 0.0138410992842,
    ("half", 1.054571817e-34): 0.0163023430658,
}
DEFAULT_CACHE = ROOT / "starters" / ".cache"

INPUT_SPEC = {
    "name": "C07-arxiv-2211.15427v1.tar.gz",
    "url": "https://arxiv.org/e-print/2211.15427v1",
    "sha256": "6a1f2bef7a0f07b51219ae9ab475e7a3b6c081383af9419d8fe789b562241d24",
}

SETTINGS = {
    "hbar_J_s": [1.05457e-32, 1.054571817e-34],
    "spin_conventions": ["Pauli", "half"],
    "angles_over_pi": [0.0, 0.25, 0.5, 0.75, 1.0],
    "delta_s": 5e-5,
    "steps": 15,
    "kd_s_inv": 1e4,
    "sample_steps": [1, 5, 15],
    "shots_per_budget_unit": [1024, 8192],
    "discrete_shots_scan": [1024, 8192, 65536],
    "seeds_r49": [2026104901, 2026104902, 2026104903],
    "seed_discrete": 2026104801,
    "arms": ["full17", "povm", "spectral"],
    "gamma_J_per_T": 9.27e-24,
    "A_T": [1e-4, 1e-4, 2e-4],
    "B_T": 5e-5,
    "phi_rad": 0.0,
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_arxiv_source(cache_dir: Path) -> tuple[Path, str, list[str]]:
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
        fd, tmp_name = tempfile.mkstemp(prefix=".c07-", dir=str(cache_dir))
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
        members = tf.getnames()
    if "quantum_algo_rpm.tex" not in members:
        raise ValueError("arXiv 源包缺少 quantum_algo_rpm.tex")
    return dest, digest, members


def kron3(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    return np.kron(np.kron(a, b), c)


def phase_fix(v: np.ndarray) -> np.ndarray:
    out = v.copy()
    for j in range(out.shape[1]):
        pivot = int(np.argmax(np.abs(out[:, j])))
        z = out[pivot, j]
        if abs(z) > 0:
            out[:, j] *= z.conjugate() / abs(z)
    return out


def sz_nagy_dilate(w10: np.ndarray, psi10: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """将 10×10 收缩算符嵌入 16×16（补 6 维恒等）并做 32×32（5 比特）Sz.-Nagy 酉扩张。"""
    i32 = np.eye(32, dtype=complex)
    w16 = np.zeros((16, 16), dtype=complex)
    w16[:10, :10] = w10
    w16[10:, 10:] = np.eye(6, dtype=complex)
    u, s, vh = np.linalg.svd(w16, full_matrices=True)
    if float((s * s - 1.0).max()) > 1e-12:
        raise ValueError("非收缩算符，无法做酉扩张")
    d = np.sqrt(np.maximum(0.0, 1.0 - s * s))
    dl = (u * d) @ u.conj().T
    dr = (vh.conj().T * d) @ vh
    u_dil = np.block([[w16, dl], [dr, -w16.conj().T]])
    unit_err = float(np.max(np.abs(u_dil.conj().T @ u_dil - i32)))
    inp = np.zeros(32, dtype=complex)
    inp[:10] = psi10
    out = u_dil @ inp
    raw = np.abs(out) ** 2
    prob = raw / raw.sum()
    return raw, prob, unit_err


def build_common() -> dict:
    i2 = np.eye(2, dtype=complex)
    x = np.array([[0, 1], [1, 0]], dtype=complex)
    y = np.array([[0, -1j], [1j, 0]], dtype=complex)
    z = np.diag([1.0, -1.0]).astype(complex)
    singlet_e = np.array([0, 1, -1, 0], dtype=complex) / math.sqrt(2.0)
    electronic = [
        singlet_e,
        np.array([0, 1, 1, 0], dtype=complex) / math.sqrt(2.0),
        np.array([1, 0, 0, 0], dtype=complex),
        np.array([0, 0, 0, 1], dtype=complex),
    ]
    psi0 = np.zeros(10, dtype=complex)
    psi0[:8] = np.kron(singlet_e, np.array([1.0, -1.0], dtype=complex) / math.sqrt(2.0))
    rho0 = np.outer(psi0, psi0.conj())
    prp = np.diag([1.0] * 8 + [0.0, 0.0]).astype(complex)
    ps = np.diag([0.0] * 8 + [1.0, 0.0]).astype(complex)
    pt = np.diag([0.0] * 9 + [1.0]).astype(complex)
    jumps = []
    for nuc in range(2):
        for ch, e_vec in enumerate(electronic):
            v = np.zeros(10, dtype=complex)
            v[:8] = np.kron(e_vec, i2[:, nuc])
            p = np.zeros((10, 10), dtype=complex)
            p[8 if ch == 0 else 9, :] = v.conj()
            jumps.append(p)
    jumps_arr = np.asarray(jumps)
    spin_s = (jumps_arr[0].conj().T @ jumps_arr[0] + jumps_arr[4].conj().T @ jumps_arr[4])[:8, :8]
    spin_t = np.eye(8, dtype=complex) - spin_s
    return {
        "i2": i2,
        "paulis": [x, y, z],
        "psi0": psi0,
        "rho0": rho0,
        "PRP": prp,
        "PS": ps,
        "PT": pt,
        "jumps": jumps_arr,
        "spinS": spin_s,
        "spinT": spin_t,
    }


def build_hamiltonian_and_liouvillian(common: dict, spin_conv: str, hbar: float, theta: float) -> tuple[np.ndarray, np.ndarray]:
    factor = 1.0 if spin_conv == "Pauli" else 0.5
    i2 = common["i2"]
    paulis = common["paulis"]
    h8 = np.zeros((8, 8), dtype=complex)
    for p_mat, a_coef in zip(paulis, SETTINGS["A_T"]):
        h8 += (factor ** 2) * a_coef * kron3(p_mat, i2, p_mat)
    b_vec = [SETTINGS["B_T"] * math.sin(theta), 0.0, SETTINGS["B_T"] * math.cos(theta)]
    for p_mat, b_comp in zip(paulis, b_vec):
        h8 += factor * b_comp * (kron3(p_mat, i2, i2) + kron3(i2, p_mat, i2))
    h10 = np.zeros((10, 10), dtype=complex)
    h10[:8, :8] = (SETTINGS["gamma_J_per_T"] * h8) / hbar
    i10 = np.eye(10, dtype=complex)
    liouv = -1j * (np.kron(i10, h10) - np.kron(h10.T, i10))
    kd = SETTINGS["kd_s_inv"]
    for p_jump in common["jumps"]:
        d = p_jump.conj().T @ p_jump
        liouv += kd * (np.kron(p_jump.conj(), p_jump) - 0.5 * np.kron(i10, d) - 0.5 * np.kron(d.T, i10))
    return h10, liouv


def discrete_dt_refinement_scan(common: dict) -> list[dict]:
    """固定代表性设置（Pauli，标准 ħ，θ = π/4，终态 T = 750 μs），扫描离散步长 Δt 展示 O(k_d Δt) 一阶偏差。"""
    spin_conv = "Pauli"
    hbar = 1.054571817e-34
    theta = 0.25 * math.pi
    t_total = 7.5e-4  # 750 us = 15 * 50 us
    h10, liouv = build_hamiltonian_and_liouvillian(common, spin_conv, hbar, theta)
    rho_exact = (expm(t_total * liouv) @ common["rho0"].reshape(100, order="F")).reshape((10, 10), order="F")
    y_exact = np.array([
        float(np.trace(common["PS"] @ rho_exact).real),
        float(np.trace(common["PT"] @ rho_exact).real),
    ])
    i10 = np.eye(10, dtype=complex)
    prp = common["PRP"]
    kd = SETTINGS["kd_s_inv"]
    rows = []
    for dt_us in (50.0, 25.0, 10.0, 5.0, 1.0):
        dt = dt_us * 1e-6
        n_steps = int(round(t_total / dt))
        q = kd * dt
        u_step = expm(-1j * h10 * dt)
        kraus = [((math.sqrt(1.0 - q) * prp) + (i10 - prp)) @ u_step] + [math.sqrt(q) * p @ u_step for p in common["jumps"]]
        rho = common["rho0"].copy()
        max_err_traj = 0.0
        for step in range(1, n_steps + 1):
            rho = sum(k @ rho @ k.conj().T for k in kraus)
            if dt_us == 50.0 or step == n_steps:
                rho_c = (expm(step * dt * liouv) @ common["rho0"].reshape(100, order="F")).reshape((10, 10), order="F")
                yc = np.array([float(np.trace(common["PS"] @ rho_c).real), float(np.trace(common["PT"] @ rho_c).real)])
                yd = np.array([float(np.trace(common["PS"] @ rho).real), float(np.trace(common["PT"] @ rho).real)])
                max_err_traj = max(max_err_traj, float(np.max(np.abs(yd - yc))))
        yd_end = np.array([float(np.trace(common["PS"] @ rho).real), float(np.trace(common["PT"] @ rho).real)])
        rows.append({
            "dt_us": dt_us,
            "steps_to_750us": n_steps,
            "q_kd_dt": q,
            "complete_jump_paths": 8 * n_steps + 1,
            "endpoint_abs_error": float(np.max(np.abs(yd_end - y_exact))),
            "trajectory_max_error": max_err_traj,
        })
    return rows


def sample_full17(
    probs: list[np.ndarray], budget: int, rng: np.random.Generator, historical: bool
) -> tuple[float, float, int]:
    base, rem = divmod(budget, len(probs))
    shots = [base + (j < rem) for j in range(len(probs))]
    if historical:
        counts = [rng.multinomial(b, p) for b, p in zip(shots, probs)]
        shelves = [c[8:10] for c in counts]
    else:
        # 对 S/T 计数求边缘分布，不让 30 类非产物的浮点尾数影响下一支的随机流。
        counts = [
            child.multinomial(b, [p[8], p[9], 1 - p[8] - p[9]])
            for child, b, p in zip(rng.spawn(len(probs)), shots, probs)
        ]
        shelves = [c[:2] for c in counts]
    est_s, est_t = (math.fsum(int(c[i]) / b for c, b in zip(shelves, shots)) for i in (0, 1))
    return est_s, est_t, int(np.sum(counts))


def run_benchmark(cache_dir: Path, historical: bool = False) -> dict:
    t0 = time.monotonic()
    _, sha_in, _ = ensure_arxiv_source(cache_dir)
    common = build_common()
    i8 = np.eye(8, dtype=complex)
    i10 = np.eye(10, dtype=complex)
    kd = SETTINGS["kd_s_inv"]
    dt = SETTINGS["delta_s"]
    q_disc = kd * dt  # 0.5

    max_full100_diff = 0.0
    max_dilation_unit_err = 0.0
    max_discrete_cont_err = 0.0
    worst_discrete_case = {}
    variance_ineq_violations = 0
    total_points = 0
    shots_drawn = dict.fromkeys([*SETTINGS["arms"], "discrete"], 0)

    # 保存采样行以汇总 4 组 (spin, hbar) × 3 种连续读出方案的中位最大误差
    cont_sampling_rows = []
    disc_shot_invariance = []
    anisotropy_rows = []

    for si, spin_conv in enumerate(SETTINGS["spin_conventions"]):
        for hi, hbar in enumerate(SETTINGS["hbar_J_s"]):
            s_yields_t15 = []
            for ai, a_over_pi in enumerate(SETTINGS["angles_over_pi"]):
                theta = a_over_pi * math.pi
                case_id = f"{spin_conv}_hbar{hi}_angle{ai}"
                h10, liouv = build_hamiltonian_and_liouvillian(common, spin_conv, hbar, theta)

                # 1) 经典 100×100 Liouvillian 精确传播
                e_step = expm(dt * liouv)
                e_pow = np.eye(100, dtype=complex)
                cont_yields = [[0.0, 0.0, 1.0]]
                for n in range(1, SETTINGS["steps"] + 1):
                    e_pow = e_step @ e_pow
                    rho_n = (e_pow @ common["rho0"].reshape(100, order="F")).reshape((10, 10), order="F")
                    cont_yields.append([
                        float(np.trace(common["PS"] @ rho_n).real),
                        float(np.trace(common["PT"] @ rho_n).real),
                        float(np.trace(common["PRP"] @ rho_n).real),
                    ])
                cont_yields_arr = np.asarray(cont_yields)
                s_yields_t15.append(float(cont_yields_arr[15, 0]))

                # 2) R48 离散步长 q = 0.5 Kraus 通道及酉扩张路径采样
                u_step = expm(-1j * h10 * dt)
                k_disc = [((math.sqrt(1.0 - q_disc) * common["PRP"]) + (i10 - common["PRP"])) @ u_step] + [
                    math.sqrt(q_disc) * p @ u_step for p in common["jumps"]
                ]
                rho_d = common["rho0"].copy()
                disc_yields = [[0.0, 0.0, 1.0]]
                for n in range(1, SETTINGS["steps"] + 1):
                    rho_d = sum(k @ rho_d @ k.conj().T for k in k_disc)
                    disc_yields.append([
                        float(np.trace(common["PS"] @ rho_d).real),
                        float(np.trace(common["PT"] @ rho_d).real),
                        float(np.trace(common["PRP"] @ rho_d).real),
                    ])
                disc_yields_arr = np.asarray(disc_yields)
                diff_mat = np.abs(disc_yields_arr[1:, :2] - cont_yields_arr[1:, :2])
                c_max = float(diff_mat.max())
                if c_max > max_discrete_cont_err:
                    n_idx, ch_idx = np.unravel_index(int(np.argmax(diff_mat)), diff_mat.shape)
                    max_discrete_cont_err = c_max
                    worst_discrete_case = {
                        "case_id": case_id,
                        "step_n": int(n_idx + 1),
                        "time_us": float((n_idx + 1) * 50.0),
                        "channel": "S" if ch_idx == 0 else "T",
                        "discrete_yield": float(disc_yields_arr[n_idx + 1, ch_idx]),
                        "continuous_yield": float(cont_yields_arr[n_idx + 1, ch_idx]),
                        "abs_bias": c_max,
                    }

                # 在发生全模型最大离散偏差的情形（half, 标准 ħ, θ = π）演示增加 shots 无法消除 0.2429 系统偏差
                if si == 1 and hi == 1 and ai == 4:
                    powers = [i10]
                    for n in range(1, 16):
                        powers.append(k_disc[0] @ powers[-1])
                    ops = [powers[n] for n in range(1, 16)]
                    for ell in range(1, 16):
                        for j in range(1, 9):
                            ops.append(k_disc[j] @ powers[ell - 1])
                    path_probs = []
                    for op in ops:
                        _, pr, uerr = sz_nagy_dilate(op, common["psi0"])
                        max_dilation_unit_err = max(max_dilation_unit_err, uerr)
                        path_probs.append(pr)
                    for n_shots in SETTINGS["discrete_shots_scan"]:
                        rng_d = np.random.default_rng(
                            np.random.SeedSequence([SETTINGS["seed_discrete"], si, hi, ai, n_shots])
                        )
                        max_err_to_disc = 0.0
                        max_err_to_cont = 0.0
                        for n_step in (1, 2, 5, 15):
                            ids = [n_step - 1] + list(range(15, 15 + 8 * n_step))
                            cnts = np.asarray([rng_d.multinomial(n_shots, path_probs[k]) for k in ids])
                            shots_drawn["discrete"] += int(cnts.sum())
                            est_st = np.array([cnts[:, 8].sum() / n_shots, cnts[:, 9].sum() / n_shots])
                            max_err_to_disc = max(max_err_to_disc, float(np.max(np.abs(est_st - disc_yields_arr[n_step, :2]))))
                            max_err_to_cont = max(max_err_to_cont, float(np.max(np.abs(est_st - cont_yields_arr[n_step, :2]))))
                        disc_shot_invariance.append({
                            "shots_per_path": n_shots,
                            "max_ST_error_vs_discrete": max_err_to_disc,
                            "max_ST_error_vs_continuous": max_err_to_cont,
                        })

                # 3) R49 直接连续效应算符及三种量子读出方案
                eval_h, v_h = np.linalg.eigh(h10[:8, :8])
                v_h = phase_fix(v_h)
                pse = v_h.conj().T @ common["spinS"] @ v_h
                pte = v_h.conj().T @ common["spinT"] @ v_h
                omega = eval_h[:, None] - eval_h[None, :]
                e_pow_check = np.eye(100, dtype=complex)

                full_probs = {}
                povm_probs = {}
                spec_probs = {}
                spec_lams = {}
                surv_map = {}

                for n in range(1, SETTINGS["steps"] + 1):
                    total_points += 1
                    t = n * dt
                    surv = math.exp(-kd * t)
                    kernel = kd * (-np.expm1((-kd + 1j * omega) * t)) / (kd - 1j * omega)
                    raw_q = [v_h @ (pse * kernel) @ v_h.conj().T, v_h @ (pte * kernel) @ v_h.conj().T]
                    u8 = (v_h * np.exp(-1j * eval_h * t)) @ v_h.conj().T

                    k_cont = []
                    k0 = np.zeros((10, 10), dtype=complex)
                    k0[:8, :8] = math.sqrt(surv) * u8
                    k0[8:, 8:] = np.eye(2, dtype=complex)
                    k_cont.append(k0)
                    q_used, q_vec, q_root = [], [], []
                    for br in range(2):
                        lam, v_br = np.linalg.eigh(raw_q[br])
                        v_br = phase_fix(v_br)
                        used = np.clip(lam, 0.0, 1.0)
                        q_used.append(used)
                        q_vec.append(v_br)
                        q_root.append((v_br * np.sqrt(used)) @ v_br.conj().T)
                        for j in range(8):
                            w = np.zeros((10, 10), dtype=complex)
                            w[8 + br, :8] = math.sqrt(float(used[j])) * v_br[:, j].conj()
                            k_cont.append(w)
                    c_super = sum(np.kron(k.conj(), k) for k in k_cont)
                    e_pow_check = e_step @ e_pow_check
                    max_full100_diff = max(max_full100_diff, float(np.max(np.abs(c_super - e_pow_check))))

                    # 方差不等式核验：3q 本征基单次方差 <= 5q POVM 三分类单次方差 y*(1-y)
                    v_s = q_vec[0]
                    lam_s = q_used[0]
                    raw_3q = np.abs(v_s.conj().T @ common["psi0"][:8]) ** 2
                    mu_s = float(np.dot(raw_3q, lam_s))
                    var_3q = max(0.0, float(np.dot(raw_3q, lam_s * lam_s) - mu_s * mu_s))
                    var_povm_s = cont_yields_arr[n, 0] * (1.0 - cont_yields_arr[n, 0])
                    var_povm_t = cont_yields_arr[n, 1] * (1.0 - cont_yields_arr[n, 1])
                    if var_3q > min(var_povm_s, var_povm_t) + 1e-12:
                        variance_ineq_violations += 1

                    if n in SETTINGS["sample_steps"]:
                        surv_map[n] = surv
                        spec_probs[n] = raw_3q / raw_3q.sum()
                        spec_lams[n] = lam_s
                        # 5q POVM
                        v_iso = np.vstack([q_root[0], q_root[1], math.sqrt(surv) * u8, np.zeros((8, 8), dtype=complex)])
                        q_full, _ = qr(v_iso, mode="full")
                        u_obs = np.column_stack([v_iso, phase_fix(q_full[:, 8:])])
                        inp32 = np.zeros(32, dtype=complex)
                        inp32[:8] = common["psi0"][:8]
                        raw_p = np.abs(u_obs @ inp32) ** 2
                        povm_probs[n] = raw_p / raw_p.sum()
                        # 17 分支 5q 酉扩张
                        br_probs = []
                        for k_op in k_cont:
                            _, pr, uerr = sz_nagy_dilate(k_op, common["psi0"])
                            max_dilation_unit_err = max(max_dilation_unit_err, uerr)
                            br_probs.append(pr)
                        full_probs[n] = br_probs

                for arm_tag, arm in enumerate(SETTINGS["arms"]):
                    for m_unit in SETTINGS["shots_per_budget_unit"]:
                        for seed in SETTINGS["seeds_r49"]:
                            for n_step in SETTINGS["sample_steps"]:
                                b_tot = (8 * n_step + 1) * m_unit
                                rng = np.random.default_rng(
                                    np.random.SeedSequence([seed, si, hi, ai, m_unit, n_step, arm_tag])
                                )
                                if arm == "full17":
                                    est_s, est_t, draws = sample_full17(full_probs[n_step], b_tot, rng, historical)
                                elif arm == "povm":
                                    cnt = rng.multinomial(b_tot, povm_probs[n_step])
                                    draws = int(cnt.sum())
                                    est_s = float(cnt[:8].sum()) / b_tot
                                    est_t = float(cnt[8:16].sum()) / b_tot
                                else:
                                    cnt = rng.multinomial(b_tot, spec_probs[n_step])
                                    draws = int(cnt.sum())
                                    lam_s = spec_lams[n_step]
                                    est_s = math.fsum(float(lam_s[j]) * int(cnt[j]) / b_tot for j in range(8))
                                    est_t = (1.0 - surv_map[n_step]) - est_s
                                shots_drawn[arm] += draws
                                err = max(abs(est_s - cont_yields_arr[n_step, 0]), abs(est_t - cont_yields_arr[n_step, 1]))
                                cont_sampling_rows.append({
                                    "arm": arm,
                                    "spin_convention": spin_conv,
                                    "hbar_index": hi,
                                    "hbar_J_s": hbar,
                                    "M": m_unit,
                                    "seed": seed,
                                    "n": n_step,
                                    "max_ST_error": float(err),
                                })

            anisotropy_rows.append({
                "spin_convention": spin_conv,
                "hbar_J_s": hbar,
                "singlet_yields_t750us_by_angle": s_yields_t15,
                "anisotropy_span_t750us": float(max(s_yields_t15) - min(s_yields_t15)),
            })

    # 先在每个种子内取全网格最大误差，再在种子之间取中位数。
    readout_summary = []
    for spin_conv in SETTINGS["spin_conventions"]:
        for hi, hbar in enumerate(SETTINGS["hbar_J_s"]):
            entry = {"spin_convention": spin_conv, "hbar_J_s": hbar}
            for arm in SETTINGS["arms"]:
                seed_maxes = []
                for seed in SETTINGS["seeds_r49"]:
                    vals = [
                        r["max_ST_error"]
                        for r in cont_sampling_rows
                        if r["arm"] == arm and r["spin_convention"] == spin_conv and r["hbar_index"] == hi
                        and r["M"] == 8192 and r["seed"] == seed
                    ]
                    seed_maxes.append(max(vals))
                entry[f"{arm}_median_max_error"] = float(np.median(seed_maxes))
                entry[f"{arm}_seed_max_errors"] = seed_maxes
            entry["ratio_povm_over_spectral"] = round(entry["povm_median_max_error"] / entry["spectral_median_max_error"], 2)
            entry["ratio_full17_over_spectral"] = round(entry["full17_median_max_error"] / entry["spectral_median_max_error"], 2)
            readout_summary.append(entry)

    dt_scan = discrete_dt_refinement_scan(common)
    wall_s = time.monotonic() - t0
    return {
        "input": {**INPUT_SPEC, "verified_sha256": sha_in},
        "full17_sampling": "historical-32" if historical else "branch-ST-other",
        "shots_drawn": shots_drawn,
        "total_channel_instances_verified": total_points,
        "full100_liouvillian_max_element_diff": max_full100_diff,
        "max_unitary_dilation_error": max_dilation_unit_err,
        "variance_inequality_violations": variance_ineq_violations,
        "discrete_kraus_negative_result": {
            "q_step": q_disc,
            "max_yield_bias_across_all_20_cases": max_discrete_cont_err,
            "worst_case": worst_discrete_case,
            "shot_invariance_Pauli_hbar34_pi4": disc_shot_invariance,
            "dt_refinement_scan_Pauli_hbar34_pi4": dt_scan,
        },
        "continuous_readout_comparison_M8192": readout_summary,
        "angular_anisotropy_t750us": anisotropy_rows,
        "wall_time_s": wall_s,
    }


def acceptance(got: dict, ref: dict, historical: bool) -> list[str]:
    fails = []
    if got["total_channel_instances_verified"] != 300:
        fails.append("未完成 20 组设置 × 15 时刻的通道核验")
    # 预算来自冻结实验，不从本轮实际执行的循环次数反推。
    per_arm = 20 * 3 * (9 + 41 + 121) * (1024 + 8192)
    expected_shots = dict.fromkeys(("full17", "povm", "spectral"), per_arm)
    expected_shots["discrete"] = (9 + 17 + 41 + 121) * (1024 + 8192 + 65536)
    if got["shots_drawn"] != expected_shots:
        fails.append(f"实际采样数与完整预算不符：{got['shots_drawn']}")
    if got["input"]["verified_sha256"] != INPUT_SPEC["sha256"]:
        fails.append("输入源包 SHA-256 不匹配")
    if not got["full100_liouvillian_max_element_diff"] <= 1e-10:
        fails.append(f"100×100 连续通道误差 {got['full100_liouvillian_max_element_diff']:.2e} > 1e-10")
    if not got["max_unitary_dilation_error"] <= 1e-10:
        fails.append(f"32 维酉扩张幺正误差 {got['max_unitary_dilation_error']:.2e} > 1e-10")
    if got["variance_inequality_violations"] != 0:
        fails.append(f"发现 {got['variance_inequality_violations']} 处 3q 方差不等式违背")
    bias = got["discrete_kraus_negative_result"]["max_yield_bias_across_all_20_cases"]
    if not math.isclose(bias, 0.242912169, abs_tol=1e-6, rel_tol=0):
        fails.append(f"离散 Kraus 最大产率偏差 {bias:.9f} 与 0.242912169 不符")
    samples = {(r["spin_convention"], r["hbar_J_s"]): r for r in got["continuous_readout_comparison_M8192"]}
    for row_r in ref["continuous_readout_comparison_M8192"]:
        case = row_r["spin_convention"], row_r["hbar_J_s"]
        if case not in samples:
            fails.append(f"缺少读出结果：{case}")
            continue
        row_g = samples[case]
        for key in ("full17_median_max_error", "povm_median_max_error", "spectral_median_max_error"):
            expected = FULL17_BRANCH_MEDIANS[case] if key == "full17_median_max_error" and not historical else row_r[key]
            if not math.isclose(row_g[key], expected, abs_tol=1e-7, rel_tol=0):
                fails.append(f"{case} {key} 偏差 {row_g[key] - expected:.2e}")
    return fails


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=None, help="另存本次运行的 JSON（缺省只打印）")
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE, help="下载缓存目录")
    parser.add_argument("--check", action="store_true", help="核对采样预算、物理门限与所选抽样协议的冻结参照")
    parser.add_argument("--historical", action="store_true", help="重跑历史 32 类抽样；其固定种子结果依赖数值环境")
    args = parser.parse_args()
    if args.out is not None and args.out.resolve() == COMMITTED:
        parser.error("历史归档只读，请另选 --out 路径")

    report = run_benchmark(args.cache_dir, args.historical)
    print(f"17 分支抽样：{report['full17_sampling']}；各方案实际采样数：{report['shots_drawn']}")
    print(f"{report['total_channel_instances_verified']} 个 100×100 连续通道对 Liouvillian 最大元素差："
          f"{report['full100_liouvillian_max_element_diff']:.3e}；酉扩张最大误差："
          f"{report['max_unitary_dilation_error']:.3e}；方差不等式违背：{report['variance_inequality_violations']}")
    print(
        f"离散步长 Kraus（Δt=50 μs, q=0.5）全模型最大产率偏差："
        f"{report['discrete_kraus_negative_result']['max_yield_bias_across_all_20_cases']:.9f} "
        f"({report['discrete_kraus_negative_result']['worst_case']})"
    )
    print("离散通道随每路径 shots 增加的误差（half, 标准 ħ, θ=π, n∈{1,2,5,15}）：")
    for srow in report["discrete_kraus_negative_result"]["shot_invariance_Pauli_hbar34_pi4"]:
        print(
            f"  N={srow['shots_per_path']:>6}：相对离散真值 {srow['max_ST_error_vs_discrete']:.5f}，"
            f"相对连续 Liouvillian 真值 {srow['max_ST_error_vs_continuous']:.5f}"
        )
    print("连续效应算符 M=8192 三种读出方案中位最大误差：")
    for row in report["continuous_readout_comparison_M8192"]:
        print(
            f"  {row['spin_convention']:>5} ħ={row['hbar_J_s']:.3e}："
            f"17支5q={row['full17_median_max_error']:.8f} | "
            f"POVM5q={row['povm_median_max_error']:.8f} | "
            f"本征3q={row['spectral_median_max_error']:.8f} "
            f"（优于 POVM {row['ratio_povm_over_spectral']:.1f}×，优于 17 支 {row['ratio_full17_over_spectral']:.1f}×）"
        )
    print(f"墙钟耗时：{report['wall_time_s']:.2f} s")

    if args.out is not None:
        out_path = args.out.resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.check:
        fails = acceptance(report, json.loads(COMMITTED.read_text(encoding="utf-8")), args.historical)
        for f in fails:
            print(f"  ✗ {f}")
        print("C07 验收判据全部满足。" if not fails else f"{len(fails)} 项验收判据未满足。")
        sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
