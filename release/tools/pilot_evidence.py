"""Frozen evidence for full pilot reruns. Only read JSON and source bytes, never load solution code."""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

C07 = "C07/qaidao-kraus-step-vs-eigenreadout"
BUDGET = "B16/qaidao-vqe-shot-budget"
ADAPTIVE = "B16/qaidao-adaptive-shot-allocation"
# Solution, not problem, determines the required protocol and reference.
PILOTS = {
    C07: ("kraus_vs_eigenreadout", "c07_benchmark", "branch-ST-other"),
    BUDGET: ("shot_budget", "shot_budget", "VQE-measurement-scan"),
    ADAPTIVE: ("shot_allocation", "shot_allocation", "VQE-adaptive-five-budgets"),
}
BAD_REPORT = (ValueError, KeyError, IndexError, TypeError, ArithmeticError, OSError)
BRANCH_MEDIANS = {
    ("Pauli", 1.05457e-32): 0.0109954253753,
    ("Pauli", 1.054571817e-34): 0.0114919216032,
    ("half", 1.05457e-32): 0.0138410992842,
    ("half", 1.054571817e-34): 0.0163023430658,
}


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(",", ":"))


def binding(root: Path, pilot: str, commit: str) -> dict:
    script, reference, protocol = PILOTS[pilot]
    directory = Path("solutions") / pilot
    problem = pilot.split("/")[0]
    files = [directory / "solution.json", directory / "code" / f"{script}.py",
             directory / "data" / f"{reference}.json", Path("starters/requirements.txt"),
             Path("starters") / problem / "inputs.json"]
    if pilot != C07:
        files.extend([Path("starters/B16/run.py"), Path("starters/_common.py"),
                      Path("starters/B16/geometries.json"), Path("problems/biomedicine/B16/inputs/sources.json")])
    if pilot == ADAPTIVE:
        files.append(Path("solutions") / BUDGET / "code/shot_budget.py")
    # Include dependencies, but never review.json or REVIEW.md. Shallow CI only needs file contents.
    hashes = {p.as_posix(): hashlib.sha256((root / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}
    inputs = json.loads((root / files[0]).read_text(encoding="utf-8"))["reproducibility"]["inputs"]
    return {
        "solution": pilot, "profile": "full-check-v1", "protocol": protocol,
        "input_sha256": [item["sha256"] for item in inputs],
        "version_sha256": hashlib.sha256(canonical([commit, hashes]).encode()).hexdigest(),
    }


def metrics(root: Path, pilot: str, data: dict) -> list[dict]:
    """Derive the same rows from --out at recording time and from its snapshot at review time."""
    canonical(data)  # Reject NaN and infinities, even in columns omitted from the summary.
    reference = root / "solutions" / pilot / "data" / (PILOTS[pilot][1] + ".json")
    ref = json.loads(reference.read_text(encoding="utf-8"))
    rows = []

    def exact(name, value, expected, unit="1"):
        rows.append(dict(observable=name, observed=value, unit=unit, tolerance={"equals": expected},
                         within_tolerance=canonical(value) == canonical(expected)))

    def between(name, value, low, high, unit="1"):
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(name)
        # Avoid platform-specific last-bit differences in reported erf/sqrt bounds.
        bounds = {"min": float(f"{low:.12g}"), "max": float(f"{high:.12g}")}
        rows.append(dict(observable=name, observed=value, unit=unit, tolerance=bounds,
                         within_tolerance=low <= value <= high))

    if pilot == C07:
        exact("input", data["input"]["verified_sha256"], ref["input"]["verified_sha256"], "SHA-256")
        exact("sampling", data["full17_sampling"], PILOTS[pilot][2])
        exact("instances", data["total_channel_instances_verified"], 300)
        for arm in ("full17", "povm", "spectral", "discrete"):
            count = (9 + 17 + 41 + 121) * (1024 + 8192 + 65536) if arm == "discrete" else 20 * 3 * (9 + 41 + 121) * (1024 + 8192)
            exact("shots." + arm, data["shots_drawn"][arm], count, "shots")
        for key in ("full100_liouvillian_max_element_diff", "max_unitary_dilation_error"):
            between(key, data[key], 0, 1e-10)
        exact("variance_inequality_violations", data["variance_inequality_violations"], 0)
        bias = data["discrete_kraus_negative_result"]["max_yield_bias_across_all_20_cases"]
        between("discrete_bias", bias, 0.242912169 - 1e-6, 0.242912169 + 1e-6)
        key = "continuous_readout_comparison_M8192"
        samples = {(r["spin_convention"], r["hbar_J_s"]): r for r in data[key]}
        if len(data[key]) != 4 or set(samples) != set(BRANCH_MEDIANS):
            raise ValueError("C07 requires four distinct spin and hbar settings")
        for r in ref[key]:
            case = (r["spin_convention"], r["hbar_J_s"])
            for method in ("full17", "povm", "spectral"):
                name = method + "_median_max_error"
                # The archived raw numbers for full17 use the previous historical-32 protocol.
                target = BRANCH_MEDIANS[case] if method == "full17" else r[name]
                between(f"{case[0]}.{case[1]}.{name}", samples[case][name], target - 1e-7, target + 1e-7)
        return rows

    for key in sorted(ref.keys() - {"species"}):
        exact(key, data[key], ref[key], "Ha" if key == "chem_acc_Ha" else "1")
    for name in ("H2O", "5"):
        got, target = data["species"][name], ref["species"][name]
        between(name + ".E_CASCI", got["E_CASCI"], target["E_CASCI"] - 1e-6, target["E_CASCI"] + 1e-6, "Ha")
        between(name + ".VQE-CASCI", got["vqe_minus_casci"], -1e-8, 1e-8, "Ha")
        exact(name + ".bases", got["bases"], target["bases"])
        if pilot == BUDGET:
            key = "shots_per_basis_for_95pct_chem_acc"
            between(name + ".shots95", got[key], target[key] - 1, target[key] + 1, "shots")
            key = "sigma_single_shot"
            between(name + ".sigma", got[key], target[key] * 0.999, target[key] * 1.001, "Ha")
            exact(name + ".scan", [r["shots_per_basis"] for r in got["scan"]], [256, 1024, 4096, 8192, 32768], "shots")
            for r in got["scan"]:
                prefix = f"{name}.{r['shots_per_basis']}."
                sigma = r["sigma_analytic"]
                se = 5 / math.sqrt(2 * 1999)
                between(prefix + "empirical_sigma", r["sigma_empirical"], sigma * (1-se), sigma * (1+se), "Ha")
                p = math.erf(0.0016 / (sigma * math.sqrt(2)))
                tol = max(5 * math.sqrt(p * (1-p) / 2000), 0.01)
                between(prefix + "hit_rate", r["fraction_within_chem_acc"], max(0, p-tol), min(1, p+tol))
                tol = 5 * sigma / math.sqrt(2000)
                between(prefix + "bias", r["bias"], -tol, tol, "Ha")
            continue

        oracle = target["asymptotic_sigma_sqrtB"]["ney_oracle"]
        between(name + ".Neyman", got["asymptotic_sigma_sqrtB"]["ney_oracle"], oracle * 0.999, oracle * 1.001, "Ha")
        exact(name + ".budgets", [r["total_shots"] for r in got["budgets"]], [1024, 4096, 16384, 32768, 65536], "shots")
        for r in got["budgets"]:
            b = r["total_shots"]
            prefix = f"{name}.{b}."
            exact(prefix + "pilot", r["pilot_shots_total"], len(target["bases"]) * 128, "shots")
            for method in ("equal", "coeff_weighted", "two_stage_adaptive"):
                st = r["methods"][method]
                label = prefix + method
                between(label + ".shots", sum(st["mean_shots_per_group"]), b - 1e-6, b + 1e-6, "shots")
                tol = 5 * st["rmse_Ha"] / math.sqrt(2000)
                between(label + ".bias", st["bias_Ha"], -tol, tol, "Ha")
                between(label + ".hit_rate", st["fraction_within_chem_acc"], 0, 1)
                between(label + ".hit_se", st["fraction_within_chem_acc_se"], 0, 0.5 / math.sqrt(2000))
            for method in ("coeff_weighted_vs_equal", "two_stage_vs_equal", "two_stage_vs_coeff"):
                comp = r["comparisons"][method]
                lo, hi = comp["ci95"]
                between(prefix + method + ".ratio", comp["ratio"], max(0, lo), hi)
                verdict = "better" if hi < 1 else "worse" if lo > 1 else "indistinguishable"
                if b == 1024 and (method == "two_stage_vs_equal" or (name == "H2O" and method == "coeff_weighted_vs_equal")):
                    exact(prefix + method, verdict, "worse")
                elif name == "5" and ((method == "two_stage_vs_equal" and b >= 4096) or (method == "two_stage_vs_coeff" and b >= 16384)):
                    exact(prefix + method, verdict, "better")
    return rows


def eligible(root: Path, pilot: str, record: dict) -> bool:
    """Past and failed records remain readable, but only a complete current run counts."""
    try:
        script = f"solutions/{pilot}/code/{PILOTS[pilot][0]}.py"
        return (
            type(record["exit_code"]) is int and record["exit_code"] == 0
            and record["command"].split()[:5] == ["python", "-B", script, "--check", "--out"]
            and len(record["command"].split()) == 6
            and re.fullmatch("[0-9a-f]{64}", record["log_sha256"]) is not None
            and record["evidence"] == binding(root, pilot, record["solution_commit"])
            and canonical(record["results"]) == canonical(metrics(root, pilot, record["measurements"]))
        )
    except BAD_REPORT:
        return False
