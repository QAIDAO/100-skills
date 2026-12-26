"""Stress tests for observable recovery, with public calibration grids."""
import json
import math
from itertools import product

import numpy as np
from scipy.stats import binom

from common import require
from vibrations import _spectrum, _vibronic_probabilities


def _generating_function(mol, model, dim):
    """Fock coefficients of exp(b.x + x.A.x/2), integrating in initial coordinates."""
    theta = mol["theta_rad"] if model == "full" else 0.
    c, s = np.cos(theta), np.sin(theta)
    m = (np.diag(np.exp(mol["zeta_prime"])) @ np.array([[c, -s], [s, c]])
         @ np.diag(np.exp(-np.array(mol["zeta"]))))
    t = np.vstack([m, np.eye(2)])
    offset = np.r_[np.sqrt(2)*np.array(mol["alpha"]), 0., 0.]
    metric = t.T @ t
    proj = t @ np.linalg.solve(metric, t.T)
    a = 2*proj-np.eye(4)
    b = np.sqrt(2)*(np.eye(4)-proj) @ offset
    shape = (dim, dim, *(np.max(mol["initial_fock"], axis=0)+1))
    coeff = np.zeros(shape)
    coeff.flat[0] = (2*math.sqrt(np.linalg.det(m)/np.linalg.det(metric))
                     * math.exp(-.5*offset @ (np.eye(4)-proj) @ offset))
    for index in np.ndindex(shape):
        if not any(index):
            continue
        i = next(k for k, n in enumerate(index) if n)
        prev = list(index)
        prev[i] -= 1
        val = b[i]*coeff[tuple(prev)]
        for j, count in enumerate(prev):
            if count:
                prev[j] -= 1
                val += a[i, j]*math.sqrt(count)*coeff[tuple(prev)]
                prev[j] += 1
        coeff[index] = val/math.sqrt(index[i])
    return [coeff[:, :, i, j]**2 for i, j in mol["initial_fock"]]


def weak_bands(inputs, reference):
    from scipy.stats import poisson
    dim = 40
    rows = []
    for mol in json.loads(inputs["F10-modes.json"])["molecules"]:
        full, parallel = (_generating_function(mol, kind, dim) for kind in ("full", "parallel"))
        quad = _vibronic_probabilities(mol, "full", dim, 48)
        displaced = _vibronic_probabilities(mol, "displacement", dim, 48)
        s = np.square(mol["alpha"])
        counts = poisson.pmf(np.arange(dim)[None, :], s[:, None])
        vacuum = mol["initial_fock"].index([0, 0])
        require(np.max(abs(displaced[vacuum]-np.outer(*counts))) < 1e-10,
                "纯位移真空与相干态光子统计不符")
        freq, final = (np.rint(np.array(mol[k])*100).astype(int) for k in ("nu_cm1", "nu_prime_cm1"))
        for initial, accurate, approx, integration in zip(mol["initial_fock"], full, parallel, quad):
            diff = abs(accurate-integration).max()
            bins = (final @ np.indices((dim, dim)).reshape(2, -1)-freq @ initial)//10000
            target = _spectrum(accurate, bins)
            test = _spectrum(approx, bins)
            tv = .5*sum(abs(target-test))
            ref = next(r for r in reference if r["molecule"] == mol["name"] and r["initial"] == initial)
            require(diff < 1e-8 and abs(tv-ref["parallel"]["spectrum_TV"]) < 1e-8, "生成函数与积分不符")
            weak = (target >= .001) & (target <= .01)
            truth = target[weak]
            row = {"molecule": mol["name"], "initial": initial, "max_probability_difference": diff,
                   "model_TV_without_rotation": tv, "weak_bins": len(truth), "budgets": []}
            if initial == [0, 0]:
                row.update(coherent_vacuum_probability=np.exp(-sum(s)),
                           single_mode_draws=65536*len(s))
            for shots in (1024, 4096, 16384, 65536):
                # Marginal count law of each bin is binomial. Summing its
                # success probabilities needs no independence between bins.
                lo, hi = np.ceil(.5*shots*truth), np.floor(2*shots*truth)
                def expected(p):
                    prob = binom.cdf(hi, shots, p[weak])-binom.cdf(lo-1, shots, p[weak])
                    return prob.mean() if len(prob) else None
                row["budgets"].append({"shots": shots, "full_expected_recall": expected(target),
                                       "parallel_expected_recall": expected(test)})
            rows.append(row)
    return rows


def leakage(inputs, reference):
    """Common energy drift rotates C(t) but preserves its modulus.

    For t=π/Δ the two phases are opposite and |C| = 1-2w for w<=1/2.
    A control uses only a known splitting and the two-line family. It does
    not estimate a free line shape. The bound uses Hoeffding + union bound.
    """
    shots = reference["shots_per_batch"]
    half = shots//2
    rng = np.random.default_rng(8427)
    rows = []
    for shift, w in product((0., .02, .05, .10), (0., .03, .1)):
        t = np.pi/1.2
        z = np.exp(1j*shift*t)*(1-2*w)
        xy = np.array([z.real, z.imag])
        draws = 2*rng.binomial(half, (1+xy)/2, size=(100, 2))/half-1
        # U-statistic removes the diagonal within each quadrature.
        radius = np.sqrt(np.maximum(0., ((draws**2).sum(1)*half-2)/(half-1)))
        estimate = (1-radius)/2
        margin = math.sqrt(2*math.log(4/.05)/half)
        lower = (1-np.linalg.norm(abs(draws)+margin, axis=1))/2
        for eta in (.2, .4):
            def integral(x):
                return (math.atan((-.8-x)/eta)-math.atan((-1.6-x)/eta))/math.pi
            sensitivity = integral(-1.2)-integral(0.)
            target = w*sensitivity
            observed = (1-w)*integral(-shift)+w*integral(-1.2-shift)-integral(0.)
            recentered = ((1-w)*integral(0.)+w*integral(-1.2))-integral(0.)
            require(abs(target-recentered) < 1e-12, "平移回代错误")
            rows.append({"shift_to_lower_eV": shift, "eta_eV": eta, "weight": w,
                         "fixed_window_bias": observed-target, "centered_control": target,
                         "fixed_window_within_0.005": abs(observed-target) <= .005,
                         "magnitude_area_RMSE": np.sqrt(np.mean((estimate*sensitivity-target)**2)),
                         "magnitude_positive_batches_of_100": int(np.sum(lower > 0))})
    from applications import core_window
    return {"shots": shots, "seed": 8427, "time_inv_eV": t, "rows": rows,
            "derived_XAS": core_window(inputs)}


def hit_rate(inputs, reference):
    """Test fixed, classical proposal streams. No coordinate inference."""
    from extracts import q71
    q = q71(inputs)
    optimum = reference["exact_min"]
    couplings = np.triu(q+q.T, 1)
    single = q.diagonal()
    require(abs(single.sum()/2+couplings.sum()/4-reference["uniform_mean"]) < 1e-8,
            "上三角展开不符")
    trap = None
    # Deterministic steepest descent over Hamming neighbours. This part
    # creates a witness only, and consumes no shots in either comparison.
    for seed in range(64):
        x = np.random.default_rng(593+seed).integers(2, size=71)
        while True:
            costs = (1-2*x)*(single+(couplings+couplings.T) @ x)
            if costs.min() >= -1e-10:
                break
            x[costs.argmin()] ^= 1
        val = x @ q @ x
        if optimum+1 < val < 0:
            trap = {"selected": np.flatnonzero(x), "cost": val, "best_flip_change": costs.min(),
                    "mixture_probability_optimum_vs_empty": val/optimum}
            break
    require(trap is not None, "未能构造单翻转反例")
    # Vectorised pairs share starting points and first proposed bit. Both
    # include the initial evaluation in the budget and never call an oracle.
    rng = np.random.default_rng(998)
    batch = np.arange(64)
    initial = rng.integers(2, size=(64, 71))
    paths = np.stack((initial, initial))
    values = np.einsum("aki,ij,akj->ak", paths, q, paths)
    records = []
    bootstrap = np.random.default_rng(2234).integers(64, size=(10000, 64))
    for step in range(2, 1025):
        proposals = paths.copy()
        first = rng.integers(71, size=64)
        proposals[:, batch, first] ^= 1
        second = (first+rng.integers(1, 71, size=64)) % 71
        proposals[1, batch, second] ^= 1
        energy = np.sum((proposals @ q)*proposals, axis=-1)
        improve = energy < values
        paths[improve] = proposals[improve]
        values[improve] = energy[improve]
        if step in (64, 256, 1024):
            hits = (values <= optimum+1).astype(int)
            diff = hits[1]-hits[0]
            require(np.max(abs(values-np.sum((paths @ q)*paths, axis=2))) < 1e-8, "位串回代失败")
            records.append({"proposals": step, "mean_best": values.mean(1), "hits_of_64": hits.sum(1),
                            "paired_difference": diff.mean(),
                            "bootstrap_95": np.quantile(diff[bootstrap].mean(1), [.025, .975]),
                            "success_by_seed": hits.tolist(), "best_costs": values.tolist()})
    return {"one_flip_witness": trap, "order": ["one_bit", "two_bits_preserve_parity"],
            "seed": 998, "bootstrap_seed": 2234, "rows": records}
