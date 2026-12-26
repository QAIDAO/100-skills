"""Compare a physical observable with what the measurement actually returns."""
from itertools import combinations, product
from math import ceil

import numpy as np
from scipy.linalg import eigh, expm

from common import require


def separation(inputs, reference):
    from scipy.stats import binom
    from active import EV, _sectors, _density, records
    n = 20
    while binom.sf(19, n, .075) < .95:
        n += 1
    curve = reference["cluster"]
    zero = curve[-1]["interaction_eV"]
    rows = []
    for model in (records(inputs)[2], records(inputs)[-1]):
        _, e, v, spin = _sectors(model, roots=36)
        a, b = np.flatnonzero(abs(spin) < 1e-7)[:2]
        gap = (e[b]-e[a])*EV
        require(gap > 1e-9, "混合测试需非简并单重基态")
        p = min(.05/gap, 1.)
        def charge(w):
            dm = _density(w.reshape(6, 6), w.reshape(6, 6), 4, 2)
            return model["water_constant"]-np.sum(np.array(model["water_population_matrix"])*dm)
        q = charge(v[:, a])
        shifts = [charge(v[:, a]*np.sqrt(1-p)+z*v[:, b]*np.sqrt(p))-q for z in (-1, 1)]
        rows.append(dict(distance_A=float(model["name"]), charge_e=q, mixing=p,
                         max_shift_tested_e=max(abs(np.array(shifts)))))
    return dict(HF_expected=256*.075, HF_at_least_20=binom.sf(19, 256, .075), shots_95=n,
                ten_A_residual_eV=zero, near_fragment_eV=curve[0]["interaction_eV"],
                near_rebased_eV=curve[0]["interaction_eV"]-zero, charge_mixing=rows)


def flow(_, reference):
    # Four independent two-bit nonnegative flows. No repair or feasibility projection.
    x, y, z, w = np.array(list(product(range(4), repeat=4))).T
    a, b, c = x+2*y, x+w, z+w
    cost = 4*a+5*b+9*c+x+2*y+3*z+w+2*sum((u > 0).astype(int) for u in (x, y, z, w))
    def score(r):
        dx, dy = r["demand"]
        slack = sum(np.maximum(v, 0) for v in (a-r["A_capacity"], b-4, c-4, dx-x-z, dy-y-w))
        valid = slack == 0
        goal = valid & (cost == r["cost"])
        require(np.min(cost[valid]) == r["cost"] and np.sum(goal) == r["number_of_optima"],
                "编码改变最优解")
        return cost+64*slack, valid, goal
    index = np.arange(len(cost))
    def run(case, angles):
        e, ok, target = case
        psi = np.ones(len(e), complex)/16
        for gamma, beta in angles:
            psi *= np.exp(-1j*gamma*e)
            for j in range(8):
                psi = np.cos(beta)*psi-1j*np.sin(beta)*psi[index ^ (1 << j)]
        p = abs(psi)**2
        require(abs(p.sum()-1) < 1e-12, "混合层概率不守恒")
        return dict(feasible=sum(p[ok]), optimum=sum(p[target]))
    init = score(reference[0])
    trial = [(2*np.pi*i/17, np.pi*j/16) for i, j in product(range(1, 17), range(16))]
    gamma, beta = max(trial, key=lambda pair: round(run(init, [pair])["optimum"], 12))
    layer = (gamma, beta)
    results = []
    for r in reference:
        s = score(r)
        results.append(dict(A=r["A_capacity"], demand=r["demand"],
                            single=run(s, [layer]), repeat=run(s, [layer, layer]),
                            stretched=run(s, [layer, (1.2*gamma, .8*beta)])))
    wins = [r["stretched"]["optimum"] > r["single"]["optimum"]+1e-12 for r in results[1:]]
    return dict(gamma=gamma, beta=beta, rows=results, wins=int(sum(wins)),
                max_held_out_feasible=max(r["stretched"]["feasible"] for r in results[1:]))


def overlap(_, reference):
    from transport import _weights
    from scipy.fft import dstn, idstn
    out = []
    for r in reference["rows"]:
        n = r["n"]
        modes = 2-2*np.cos(np.arange(1, n+1)*np.pi/(n+1))
        denom = modes[:, None]+modes
        rhs = np.zeros((n, n))
        rhs[-1] = 1.
        field = idstn(dstn(rhs, type=1, norm="ortho")/denom, type=1, norm="ortho")
        nodes = np.linspace(0., 1., n+2)
        weights = np.outer(_weights(nodes, .5, .85), _weights(nodes, .25, .75))[1:-1, 1:-1]
        scale = np.linalg.norm(weights)*np.linalg.norm(field)
        ov = np.sum(weights*field)/scale
        mean = scale*ov+r["boundary_contribution"]
        require(abs(mean-r["mean"]) < 1e-12 and abs(ov) <= 1, "两种网格解不符")
        # Two outcomes in +/-1. Error allowance left after grid bias.
        tol = .01-abs(r["signed_discretization_error"])
        require(tol > 0, "网格误差已耗尽预算")
        shots = ceil(2*np.log(40)*(scale/tol)**2)
        out.append(dict(n=n, overlap=ov, scale=scale, unscaled_bias=ov-mean,
                        mean=mean, condition=denom.max()/denom.min(), shots_95=shots))
    return out


def survival(_, reference):
    from scipy.linalg import solve_sylvester
    # Commuting scalar check of Eq. (1): tan(theta) maps the Cauchy measure
    # to the uniform measure on (-pi/2, pi/2). No oscillator hardware implied.
    quadrature = []
    for n in (32, 256, 2048):
        z = np.tan(np.pi*((np.arange(n)+.5)/n-.5))
        quadrature.append(dict(nodes=n, error=np.mean(np.cos(z))-np.exp(-1.)))
    pauli = np.array([[[0, 1], [1, 0]], [[0, -1j], [1j, 0]], [[1, 0], [0, -1]]])/2
    eye = np.eye(2)
    a, b, nucleus = (np.kron(pauli, np.eye(4)), np.kron(eye, np.kron(pauli, eye)),
                     np.kron(np.eye(4), pauli))
    s = np.array([0, 1, -1, 0])/np.sqrt(2)
    ps = np.kron(np.outer(s, s), eye)
    psi = np.kron(s, [1., -1.])/np.sqrt(2)
    rows = []
    for r in reference:
        ratio = r["kT_over_kS"]
        angle = r["angle_over_pi"]*np.pi
        h = np.sin(angle)*(a[0]+b[0])+np.cos(angle)*(a[2]+b[2])
        h += sum(k*(op @ nuc) for k, op, nuc in zip((2, 2, 4), a, nucleus))
        h *= (9.27e-24/1.054571817e-34)*5e-5/1e4
        loss = ps+ratio*(np.eye(8)-ps)
        g = -1j*h-.5*loss
        effect = solve_sylvester(g.conj().T, g, -ps)
        require(abs(psi @ effect @ psi-r["singlet"]) < 1e-10, "无限时产率不同")
        items = []
        for t in (1., 5., 10.):
            state = expm(g*t) @ psi
            p = np.vdot(state, state).real
            missing = np.vdot(state, effect @ state).real
            require(-1e-11 < missing <= p+1e-11 and p <= np.exp(-t*min(1., ratio))+1e-10,
                    "尾项超出生存界")
            items.append(dict(time=t, survival=p, missing_yield=missing, ideal_trials=1/p))
        rows.append(items)
    summary = []
    for j in range(3):
        summary.append(dict(max_tail=max(a[j]["missing_yield"] for a in rows),
                            max_survival=max(a[j]["survival"] for a in rows),
                            max_trials=max(a[j]["ideal_trials"] for a in rows)))
    return dict(scalar=quadrature, worst=summary, tails=rows)
def ramsey(_, reference):
    n = 8
    z = ((np.arange(256)[:, None] >> np.arange(n)) & 1)-.5
    free = z @ np.linspace(-.5, .5, n)
    raising = np.zeros((256, 256))
    for i in range(n):
        j = np.flatnonzero(z[:, i] < 0)
        raising[j ^ (1 << i), j] = 1.
    e, v = eigh(np.diag(free)+.1*raising @ raising.T)
    results = []
    for ref in reference:
        if ref["chi_N_over_EW"] != .8:
            continue
        t = np.asarray(ref["tau"])
        state = z[:, 0]/8 if ref["flipped_site_0"] else np.ones(256)/16
        left = state[:, None]*np.exp(-1j*np.outer(free, t))
        right = v @ ((v.T @ state)[:, None]*np.exp(-1j*np.outer(e, t)))
        coherence = np.sum(left.conj()*right, axis=0)
        px = np.sum(abs(left+right)**2, axis=0)/4
        py = np.sum(abs(left-1j*right)**2, axis=0)/4
        require(max(abs(2*px-1+1j*(2*py-1)-coherence)) < 1e-11, "干涉信号重建失败")
        response = 2*abs(np.sum(right.conj()*(raising @ right), axis=0))/n
        require(max(abs(response-ref["g"])) < 1e-10, "集体序参量与分块演化不符")
        results.append(dict(flipped=ref["flipped_site_0"], final_Ramsey=abs(coherence[-1]),
                            final_g=response[-1], max_difference=max(abs(abs(coherence)-response)),
                            lowest=ref["lowest_visible_EW"],
                            bright_minus_threshold=ref["brightest_EW"]-ref["lowest_visible_EW"]))
    return results


def marginals(inputs, reference):
    # Read only the fixed anonymous graph. No mapping back to physical objects.
    from measurements import _rows
    a = next(_rows(inputs))
    legal = np.ones(1 << 18, bool)
    labels = np.arange(len(legal))
    for i, j, _, conflict in a["pairs"]:
        if conflict:
            mask = (1 << i) | (1 << j)
            legal[labels & mask == mask] = False
    x = (labels[legal, None] >> np.arange(18)) & 1
    e = x @ a["linear"]+sum(w*x[:, i]*x[:, j] for i, j, w, _ in a["pairs"])
    best = e == e.min()
    require(len(x) == reference["feasible_count"] and sum(best) == 1
            and e.min() == reference["optimum"], "匿名控制不符")
    out = []
    for beta in (0., .01, .05, .1):
        p = np.exp(-beta*(e-e.min()))
        p /= p.sum()
        marg = p @ x
        positive = x[best][0] != 0
        out.append(dict(beta=beta, whole=p[best][0], min_true=marg[positive].min(),
                        max_other=marg[~positive].max(), top_two_correct=int(
                            positive[np.argsort(-marg, kind="stable")[:2]].sum())))
    return out


def fidelity(_, reference):
    from spins import _xxz
    from scipy.sparse.linalg import eigsh
    rows = []
    for n in (8, 12, 16):
        h, z = _xxz(n, 1, periodic=True)
        _, v = eigsh(h, k=1, which="SA", tol=1e-12,
                     v0=np.random.default_rng(121).normal(size=h.shape[0]))
        # One Schmidt cut, all other bonds untruncated. Preserve degenerate blocks.
        size = 1 << (n//2)
        words = np.sum((z > 0)*(1 << np.arange(n)), axis=1)
        exact = np.zeros(size**2)
        exact[words] = v[:, 0]
        u, s, vt = np.linalg.svd(exact.reshape(size, size), full_matrices=False)
        for rank in (4, 8, 16):
            keep = np.flatnonzero((s >= s[rank-1]-1e-10) & (s > 1e-12))
            raw = ((u[:, keep]*s[keep]) @ vt[keep]).ravel()
            prob = sum(s[keep]**2)
            psi = raw/np.sqrt(prob)
            require(abs((psi @ exact)**2-prob) < 1e-9 and abs(sum(psi[words]**2)-1) < 1e-9,
                    "截断的保真度或磁化扇区错误")
            for r in reference:
                if r["L"] != n:
                    continue
                q = r["q_over_pi"]
                weights = abs(z @ np.exp(1j*np.pi*q*np.arange(n)))**2/n
                value = weights @ psi[words]**2
                target = r["static_weight"]
                require(abs(weights @ v[:, 0]**2-target) < 1e-8, "静态和规则不一致")
                rows.append(dict(L=n, q_pi=q, limit=rank, retained=len(keep), fidelity=prob,
                                 raw_error=value/target-1, rescaled_error=prob*value/target-1))
    held = [r for r in rows if r["L"] > 8]
    return dict(rows=rows, raw_pass=sum(int(abs(r["raw_error"]) <= .03) for r in held),
                rescaled_pass=sum(int(abs(r["rescaled_error"]) <= .03) for r in held))
