"""Finite oscillator spaces. The lattice and observables are fixed before the solver."""
from itertools import combinations, product
import math

import numpy as np
from scipy import sparse
from scipy.linalg import eigh
from scipy.sparse.linalg import LinearOperator, eigsh
from scipy.special import eval_genlaguerre, gammaln

from common import require


def _ground(action, dim):
    h = LinearOperator((dim, dim), matvec=action, dtype=float)
    energy, vectors = eigsh(h, k=1, which="SA", tol=2e-12,
                            v0=np.random.default_rng(237).normal(size=dim))
    psi = vectors[:, 0]
    residual = np.linalg.norm(action(psi)-energy[0]*psi)
    require(residual < 1e-8, "振电本征对未收敛")
    return energy[0], psi, residual


def _defect(cutoff, v, g):
    d = cutoff + 1
    shape = (4, d, d, d, d)
    num = np.indices(shape[1:]).sum(0)
    x = np.diag(np.sqrt(np.arange(1, d)), 1)
    ladder = x + x.T
    hop = np.array([[0, -1, 0, -1], [-1, 0, -1, 0], [0, -1, 0, -1], [-1, 0, -1, 0.]])

    def coupled(z):
        y = np.empty_like(z)
        for i, part in enumerate(z):
            y[i] = (part.swapaxes(i, 3) @ ladder).swapaxes(i, 3)
        return y

    def action(vector):
        z = vector.reshape(shape)
        y = (hop @ z.reshape(4, -1)).reshape(shape) + num*z + g*coupled(z)
        y[0] -= v*z[0]
        return y.ravel()

    e0, psi, residual = _ground(action, math.prod(shape))
    state = psi.reshape(shape)
    density = np.sum(state**2, axis=(1, 2, 3, 4))
    z = np.zeros_like(state)
    coherent = np.array([(-g)**i/math.sqrt(math.factorial(i)) for i in range(d)])
    for j in range(4):
        z[j].swapaxes(j, 0)[:, 0, 0, 0] = coherent/np.linalg.norm(coherent)
    contraction = np.sum(state*z, axis=(1, 2, 3, 4))
    dressed = hop*np.exp(-g*g)
    dressed[0, 0] -= v
    amplitudes = eigh(dressed)[1][:, 0]
    p = np.array([state[:, 0, 0, 0, 0].sum()/2, contraction.sum()/2, amplitudes @ contraction])**2
    # Conditioned phonon states have unit norm. Cauchy-Schwarz in each
    # orthogonal electron block bounds every equal-amplitude preparation.
    ceiling = (np.sqrt(density).sum()/2)**2
    require(p[:2].max() <= ceiling+1e-10 and p.max() <= 1+1e-10, "初态重叠超出上界")
    cost = np.ceil(np.log(.05)/np.log1p(-np.minimum(p, 1.-1e-15))).astype(int)
    coupling = np.sum(state*coupled(state))
    return {"cutoff": cutoff, "V": v, "g": g, "energy": e0, "density": density,
            "correlation": coupling, "trial_site_weights": amplitudes**2,
            "uniform_upper_bound": ceiling, "p": p, "attempts_95": cost,
            "max_equal_cost_ratio_to_uniform_displaced": cost[1]/cost[2],
            "boundary_probability": max(0., 1.-np.sum(state[:, :-1, :-1, :-1, :-1]**2)),
            "residual": residual}


def defect(_, reference):
    rows = []
    for v in (0., .5):
        prev = None
        for cutoff in (4, 6, 8, 10, 12, 14):
            row = _defect(cutoff, v, 1.5)
            obs = np.r_[row["energy"], row["density"][0], row["correlation"], row["p"]]
            if prev is not None:
                change = abs(obs-prev)
                row["change"] = change
                row["within_adjacent_tolerances"] = bool(np.all(change <= [.01, .02, .05, .01, .01, .01]))
            if cutoff in (4, 6):
                ref = next(t for t in reference if t["max_phonons_per_site"] == cutoff
                           and t["V_over_t"] == v and t["g_over_t"] == 1.5)
                diff = abs(obs[:5]-np.r_[ref["E_over_t"], ref["sites"][0], ref["density_displacement"],
                                        ref["bare_overlap_squared"], ref["displaced_overlap_squared"]])
                row["sparse_crosscheck_max_error"] = diff.max()
                require(diff.max() < 1e-8, "与原基 Kronecker 校准不符")
            if not v:
                require(np.max(abs(row["density"]-.25)) < 1e-8, "平移对称破缺")
            prev = obs
            rows.append(row)
    return {"trial_order": ["uniform vacuum", "uniform displaced", "weighted displaced"], "rows": rows}
def _displace(d, alpha):
    """P_d D(alpha) P_d, not exp(P_d log(D) P_d)."""
    m, n = np.indices((d, d))
    k = np.minimum(m, n)
    r = abs(m-n)
    return (np.exp(-alpha**2/2+.5*(gammaln(k+1)-gammaln(k+r+1)))
            * np.where(m >= n, alpha, -alpha)**r * eval_genlaguerre(k, r, alpha**2))


def _chain():
    masks = [sum(1 << i for i in occupied) for occupied in combinations(range(4), 2)]
    up, down = np.array(list(product(masks, repeat=2))).T
    # Open chain. Fermions of each spin occupy consecutive orbitals.
    n_up = (up[:, None] >> np.arange(4)) & 1
    n_down = (down[:, None] >> np.arange(4)) & 1
    charge = n_up+n_down-1
    spin = n_up-n_down
    doublons = (n_up*n_down).sum(1)
    require(np.all(2*doublons == (charge**2).sum(1)), "半填充恒等式不符")
    hops = []
    for i in range(3):
        mask = 3 << i
        h = (((up[:, None] ^ up) == mask) & (down[:, None] == down)) | (
            ((down[:, None] ^ down) == mask) & (up[:, None] == up))
        hops.append(sparse.csr_matrix(-1.*(h & (charge[:, None, i] > charge[:, i]))))
    stagger = np.array([1, -1, 1, -1])
    return charge, doublons, (charge @ stagger)**2/4, (spin @ stagger)**2/4, hops


def _hh(g2, d, frame):
    charge, doublons, nq, sq, hops = _chain()
    if frame == "static":
        d = 1
    g = math.sqrt(g2)
    w = 10.
    dims = (d,)*4
    local = np.indices(dims).sum(0).ravel()*w
    site_energy = (4 if frame == "bare" else (4-2*g2/w))*doublons
    diag = local[None, :]+site_energy[:, None]
    hop = sum(hops)
    hop = hop + hop.T
    lowering = np.diag(np.sqrt(np.arange(1, d)), 1)
    boson = lowering+lowering.T
    pos = _displace(d, g/w)
    neg = pos.T
    pairs = [(i, *h.nonzero()) for i, h in enumerate(hops)]

    def local_apply(z, i, op):
        x = z.reshape((-1, *dims)).swapaxes(1+i, 4)
        return (x @ op.T).swapaxes(1+i, 4).reshape(z.shape)

    def action(z):
        z = z.reshape(-1, d**4)
        y = diag*z
        if frame == "displaced":
            for i, left, right in pairs:
                # One target per source for a specified bond and spin. There
                # can be two indistinguishable charge moves, so use add.at.
                for a, b, u, v in [(left, right, pos, neg), (right, left, neg, pos)]:
                    moved = local_apply(local_apply(z[b], i, u), i+1, v)
                    np.add.at(y, a, -moved)
        else:
            y += hop @ z
            if frame == "bare":
                for i in range(4):
                    y += (g*charge[:, i:i+1])*local_apply(z, i, boson)
        return y.ravel()

    energy, psi, res = _ground(action, diag.size)
    prob = psi.reshape(-1, d**4)**2
    sites = prob.sum(1)
    edge = prob[:, np.max(np.indices(dims), axis=0).ravel() == d-1].sum() if d > 1 else None
    return {"g2": g2, "frame": frame, "dimension_per_mode": d, "dimension": len(psi),
            "energy_per_site": energy/4, "N_pi": sites @ nq, "S_pi": sites @ sq,
            "N_minus_S": sites @ (nq-sq), "edge_probability_in_frame": edge, "residual": res}


def f06(_):
    rows = []
    for g2 in (0, 15, 10, 20, 25):
        rows.append(_hh(g2, 1, "static"))
        for frame in ("bare", "displaced"):
            for d in (2, 4):
                rows.append(_hh(g2, d, frame))
    for col in ("energy_per_site", "N_pi", "S_pi"):
        require(np.ptp([x[col] for x in rows[:5]]) < 1e-9, "零耦合的静态与声子基准不符")
    return rows


def _hh_values(row):
    return np.array([row[k] for k in ("energy_per_site", "N_pi", "S_pi")])


def polaron(_, reference):
    out = []
    for g2 in (15, 10, 20, 25):
        previous = [r for r in reference if r["g2"] == g2]
        ext = [_hh(g2, 6, frame) for frame in ("bare", "displaced")]
        deltas = [abs(_hh_values(x)-_hh_values(y)) for x, y in
                  zip(ext, (previous[2], previous[4]))]
        cross = abs(_hh_values(ext[0])-_hh_values(ext[1]))
        envelope = np.max([*deltas, cross], axis=0)
        passed = bool(np.all(envelope <= [.005, .02, .02]))
        lo = min(x["N_minus_S"] for x in ext)-sum(envelope[1:])
        hi = max(x["N_minus_S"] for x in ext)+sum(envelope[1:])
        out.append({"g2": g2, "d6": ext, "d4_to_d6": deltas, "basis_spread": cross,
                    "passes_change_test": passed, "sensitivity_interval_not_CI": [lo, hi],
                    "dominant": "unresolved" if not passed or lo <= 0 <= hi else ("N" if lo > 0 else "S"),
                    "static_N_minus_S": previous[0]["N_minus_S"]})
    return out
