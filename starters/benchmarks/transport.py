"""Spectral windows, first-passage probabilities and local observables."""
from collections import defaultdict
from fractions import Fraction
from itertools import product
import math

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

from common import require


def _window(eta, weight, stop=40):
    a, b = -1.6, -.8
    dt = .1
    t = np.arange(round(stop/dt)+1) * dt
    kernel = (b-a)*np.sinc((b-a)*t/(2*np.pi)) * np.exp((.5j*(a+b)-eta)*t) * dt/np.pi
    kernel[[0, -1]] *= .5
    corr = 1 - weight + weight * np.exp(1.2j*t)
    def area(center):
        return (np.arctan((b-center)/eta) - np.arctan((a-center)/eta))/np.pi
    return t, kernel, corr, area(0), weight * (area(-1.2) - area(0))


def m04(_):
    """Monte Carlo of ±1 readouts. One draw = one basis, time, and binary outcome."""
    shots = 2**18
    rng = np.random.default_rng(416)
    rows = []
    for eta, weight in product((.2, .4), (.10, 0., .03)):
        time, kernel, corr, leak, target = _window(eta, weight)
        _, longer, signal, _, _ = _window(eta, weight, stop=80)
        exact_grid = (kernel @ corr).real - leak
        for rate in (0., eta):
            # Use inverse-probability weighting for both quadratures. No target
            # value enters the readout rule. The known main peak is subtracted.
            p = np.exp(-rate * time)
            p = np.tile(p/(2*p.sum()), 2)
            values = np.r_[kernel.real, -kernel.imag] / p
            mean = np.r_[corr.real, corr.imag]
            counts = rng.multinomial(shots, p, size=100)
            positives = rng.binomial(counts, np.clip((1+mean)/2, 0, 1))
            observed = (2*positives - counts) @ values / shots
            se = np.sqrt((counts @ (values**2)/shots - observed**2)/(shots-1))
            estimate = observed - leak
            rows.append({"eta_eV": eta, "weight": weight, "allocation": "exp" if rate else "uniform",
                         "true_corrected_area": target, "finite_grid_bias": exact_grid-target,
                         "window_doubling_change": (longer @ signal).real - leak - exact_grid,
                         "RMSE": np.sqrt(np.mean((estimate-target)**2)),
                         "positive_batches_of_100": int(sum(estimate - 1.64485362695*se > 0)),
                         "mean_time_per_shot_inv_eV": p @ np.tile(time, 2)})
    return {"shots_per_batch": shots, "rng_seed": 416, "rows": rows}


def m24(_):
    shift = np.array([-40., -10., 20., 60.])
    v = np.array([[1., 3., 1., 1.], [2., 1., 3., 2.]])
    rows = []
    for eta in (20, 5, 10, 40):
        terms = 2*v**2 * eta/(shift**2 + eta**2)
        rows.append({"eta_meV": eta, "width_AB_meV": terms.sum(axis=1),
                     "two_nearest_AB_meV": terms[:, 1:3].sum(axis=1)})
    return rows


def m25(_):
    rows = []
    for n, v in ((6, 0), (6, 2), (8, 1), (8, 4)):
        h = np.zeros((n*n, n*n))
        for i, j in product(range(n), repeat=2):
            a = n*i+j
            h[a, a] = -v*sum(math.cos(2*math.pi*q/n) for q in (i, j, i+j))
            for u, w in ((1, 0), (0, 1), (1, -1)):
                b = n*((i+u) % n) + ((j+w) % n)
                h[a, b] = h[b, a] = -1
        e, states = np.linalg.eigh(h)
        psi = states[:, 0]
        rows.append({"L": n, "V_meV": v, "E0_meV": e[0], "IPR": sum(psi**4),
                     "bright_overlap_squared": psi.sum()**2/n**2, "matched_uniform_shift_meV": e[0]+6,
                     "matched_uniform_IPR": 1/n**2, "matched_bright_overlap_squared": 1.})
    return rows


def m28(_):
    sigma = .3
    times = np.arange(81)/4
    curves = []
    for tau in (.5, 5.):
        u = times/tau
        # The Gaussian filter integral for a Hahn sequence is 4χ(t/2)−χ(t).
        ramsey = (sigma*tau)**2*(u + np.expm1(-u))
        echo = 4*(sigma*tau)**2*(u/2 + np.expm1(-u/2)) - ramsey
        for name, exponent in (("Ramsey", ramsey), ("Hahn", echo)):
            require(exponent.min() > -1e-10, "退相干指数为负")
            curves.append({"tau_us": tau, "sequence": name, "W": np.exp(-exponent),
                           "T2_us_interpolated": float(np.interp(1., exponent, times)) if exponent[-1] >= 1 else None})
    return {"grid_us": times, "T2_null_means_lower_bound_us": 20, "curves": curves}


def m29(_):
    rows = []
    for i in range(11):
        lam = i/10
        a = .2 - math.hypot(.2, .05*lam)
        b = .08 - math.hypot(.05, .12*lam)
        rows.append({"lambda": lam, "B_minus_A_meV": 1000*(b-a),
                     "omission_error_meV": 1000*(.03 - (b-a))})
    return rows


def first_passage(steps, boundary):
    distances = ((3, 4, 2, 1), (4, 4, 2, 0))
    survive = (Fraction(3, 4), Fraction(3, 5))
    live = {0: Fraction(1)}
    lost, hit = Fraction(0), Fraction(0)
    for step in range(steps):
        updated = defaultdict(Fraction)
        for pos, weight in live.items():
            region = int(pos >= 4)
            continuing = weight * (survive[region] if step else 1)
            lost += weight - continuing
            for dx, frequency in enumerate(distances[region]):
                mass = continuing * Fraction(frequency, 10)
                if pos + dx >= boundary:
                    hit += mass
                else:
                    updated[pos+dx] += mass
        live = updated
        require(sum(live.values()) + lost + hit == 1, "轨迹概率不守恒")
    return hit


def c14(_):
    rows = []
    for n, distance in ((3, 4), (5, 7), (8, 10)):
        p = first_passage(n, distance)
        rows.append({"flights": n, "boundary": distance, "first_passage": str(p), "probability": float(p)})
    return rows


def _weights(nodes, a, b):
    # Exact integration of the piecewise linear hat functions on a subinterval.
    w = np.zeros_like(nodes)
    for i, (left, right) in enumerate(zip(nodes, nodes[1:])):
        p, q = max(left, a), min(right, b)
        if p < q:
            z = ((p+q)/2 - left)/(right-left)
            w[i:i+2] += (q-p)*np.array([1-z, z])/(b-a)
    require(abs(w.sum()-1) < 1e-12, "工作区面积权重不完整")
    return w


def c15(_):
    # Sine expansion of the harmonic solution with T(1,y)=1.
    a, b, c, d = .50, .85, .25, .75
    k = np.pi*np.arange(1, 200, 2)
    xpart = (np.cosh(k*b) - np.cosh(k*a)) / ((b-a)*k*np.sinh(k))
    ypart = (np.cos(k*c) - np.cos(k*d)) / ((d-c)*k)
    continuum = np.sum(4*xpart*ypart/k)
    rows = []
    for n in (4, 8, 16, 32):
        ax = sparse.diags([-1, 2, -1], [-1, 0, 1], shape=(n, n))
        operator = sparse.kronsum(ax, ax, format="csc")
        rhs = np.zeros((n, n))
        rhs[-1, :] = 1.
        t = spsolve(operator, rhs.ravel())
        nodes = np.linspace(0., 1., n+2)
        field = np.zeros((n+2, n+2))
        field[1:-1, 1:-1] = t.reshape(n, n)
        field[-1, 1:-1] = 1.
        weights = np.outer(_weights(nodes, a, b), _weights(nodes, c, d))
        average = (field*weights).sum()
        interior = weights[1:-1, 1:-1].ravel()
        boundary = weights[-1, 1:-1].sum()
        adjoint = spsolve(operator.T, interior)
        require(abs(average - (adjoint @ rhs.ravel()+boundary)) < 1e-12, "伴随积分不一致")
        rows.append({"n": n, "mean": average, "boundary_contribution": boundary,
                     "l2_norm": np.linalg.norm(t), "signed_discretization_error": average-continuum,
                     "relative_residual": np.linalg.norm(operator @ t - rhs.ravel())/np.linalg.norm(rhs)})
    return {"continuum_mean": continuum, "rows": rows}


def c05(_):
    """Initial wave-packet support only. No Coulomb propagation or stopping estimate."""
    dk = 2*np.pi/861.328194**(1/3)
    sigma = 5.
    radius = 256
    index = np.arange(-radius, radius+1)
    w = np.exp(-.5*(dk*index/sigma)**2)
    a = dk/(np.sqrt(2)*sigma)
    tail_bound = np.sqrt(np.pi)*math.erfc(radius*a)/a
    rows = []
    for k in (1, 2, 4, 8, 16, 32):
        kept = w[abs(index) <= k].sum()
        inner = w[abs(index) < k].sum()
        rows.append({"K": k, "retained_probability": (kept/w.sum())**3,
                     "initial_boundary_given_retained": 1 - (inner/kept)**3,
                     "physical_dimension": (2*k+1)**6, "minimum_bits": ((2*k+1)**6-1).bit_length()})
    return {"dk_au": dk, "reference_tail_1d_upper_bound": tail_bound,
            "velocities_au": dk*np.array([1400, 2800, -1400])/1836, "rows": rows}
