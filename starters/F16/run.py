"""F16 入门：共线 H + H₂ 反应散射波包关联、15 比特受控 QFT–Strang 重叠读出与时间窗误差定位。

做四件事，仅依赖 numpy 与 scipy（无需 Fortran 编译器），全部在笔记本 CPU 上完成：
1. 校验并读取随题提供的 POTLIB 样条与系数，
   经牛顿法求渐近零点 EZ 并在 128×128 键长网格向量化求值 LSTH H₃ 势能面；
2. 求解渐近 H₂ 振动基态本征波函数，构造反应物通道 A 与产物通道 B 高斯波包；
3. 经典基线：用 Chebyshev 多项式精确传播准备 Møller 态 r(τ), p(τ)，计算 t ∈ [-1200, 1200] au 复相关函数 C_τ(t)
   及有限傅里叶谱 F(E) = trapz[w(t) C(t) exp(+iEt)] / (2π)；
4. 量子端：在 15 量子比特寄存器（14 个位置网格比特 + 1 个 Hadamard-test 辅助比特，32,768 维态矢）上，
   执行受控二阶 QFT–Strang 分裂算符演化（dt=0.25 au），通过辅助比特 ⟨X⟩ + i⟨Y⟩ 测量提取量子复相关 C_Strang(t)，
   与经典 Chebyshev 对比轨迹误差、准备时间 τ 敏感性与有限时间窗壳层残差。

默认 quick 模式计算 τ = 0, 100 au（约 25 秒）。加 --all 覆盖 τ = 0, 100, 200, 400 au（约 1 分钟）。
运行：python starters/F16/run.py [--all] [--out results.json]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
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
from scipy.fft import fft2, ifft2
from scipy.linalg import eigh
from scipy.special import jv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import check, offline_model  # noqa: E402

# 冻结 128×128 扩域共线散射模型参数（对应 f16-r133 / r134 / r135）
GRID_N = 128
AXIS_START_BOHR = 0.4
GRID_SPACING_BOHR = 0.1875
MODEL = offline_model(HERE, "F16-lsth.json")
PROTON_MASS_AU = MODEL["coordinate_convention"]["mass"]
PACKET_R0_BOHR = 4.0
PACKET_SIGMA_BOHR = 0.6
PACKET_KA = -8.2
PACKET_KB = 8.2
STRANG_DT_AU = 0.25
T_MAX_AU = 1200
CHEB_TAIL_LIMIT = 1e-16


def parse_lsth_fortran(fortran_text: str) -> dict[str, dict | np.ndarray]:
    """从 POTLIB `h3lsth.f` 的 BLOCK DATA 段直接解析全部精确双精度常数与 87 点样条表。"""
    in_block = False
    logical_lines: list[str] = []
    for raw in fortran_text.splitlines():
        if not raw.strip() or raw[0] in ("C", "c", "*"):
            continue
        stmt = raw[:72]
        upper = stmt.strip().upper()
        if upper.startswith("BLOCK DATA"):
            in_block = True
            continue
        if not in_block:
            continue
        if upper == "END":
            break
        if len(stmt) > 5 and stmt[5] != " ":
            logical_lines[-1] += stmt[6:].strip()
        else:
            logical_lines.append(stmt[6:].strip())

    scalars: dict[str, float] = {}
    arrays = {
        "RKW": np.empty(87, dtype=np.float64),
        "EKW": np.empty(87, dtype=np.float64),
        "WKW": np.empty(87, dtype=np.float64),
    }
    for line in logical_lines:
        if not line.upper().startswith("DATA "):
            continue
        body = line[5:].strip()
        m_arr = re.match(r"\((\w+)\(I\),I=(\d+),(\d+)\)/([^/]+)/", body, re.IGNORECASE)
        if m_arr:
            name = m_arr.group(1).upper()
            i0, i1 = int(m_arr.group(2)), int(m_arr.group(3))
            vals = [float(x.strip().upper().replace("D", "E")) for x in m_arr.group(4).split(",") if x.strip()]
            arrays[name][i0 - 1 : i1] = vals
        else:
            m_sc = re.match(r"([^/]+)/([^/]+)/", body)
            if m_sc is None:
                raise ValueError(f"无法解析 DATA 语句：{line}")
            names = [k.strip().upper() for k in m_sc.group(1).split(",")]
            vals = [float(x.strip().upper().replace("D", "E")) for x in m_sc.group(2).split(",")]
            for k, v in zip(names, vals):
                scalars[k] = v
    return {"scalars": scalars, "arrays": arrays}


def spl1d2_scalar(rkw: np.ndarray, ekw: np.ndarray, wkw: np.ndarray, y: float) -> tuple[float, float, float]:
    """复现 Fortran `SPL1D2` 三次样条函数值、一阶与二阶导数。"""
    if y <= rkw[0]:
        i = 0
    elif y >= rkw[-1]:
        i = len(rkw) - 2
    else:
        i = int(np.searchsorted(rkw, y, side="right")) - 1
    flk = float(rkw[i + 1] - rkw[i])
    dy1 = float(rkw[i + 1] - y)
    dy0 = float(y - rkw[i])
    s1 = (
        (wkw[i] * dy1**3 + wkw[i + 1] * dy0**3) / (6.0 * flk)
        + (ekw[i + 1] / flk - wkw[i + 1] * flk / 6.0) * dy0
        + (ekw[i] / flk - flk * wkw[i] / 6.0) * dy1
    )
    s2 = (
        (wkw[i + 1] * dy0**2 - wkw[i] * dy1**2) / (2.0 * flk)
        + (ekw[i + 1] - ekw[i]) / flk
        + flk * (wkw[i] - wkw[i + 1]) / 6.0
    )
    s3 = (wkw[i] * dy1 + wkw[i + 1] * dy0) / flk
    return float(s1), float(s2), float(s3)


def prepot_ez(rkw: np.ndarray, ekw: np.ndarray, wkw: np.ndarray) -> float:
    """复现 `PREPOT` 牛顿迭代求 H₂ 双体势能曲线极小值 EZ。"""
    r = 1.40105
    for _ in range(30):
        s1, s2, s3 = spl1d2_scalar(rkw, ekw, wkw, r)
        if abs(s2) < 1e-10:
            return s1
        r -= s2 / s3
    raise RuntimeError("PREPOT 牛顿迭代未收敛")


def vh2_vectorized(
    r_arr: np.ndarray,
    rkw: np.ndarray,
    ekw: np.ndarray,
    wkw: np.ndarray,
    c6: float,
    c8: float,
) -> np.ndarray:
    """向量化复现 `VH2`（r ≤ 10 bohr 用三次样条 SPL1D2，r > 10 bohr 用渐近色散项 VBIGR）。"""
    r = np.asarray(r_arr, dtype=np.float64)
    out = np.empty_like(r)
    big = r > 10.0
    if np.any(big):
        rb = r[big]
        r2 = rb * rb
        r6 = r2 * r2 * r2
        out[big] = -(c6 + c8 / r2) / r6
    if np.any(~big):
        rs = r[~big]
        idx = np.clip(np.searchsorted(rkw, rs, side="right") - 1, 0, len(rkw) - 2)
        x0, x1 = rkw[idx], rkw[idx + 1]
        f0, f1 = ekw[idx], ekw[idx + 1]
        w0, w1 = wkw[idx], wkw[idx + 1]
        flk = x1 - x0
        dy1 = x1 - rs
        dy0 = rs - x0
        out[~big] = (
            (w0 * dy1**3 + w1 * dy0**3) / (6.0 * flk)
            + (f1 / flk - w1 * flk / 6.0) * dy0
            + (f0 / flk - flk * w0 / 6.0) * dy1
        )
    return out


def evaluate_lsth_pes(x1: np.ndarray, x2: np.ndarray, x3: np.ndarray, parsed: dict, ez: float) -> np.ndarray:
    """向量化复现 `ENTRY POT` 共线/三体 LSTH 势能面（含内部一次减去 EZ）。"""
    sc, ar = parsed["scalars"], parsed["arrays"]
    rkw, ekw, wkw = ar["RKW"], ar["EKW"], ar["WKW"]
    c6, c8 = sc["C6"], sc["C8"]
    c_val, a_val, a1_val, f_val = sc["C"], sc["A"], sc["A1"], sc["F"]
    fns = sc["FN"]
    f1, f2, f3 = sc["FB1"], sc["FB2"], sc["FB3"]
    an1, an2, an3, an4 = sc["XN1"], sc["XN2"], sc["XN3"], sc["XN4"]
    b1, b2 = sc["B1"], sc["B2"]
    w1, w2, w3 = sc["G1"], sc["G2"], sc["G3"]
    d1, d2, d3, d4 = sc["D1"], sc["D2"], sc["D3"], sc["D4"]
    xl1, xl2 = sc["XL1"], sc["XL2"]

    s1 = vh2_vectorized(x1, rkw, ekw, wkw, c6, c8)
    s2 = vh2_vectorized(x2, rkw, ekw, wkw, c6, c8)
    s3 = vh2_vectorized(x3, rkw, ekw, wkw, c6, c8)
    x21, x22, x23 = x1 * x1, x2 * x2, x3 * x3
    t1 = c_val * (a_val + x1 + a1_val * x21) * np.exp(-f_val * x1)
    t2 = c_val * (a_val + x2 + a1_val * x22) * np.exp(-f_val * x2)
    t3 = c_val * (a_val + x3 + a1_val * x23) * np.exp(-f_val * x3)
    xq = 0.5 * ((s1 + t1) + (s2 + t2) + (s3 + t3))
    xj1, xj2, xj3 = s1 - t1, s2 - t2, s3 - t3
    xj = np.sqrt(((xj1 - xj2) ** 2 + (xj2 - xj3) ** 2 + (xj3 - xj1) ** 2) / 8.0)
    elond = xq - xj

    r_sum = x1 + x2 + x3
    r2 = r_sum * r_sum
    r3 = r2 * r_sum
    exns = np.exp(-fns * r3)
    wn = np.abs((x1 - x2) * (x2 - x3) * (x3 - x1))
    wn2 = wn * wn
    ens = np.where(exns == 0.0, 0.0, (an1 * wn2 + an2 * wn2 * wn + an3 * wn2 * wn2 + an4 * wn2 * wn2 * wn) * exns)

    cos_h = 0.5 * (x21 + x22 + x23)
    wb = (x21 - cos_h) / (x2 * x3) + (x22 - cos_h) / (x1 * x3) + (x23 - cos_h) / (x1 * x2) + 1.0
    wb2 = wb * wb
    exf1 = np.exp(-f1 * r_sum)
    exf2 = np.exp(-f2 * r2)
    exf3 = np.exp(-f3 * r_sum)
    eb1 = wb * ((b1 + b2 * r_sum) * exf1 + (xl1 + xl2 * r2) * exf3)
    eb2 = (wb2 * w1 + wb2 * wb * w2 + wb2 * wb2 * w3) * exf2
    eq = (x1 - x2) ** 2 + (x2 - x3) ** 2 + (x3 - x1) ** 2
    ri = 1.0 / x1 + 1.0 / x2 + 1.0 / x3
    eb4 = (wb * d1 * exf1 + wb2 * d2 * exf2) * ri + (d3 * exf1 + d4 * exf2) * wb * eq
    return elond + ens + eb1 + eb2 + eb4 - ez


def local_parameters() -> dict:
    # 历史程序保留完整三体公式，严格共线时弯曲项为零。其余常数来自同一
    # POTLIB BLOCK DATA，保留原运算顺序以便逐项回归，联网核源时核对全部数值。
    bending = {
        "FB1": 0.52, "FB2": 0.052, "FB3": 0.79,
        "B1": 3.0231771503, "B2": -1.08935219,
        "G1": 1.7732141742, "G2": -2.0979468223, "G3": -3.978850217,
        "D1": 0.4908116374, "D2": -0.8718696387, "D3": 0.1612118092,
        "D4": -0.1273731045, "XL1": -13.3599568553, "XL2": 0.9877930913,
    }
    return {
        "scalars": {**MODEL["coefficients"], **bending},
        "arrays": {k: np.asarray(v, dtype=np.float64) for k, v in MODEL["spline"].items()},
    }


def build_scattering_model() -> dict[str, np.ndarray | float]:
    parsed = local_parameters()
    sc, ar = parsed["scalars"], parsed["arrays"]
    ez = prepot_ez(ar["RKW"], ar["EKW"], ar["WKW"])

    axis = AXIS_START_BOHR + GRID_SPACING_BOHR * np.arange(GRID_N, dtype=np.float64)
    x_grid, y_grid = np.meshgrid(axis, axis, indexing="ij")
    v_pes = evaluate_lsth_pes(x_grid, y_grid, x_grid + y_grid, parsed, ez)
    pair_shifted = vh2_vectorized(axis, ar["RKW"], ar["EKW"], ar["WKW"], sc["C6"], sc["C8"]) - ez

    freq = np.arange(GRID_N, dtype=np.int64)
    signed = np.where(freq < GRID_N // 2, freq, freq - GRID_N)
    p_1d = 2.0 * np.pi * signed / (GRID_N * GRID_SPACING_BOHR)
    t_kin = (p_1d[:, None] ** 2 - p_1d[:, None] * p_1d[None, :] + p_1d[None, :] ** 2) / PROTON_MASS_AU

    dft = np.exp(-2j * np.pi * np.outer(np.arange(GRID_N), np.arange(GRID_N)) / GRID_N) / np.sqrt(GRID_N)
    h2_1d = dft.conj().T @ np.diag((p_1d * p_1d) / PROTON_MASS_AU) @ dft + np.diag(pair_shifted)
    h2_1d = 0.5 * (h2_1d + h2_1d.conj().T)
    evals, evecs = eigh(h2_1d)
    phi0 = evecs[:, 0].copy()
    pivot = int(np.argmax(np.abs(phi0)))
    phi0 *= np.conj(phi0[pivot]) / abs(phi0[pivot])

    def make_packet(k_mom: float, arrangement: str) -> np.ndarray:
        r_jacobi = x_grid + 0.5 * y_grid if arrangement == "A" else y_grid + 0.5 * x_grid
        vib = phi0[None, :] if arrangement == "A" else phi0[:, None]
        gauss = ((2.0 * np.pi * PACKET_SIGMA_BOHR**2) ** (-0.25)) * np.exp(
            -((r_jacobi - PACKET_R0_BOHR) ** 2) / (4.0 * PACKET_SIGMA_BOHR**2)
            + 1j * k_mom * (r_jacobi - PACKET_R0_BOHR)
        )
        raw = (np.sqrt(GRID_SPACING_BOHR) * gauss * vib).ravel()
        return raw / np.sqrt(float(np.vdot(raw, raw).real))

    va = np.broadcast_to(pair_shifted[None, :], (GRID_N, GRID_N)).copy()
    vb = np.broadcast_to(pair_shifted[:, None], (GRID_N, GRID_N)).copy()
    return {
        "ez_ha": ez,
        "h2_ground_ha": float(evals[0]),
        "V": v_pes,
        "Va": va,
        "Vb": vb,
        "T": t_kin,
        "psi_A": make_packet(PACKET_KA, "A"),
        "psi_B": make_packet(PACKET_KB, "B"),
    }


def fft_h_action(v: np.ndarray, v_pot: np.ndarray, t_kin: np.ndarray) -> np.ndarray:
    x = v.reshape(v_pot.shape)
    return (ifft2(t_kin * fft2(x, norm="ortho"), norm="ortho") + v_pot * x).ravel()


def make_chebyshev_plan(v_pot: np.ndarray, t_kin: np.ndarray, dt: float) -> dict:
    lo = float(np.min(v_pot))
    hi = float(np.max(v_pot) + np.max(t_kin))
    centre = 0.5 * (lo + hi)
    radius = 0.5 * (hi - lo)
    a = radius * abs(dt)
    for degree in range(max(4097, int(a) + 512)):
        q = a / (2.0 * (degree + 2))
        if q >= 1.0:
            continue
        log_bound = math.log(2.0) + (degree + 1) * math.log(0.5 * a) - math.lgamma(degree + 2) - math.log1p(-q)
        if log_bound <= math.log(CHEB_TAIL_LIMIT):
            break
    else:
        raise RuntimeError("Chebyshev 阶数超出上限")
    coeffs = np.array([jv(0, radius * dt)] + [2.0 * ((-1j) ** k) * jv(k, radius * dt) for k in range(1, degree + 1)])
    sub_dts = np.sign(dt) * np.arange(1, int(round(abs(dt))) + 1, dtype=np.float64)
    ks = np.arange(degree + 1, dtype=np.float64)
    phase_factors = np.where(ks == 0, 1.0, 2.0) * ((-1j) ** (ks % 4))
    coeff_table = jv(ks[None, :], radius * sub_dts[:, None]) * phase_factors[None, :]
    shift_phases = np.exp(-1j * centre * sub_dts)
    return {
        "centre": centre,
        "radius": radius,
        "degree": degree,
        "dt": dt,
        "coeffs": coeffs,
        "coeff_table": coeff_table,
        "shift_phases": shift_phases,
        "V": v_pot,
        "T": t_kin,
    }


def chebyshev_chunk_step(v: np.ndarray, plan: dict, bra: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray | None]:
    """执行单个时间块 dt 的 Chebyshev 传播；若给定 bra，复用同一递推序列同时算出块内全部整数步内积。"""
    r_val, c_val = plan["radius"], plan["centre"]
    coeffs, degree = plan["coeffs"], plan["degree"]
    v_pot, t_kin = plan["V"], plan["T"]
    moments = np.empty(degree + 1, dtype=np.complex128) if bra is not None else None
    prev = v.copy()
    out = coeffs[0] * prev
    if moments is not None:
        moments[0] = np.vdot(bra, prev)
    if degree > 0:
        cur = (fft_h_action(prev, v_pot, t_kin) - c_val * prev) / r_val
        out = out + coeffs[1] * cur
        if moments is not None:
            moments[1] = np.vdot(bra, cur)
        for k in range(2, degree + 1):
            nxt = 2.0 * (fft_h_action(cur, v_pot, t_kin) - c_val * cur) / r_val - prev
            out = out + coeffs[k] * nxt
            if moments is not None:
                moments[k] = np.vdot(bra, nxt)
            prev, cur = cur, nxt
    next_state = out * np.exp(-1j * c_val * plan["dt"])
    chunk_corrs = plan["shift_phases"] * (plan["coeff_table"] @ moments) if moments is not None else None
    return next_state, chunk_corrs


def make_qft_strang_plan(v_pot: np.ndarray, t_kin: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    return np.exp(-0.5j * dt * v_pot), np.exp(-1j * dt * t_kin)


def qft_strang_substep(v: np.ndarray, plan: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    half_v, full_t = plan
    x = v.reshape(half_v.shape)
    # QFT_7^† ⊗ QFT_7^† 对应正交归一 2D FFT，QFT_7 ⊗ QFT_7 对应 2D IFFT
    return (half_v * ifft2(full_t * fft2(half_v * x, norm="ortho"), norm="ortho")).ravel()


def controlled_qft_strang_unit(reg15: np.ndarray, plan: tuple[np.ndarray, np.ndarray], substeps: int = 4) -> np.ndarray:
    """对 15 量子比特寄存器 (2, 16384) 执行受辅助比特 |1⟩ 控制的二阶 QFT–Strang 演化。"""
    out = reg15.copy()
    branch1 = out[1]
    for _ in range(substeps):
        branch1 = qft_strang_substep(branch1, plan)
    out[1] = branch1
    return out


def hadamard_test_readout(reg15: np.ndarray) -> complex:
    """在 15 比特态矢上对辅助比特施加 H 与 H·S†，由 Born 概率 P(0)−P(1) 读取复重叠。"""
    inv_sqrt2 = 1.0 / math.sqrt(2.0)
    # X 基测量：H_anc |Φ⟩
    psi_x0 = inv_sqrt2 * (reg15[0] + reg15[1])
    psi_x1 = inv_sqrt2 * (reg15[0] - reg15[1])
    re_val = float(np.vdot(psi_x0, psi_x0).real - np.vdot(psi_x1, psi_x1).real)
    # Y 基测量：(H S†)_anc |Φ⟩
    psi_y0 = inv_sqrt2 * (reg15[0] - 1j * reg15[1])
    psi_y1 = inv_sqrt2 * (reg15[0] + 1j * reg15[1])
    im_val = float(np.vdot(psi_y0, psi_y0).real - np.vdot(psi_y1, psi_y1).real)
    return complex(re_val, im_val)


def finite_fourier_spectrum(
    times: np.ndarray,
    corr: np.ndarray,
    phase_matrix: np.ndarray,
    left: int,
    right: int,
    step: int = 1,
    taper: str = "rectangular",
) -> np.ndarray:
    mask = (times >= left) & (times <= right)
    idx = np.flatnonzero(mask)[::step]
    st = times[idx]
    weights = np.ones(len(idx), dtype=np.float64) * step
    weights[[0, -1]] *= 0.5
    if taper == "hann":
        weights *= 0.5 * (1.0 + np.cos(np.pi * st / right))
    return (phase_matrix[:, idx] @ (weights * corr[idx])) / (2.0 * math.pi)


def norm_diff_to_ref(delta: np.ndarray, ref: np.ndarray) -> float:
    return float(np.max(np.abs(delta)) / np.max(np.abs(ref)))


def main() -> None:
    parser = argparse.ArgumentParser(description="F16 共线 H + H2 反应散射波包关联与 15 比特 QFT–Strang 基准")
    parser.add_argument("--all", action="store_true", help="运行完整 τ = 0, 100, 200, 400 au 准备时间收敛序列")
    parser.add_argument("--out", type=Path, default=HERE / "results.json", help="结果 JSON 输出路径")
    args = parser.parse_args()

    t_start = time.time()
    model = build_scattering_model()
    print(
        f"LSTH 势能面初始化完成：EZ = {model['ez_ha']:.12f} Ha，"
        f"128 点 H₂ 振动基态能 = {model['h2_ground_ha']:.8f} Ha"
    )

    potentials = {"H": model["V"], "H0A": model["Va"], "H0B": model["Vb"]}
    t_kin = model["T"]
    cheb_chunk_au = 50
    cheb_plans = {
        (k, s): make_chebyshev_plan(v, t_kin, float(s * cheb_chunk_au))
        for k, v in potentials.items()
        for s in (-1, 1)
    }
    strang_plans = {
        (k, s): make_qft_strang_plan(v, t_kin, float(s) * STRANG_DT_AU)
        for k, v in potentials.items()
        for s in (-1, 1)
    }

    taus = (0, 100, 200, 400) if args.all else (0, 100)
    times = np.arange(-T_MAX_AU, T_MAX_AU + 1, dtype=np.int64)
    energies = np.arange(601, dtype=np.float64) * 0.0002
    phase_matrix = np.exp(1j * energies[:, None] * times[None, :])
    substeps_per_au = int(round(1.0 / STRANG_DT_AU))

    c_cheb_by_tau: dict[int, np.ndarray] = {}
    c_strang_by_tau: dict[int, np.ndarray] = {}
    strang_err_by_tau: dict[int, float] = {}

    print(
        f"\n{'τ/au':>6} {'|C_Strang−C_Cheb|_max':>24} {'正壳层 max|F|/Ha⁻¹':>20} {'负壳层 max|F|/Ha⁻¹':>20} {'耗时/s':>8}",
        flush=True,
    )
    for tau in taus:
        t_tau = time.time()
        # 准备 Møller 波包：r = U_H(+τ) U_H0A(-τ) ψ_A，p = U_H(-τ) U_H0B(+τ) ψ_B
        prep_cheb: dict[str, np.ndarray] = {}
        prep_strang: dict[str, np.ndarray] = {}
        for side, init_psi, ch_op, s1, s2 in (
            ("r", model["psi_A"], "H0A", -1, 1),
            ("p", model["psi_B"], "H0B", 1, -1),
        ):
            wc = init_psi.copy()
            ws = init_psi.copy()
            for op_key, sign in ((ch_op, s1), ("H", s2)):
                if tau % cheb_chunk_au != 0:
                    raise RuntimeError("准备时间与传播分段不一致")
                for _ in range(tau // cheb_chunk_au):
                    wc, _ = chebyshev_chunk_step(wc, cheb_plans[(op_key, sign)])
                for _ in range(tau * substeps_per_au):
                    ws = qft_strang_substep(ws, strang_plans[(op_key, sign)])
            prep_cheb[side] = wc
            prep_strang[side] = ws

        # t ∈ [-1200, 1200] au 正负双向关联传播与 15 比特 Hadamard 重叠读出
        c_cheb = np.empty(len(times), dtype=np.complex128)
        c_strang = np.empty(len(times), dtype=np.complex128)
        reg0 = np.stack([prep_strang["p"], prep_strang["r"]]) / math.sqrt(2.0)

        c_cheb[T_MAX_AU] = np.vdot(prep_cheb["p"], prep_cheb["r"])
        c_strang[T_MAX_AU] = hadamard_test_readout(reg0)

        for sign in (-1, 1):
            wc = prep_cheb["r"].copy()
            reg = reg0.copy()
            for chunk_start in range(0, T_MAX_AU, cheb_chunk_au):
                wc, chunk_vals = chebyshev_chunk_step(wc, cheb_plans[("H", sign)], bra=prep_cheb["p"])
                if chunk_vals is None:
                    raise RuntimeError("分段传播未产生关联数据")
                for m_step in range(1, cheb_chunk_au + 1):
                    step = chunk_start + m_step
                    reg = controlled_qft_strang_unit(reg, strang_plans[("H", sign)], substeps_per_au)
                    idx = T_MAX_AU + sign * step
                    c_cheb[idx] = chunk_vals[m_step - 1]
                    c_strang[idx] = hadamard_test_readout(reg)

        c_cheb_by_tau[tau] = c_cheb
        c_strang_by_tau[tau] = c_strang
        strang_diff = float(np.max(np.abs(c_strang - c_cheb)))
        strang_err_by_tau[tau] = strang_diff

        f_pos = finite_fourier_spectrum(times, c_cheb, phase_matrix, 1000, 1200, 1, "rectangular")
        f_neg = finite_fourier_spectrum(times, c_cheb, phase_matrix, -1200, -1000, 1, "rectangular")
        print(
            f"{tau:6d} {strang_diff:24.3e} {float(np.max(np.abs(f_pos))):20.8f}"
            f" {float(np.max(np.abs(f_neg))):20.8e} {time.time() - t_tau:8.1f}",
            flush=True,
        )

    # 计算 REFERENCE.md 中的窗口敏感性、采样粗化、末端壳层与准备时间收敛指标
    f_rect_1200_tau0 = finite_fourier_spectrum(times, c_cheb_by_tau[0], phase_matrix, -1200, 1200, 1, "rectangular")
    f_rect_1000_tau0 = finite_fourier_spectrum(times, c_cheb_by_tau[0], phase_matrix, -1000, 1000, 1, "rectangular")
    f_hann_1200_tau0 = finite_fourier_spectrum(times, c_cheb_by_tau[0], phase_matrix, -1200, 1200, 1, "hann")
    f_dt4_1200_tau0 = finite_fourier_spectrum(times, c_cheb_by_tau[0], phase_matrix, -1200, 1200, 4, "rectangular")
    f_pos_tau0 = finite_fourier_spectrum(times, c_cheb_by_tau[0], phase_matrix, 1000, 1200, 1, "rectangular")
    f_neg_tau0 = finite_fourier_spectrum(times, c_cheb_by_tau[0], phase_matrix, -1200, -1000, 1, "rectangular")

    f_rect_1200_tau100 = finite_fourier_spectrum(
        times, c_cheb_by_tau[100], phase_matrix, -1200, 1200, 1, "rectangular"
    )

    results: dict[str, float] = {
        "strang_vs_cheb_max_C_diff_tau0": strang_err_by_tau[0],
        "strang_vs_cheb_max_C_diff_tau100": strang_err_by_tau[100],
        "window_diff_T1000_1200_tau0": norm_diff_to_ref(f_rect_1000_tau0 - f_rect_1200_tau0, f_rect_1200_tau0),
        "hann_vs_rect_diff_tau0": norm_diff_to_ref(f_hann_1200_tau0 - f_rect_1200_tau0, f_rect_1200_tau0),
        "dt4_vs_dt1_diff_tau0": norm_diff_to_ref(f_dt4_1200_tau0 - f_rect_1200_tau0, f_rect_1200_tau0),
        "pos_shell_maxF_tau0": float(np.max(np.abs(f_pos_tau0))),
        "neg_shell_maxF_tau0": float(np.max(np.abs(f_neg_tau0))),
        "tau_0_to_100_max_C_diff": float(np.max(np.abs(c_cheb_by_tau[100] - c_cheb_by_tau[0]))),
        "tau_0_to_100_rect_spec_diff": norm_diff_to_ref(f_rect_1200_tau100 - f_rect_1200_tau0, f_rect_1200_tau100),
    }

    if args.all:
        for tau in (200, 400):
            f_pos = finite_fourier_spectrum(times, c_cheb_by_tau[tau], phase_matrix, 1000, 1200, 1, "rectangular")
            f_neg = finite_fourier_spectrum(times, c_cheb_by_tau[tau], phase_matrix, -1200, -1000, 1, "rectangular")
            results[f"pos_shell_maxF_tau{tau}"] = float(np.max(np.abs(f_pos)))
            results[f"neg_shell_maxF_tau{tau}"] = float(np.max(np.abs(f_neg)))
            results[f"strang_vs_cheb_max_C_diff_tau{tau}"] = strang_err_by_tau[tau]
        f_rect_1200_tau400 = finite_fourier_spectrum(
            times, c_cheb_by_tau[400], phase_matrix, -1200, 1200, 1, "rectangular"
        )
        f_rect_1200_tau200 = finite_fourier_spectrum(
            times, c_cheb_by_tau[200], phase_matrix, -1200, 1200, 1, "rectangular"
        )
        results["tau_100_to_200_max_C_diff"] = float(np.max(np.abs(c_cheb_by_tau[200] - c_cheb_by_tau[100])))
        results["tau_200_to_400_max_C_diff"] = float(np.max(np.abs(c_cheb_by_tau[400] - c_cheb_by_tau[200])))
        results["tau_200_to_400_rect_spec_diff"] = norm_diff_to_ref(
            f_rect_1200_tau400 - f_rect_1200_tau200, f_rect_1200_tau400
        )

    print(f"\nτ=0→100 关联最大复差 = {results['tau_0_to_100_max_C_diff']:.9f}，总耗时 {time.time() - t_start:.1f}s")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    sys.exit(0 if check(results, HERE / "expected.json", "full" if args.all else "quick") else 1)


if __name__ == "__main__":
    main()
