"""Deliberately synthetic controls. No molecular or device claims are supported."""
from itertools import combinations, product
import math

import numpy as np
from scipy.constants import physical_constants
from scipy.linalg import eigh
from scipy.special import logsumexp

from active import records
from common import require

KB = physical_constants["Boltzmann constant in eV/K"][0]


def b28(inputs):
    a = records(inputs)[0]
    u = a["U_eV"]
    rows = []
    for r in a["stretch_A"]:
        t = a["hopping_eV"]*np.exp(-r*a["decay_inv_A"])
        # The singlet basis consists of the Heitler-London state and two
        # doubly occupied states. Phases give equal hopping signs.
        b = -math.sqrt(2)*t
        e, v = eigh([[0, b, b], [b, u, 0], [b, 0, u]])
        require(abs(e[0]-(u-math.hypot(u, 4*t))/2) < 1e-10, "双中心能量错误")
        coherence = math.sqrt(2)*v[0, 0]*(v[1, 0]+v[2, 0])
        require(abs(coherence-4*t/math.hypot(u, 4*t)) < 1e-10, "自然占据数错误")
        rows.append({"extension_A": r, "singlets_eV": e, "triplet_minus_singlet_eV": a["triplet_shift_eV"]-e[0],
                     "occupations": [1+coherence, 1-coherence]})
    return rows


def b30(inputs):
    a = records(inputs)[0]
    rows = []
    for steps in (3, 6):
        x, y = np.indices((steps+1, steps+1))/steps
        shape = 4*(a["barrier_eV"][0]*x*(1-x)+a["barrier_eV"][1]*y*(1-y))
        u, v = a["skew_eV"]
        h = np.array([[shape+u*(x-y), np.full_like(x, a["coupling_eV"])],
                      [np.full_like(x, a["coupling_eV"]), shape+a["offset_eV"]+v*(x-y)]])
        e = np.linalg.eigvalsh(h.transpose(2, 3, 0, 1))[:, :, 0]
        e -= e[0, 0]
        barriers = [np.inf, np.inf]
        for order in combinations(range(2*steps), steps):
            take = np.zeros(steps*2, int)
            take[list(order)] = 1
            price = np.max(e[take.cumsum(), (1-take).cumsum()])
            k = int(1-take[0])
            barriers[k] = min(barriers[k], price)
        for k in range(2):
            # Dynamic programming on a directed acyclic lattice.
            prices = np.full_like(e, np.inf)
            prices[0, 0] = 0.
            for i, j in np.ndindex(e.shape):
                if i+j == 0 or (i+j == 1 and (i, j)[k] == 0):
                    continue
                best = min(prices[i-1, j] if i else np.inf, prices[i, j-1] if j else np.inf)
                prices[i, j] = max(e[i, j], best)
            require(abs(prices[-1, -1]-barriers[k]) < 1e-11, "枚举和最小峰高递推不符")
        rows.append({"step_A": a["maximum_A"]/steps, "best_barriers_eV": barriers,
                     "resolved_by_0.10_eV": abs(barriers[0]-barriers[1]) > .10})
    return rows


def b31(inputs):
    a = records(inputs)[0]
    spin = []
    for s in a["spins"]:
        z = np.arange(-s, s+1)
        up = np.diag(np.sqrt((s-z[:-1])*(s+z[:-1]+1)), -1)
        spin.append(((up+up.T)/2, (up-up.T)/(2j), np.diag(z)))
    exchange = sum(np.kron(x, y) for x, y in zip(*spin))
    require(np.allclose(np.linalg.eigvalsh(exchange), [-1.]*2+[.5]*4), "角动量加法错误")
    out = []
    for r in a["grid_A"]:
        j = (r-a["zero_A"])*a["slope_eV_A"]
        e = np.linalg.eigvalsh(j*exchange)
        out.append({"R_A": r, "low_energy_eV": e[0], "quartet_minus_doublet_eV": 1.5*j,
                    "ground_multiplicity": int(sum(abs(e-e[0]) < 1e-8))})
    return out


def b33(inputs):
    a = records(inputs)[0]
    kbt = KB*a["T_K"]
    hbar = physical_constants["reduced Planck constant in eV s"][0]
    theta = np.arange(a["frames"])*2*np.pi/a["frames"]
    g = a["G_mean_eV"]+a["G_amplitude_eV"]*np.cos(theta)
    inner = a["lambda_mean_eV"]+a["lambda_amplitude_eV"]*np.sin(theta)
    # Two parabolas of equal curvature. Four-point energies at the two minima.
    points = np.array([np.zeros_like(g), g+inner, g, inner])
    lam = .5*((points[1]-points[2])+(points[3]-points[0]))+a["external_reorganization_eV"]
    v = a["coupling_meV"]*1e-3*(1.+.48*np.cos(2*theta+.12))
    def rate(x, y, z):
        return 2*np.pi/hbar*z*z*np.exp(-(x+y)**2/(4*y*kbt))/np.sqrt(4*np.pi*y*kbt)
    r = rate(g, lam, v)
    require(abs(np.log(r/rate(-g, lam, v))+g/kbt).max() < 1e-9, "详细平衡不符")
    return {"log10_rates": np.log10(r), "arithmetic_per_s": r.mean(),
            "geometric_per_s": np.exp(np.log(r).mean()), "mean_input_per_s": rate(g.mean(), lam.mean(), v.mean()),
            "between_frames_log10_variance": np.var(np.log10(r), ddof=1)}


def c18(inputs):
    a = records(inputs)[0]
    ev_per_nN_A = 1e-19/physical_constants["electron volt"][0]
    out = []
    for coeff, length in zip(a["A_eV"], a["length_A"]):
        critical = 8*coeff/(3*np.sqrt(3)*length*ev_per_nN_A)
        for force in a["force_nN"]:
            bias = force*length*ev_per_nN_A
            z = np.roots([4*coeff, 0., -4*coeff, -bias])
            real = np.sort(z[abs(z.imag) < 1e-10].real)
            require((len(real) == 3) == (force < critical), "驻点数与解析临界力矛盾")
            energy = coeff*(real**2-1)**2-bias*real
            barrier = energy[1]-energy[0] if len(real) == 3 else None
            out.append({"force_nN": force, "critical_force_nN": critical, "stationary_points": real,
                        "curvature": 4*coeff*(3*real**2-1), "barrier_eV": barrier})
    return out


def m05(inputs):
    a = records(inputs)[0]
    x = np.linspace(0., a["cutoff_Ha"], 3281)
    poles = np.array(a["centers_Ha"])
    eta = a["eta_Ha"]
    dipoles = np.array(a["dipoles"])
    kernel = eta/np.pi/((x[:, None]-poles)**2+eta**2)
    out = []
    for q in a["directions"]:
        strengths = (dipoles @ q)**2
        area = strengths @ ((np.arctan((x[-1]-poles)/eta)+np.arctan(poles/eta))/np.pi)
        spec = kernel @ strengths
        require(abs(np.trapz(spec, x)-area) < 1e-6, "数值积分与洛伦兹解析面积不符")
        if not out:
            control = spec/area
        missing = kernel @ (dipoles**2 @ np.square(q))
        out.append({"direction": q, "area": area, "TV_vs_first": np.trapz(abs(spec/area-control), x)/2,
                    "dropping_interference_relative_error": np.trapz(missing-spec, x)/area})
    return out


def m09(inputs):
    a = records(inputs)[0]
    pairs = list(combinations(range(18), 2))
    rows = []
    for offset, scale in product(a["systems_shift_eV"], a["scale"]):
        eps = np.array(a["epsilon_eV"])+(scale-1)*np.array(a["correction_eV"])
        eps[1] += offset
        v = np.diag(np.full(8, a["hopping_eV"]), 1)
        one = np.kron(np.diag(eps)+v+v.T, np.eye(2))
        idx = np.array([18*i+j for i, j in pairs])
        swap = np.array([18*j+i for i, j in pairs])
        lift = np.zeros((18**2, len(pairs)))
        lift[idx, np.arange(len(idx))] = 1/np.sqrt(2)
        lift[swap, np.arange(len(idx))] = -1/np.sqrt(2)
        repulsion = np.array([a["on_site_eV"]*(i//2 == j//2) for i, j in pairs])
        h = lift.T @ np.kron(one, np.eye(18)) @ lift*2+np.diag(repulsion)
        e, u = eigh(h)
        dip = np.diag(np.arange(18)//2)
        d = lift.T @ np.kron(dip, np.eye(18)) @ lift*2
        s = (u[:, 0] @ d @ u)**2
        require(abs(s.sum()-np.linalg.norm(d @ u[:, 0])**2) < 1e-9, "偶极完备性失败")
        bright = np.flatnonzero((s > 1e-6) & (e-e[0] > 1e-8))[0]
        rows.append({"model_shift": offset, "scale": scale, "two_hole_dimension": len(pairs),
                     "lowest_bright_gap_eV": e[bright]-e[0], "strength": s[bright]})
    return rows


def _fragment_energy(h, count, rank):
    e, u = eigh(h)
    density = u[:, :count] @ u[:, :count].T
    energy = 0.
    sites = np.eye(len(h))
    for start in range(0, len(h), 2):
        f = sites[:, start:start+2]
        env = np.delete(sites, [start, start+1], axis=1)
        bath = np.linalg.svd(env.T @ density @ f, full_matrices=False)[0]
        q = np.column_stack((f, env @ bath[:, :rank]))
        # Project the occupied density, with no embedded re-optimisation.
        reduced = q @ (q.T @ density @ q) @ q.T
        energy += 2*np.trace(f.T @ h @ reduced @ f)
    return energy, 2*sum(e[:count])


def m11(inputs):
    a = records(inputs)[0]
    out = []
    for factor in a["orientation"]:
        vals = []
        for field in a["local_field"]:
            v = np.diag(a["hopping"], 1)
            v[3, 4] *= factor
            h = v+v.T+np.diag(a["onsite"])
            h[2, 2] += field
            values = [_fragment_energy(h, a["occupation_pairs"], r) for r in (0, 1, 2)]
            require(abs(values[2][0]-values[2][1]) < 1e-9, "满秩浴未恢复一体能量")
            vals.append([x[0] for x in values]+[values[0][1]])
        out.append({"factor": factor, "energy_response_by_rank_then_exact": np.subtract(vals[1], vals[0])})
    return out


def m13(inputs):
    a = records(inputs)[0]
    low, correction, weight = (np.asarray(a[k]) for k in ("low_kcal_mol", "increments_kcal_mol", "multiplicity"))
    rt = 8.314462618*a["T_K"]/4184
    def difference(e, w=weight):
        val = -rt*logsumexp(-e/rt, axis=1, b=w)
        direct = -rt*np.log(np.sum(w*np.exp(-e/rt), axis=1))
        require(np.max(abs(val-direct)) < 1e-10, "系综权重复核失败")
        return val[0]-val[1]
    exact = difference(low+correction)
    trials = []
    for x, y in combinations(range(low.size), 2):
        e = low.copy()
        e.flat[[x, y]] += correction.flat[[x, y]]
        trials.append({"indices": [x, y], "error": difference(e)-exact})
    omitted = []
    for i in range(low.size):
        w = weight.copy()
        w.flat[i] = 0
        omitted.append(difference(low+correction, w)-exact)
    prioritised = np.argsort(-(weight*np.exp(-low/rt)/np.sum(weight*np.exp(-low/rt), axis=1)[:, None]).ravel())[:2]
    return {"all_high_kcal_mol": exact, "low_kcal_mol": difference(low),
            "two_lowest": np.argsort(low.ravel())[:2], "sensitivity_order": prioritised,
            "paired_trials": trials, "leave_one_out_drift": omitted}


def m26(inputs):
    a = records(inputs)[0]
    gap = np.array(a["gap_meV"])
    v = np.array(a["soc_vector_meV"])
    angle = np.array(a["angle_deg"])
    out = []
    for eta in (5, 10, 20):
        metric = (np.sum(v*v, axis=-1)/(gap**2+eta**2)).sum(axis=1)
        check = np.sum(abs(v/(gap[:, :, None]+1j*eta))**2, axis=(1, 2))
        require(abs(check-metric).max() < 1e-12, "复分母检查失败")
        out.append({"eta_meV": eta, "score": metric, "top_angle_deg": angle[metric.argmax()]})
    return {"smallest_T1_gap_angle_deg": angle[abs(gap[:, 0]).argmin()], "broadenings": out}
