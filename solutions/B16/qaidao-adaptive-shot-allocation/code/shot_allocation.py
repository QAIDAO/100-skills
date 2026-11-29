"""B16-M02 示例解法：严格相同总测量预算下对比等分、|c_P| 加权与两阶段先导方差自适应分配。

直接复用 starters/B16/run.py 与 solutions/B16/qaidao-vqe-shot-budget/code/shot_budget.py 的
几何、4×4 CAS(2e,2o) 哈密顿量、固定最优 VQE 参数及逐比特对易分组，不复制模型代码。

在总测量预算 B ∈ {1024, 4096, 16384, 32768, 65536} shots 下公平对比三种分配策略：
  1. equal：各测量基等分总预算 B；
  2. coeff_weighted：按各组 Pauli 系数绝对值之和 w_g = Σ_{P∈g} |c_P| 比例分配 B；
  3. two_stage_adaptive：第一阶段每组固定投入 m_pilot = 128 shots 估计组内方差（严格计入总预算 B！），
     第二阶段将剩余 B - G*m_pilot shots 按经验标准差比例分配，并仅用第二阶段独立样本做无偏能量估计。

运行（仓库根目录）：
  python -B solutions/B16/qaidao-adaptive-shot-allocation/code/shot_allocation.py [--out 路径] [--check]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "solutions" / "B16" / "qaidao-vqe-shot-budget" / "code"))
import shot_budget as sb  # noqa: E402

CHEM_ACC = sb.CHEM_ACC  # 1.6e-3 Ha
BUDGETS = (1024, 4096, 16384, 32768, 65536)
PILOT_PER_GROUP = 128
REPEATS = 2000
N_BOOT = 2000
BASE_SEED = 20261129
BOOT_SEED = 20261130
METHODS = ("equal", "coeff_weighted", "two_stage_adaptive")
COMMITTED = HERE.parent / "data" / "shot_allocation.json"

ACCEPT = {
    "vqe_minus_casci_abs": 1e-8,
    "casci_tol": 1e-6,
    "rel_tol": 1e-3,
    "n_se": 5.0,
}


def integer_allocate(total: int, weights: np.ndarray, min_shots: int = 1) -> np.ndarray:
    """按非负权重做最大余数整数分配，保证每组至少 min_shots 且总和严格等于 total。"""
    g = len(weights)
    if total < g * min_shots:
        raise ValueError(f"total={total} 小于最小保底 {g * min_shots}")
    rem_total = total - g * min_shots
    w = np.asarray(weights, dtype=float)
    w_sum = float(w.sum())
    if w_sum <= 0.0:
        raw = np.full(g, rem_total / g)
    else:
        raw = rem_total * (w / w_sum)
    base = np.floor(raw).astype(int)
    leftover = int(rem_total - base.sum())
    if leftover > 0:
        order = np.argsort(-(raw - base), kind="mergesort")
        base[order[:leftover]] += 1
    alloc = base + min_shots
    assert int(alloc.sum()) == total
    return alloc


def group_stats(psi: np.ndarray, terms: dict[str, float], grp: dict[str, list[str]]) -> dict:
    bases = list(grp.keys())
    probs = [sb.outcome_probs(psi, b) for b in bases]
    vals = [sum(terms[p] * sb.eigenvalue(p) for p in grp[b]) for b in bases]
    means = np.array([float(p @ v) for p, v in zip(probs, vals)])
    vars_1 = np.array([max(0.0, float(p @ (v ** 2) - (p @ v) ** 2)) for p, v in zip(probs, vals)])
    sigmas = np.sqrt(vars_1)
    coeff_w = np.array([float(sum(abs(terms[p]) for p in grp[b])) for b in bases])
    return {
        "bases": bases,
        "probs": probs,
        "vals": vals,
        "means": means,
        "sigmas": sigmas,
        "coeff_weights": coeff_w,
    }


def simulate_fixed_allocation(
    alloc: np.ndarray, e_id: float, probs: list[np.ndarray], vals: list[np.ndarray], rng: np.random.Generator, repeats: int
) -> np.ndarray:
    est = np.full(repeats, e_id, dtype=float)
    for m_g, p_g, v_g in zip(alloc, probs, vals):
        counts = rng.multinomial(int(m_g), p_g, size=repeats)
        est += (counts @ v_g) / int(m_g)
    return est


def simulate_two_stage(
    total_budget: int,
    m_pilot: int,
    e_id: float,
    probs: list[np.ndarray],
    vals: list[np.ndarray],
    coeff_w: np.ndarray,
    rng: np.random.Generator,
    repeats: int,
) -> tuple[np.ndarray, np.ndarray]:
    """两阶段样本分割自适应分配：
    阶段 1 每组测 m_pilot 次估计标准差（计入总预算 total_budget）；
    阶段 2 将剩余 total_budget - G*m_pilot 按估计标准差分配，仅用阶段 2 样本做无偏估计。
    返回 (energies, mean_total_alloc_per_group)。
    """
    g = len(probs)
    b_pilot = g * m_pilot
    b_main = total_budget - b_pilot
    if b_main < g:
        raise ValueError(f"总预算 {total_budget} 不足以支付先导测量 {b_pilot} + 每组至少 1 次主测量")

    # 阶段 1：向量化抽取全部 repeats 次先导样本，计算无偏样本方差 + 平滑下界防零坍缩
    pilot_sigmas = np.zeros((repeats, g), dtype=float)
    for j, (p_g, v_g) in enumerate(zip(probs, vals)):
        c1 = rng.multinomial(m_pilot, p_g, size=repeats)
        mean1 = (c1 @ v_g) / m_pilot
        mean_sq1 = (c1 @ (v_g ** 2)) / m_pilot
        var1 = np.maximum(0.0, (m_pilot / (m_pilot - 1)) * (mean_sq1 - mean1 ** 2))
        # Laplace/Rule-of-Three 先验平滑下界 O(w_g^2 / m_pilot)，防止低翻转率组在 m_pilot 次内零翻转时方差坍缩为 0
        floor_sq = (coeff_w[j] ** 2) / m_pilot
        pilot_sigmas[:, j] = np.sqrt(var1 + floor_sq)

    # 阶段 2：逐次按 pilot_sigmas[r] 分配 b_main，严格保证 m_pilot*G + sum(m2) == total_budget
    energies = np.full(repeats, e_id, dtype=float)
    total_alloc_sum = np.zeros(g, dtype=float)
    for r in range(repeats):
        m2 = integer_allocate(b_main, pilot_sigmas[r], min_shots=1)
        total_alloc_sum += (m2 + m_pilot)
        e_r = e_id
        for j, (m_g, p_g, v_g) in enumerate(zip(m2, probs, vals)):
            c2 = rng.multinomial(int(m_g), p_g)
            e_r += float(c2 @ v_g) / int(m_g)
        energies[r] = e_r
    return energies, total_alloc_sum / repeats


def summarize_samples(samples: np.ndarray, e_true: float) -> dict:
    err = samples - e_true
    rmse = float(np.sqrt(np.mean(err ** 2)))
    sd = float(np.std(samples, ddof=1))
    bias = float(np.mean(err))
    within = float(np.mean(np.abs(err) <= CHEM_ACC))
    within_se = float(math.sqrt(within * (1.0 - within) / len(samples)))
    return {
        "rmse_Ha": rmse,
        "sd_Ha": sd,
        "bias_Ha": bias,
        "fraction_within_chem_acc": within,
        "fraction_within_chem_acc_se": within_se,
    }


def bootstrap_rmse_ratio(
    err_num: np.ndarray, err_den: np.ndarray, rng: np.random.Generator, n_boot: int = N_BOOT
) -> dict:
    """非参数自助法计算 RMSE(num)/RMSE(den) 的 95% 百分位置信区间。"""
    n = len(err_num)
    sq_num = err_num ** 2
    sq_den = err_den ** 2
    idx_num = rng.integers(0, n, size=(n_boot, n))
    idx_den = rng.integers(0, n, size=(n_boot, n))
    ratios = np.sqrt(sq_num[idx_num].mean(axis=1) / sq_den[idx_den].mean(axis=1))
    point = float(np.sqrt(sq_num.mean() / sq_den.mean()))
    lo, hi = np.percentile(ratios, [2.5, 97.5])
    verdict = "better" if hi < 1.0 else ("worse" if lo > 1.0 else "indistinguishable")
    return {
        "ratio": point,
        "ci95": [float(lo), float(hi)],
        "verdict_vs_denominator": verdict,
    }


def acceptance(report: dict, committed: dict) -> list[str]:
    fails = []
    n_se = ACCEPT["n_se"]
    for sp_name, ref_sp in committed["species"].items():
        got_sp = report["species"].get(sp_name)
        if got_sp is None:
            fails.append(f"{sp_name}：结果缺失")
            continue
        if abs(got_sp["vqe_minus_casci"]) > ACCEPT["vqe_minus_casci_abs"]:
            fails.append(f"{sp_name}：VQE−CASCI = {got_sp['vqe_minus_casci']:.2e} Ha")
        if abs(got_sp["E_CASCI"] - ref_sp["E_CASCI"]) > ACCEPT["casci_tol"]:
            fails.append(f"{sp_name}：CASCI 与已提交差 {got_sp['E_CASCI'] - ref_sp['E_CASCI']:.2e} Ha")
        if abs(got_sp["asymptotic_sigma_sqrtB"]["ney_oracle"] / ref_sp["asymptotic_sigma_sqrtB"]["ney_oracle"] - 1.0) > ACCEPT["rel_tol"]:
            fails.append(f"{sp_name}：Neyman 渐近系数相对偏差超限")
        for b_row, r_row in zip(got_sp["budgets"], ref_sp["budgets"]):
            b = b_row["total_shots"]
            for m in METHODS:
                st = b_row["methods"][m]
                if abs(sum(st["mean_shots_per_group"]) - b) > 1e-6:
                    fails.append(f"{sp_name} B={b} {m}：总测量预算不守恒")
                if abs(st["bias_Ha"]) > n_se * st["rmse_Ha"] / math.sqrt(REPEATS):
                    fails.append(f"{sp_name} B={b} {m}：无偏性检验未通过 bias={st['bias_Ha']:.2e}")
        # 核心科学结论检验：
        # 1) H2O 上 coeff_weighted 显著劣于 equal，且 B=1024 时 two_stage_adaptive 因先导挤占显著劣于 equal
        # 2) 产物 5 上 B=1024 时 two_stage_adaptive 劣于 equal（先导挤占失效点），而在 B>=4096 时显著优于 equal 与 coeff_weighted
        if sp_name == "H2O":
            b1024 = got_sp["budgets"][0]["comparisons"]
            if b1024["coeff_weighted_vs_equal"]["verdict_vs_denominator"] != "worse":
                fails.append("H2O B=1024：coeff_weighted 应显著劣于 equal")
            if b1024["two_stage_vs_equal"]["verdict_vs_denominator"] != "worse":
                fails.append("H2O B=1024：two_stage_adaptive 先导挤占应显著劣于 equal")
        if sp_name == "5":
            b1024 = got_sp["budgets"][0]["comparisons"]
            if b1024["two_stage_vs_equal"]["verdict_vs_denominator"] != "worse":
                fails.append("产物 5 B=1024：two_stage_adaptive 先导挤占失效点未复现")
            for idx in range(1, len(BUDGETS)):
                cmp_b = got_sp["budgets"][idx]["comparisons"]
                if cmp_b["two_stage_vs_equal"]["verdict_vs_denominator"] != "better":
                    fails.append(f"产物 5 B={BUDGETS[idx]}：two_stage_adaptive 应显著优于 equal")
                if idx >= 2 and cmp_b["two_stage_vs_coeff"]["verdict_vs_denominator"] != "better":
                    fails.append(f"产物 5 B={BUDGETS[idx]}：two_stage_adaptive 应显著优于 coeff_weighted")
    return fails


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=None, help="输出 JSON 路径（非 --check 模式缺省写入 data/shot_allocation.json）")
    parser.add_argument("--check", action="store_true", help="按事先声明的统计判据验收（不覆盖仓库存档）")
    args = parser.parse_args()

    geoms = sb.starter.load_geometries()
    boot_rng = np.random.default_rng(BOOT_SEED)
    species_out = {}
    seeds_used = []

    for sp_idx, name in enumerate(sb.starter.QUICK):
        h, _, e_casci = sb.starter.cas_hamiltonian(geoms[name])
        best = None
        for s in (0, 1, 2):
            x0 = np.random.default_rng(s).uniform(-np.pi, np.pi, 4)
            res = sb.starter.minimize(
                lambda t: sb.starter.ansatz(t) @ h @ sb.starter.ansatz(t),
                x0,
                method="BFGS",
                options={"gtol": 1e-10},
            )
            best = res if best is None or res.fun < best.fun else best
        psi = sb.starter.ansatz(best.x)
        terms = sb.pauli_terms(h)
        grp = sb.groups(terms)
        gs = group_stats(psi, terms, grp)
        g_cnt = len(gs["bases"])
        e_id = terms.get("II", 0.0)
        sigmas = gs["sigmas"]
        coeff_w = gs["coeff_weights"]

        sig_eq_asym = float(np.sqrt(g_cnt * np.sum(sigmas ** 2)))
        p_coeff = coeff_w / coeff_w.sum()
        sig_cw_asym = float(np.sqrt(np.sum((sigmas ** 2) / p_coeff)))
        sig_ney_asym = float(np.sum(sigmas))
        cs_gain = 1.0 - (sig_ney_asym ** 2) / (g_cnt * float(np.sum(sigmas ** 2)))
        b_crit = float(g_cnt * PILOT_PER_GROUP / cs_gain) if cs_gain > 1e-6 else None

        print(f"\n=== 体系 {name}（CASCI = {e_casci:.10f} Ha，G = {g_cnt} 组，先导 {g_cnt * PILOT_PER_GROUP} shots）===")
        for b_name, cw, sg in zip(gs["bases"], coeff_w, sigmas):
            print(f"  组 {b_name}[{' '.join(grp[b_name])}]：Σ|c_P| = {cw:.6f} Ha，单次 σ_g = {sg:.6f} Ha")
        print(
            f"  渐近 √B·σ：equal={sig_eq_asym:.5f}，|c|加权={sig_cw_asym:.5f}，Neyman下界={sig_ney_asym:.5f} Ha"
            + (f"，理论先导收支平衡预算 B_crit ≈ {b_crit:.0f} shots" if b_crit else "（两组等方差，equal 已是严格最优）")
        )

        budget_rows = []
        for b in BUDGETS:
            alloc_eq = integer_allocate(b, np.ones(g_cnt), min_shots=1)
            alloc_cw = integer_allocate(b, coeff_w, min_shots=1)

            samples_by_m = {}
            method_entries = {}
            for m_idx, m_name in enumerate(METHODS):
                seed_seq = [BASE_SEED, sp_idx, b, m_idx]
                seeds_used.append(seed_seq)
                rng = np.random.default_rng(np.random.SeedSequence(seed_seq))
                if m_name == "equal":
                    s_arr = simulate_fixed_allocation(alloc_eq, e_id, gs["probs"], gs["vals"], rng, REPEATS)
                    mean_alloc = alloc_eq.astype(float)
                    analytic_sig = float(np.sqrt(np.sum((sigmas ** 2) / alloc_eq)))
                elif m_name == "coeff_weighted":
                    s_arr = simulate_fixed_allocation(alloc_cw, e_id, gs["probs"], gs["vals"], rng, REPEATS)
                    mean_alloc = alloc_cw.astype(float)
                    analytic_sig = float(np.sqrt(np.sum((sigmas ** 2) / alloc_cw)))
                else:
                    s_arr, mean_alloc = simulate_two_stage(
                        b, PILOT_PER_GROUP, e_id, gs["probs"], gs["vals"], coeff_w, rng, REPEATS
                    )
                    # 理想先导无噪时的阶段 2 解析参考：sig_ney / sqrt(B - G*m_pilot)
                    analytic_sig = float(sig_ney_asym / math.sqrt(b - g_cnt * PILOT_PER_GROUP))
                samples_by_m[m_name] = s_arr
                st = summarize_samples(s_arr, e_casci)
                st["analytic_ref_sigma_Ha"] = analytic_sig
                st["mean_shots_per_group"] = [float(x) for x in mean_alloc]
                method_entries[m_name] = st

            err_eq = samples_by_m["equal"] - e_casci
            err_cw = samples_by_m["coeff_weighted"] - e_casci
            err_ad = samples_by_m["two_stage_adaptive"] - e_casci
            cmps = {
                "coeff_weighted_vs_equal": bootstrap_rmse_ratio(err_cw, err_eq, boot_rng),
                "two_stage_vs_equal": bootstrap_rmse_ratio(err_ad, err_eq, boot_rng),
                "two_stage_vs_coeff": bootstrap_rmse_ratio(err_ad, err_cw, boot_rng),
            }
            ney_sigma = float(sig_ney_asym / math.sqrt(b))
            budget_rows.append({
                "total_shots": b,
                "pilot_shots_total": g_cnt * PILOT_PER_GROUP,
                "pilot_fraction": round(g_cnt * PILOT_PER_GROUP / b, 6),
                "neyman_oracle_sigma_Ha": ney_sigma,
                "methods": method_entries,
                "comparisons": cmps,
            })
            r_cw = cmps["coeff_weighted_vs_equal"]
            r_ad = cmps["two_stage_vs_equal"]
            print(
                f"  B={b:>6}：RMSE(mHa) equal={1e3*method_entries['equal']['rmse_Ha']:.3f} | "
                f"|c|={1e3*method_entries['coeff_weighted']['rmse_Ha']:.3f} "
                f"(比值 {r_cw['ratio']:.3f} [{r_cw['ci95'][0]:.3f},{r_cw['ci95'][1]:.3f}] {r_cw['verdict_vs_denominator']}) | "
                f"2-stage={1e3*method_entries['two_stage_adaptive']['rmse_Ha']:.3f} "
                f"(比值 {r_ad['ratio']:.3f} [{r_ad['ci95'][0]:.3f},{r_ad['ci95'][1]:.3f}] {r_ad['verdict_vs_denominator']})"
            )

        species_out[name] = {
            "E_CASCI": float(e_casci),
            "vqe_minus_casci": float(best.fun - e_casci),
            "bases": {b_name: grp[b_name] for b_name in gs["bases"]},
            "group_coeff_sum_Ha": {b_name: float(w) for b_name, w in zip(gs["bases"], coeff_w)},
            "group_single_shot_sigma_Ha": {b_name: float(s) for b_name, s in zip(gs["bases"], sigmas)},
            "asymptotic_sigma_sqrtB": {
                "equal": sig_eq_asym,
                "coeff_weighted": sig_cw_asym,
                "ney_oracle": sig_ney_asym,
            },
            "analytic_pilot_breakeven_budget": b_crit,
            "shots_for_95pct_chem_acc_asymptotic": {
                "equal": int(math.ceil((1.96 * sig_eq_asym / CHEM_ACC) ** 2)),
                "coeff_weighted": int(math.ceil((1.96 * sig_cw_asym / CHEM_ACC) ** 2)),
                "ney_oracle": int(math.ceil((1.96 * sig_ney_asym / CHEM_ACC) ** 2)),
            },
            "budgets": budget_rows,
        }

    report = {
        "base_seed": BASE_SEED,
        "bootstrap_seed": BOOT_SEED,
        "repeats": REPEATS,
        "n_bootstrap": N_BOOT,
        "pilot_shots_per_group": PILOT_PER_GROUP,
        "chem_acc_Ha": CHEM_ACC,
        "budgets": list(BUDGETS),
        "seed_tuples_count": len(seeds_used),
        "species": species_out,
    }
    out_target = args.out if args.out is not None else (None if args.check else COMMITTED)
    if out_target is not None:
        out_path = out_target.resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\n结果已写入 {out_path}")

    if args.check:
        fails = acceptance(report, json.loads(COMMITTED.read_text(encoding="utf-8")))
        for f in fails:
            print(f"  ✗ {f}")
        print("B16-M02 验收判据全部满足。" if not fails else f"{len(fails)} 项验收判据未满足。")
        sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
