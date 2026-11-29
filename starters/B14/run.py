"""B14 入门：四位点光合激子网络的高温 NMR 噪声轨迹、Strang 门层与两比特全局短线路合成。

做四件事，仅依赖 numpy 与 scipy，全部在笔记本 CPU 上完成：
1. 下载并校验 Wang et al. (npj Quantum Inf. 2018) 官方公开补充材料 PDF 的 SHA-256；
2. 用全周期 FFT 精确生成 500 条轨迹的 J=5000 谐波 Drude–Lorentz 余弦中点噪声（dt=10 μs 与 5 μs）；
3. 经典基线：每步精确对角化 4×4 瞬时哈密顿量 H + diag(δε(t_k)) 做中点幺正传播，检验时间步细化差；
4. 量子端：（a）两比特二阶 Strang 门层模拟（静态 KAK 门层 + 半步 RZ/CX 相位噪声层）；
   （b）对前缀幺正演化算符做 SVD 最近酉投影 W = L R† 与纯 NumPy 两比特 KAK 分解（≤3 个 CX + RZ/RY），
   逐门重放四个计算基态并核验算符与位点布居精度。

默认 quick 模式跑完整 500 轨迹经典与 Strang 对照，并合成代表性前缀子集（约 15 秒）。
加 --all 合成全部 120,000 个非零前缀（约 1–2 分钟）。
运行：python starters/B14/run.py [--all] [--out results.json]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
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
from scipy.linalg import expm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import check, fetch_inputs  # noqa: E402

# 冻结物理参数（Wang et al., npj Quantum Inf. 2018 SI Eq. S97/S98/S105–S107）
H_2PI_KHZ = (
    (650.0, 6.304, 0.8059, 0.237),
    (6.304, 645.0, 6.595, 0.8059),
    (0.8059, 6.595, 615.0, 6.304),
    (0.237, 0.8059, 6.304, 610.0),
)
MODELS = ("literal_rank2", "independent_rank3")
DT_S = (1e-5, 5e-6)
TRAJECTORIES = 500
HARMONICS = 5000
TIME_FINAL_S = 0.012
OUTPUT_SPACING_S = 0.0001
NOISE_PERIOD_S = 0.2
OMEGA0_RAD_S = 10.0 * np.pi
LAMBDA_RAD_S = 20.0 * np.pi
GAMMA_RAD_S = 90000.0 * np.pi
HBAR_JS = 1.055e-34
KB_JK = 1.381e-23
T_EFFECTIVE_K = 5e-5
PHASE_SEED = 202610041421
QUICK_SYNTHESIS_TRAJECTORIES = 16

# 两比特 KAK 魔基 M 与 3-CX Weyl 核心常值正交标架
M_MAGIC = np.array(
    [
        [1.0, 0.0, 0.0, 1.0j],
        [0.0, 1.0j, 1.0, 0.0],
        [0.0, 1.0j, -1.0, 0.0],
        [1.0, 0.0, 0.0, -1.0j],
    ],
    dtype=np.complex128,
) / np.sqrt(2.0)

V_LEFT_SO4 = np.array(
    [
        [1.0, 0.0, 0.0, -1.0],
        [0.0, -1.0, 1.0, 0.0],
        [0.0, -1.0, -1.0, 0.0],
        [1.0, 0.0, 0.0, 1.0],
    ],
    dtype=np.float64,
) / np.sqrt(2.0)

P_RIGHT_SO4 = np.array(
    [
        [-1.0, 0.0, 0.0, -1.0],
        [0.0, -1.0, 1.0, 0.0],
        [0.0, 1.0, 1.0, 0.0],
        [-1.0, 0.0, 0.0, 1.0],
    ],
    dtype=np.float64,
) / np.sqrt(2.0)


def det4(a: np.ndarray) -> complex | float:
    """用 2×2 Laplace 子式直接求 4×4 行列式，避免 BLAS 小矩阵开销与告警。"""
    m01 = a[0, 0] * a[1, 1] - a[0, 1] * a[1, 0]
    m02 = a[0, 0] * a[1, 2] - a[0, 2] * a[1, 0]
    m03 = a[0, 0] * a[1, 3] - a[0, 3] * a[1, 0]
    m12 = a[0, 1] * a[1, 2] - a[0, 2] * a[1, 1]
    m13 = a[0, 1] * a[1, 3] - a[0, 3] * a[1, 1]
    m23 = a[0, 2] * a[1, 3] - a[0, 3] * a[1, 2]
    n01 = a[2, 0] * a[3, 1] - a[2, 1] * a[3, 0]
    n02 = a[2, 0] * a[3, 2] - a[2, 2] * a[3, 0]
    n03 = a[2, 0] * a[3, 3] - a[2, 3] * a[3, 0]
    n12 = a[2, 1] * a[3, 2] - a[2, 2] * a[3, 1]
    n13 = a[2, 1] * a[3, 3] - a[2, 3] * a[3, 1]
    n23 = a[2, 2] * a[3, 3] - a[2, 3] * a[3, 2]
    return m01 * n23 - m02 * n13 + m03 * n12 + m12 * n03 - m13 * n02 + m23 * n01


def drude_amplitudes(n_harm: int, omega0: float, lam: float, gamma: float, beta_s: float) -> np.ndarray:
    """SI Eq. S97/S98 高温 Drude–Lorentz 谱密度离散谐波振幅。"""
    w = omega0 * np.arange(1, n_harm + 1, dtype=np.float64)
    f2 = 2.0 * lam * gamma * omega0 / (np.tanh(0.5 * beta_s * w) * w * (w * w + gamma * gamma))
    return np.sqrt(2.0 / np.pi) * w * np.sqrt(f2)


def fourier_midpoints(phases: np.ndarray, amplitudes: np.ndarray, period: float, dt: float, count: int) -> np.ndarray:
    """利用全周期 IFFT 精确求有限余弦级数在各步中点 (k + 0.5)*dt 的取值。"""
    n_grid = round(period / dt)
    j = np.arange(1, amplitudes.size + 1, dtype=np.float64)
    coeff = np.zeros(phases.shape[:-1] + (n_grid,), dtype=np.complex128)
    z = (0.5 * n_grid) * amplitudes * np.exp(1j * (phases + np.pi * j / n_grid))
    coeff[..., j.astype(int)] = z
    coeff[..., n_grid - j.astype(int)] = z.conj()
    noise = np.fft.ifft(coeff, axis=-1)
    return noise.real[..., :count].copy()


def site_noise_coefficients(processes: np.ndarray, model: str) -> tuple[np.ndarray, np.ndarray]:
    """将 4 路浴过程映射为中心化位点噪声与两比特对角 Pauli 系数 (ZI, IZ, ZZ)。"""
    if model == "literal_rank2":
        d = np.stack([processes[..., 0], processes[..., 1], -processes[..., 1], -processes[..., 0]], axis=-1)
        a = 0.5 * processes[..., 0] + 0.5 * processes[..., 1]
        b = 0.5 * processes[..., 0] - 0.5 * processes[..., 1]
        abc = np.stack([a, b, np.zeros_like(a)], axis=-1)
        return d, abc
    if model == "independent_rank3":
        d = processes - processes.mean(axis=-1, keepdims=True)
        transform = np.array([[1, 1, -1, -1], [1, -1, 1, -1], [1, -1, -1, 1]], dtype=np.float64) / 4.0
        return d, d @ transform.T
    raise ValueError(f"未知噪声模型：{model}")


def apply_gate(states: np.ndarray, name: str, wires: list[int], angle: float | np.ndarray | None = None) -> np.ndarray:
    """批量演化 (M, 4) 两比特态矢，计算基下标对应二进制 |q1 q0⟩。"""
    out = states.copy()
    if name == "cx":
        c, t = wires
        perm = np.arange(4)
        for i in range(4):
            if (i >> c) & 1:
                perm[i] = i ^ (1 << t)
        return out[:, perm]
    q = wires[0]
    lo = [i for i in range(4) if not ((i >> q) & 1)]
    hi = [i ^ (1 << q) for i in lo]
    a = np.asarray(angle, dtype=np.float64)
    if a.ndim == 1:
        a = a[:, None]
    if name == "rz":
        out[:, lo] *= np.exp(-0.5j * a)
        out[:, hi] *= np.exp(0.5j * a)
    elif name == "ry":
        c, s = np.cos(0.5 * a), np.sin(0.5 * a)
        v = states
        out[:, lo] = c * v[:, lo] - s * v[:, hi]
        out[:, hi] = s * v[:, lo] + c * v[:, hi]
    else:
        raise ValueError(f"不支持的门类型：{name}")
    return out


def apply_native(states: np.ndarray, gates: list[dict], global_phase: float = 0.0) -> np.ndarray:
    out = states
    for g in gates:
        out = apply_gate(out, g["name"], g["wires"], g.get("angle"))
    return np.exp(1j * global_phase) * out


def noise_half_layer(states: np.ndarray, abc: np.ndarray, dt: float, model: str) -> np.ndarray:
    """半步对角相位噪声门层 exp[-i (dt/2) (a ZI + b IZ + c ZZ)]。"""
    out = apply_gate(states, "rz", [1], abc[:, 0] * dt)
    out = apply_gate(out, "rz", [0], abc[:, 1] * dt)
    if model == "independent_rank3":
        out = apply_gate(out, "cx", [1, 0])
        out = apply_gate(out, "rz", [0], abc[:, 2] * dt)
        out = apply_gate(out, "cx", [1, 0])
    return out


def zyz_decompose(u: np.ndarray) -> tuple[float, float, float, float]:
    """单比特 U(2) = exp(i*phase) RZ(alpha) RY(beta) RZ(gamma)。"""
    det = u[0, 0] * u[1, 1] - u[0, 1] * u[1, 0]
    phase = 0.5 * float(np.angle(det))
    v = u * np.exp(-1j * phase)
    c = float(np.hypot(abs(v[0, 0]), abs(v[1, 1])) / np.sqrt(2.0))
    s = float(np.hypot(abs(v[1, 0]), abs(v[0, 1])) / np.sqrt(2.0))
    beta = 2.0 * float(np.arctan2(s, c))
    if s < 1e-14:
        alpha, gamma = 2.0 * float(np.angle(v[1, 1])), 0.0
    elif c < 1e-14:
        alpha, gamma = 2.0 * float(np.angle(v[1, 0])), 0.0
    else:
        p_plus = float(np.angle(v[1, 1]))
        p_minus = float(np.angle(v[1, 0]))
        alpha, gamma = p_plus + p_minus, p_plus - p_minus
    return phase, alpha, beta, gamma


def factor_su2_kron(q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """将 Q ∈ SU(2)⊗SU(2) 分解为 A ⊗ B（A, B ∈ SU(2)）。"""
    reshaped = q.reshape(2, 2, 2, 2).transpose(0, 2, 1, 3).reshape(4, 4)
    u, s, vh = np.linalg.svd(reshaped)
    a = (u[:, 0] * np.sqrt(s[0])).reshape(2, 2)
    b = (vh[0, :] * np.sqrt(s[0])).reshape(2, 2)
    det_a = a[0, 0] * a[1, 1] - a[0, 1] * a[1, 0]
    scale = np.exp(-0.5j * np.angle(det_a))
    return a * scale, b / scale


def simultaneous_so4(g: np.ndarray) -> np.ndarray:
    """同时正交对角化对称幺正矩阵 G = U_B U_B^T 的实部与虚部，返回 O1 ∈ SO(4)。"""
    gr = 0.5 * (g.real + g.real.T)
    gi = 0.5 * (g.imag + g.imag.T)
    ev_r, v = np.linalg.eigh(gr)
    used = [False, False, False, False]
    for i in range(4):
        if used[i]:
            continue
        grp = [j for j in range(i, 4) if abs(ev_r[j] - ev_r[i]) < 1e-6]
        for j in grp:
            used[j] = True
        if len(grp) > 1:
            sub = v[:, grp].T @ gi @ v[:, grp]
            _, w_sub = np.linalg.eigh(0.5 * (sub + sub.T))
            v[:, grp] = v[:, grp] @ w_sub
    if float(det4(v)) < 0.0:
        v[:, 0] *= -1.0
    return v


def circuit_depth(gates: list[dict]) -> int:
    heights = [0, 0]
    for g in gates:
        h = max(heights[w] for w in g["wires"]) + 1
        for w in g["wires"]:
            heights[w] = h
    return max(heights)


def kak_decompose_u4(w: np.ndarray) -> tuple[list[dict], float]:
    """纯 NumPy 两比特 KAK 分解：任意 W ∈ U(4) → ≤3 个 CX + RZ/RY 门序列与全局相位。"""
    if float(np.max(np.abs(w - np.eye(4)))) < 1e-14:
        return [], 0.0
    gphase = 0.25 * float(np.angle(det4(w)))
    w0 = w * np.exp(-1j * gphase)
    ub = M_MAGIC.conj().T @ w0 @ M_MAGIC
    sym = ub @ ub.T
    o1 = simultaneous_so4(sym)
    lam = np.diag(o1.T @ sym @ o1)
    phi = 0.5 * np.angle(lam)
    d_conj = np.exp(-1j * phi)
    p_real = ((d_conj[:, None] * o1.T) @ ub).real
    if float(det4(p_real)) < 0.0:
        phi[0] += np.pi
        p_real[0, :] *= -1.0
    u_p, _, vh_p = np.linalg.svd(p_real)
    p_orth = u_p @ vh_p
    if float(det4(p_orth)) < 0.0:
        u_p[:, -1] *= -1.0
        p_orth = u_p @ vh_p

    delta = 0.25 * float(phi[0] + phi[1] + phi[2] + phi[3])
    a = 0.25 * float(phi[0] + phi[1] - phi[2] - phi[3])
    b = 0.25 * float(-phi[0] + phi[1] - phi[2] + phi[3])
    c = 0.25 * float(phi[0] - phi[1] - phi[2] + phi[3])

    ql = M_MAGIC @ (o1 @ V_LEFT_SO4.T) @ M_MAGIC.conj().T
    qr_mat = M_MAGIC @ (P_RIGHT_SO4.T @ p_orth) @ M_MAGIC.conj().T
    a_l, b_l = factor_su2_kron(ql)
    a_r, b_r = factor_su2_kron(qr_mat)

    total_phase = gphase + delta - 0.25 * np.pi
    gates: list[dict] = []

    def emit_zyz(wire: int, u1: np.ndarray) -> None:
        nonlocal total_phase
        ph, al, be, ga = zyz_decompose(u1)
        total_phase += ph
        if abs(ga) > 1e-14:
            gates.append({"name": "rz", "wires": [wire], "angle": ga})
        if abs(be) > 1e-14:
            gates.append({"name": "ry", "wires": [wire], "angle": be})
        if abs(al) > 1e-14:
            gates.append({"name": "rz", "wires": [wire], "angle": al})

    emit_zyz(1, a_r)
    emit_zyz(0, b_r)
    gates.append({"name": "cx", "wires": [0, 1]})
    gates.append({"name": "ry", "wires": [0], "angle": float(-2.0 * b - 0.5 * np.pi)})
    gates.append({"name": "cx", "wires": [1, 0]})
    gates.append({"name": "rz", "wires": [1], "angle": float(0.5 * np.pi - 2.0 * c)})
    gates.append({"name": "ry", "wires": [0], "angle": float(2.0 * a - 0.5 * np.pi)})
    gates.append({"name": "cx", "wires": [0, 1]})
    emit_zyz(1, a_l)
    emit_zyz(0, b_l)
    wrapped_phase = float((total_phase + np.pi) % (2.0 * np.pi) - np.pi)
    return gates, wrapped_phase


def compile_and_verify_prefix(u_orig: np.ndarray, target_pop: np.ndarray) -> dict[str, float | int]:
    """对前缀幺正算符做显式 SVD 最近酉投影 W=LR†（不回写原 U），KAK 编译并全基重放校验。"""
    l_mat, _, rh_mat = np.linalg.svd(u_orig, full_matrices=True)
    w_proj = l_mat @ rh_mat
    proj_spec = float(np.linalg.norm(w_proj - u_orig, 2))
    gates, gphase = kak_decompose_u4(w_proj)
    native = apply_native(np.eye(4, dtype=np.complex128), gates, gphase).T
    op_diff = float(np.max(np.abs(native - u_orig)))
    pop_diff = float(np.max(np.abs(np.abs(native[:, 0]) ** 2 - target_pop)))
    cx_count = sum(g["name"] == "cx" for g in gates)
    return {
        "proj_spec": proj_spec,
        "op_diff": op_diff,
        "pop_diff": pop_diff,
        "cx": cx_count,
        "gates": len(gates),
        "depth": circuit_depth(gates),
    }


def midpoint_unitary_step(h_centered: np.ndarray, site_noise: np.ndarray, dt: float, u_batch: np.ndarray) -> np.ndarray:
    """批量精确对角化瞬时 4×4 哈密顿量 H + diag(noise) 并左乘更新前缀幺正矩阵。"""
    h = np.broadcast_to(h_centered, u_batch.shape).copy()
    h[:, np.arange(4), np.arange(4)] += site_noise
    ev, vec = np.linalg.eigh(h)
    step = (vec * np.exp(-1j * ev * dt)[:, None, :]) @ vec.conj().transpose(0, 2, 1)
    return step @ u_batch


def main() -> None:
    parser = argparse.ArgumentParser(description="B14 四位点激子网络与两比特线路合成基准")
    parser.add_argument("--all", action="store_true", help="合成全部 120,000 个非零前缀演化算符")
    parser.add_argument("--out", type=Path, default=HERE / "results.json", help="结果 JSON 输出路径")
    args = parser.parse_args()

    t_start = time.time()
    si_pdf = fetch_inputs(HERE)["B14-npjqi2018-SI.pdf"]
    assert si_pdf.stat().st_size > 800_000

    h_raw = np.asarray(H_2PI_KHZ, dtype=np.float64) * 2.0 * np.pi * 1000.0
    h_centered = h_raw - (np.trace(h_raw) / 4.0) * np.eye(4)
    beta_s = HBAR_JS / (KB_JK * T_EFFECTIVE_K)
    amp = drude_amplitudes(HARMONICS, OMEGA0_RAD_S, LAMBDA_RAD_S, GAMMA_RAD_S, beta_s)
    phases = np.random.default_rng(PHASE_SEED).uniform(0.0, 2.0 * np.pi, size=(TRAJECTORIES, 4, HARMONICS))

    static_compiled = []
    for dt in DT_S:
        u_static = expm(-1j * h_centered * dt)
        gates, gphase = kak_decompose_u4(u_static)
        u_replay = apply_native(np.eye(4, dtype=np.complex128), gates, gphase).T
        assert float(np.max(np.abs(u_replay - u_static))) < 1e-12
        static_compiled.append((gates, gphase))

    classical_pop = np.empty((2, 2, TRAJECTORIES, 121, 4), dtype=np.float64)
    strang_pop = np.empty((2, 2, TRAJECTORIES, 121, 4), dtype=np.float64)

    n_synth_traj = TRAJECTORIES if args.all else QUICK_SYNTHESIS_TRAJECTORIES
    max_proj_spec = 0.0
    max_op_diff = 0.0
    max_pop_diff = 0.0
    max_cx = 0
    max_gates = 0
    max_depth = 0
    synthesized_count = 0

    print(f"{'时间步/μs':>10} {'噪声模型':>18} {'Strang−经典布居差':>18} {'阶段耗时/s':>10}")
    for di, dt in enumerate(DT_S):
        steps = round(TIME_FINAL_S / dt)
        stride = round(OUTPUT_SPACING_S / dt)
        noise = np.empty((TRAJECTORIES, 4, steps), dtype=np.float64)
        for lo in range(0, TRAJECTORIES, 8):
            hi = min(TRAJECTORIES, lo + 8)
            noise[lo:hi] = fourier_midpoints(phases[lo:hi], amp, NOISE_PERIOD_S, dt, steps)

        gates_dt, gphase_dt = static_compiled[di]
        for mi, model in enumerate(MODELS):
            t_branch = time.time()
            q = np.zeros((TRAJECTORIES, 4), dtype=np.complex128)
            q[:, 0] = 1.0
            v = q.copy()
            strang_pop[mi, di, :, 0] = np.abs(q) ** 2
            classical_pop[mi, di, :, 0] = np.abs(v) ** 2
            u_prefix = (
                np.broadcast_to(np.eye(4, dtype=np.complex128), (n_synth_traj, 4, 4)).copy()
                if di == 1
                else None
            )

            out_idx = 0
            for k in range(steps):
                site, abc = site_noise_coefficients(noise[:, :, k], model)
                q = noise_half_layer(q, abc, dt, model)
                q = apply_native(q, gates_dt, gphase_dt)
                q = noise_half_layer(q, abc, dt, model)

                h_step = np.broadcast_to(h_centered, (TRAJECTORIES, 4, 4)).copy()
                h_step[:, np.arange(4), np.arange(4)] += site
                ev, vec = np.linalg.eigh(h_step)
                v = np.einsum("mij,mj->mi", vec, np.exp(-1j * ev * dt) * np.einsum("mji,mj->mi", vec.conj(), v))

                if u_prefix is not None:
                    u_prefix = midpoint_unitary_step(h_centered, site[:n_synth_traj], dt, u_prefix)

                if (k + 1) % stride == 0:
                    out_idx += 1
                    strang_pop[mi, di, :, out_idx] = np.abs(q) ** 2
                    classical_pop[mi, di, :, out_idx] = np.abs(v) ** 2
                    if u_prefix is not None:
                        for r in range(n_synth_traj):
                            info = compile_and_verify_prefix(u_prefix[r], classical_pop[mi, di, r, out_idx])
                            max_proj_spec = max(max_proj_spec, float(info["proj_spec"]))
                            max_op_diff = max(max_op_diff, float(info["op_diff"]))
                            max_pop_diff = max(max_pop_diff, float(info["pop_diff"]))
                            max_cx = max(max_cx, int(info["cx"]))
                            max_gates = max(max_gates, int(info["gates"]))
                            max_depth = max(max_depth, int(info["depth"]))
                            synthesized_count += 1

            ens_err = float(np.max(np.abs(strang_pop[mi, di].mean(axis=0) - classical_pop[mi, di].mean(axis=0))))
            print(f"{dt * 1e6:10.1f} {model:>18} {ens_err:18.9f} {time.time() - t_branch:10.2f}")

    cm = classical_pop.mean(axis=2)
    nm = strang_pop.mean(axis=2)
    classical_refinement = float(np.max(np.abs(cm[:, 0] - cm[:, 1])))
    strang_dt10_diff = float(np.max(np.abs(nm[:, 0] - cm[:, 0])))
    strang_dt5_diff = float(np.max(np.abs(nm[:, 1] - cm[:, 1])))

    print(
        f"\n全局 KAK 短线路合成：共核验 {synthesized_count} 个非零前缀，"
        f"最大算符差 {max_op_diff:.3e}，最大布居差 {max_pop_diff:.3e}，"
        f"最大 CX/门数/深度 = {max_cx}/{max_gates}/{max_depth}（总耗时 {time.time() - t_start:.1f}s）"
    )
    print(f"经典 10 μs vs 5 μs 系综时间细化最大差 = {classical_refinement:.9f}（> 0.002 连续时间门限）")

    results: dict[str, float | int] = {
        "classical_dt_refinement_diff": classical_refinement,
        "strang_vs_classical_pop_diff_dt10us": strang_dt10_diff,
        "strang_vs_classical_pop_diff_dt5us": strang_dt5_diff,
        "max_circuit_operator_diff": max_op_diff,
        "max_circuit_population_diff": max_pop_diff,
        "max_cx_per_circuit": max_cx,
        "max_gates_per_circuit": max_gates,
        "max_circuit_depth": max_depth,
        "prefixes_synthesized": synthesized_count,
    }
    if args.all:
        results["max_svd_projection_spectral_diff"] = max_proj_spec

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    sys.exit(0 if check(results, HERE / "expected.json", "full" if args.all else "quick") else 1)


if __name__ == "__main__":
    main()
