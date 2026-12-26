"""Reproduce finite-size controls and distinguish their sources of uncertainty."""
from collections import Counter
from itertools import combinations
from math import comb

import numpy as np

from common import require


def radial(_, reference):
    from electronic import _water_controls
    dims = [comb(n, 5)**2 for n in (8, 9, 7)]
    require(dims == [3136, 15876, 441], "STO-3G 全空间维数不符")
    rows = reference["curves_degrees"]
    def score(i, j):
        points = (0, i, j, 12)
        x = np.array(points)/6-1
        return np.linalg.cond(np.vander(x, 4)), points
    cond, indices = min(score(i, j) for i, j in combinations(range(1, 12), 2))
    alt = _water_controls(rows, indices)
    return dict(dimensions=dims, radii_A=[rows[90][i]["r_A"] for i in indices],
                condition=cond, uniform_condition=score(4, 8)[0],
                held_out=alt, uniform=reference["held_out_120deg"])


def matching(inputs, reference):
    from extracts import values
    from scipy.stats import binom
    data = values("B11", inputs)
    edges = [sum(1 << int(v) for v in pair) for pair in data["edges"]]
    matching = Counter(a | b for a, b in combinations(edges, 2) if not a & b)
    masks = [sum(1 << i for i in s) for s in combinations(range(24), 4)]
    counts = np.array([matching[m] for m in masks])
    ideal = counts**2/sum(counts**2)
    linear = counts/sum(counts)
    clique = counts == 3
    require(abs(ideal[clique].sum()-reference["ideal_collision_free_four"][
        "clique_matching_squared"]) < 1e-12, "独立边枚举与邻接矩阵不一致")
    observed = Counter(x for x in data["test_masks"] if int(x).bit_count() == 4)
    n = sum(observed.values())
    raw = np.array([observed[m] for m in masks])/n
    # Each marginal count is Bin(n,p). Half the mean absolute deviation
    # divided by n equals p*(1-p)*Pr[Bin(n-1,p)=floor(n*p)].
    expected = np.sum(ideal*(1-ideal)*binom.pmf(np.floor(n*ideal), n-1, ideal))
    rng = np.random.default_rng(202607)
    sim = np.array([.5*np.sum(abs(rng.multinomial(n, ideal)/n-ideal)) for _ in range(256)])
    return dict(strata=np.bincount(counts), ideal_clique=ideal[clique].sum(),
                linear_clique=linear[clique].sum(), uniform_clique=np.mean(clique),
                linear_TV=.5*sum(abs(linear-ideal)), clicks=n, observed_clique=raw[clique].sum(),
                off_support=raw[counts == 0].sum(), observed_TV=.5*sum(abs(raw-ideal)),
                iid_expected_TV=expected, iid_central_95=np.quantile(sim, [.025, .975]))


def rare(_, reference):
    # Table 1 uses *variance reduction*; reciprocal values are variance
    # relative to the unmodified Monte Carlo estimate at the same draw count.
    factors = np.array([[58.75, 40.58, .92], [1.33, 151.36, .88]])
    rows = []
    def propose(tau, duplicate=False):
        weights = np.exp(-np.array([1., 1.2, 1.2])/tau)
        if duplicate:
            weights = np.r_[weights[:2], weights[2]/2, weights[2]/2]
        # Last step is common in cost, so it cancels. The first edge has
        # common cost too. Conditional paths include *all* continuations.
        return weights/sum(weights)
    q = propose(.25)
    for row in reference["rows"]:
        p = propose(row["tau"])
        split = propose(row["tau"], True)
        require(max(abs(p[0]-row["B"]), abs(p[0]-split[0])) < 1e-12, "通道重复计数")
        w = p/q
        corrected = np.sum(q*w*np.array([1, 0, 0]))
        require(abs(corrected-p[0]) < 1e-12, "重要性权重未归一")
        rows.append(dict(tau=row["tau"], direct_TV=abs(q[0]-p[0]),
                         corrected_B=corrected, ESS_fraction=1/(q @ w**2),
                         relative_variance=float(q @ (w-1)**2), optimal_variance=0.))
    return dict(relative_variance_MLP_hybrid_static=1/factors, transfer=rows)


def quench(_, reference):
    from hubbard import _sector, _create
    rows = []
    t = np.arange(1281)*.05
    for ref in reference:
        n = ref["bath_sites"]
        sites = n+1
        m = sites//2
        orbital = np.diag([-2., *(np.arange(n)-n//2)])
        orbital[0, 1:] = orbital[1:, 0] = 1/np.sqrt(n)
        u = np.zeros(sites)
        u[0] = 4.
        levels, v = _sector(orbital, u, m, m, 1.)
        gs = v[:, 0].reshape(comb(sites, m), -1)
        # A = c + c†, P|g> = |g>. In the odd sector the two quenches
        # have amplitudes 1/sqrt(2) and -i/sqrt(2). Keep both N±1 blocks.
        signals = np.zeros((2, len(t)))
        for delta in (-1, 1):
            c = _create(sites, m, 0) if delta == 1 else _create(sites, m-1, 0).T
            e, v = _sector(orbital, u, m+delta, m, 1.)
            excitation = (c @ gs).ravel()
            evolve = np.exp(-1j*np.outer(e-levels[0], t))
            for j, a in enumerate((1., -1j)):
                psi = v @ ((v.T @ (a*excitation/np.sqrt(2)))[:, None]*evolve)
                signals[j] += np.sqrt(2)*(excitation @ psi).real
        lehmann = ref["weights"] @ np.exp(-1j*np.outer(abs(ref["poles"]), t))
        mismatch = max(abs(signals[0]+1j*signals[1]-lehmann))
        require(mismatch < 1e-9, "淬火和能谱结果不一致")
        kernel = .5/np.pi*np.exp(-.1*t)*np.sinc(.25*t/np.pi)
        errors = []
        for last in (80, 320, 1280):
            val = np.trapz((kernel*signals[0])[:last+1], t[:last+1])
            errors.append(dict(T=t[last], weight=val, error=val-ref["window_weight"]))
        rows.append(dict(bath=n, signal_error=mismatch, imag_at_1=signals[1, 20],
                         exact=ref["window_weight"], windows=errors))
    return rows
