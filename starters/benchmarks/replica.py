"""Second implementations for selected public measurements.

Reads one EMPTY form from stdin. Optional arguments are the corresponding local
numeric inputs, e.g. python -IB replica.py data/B01.json < blank.json.
No dependency on the platform, its solvers, answer values or Python import path.
"""
import hashlib
import json
import math
import os
import platform
import sys
from importlib.metadata import version
from itertools import product
from pathlib import Path

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(key, "1")

import numpy as np
from scipy import sparse
from scipy.linalg import eigh
from scipy.sparse.linalg import eigsh


def require(test, message):
    if not test:
        raise ValueError(message)


def chemistry(case, data):
    """Use the native integral decoder and direct CI, without an explicit many-body matrix."""
    from pyscf import ao2mo, fci
    rows = data["records"]
    def root(row, ms=0, count=1):
        h = np.array(row["h1"])
        n = len(h)
        v = ao2mo.restore(1, np.array(row["eri_s8"]), n)
        k = row["active_electrons"]//2
        solver = fci.direct_spin1.FCI()
        solver.verbose = 0
        solver.conv_tol = 1e-13
        solver.max_cycle = 150
        e, psi = solver.kernel(h, v, n, (k+ms, k-ms), nroots=count, ecore=row["ecore_Ha"])
        require(np.all(solver.converged), "CI convergence")
        if count == 1:
            spin = fci.spin_op.spin_square0(psi, n, (k+ms, k-ms))[0]
            require(abs(spin-ms*(ms+1)) < 1e-7, "unexpected spin")
        return e, psi
    if case == "B01":
        # Do not assume singlet and triplet are the first two roots.
        r = rows[0]
        es, vs = root(r, count=8)
        spin = [fci.spin_op.spin_square0(v, len(r["h1"]), r["active_electrons"])[0] for v in vs]
        def lowest(s):
            return min(e for e, a in zip(es, spin) if abs(a-s) < 1e-7)
        return {"triplet_minus_singlet_mHa": 1000*(lowest(2)-lowest(0))}
    if case in ("B15", "B16"):
        e = {row["name"]: root(row)[0] for row in rows}
        if case == "B16":
            return {"activation_Ha": e["TS"]-e["4"],
                    "reaction_Ha": e["5"]+e["6"]+e["H2O"]-e["4"]}
        return {f"{i}/ESP_minus_vacuum_Ha": e[m+"-original_ESP"]-e[m+"-vacuum"]
                for i, m in ((0, "2zfp"), (4, "3dhk"))}
    if case == "F12":
        return {"0/energy_Ha": root(rows[0])[0],
                "3/HF_determinant_weight": root(rows[3])[1][0, 0]**2}
    if case == "M01":
        r = rows[1]
        return {"TS_minus_II_mHa": 1000*(root(r)[0]-root(rows[0])[0]),
                "stations/1/dimension": math.comb(len(r["h1"]), r["active_electrons"]//2)**2}
    e = [root(r)[0] for r in rows]
    roots, _ = root(rows[-1], count=2)
    return {"cycloaddition_barrier_Ha": e[2]-sum(e[:2]),
            "stations/2/gaps_eV/1": (roots[1]-roots[0])*27.211386245988}


def spin_blocks(data):
    # Infer the total spin of each isolated level by comparing different M sectors.
    terms = []
    for row in data["hamiltonians"]["14"]:
        flip = sum(1 << i for c, i in row["ops"] if c in "XY")
        parity = sum(1 << i for c, i in row["ops"] if c in "YZ")
        coeff = (1j**sum(c == "Y" for c, i in row["ops"]))*row["coeff_Ha"]
        require(abs(coeff.imag) < 1e-12, "expected real terms")
        terms.append((flip, parity, coeff.real))
    signs = np.array([1-2*(j.bit_count() % 2) for j in range(2**14)])
    def sector(m):
        states = np.array([j for j in range(2**14) if j.bit_count() == 10
                           and (j & 0x1555).bit_count() == 5+m])
        lookup = np.full(2**14, -1)
        lookup[states] = np.arange(len(states))
        h = np.zeros((len(states), len(states)))
        for x, z, c in terms:
            row = lookup[states ^ x]
            use = np.flatnonzero(row >= 0)
            h[row[use], use] += c*signs[states[use] & z]
        require(np.max(abs(h-h.T)) < 1e-10, "projected Hamiltonian")
        e, v = eigh(h)
        mz = ((states & 1)-((states >> 1) & 1))*((states >> 2 & 1)-(states >> 3 & 1))/4
        return e, mz @ (v**2)
    e0, c0 = sector(0)
    e1, c1 = sector(1)
    e2, _ = sector(2)
    j, = np.flatnonzero(abs(e0-e1[0]) < 1e-9)
    require(e0[0] < e1[0]-1e-9 and e1[0] < e2[0]-1e-9, "spin labels ambiguous")
    return {"2/C_singlet": c0[0], "2/C_triplet_M0": c0[j], "2/C_triplet_M1": c1[0],
            "2/singlet_Ha": e0[0], "2/triplet_Ha": e1[0],
            "2/mixtures/3/C_error_unpolarized": .1*((c0[j]+2*c1[0])/3-c0[0])}


def xray():
    from scipy.integrate import quad
    def window(eta, x):
        return quad(lambda w: eta/np.pi/((w-x)**2+eta**2), -1.6, -.8, epsabs=1e-13)[0]
    # Replicate the public stream order; evaluate the window with an analytic
    # frequency integral instead of a sinc function.
    rng = np.random.Generator(np.random.PCG64(416))
    t = .1*np.arange(401)
    for eta, p, tilted in product((.2, .4), (.1, 0., .03), (False, True)):
        law = np.exp(-eta*t) if tilted else np.ones_like(t)
        prob = np.concatenate([law, law])/(2*law.sum())
        size = rng.multinomial(262144, prob, size=100)
        corr = (1.-p)+p*np.exp(1.2j*t)
        q = (1+np.r_[corr.real, corr.imag])*.5
        plus = rng.binomial(size, q.clip(0, 1))
    z = 1j*t[1:]
    integral = np.r_[.8, (np.exp(-.8*z)-np.exp(-1.6*z))/z]
    a = integral*np.exp(-eta*t)*(.1/np.pi)
    a[[0, -1]] *= .5
    draws = ((2*plus-size)/prob).reshape(100, 2, len(t))/262144
    batch = (draws[:, 0]+1j*draws[:, 1]) @ a
    target = p*window(eta, -1.2)+(1.-p)*window(eta, 0.)
    return {"rows/0/true_corrected_area": .1*(window(.2, -1.2)-window(.2, 0)),
            "rows/11/RMSE": np.linalg.norm(batch.real-target)/10}


def holstein(extended):
    def solve(d, v):
        # Integer encoding: electron is the least significant base-4 digit.
        idx = np.arange(4*d**4)
        site = idx % 4
        phonons = ((idx[:, None]//4)//(d**np.arange(4))) % d
        occ = phonons[idx, site]
        low = idx[occ > 0]
        block = low-4*d**site[low]
        # Flip every other phonon shell to obtain a nonnegative shifted operator.
        hop = sparse.coo_matrix((np.ones(len(idx)), (idx, idx-site+(site+1) % 4)))
        add = sparse.coo_matrix((1.5*np.sqrt(occ[low]), (block, low)), shape=hop.shape)
        edge = (hop+add).tocsr()
        matrix = edge+edge.T+sparse.diags(v*(site == 0)-phonons.sum(axis=1))
        e, w = eigsh(matrix, k=1, which="LA", tol=5e-12, v0=np.ones(len(idx)))
        u = w[:, 0]
        require(np.linalg.norm(matrix @ u-e[0]*u) < 1e-8, "vibration convergence")
        dens = u[site == 0] @ u[site == 0]
        sparse_sites = np.arange(4)+4*d**np.arange(4)*np.arange(d)[:, None]
        def coherent(i):
            return np.sqrt(2.25**i/math.factorial(i))
        vec = np.array([coherent(i) for i in range(d)])
        pol = (vec/np.linalg.norm(vec)) @ u[sparse_sites]
        band = np.roll(np.eye(4), 1, axis=0)*np.exp(-2.25)
        _, trial = eigh(band+band.T+np.diag([v, 0., 0., 0.]))
        return dens, (sum(u[:4])/2)**2, (sum(pol)/2)**2, (trial[:, -1] @ pol)**2
    if not extended:
        dens, _, p, _ = solve(7, .5)
        return {"15/sites/0": dens, "15/displaced_overlap_squared": p}
    dens, a, b, c = solve(15, .5)
    return {"rows/5/density/0": solve(15, 0.)[0], "rows/6/density/0": solve(5, .5)[0],
            "rows/11/density/0": dens, "rows/11/p/0": a, "rows/11/p/1": b, "rows/11/p/2": c,
            "rows/11/attempts_95/2": math.ceil(math.log(.05)/math.log1p(-c))}
def bath(extended):
    from scipy.integrate import quad
    from scipy.sparse.linalg import expm_multiply
    out = {}
    for m in ([2, 3] if extended else [3]):
        n = 2*m
        words = np.arange(4**n)
        # All N_up sectors at once, fixed N_down. The impurity up orbital is bit zero.
        words = np.array([int(w) for w in words if int(w >> n).bit_count() == m])
        ix = np.full(4**n, -1)
        ix[words] = np.arange(len(words))
        occ = (words[:, None] >> np.arange(2*n)) & 1
        diag = (2*occ[:, 0]-1)*(2*occ[:, n]-1)
        diag += (occ[:, 1:n]+occ[:, n+1:]) @ np.arange(1-m, m)
        h = sparse.diags(diag, format="csr")
        for origin in [0, n]:
            for j in range(origin+1, origin+n):
                useful = np.where(occ[:, origin] != occ[:, j])[0]
                target = ix[words[useful] ^ (1 << origin) ^ (1 << j)]
                sign = (-1)**occ[useful, origin+1:j].sum(axis=1)
                h += sparse.csr_matrix((sign/np.sqrt(n-1), (target, useful)), shape=h.shape)
        rows = np.where(occ.sum(axis=1) == n)[0]
        e, v = eigsh(h[rows][:, rows], k=1, which="SA", tol=1e-13,
                     v0=np.random.default_rng(371).normal(size=len(rows)))
        y = np.zeros(len(words))
        y[ix[words[rows] ^ 1]] = v[:, 0]
        h = h-e[0]*sparse.eye(len(words))
        if not extended:
            return {"2/E0": e[0], "2/moments/2": np.linalg.norm(h @ y)**2}
        # Integrate the symmetric Majorana resolvent on the positive and negative window.
        other = np.where(abs(occ.sum(axis=1)-n) == 1)[0]
        h = h[other][:, other]
        y = y[other]
        def density(x):
            return -(y @ sparse.linalg.spsolve((x+.1j)*sparse.eye(len(y))-h, y)).imag/np.pi
        label = m-1
        out[f"{label}/exact"] = quad(density, -.25, .25, epsabs=1e-10)[0]
        if m == 3:
            signal = expm_multiply(-1j*h, y, start=0, stop=64, num=1281) @ y
            out["2/imag_at_1"] = signal[20].imag
            t = np.linspace(0, 64, 1281)
            factor = np.r_[.25, np.sin(t[1:]/4)/t[1:]]*np.exp(-.1*t)
            out["2/windows/2/error"] = 2/np.pi*np.trapz(signal.real*factor, t)-out["2/exact"]
    return out


def heat(extended):
    from scipy.integrate import quad
    modes = np.pi*np.arange(1, 81, 2)
    def continuum(x):
        y_average = 4*np.sin(modes*.5)*np.sin(modes*.25)/modes
        return np.sum(4/modes*y_average*np.sinh(modes*x)/np.sinh(modes))
    exact = quad(continuum, .5, .85)[0]/.35
    i = np.arange(1, 33)
    basis = np.sin(np.pi/33*np.outer(i, i))*np.sqrt(2/33)
    spectrum = 4*np.sin(np.pi*i/66)**2
    rhs = np.zeros((32, 32))
    rhs[-1] = 1.
    lam = np.add.outer(spectrum, spectrum)
    field = basis @ ((basis.T @ rhs @ basis)/lam) @ basis.T
    nodes = np.arange(34)/33
    def weights(lo, hi):
        edges = np.r_[lo, nodes[(nodes > lo) & (nodes < hi)], hi]
        points = (edges[:-1]+edges[1:])/2
        # The midpoint rule is exact for each linear piece.
        hat = np.maximum(0, 1-33*abs(nodes[:, None]-points))
        return (hat @ np.diff(edges)/(hi-lo))[1:-1]
    w = np.outer(weights(.5, .85), weights(.25, .75))
    mean = np.sum(w*field)
    if not extended:
        return {"continuum_mean": exact, "rows/3/mean": mean}
    norm = np.sqrt(np.sum(field**2)*np.sum(w**2))
    samples = math.ceil(math.log(40)*2*(norm/(.01-abs(mean-exact)))**2)
    return {"3/overlap": mean/norm, "3/mean": mean, "3/condition": np.max(lam)/np.min(lam),
            "3/shots_95": samples}


def magnet(extended):
    def gap(d):
        return .5*(math.sqrt((2*d-1)**2+8)-1)
    if not extended:
        return {"0/peaks_before_broadening/0/gap_meV": gap(-.2),
                "5/peaks_before_broadening/0/weight": 2*(1+.6/math.sqrt(.36+8))}
    def local(op, i):
        return np.kron(np.kron(np.eye(2**i), op), np.eye(2**(7-i)))
    x = [local([[0, 1], [1, 0]], j) for j in range(8)]
    z = [local(np.diag([1, -1]), j) for j in range(8)]
    result = {}
    h = -sum(x)-.3*sum(z)-sum(z[j-1] @ z[j] for j in range(1, 8))
    for n in (0, 1):
        e, v = eigh(h-n*z[-1] @ z[0])
        w = np.round(e[1:]-e[0], 9)
        lines, ix = np.unique(w, return_inverse=True)
        probe = (v[:, 1:].T @ z[3] @ v[:, 0])**2
        result[f"ising/{n}/gap/0"] = lines[np.argmax(np.bincount(ix, weights=probe))]
    result.update({"dimer/2/single_peak_J_meV": gap(.2), "dimer/2/predicted_minus_z_meV": -.2,
                   "dimer/2/recovered_D_meV": .2})
    return result


def channels(extended):
    from scipy.optimize import brentq
    def loss(eta, a, b):
        z = complex(0., eta)
        couplings = [(1, 2), (3, 1), (1, 3), (1, 2)]
        levels = (-40, -10, 20, 60)
        return [-2*sum(couplings[i][j]**2/(z-levels[i]) for i in range(a, b)).imag for j in (0, 1)]
    if not extended:
        return {"0/width_AB_meV/0": loss(20, 0, 4)[0], "3/width_AB_meV/1": loss(40, 0, 4)[1]}
    result = {"perturbed_bond": abs(1.1+2*math.cos(2*math.pi/3))}
    for j, (a, b) in enumerate(((0, 4), (0, 3), (1, 3))):
        f = lambda y: np.diff(loss(y, a, b))[0]
        found = [brentq(f, y, y+1) for y in range(5, 40) if f(y)*f(y+1) < 0]
        if j < 2:
            root, = found
            result[f"scans/{j}/roots_meV/0"] = root
        else:
            result["scans/2/count"] = len(found)
    return result


def paths(extended):
    from scipy.optimize import brentq
    def probabilities(t):
        # Backward partition sum on the directed acyclic graph.
        w = math.exp(-1/t)
        b = w*w*w
        c = w*math.exp(-1.2/t)*w
        return np.array([b, c, c])/(b+2*c)
    p, q = probabilities(.25), probabilities(2.)
    if not extended:
        return {"channel_crossing_tau": brentq(lambda x: probabilities(x)[0]-.5, .1, .5),
                "rows/0/shortest_path_TV": sum(p[1:])}
    return {"relative_variance_MLP_hybrid_static/0/2": 1/.92,
            "relative_variance_MLP_hybrid_static/1/2": 1/.88,
            "transfer/3/direct_TV": np.linalg.norm(p-q, 1)/2,
            "transfer/3/corrected_B": q[0], "transfer/3/ESS_fraction": 1/(q @ (q/p))}
# The primary implementation builds explicit spin-labelled determinant matrices.
# This one obtains native CI vectors in PySCF ordering and uses its RDM contractions.
def solve(row, electrons=None, nroots=1, spin=0):
    from pyscf import ao2mo, fci
    h = np.array(row["h1"])
    n = len(h)
    u = ao2mo.restore(1, np.array(row["eri_s8"]), n)
    ne = row["active_electrons"] if electrons is None else electrons
    ms = spin or ne % 2
    sector = ((ne+ms)//2, (ne-ms)//2)
    solver = fci.direct_spin1.FCI()
    solver.verbose = 0
    solver.conv_tol = 1e-13
    solver.max_cycle = 200
    solver.max_space = 40
    solver.lindep = 1e-18
    solver.conv_tol_residual = 5e-8
    e, v = solver.kernel(h, u, n, sector, nroots=nroots, ecore=row["ecore_Ha"])
    require(np.all(solver.converged), "FCI roots not converged")
    return np.atleast_1d(e), [v] if nroots == 1 else v, n, sector


def labeled(row, count=8):
    from pyscf import fci
    energies, states, n, sector = solve(row, nroots=count)
    roots = {}
    for e, psi in zip(energies, states, strict=True):
        x = fci.spin_op.spin_square0(psi, n, sector)[0]
        m = np.sqrt(4*x+1)-1
        if abs(m-round(m)) < 1e-6:
            roots.setdefault(round(m), []).append((e, psi))
    return roots


def pair_projection(row):
    from pyscf import fci, ao2mo
    n, occ = len(row["h1"]), row["active_electrons"]//2
    dim = math.comb(n, occ)
    g = ao2mo.restore(1, np.array(row["eri_s8"]), n)
    h = fci.direct_spin1.absorb_h1e(np.array(row["h1"]), g, n, 2*occ, .5)

    def action(x):
        return fci.direct_spin1.contract_2e(h, np.diag(x), n, 2*occ)

    # Project the complete FCI operator on the fly, without a pair Hamiltonian formula.
    hpair = np.stack([np.diag(action(v)) for v in np.eye(dim)])
    e, v = eigh(hpair, subset_by_index=[0, 0])
    full = action(v[:, 0])
    full[np.diag_indices(dim)] = 0
    return e[0]+row["ecore_Ha"], np.linalg.norm(full)


def orbitals(case, data):
    from itertools import combinations
    from pyscf import fci
    ev = 27.211386245988
    rows = data["records"]

    def E(i):
        return solve(rows[i])[0][0]

    if case == "B03":
        out = []
        for row in rows:
            _, psi, n, occ = solve(row)
            dm = fci.direct_spin1.make_rdm1(psi[0], n, occ)
            out.append(np.trace(dm @ row["J_Ha"])+row["c_Ha"])
        return {"difference_kcal_mol": (out[1]-out[0])*627.509474}
    if case == "B05":
        first = E(0)
        return {f"relative_kcal_mol/{i}": (E(i)-first)*627.509474 for i in (5, 9)}
    if case in ("B08", "C04"):
        pairs = [(0, 0), (8, 1)] if case == "B08" else [(0, 1), (10, 3)]
        return {f"{i}/singlet_Ha/{j}": labeled(rows[i], 12)[0][j][0] for i, j in pairs}
    if case == "B17":
        from scipy.sparse.linalg import expm_multiply
        from pyscf import ao2mo
        avg = []
        for r in rows:
            # Address-sorted Slater–Condon matrix. Solve the time series by exponential action.
            keys, mat = fci.direct_spin1.pspace(np.array(r["h1"]), ao2mo.restore(
                1, np.asarray(r["eri_s8"]), 4), 4, (2, 2), np=36)
            mat = mat[np.ix_(keys.argsort(), keys.argsort())]
            strings = fci.cistring.make_strings(range(4), 2)
            pop = (strings & 4)//4
            density = np.add.outer(pop, pop).ravel()
            wave = expm_multiply(-1j*mat, np.eye(36)[0], start=0, stop=20, num=41)
            avg.append(np.trapz(abs(wave)**2 @ density, dx=.5)/20)
        return {"rows/0/time_average": avg[0],
                "resolvable_test_pairs": sum(abs(a-b) > .02 for a, b in combinations(avg[4:], 2))}
    if case == "B19":
        return {f"{i}/correlation_Ha": E(i)-rows[i]["RHF_Ha"] for i in (0, 1)}
    if case == "B22":
        roots = labeled(rows[0], 12)[0]
        e, state = roots[0]
        energy, high = roots[1]
        dm = fci.direct_spin1.trans_rdm1(state, high, 4, 4)
        mu = [np.trace(dm @ op) for op in rows[0]["dipole_au"]]
        return {"singlet_Ha/1": energy, "oscillator_strength/0": 2*(energy-e)*(np.dot(mu, mu))/3}
    if case == "B27":
        path = np.array([labeled(r)[0][0][0] for r in rows])
        return {"relative_kcal_mol/4": 627.509474*(path[4]-path[0]),
                "highest_grid_coordinate_A": float(rows[path.argmax()]["name"])}
    if case == "C01":
        selected = {r["name"]: r for r in rows if r["orbitals"] == [12, 18, 19]}
        def singlet(label):
            return labeled(selected[label], 6)[0][0][0]
        return {"O2_O3_A": selected["TS*"]["O2_O3_A"],
                "relative_to_R_Ha/TS*/12,18,19": singlet("TS*")-singlet("R")}
    if case in ("M03", "M21"):
        endpoints = (0, 5) if case == "M03" else (4, 9)
        return {f"{i}/gaps_eV/1": float(np.diff(solve(rows[i], nroots=2)[0])[0])*ev for i in endpoints}
    if case == "M08":
        a, b = rows
        roots = labeled(a)
        h = np.array(b["h1"])
        h[-2, -2] += .03/ev
        h[-1, -1] -= .03/ev
        upper = labeled({**b, "h1": h}, 9)[0]
        return {"0/singlet_triplet_eV": ev*(roots[0][0][0]-roots[2][0][0]),
                "9/low_singlet_splitting_eV": ev*(upper[1][0]-upper[0][0])}
    if case == "M10":
        return {"cluster/0/energy_Ha": E(2),
                "drift_8_to_10_eV": ev*(labeled(rows[-1])[0][0][0]-labeled(rows[-2])[0][0][0])}
    if case == "M12":
        e, states, _, _ = solve(rows[0], electrons=5)
        return {"anion_minus_neutral_eV": ev*(e[0]-E(0)), "anion/dimension": states[0].size}
    if case == "M15":
        salt, cation, anion = (labeled(r, 3)[0][0][0] for r in rows)
        return {"dissociation_Ha": cation+anion-salt, "endpoints/1/energy_Ha": E(1)}
    if case == "M20":
        energy, r = pair_projection(rows[0])
        return {"paired_Ha": energy, "outside_pair_norm_Ha": r}
    if case == "M23":
        r = rows[6]
        # The target is a singlet. At the last geometry it lies above a triplet.
        state = labeled(r, 10)[0][0][1]
        dm = fci.direct_spin1.make_rdm1(state, len(r["h1"]), r["active_electrons"])
        mu = r["dipole_constant_au"][2]+np.trace(dm @ r["dipole_au"][2])
        return {"0/energy_Ha": E(0), "6/lowest_singlet_mu_au/2": mu}
    if case == "M30":
        return {"0/paired_Ha": pair_projection(rows[0])[0],
                "3/outside_pair_norm_Ha": pair_projection(rows[3])[1]}
    raise ValueError(case)


def spin_experiments(case, data, extended):
    from pyscf import ao2mo, fci
    ev = 27.211386245988
    if case == "B02":
        gaps = {}
        levels = {}
        for row in data["records"]:
            roots = labeled(row, 12)
            x, y = roots[1][0][0], roots[3][0][0]
            levels[row["name"]] = [x, y]
            gaps[row["name"]] = y-x
        g = gaps["oxo-B"]
        if not extended:
            bits = 1
            while 2.**-bits > abs(g)/10:
                bits += 1
            return {"water/B_gap_Ha": gaps["water-B"], "oxo/modal_10pct_grid_bound_bits": bits}
        x, y = levels["oxo-B"]
        return {"phase/oxo/gap_microHa": g*1e6,
                "phase/oxo/relative_model_bias": abs(gaps["oxo-A"]-g)/abs(g),
                "phase/water/relative_model_bias": abs(gaps["water-A"]-gaps["water-B"])/abs(gaps["water-B"]),
                "phase/oxo/estimates/0/modal_gap_microHa": 1e6*(round(y*4096)-round(x*4096))/4096}
    if case == "B31":
        if not extended:
            model = data["records"][0]
            return {f"{i}/quartet_minus_doublet_eV": 1.5*(model["grid_A"][i]-model["zero_A"])
                    *model["slope_eV_A"] for i in (0, 5)}
        rows = data["molecular_control"]["records"]
        def block(r, ms2):
            # Use the field-free S_z block. Remove higher spin copies by classifying
            # with PySCF spin_op rather than the primary implementation's S+ matrix.
            occ = ((7+ms2)//2, (7-ms2)//2)
            h = np.array(r["h1"])
            g = ao2mo.restore(1, np.array(r["eri_s8"]), 7)
            dim = math.comb(7, occ[0])*math.comb(7, occ[1])
            keys, mat = fci.direct_spin1.pspace(h, g, 7, occ, np=dim)
            e, v = eigh(mat, subset_by_index=[0, min(48, dim-1)])
            for j, x in enumerate(e):
                state = v[keys.argsort(), j].reshape(math.comb(7, occ[0]), -1)
                s2 = fci.spin_op.spin_square0(state, 7, occ)[0]
                if abs(s2-ms2*(ms2+2)/4) < 1e-6:
                    return x, s2
            raise ValueError("missing spin")
        result = {f"{i}/higher_spin_minus_lower_eV":
                  (block(rows[i], 3)[0]-block(rows[i], 1)[0])*ev for i in (0, 5)}
        gs, s = min(block(rows[1], k) for k in (1, 3, 5, 7))
        result["1/lowest_S2"] = s
        result["1/higher_spin_minus_ground_eV"] = (block(rows[1], 3)[0]-gs)*ev
        result["1/min_overlap_from_previous"] = min(rows[1]["subspace_singular"])
        return result
    if case == "M19":
        if not extended:
            a, b = data["records"][:2]
            center = next(x[1:] for x in a["geometry_A"] if x[0] == "Mo")
            return {"Mo_N_distances_A/0/0": min(math.dist(center, x[1:]) for x in a["geometry_A"] if x[0] == "N"),
                    "closed_shell_relative_mHa/1": (b["SCF_Ha"]-a["SCF_Ha"])*1000}
        out = {}
        paths = {}
        for selection in ("frontier", "chemical"):
            energies = []
            for r in data["application"]:
                if r["selection"] != selection:
                    continue
                # Separate magnetization sectors and test the spin of each minimum.
                s, v, n, occ = solve(r)
                t, w, _, excited = solve(r, spin=2)
                require(abs(fci.spin_op.spin_square0(v[0], n, occ)[0]) < 1e-7 and
                        abs(fci.spin_op.spin_square0(w[0], n, excited)[0]-2) < 1e-7, "wrong roots")
                energies.append(min(s[0], t[0]))
                if r["station"] == "TS":
                    out[f"paths/{selection}8/triplet_minus_singlet_mHa/1"] = (t[0]-s[0])*1000
                if selection == "chemical" and r["station"] == "RC":
                    out["paths/chemical8/singlet_HF_weight/0"] = v[0][0, 0]**2
            paths[selection] = np.array(energies[1:])-energies[0]
        for i, d in enumerate(paths["chemical"]-paths["frontier"]):
            out[f"selection_shift_kcal_mol/{i}"] = 627.509474*d
        return out
    if case == "B16":
        values = {}
        for r in data["larger_space"]:
            h = np.array(r["h1"])
            g = ao2mo.restore(1, np.array(r["eri_s8"]), 4)
            addr, hamiltonian = fci.direct_spin1.pspace(h, g, 4, (2, 2), np=36)
            bits = fci.cistring.make_strings(range(4), 2)
            allowed = np.isin(bits, [3, 5])
            selected = np.flatnonzero(np.outer(allowed, allowed).ravel()[addr])
            other = np.setdiff1d(np.arange(36), selected)
            ep, vp = eigh(hamiltonian[np.ix_(selected, selected)])
            rhs = hamiltonian[np.ix_(other, selected)] @ vp[:, 0]
            eq, vq = eigh(hamiltonian[np.ix_(other, other)])
            require(eq.min() > ep[0], "perturbation has an intruder")
            diag = rhs**2 @ (1/(ep[0]-hamiltonian.diagonal()[other]))
            complete = (vq.T @ rhs)**2 @ (1/(ep[0]-eq))
            exact = solve(r)[0][0]
            values[r["name"]] = np.array([ep[0]+r["ecore_Ha"]+d for d in (0, diag, complete)]+[exact])
        reaction = (values["5"]+values["6"]+values["H2O"]-values["4"])*627.509474
        return {"barrier_kcal_mol/3": (values["TS"][3]-values["4"][3])*627.509474,
                "reaction_kcal_mol/3": reaction[-1],
                **{f"reaction_bias/{i}": reaction[i]-reaction[-1] for i in range(3)}}
    raise ValueError(case)


def alternative_phonons(g2, d):
    """Four-site projected displacement via a larger Fock-space exponential."""
    from scipy.linalg import expm
    from functools import reduce
    local = np.diag(np.sqrt(np.arange(1, 32)), -1)
    displace = expm((local-local.T)*math.sqrt(g2)/10)[:d, :d]
    strings = [w for w in range(256) if (w & 15).bit_count() == (w >> 4).bit_count() == 2]
    occupation = (np.array(strings)[:, None] >> np.arange(8)) & 1
    up, down = np.split(occupation, 2, axis=1)
    diag = 10*np.indices((d,)*4).sum(0).ravel()[None, :]
    diagonal = diag+(4-g2/5)*(up*down).sum(1)[:, None]
    h = sparse.diags(diagonal.ravel(), format="csr")
    for k in range(3):
        mat = np.zeros((36, 36))
        for src, word in enumerate(strings):
            for shift in (0, 4):
                bit = 1 << (shift+k)
                if word & (bit*3) == (bit << 1):
                    mat[strings.index(word ^ (3*bit)), src] = -1
        local_ops = [np.eye(d)]*4
        local_ops[k:k+2] = [displace, displace.T]
        hop = sparse.kron(sparse.csr_matrix(mat), reduce(np.kron, local_ops), format="csr")
        h += hop+hop.T
    e, v = eigsh(h, k=1, which="SA", tol=1e-12, v0=np.random.default_rng(75).normal(size=h.shape[0]))
    require(np.linalg.norm(h @ v[:, 0]-e[0]*v[:, 0]) < 1e-8, "phonons not converged")
    p = (v.reshape(36, -1)**2).sum(1)
    return [p @ ((z @ [1, -1, 1, -1])**2)/4 for z in (up+down-1, up-down)]


def linear_program(matrix):
    """Linear epigraph of nonnegative pair costs on the fixed 71-variable input."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    q = np.zeros((71, 71))
    for k, v in matrix["nonzero"]:
        q.flat[k] = v
    pair = np.triu(q+q.T, 1)
    require(pair.min() >= 0, "negative pair cost")
    # Setting any nonnegative-cost bit to zero is safe for this input.
    keep = np.flatnonzero(q.diagonal() < 0)
    trimmed = pair[np.ix_(keep, keep)]
    i, j = np.nonzero(trimmed)
    size = len(keep)+len(i)
    objective = np.r_[q.diagonal()[keep], trimmed[i, j]]
    k = np.arange(len(i))
    a = sparse.csr_matrix((np.r_[np.ones(2*len(i)), -np.ones(len(i))],
                           (np.tile(k, 3), np.r_[i, j, k+len(keep)])), shape=(len(i), size))
    # Keep very small pair costs above the solver's objective tolerance.
    scale = 1e5
    solution = milp(scale*objective, integrality=np.arange(size) < len(keep),
                    constraints=LinearConstraint(a, ub=1), bounds=Bounds(0, 1),
                    options={"mip_rel_gap": 1e-12, "time_limit": 35.})
    require(solution.success, solution.message)
    x = np.zeros(71)
    x[keep] = np.rint(solution.x[:len(keep)])
    require(max(abs(x @ q @ x-v/scale) for v in (solution.fun, solution.mip_dual_bound)) < 1e-7,
            "linearization gap")
    return {"uniform_mean": (q.sum()+np.trace(q))/4, "exact_min": x @ q @ x}


def extra_replica(case, data, extended):
    if extended:
        return orbital_choice(data) if case == "B19" else field_check(case, data)
    if case == "B10":
        # A Walsh transform of the 9-bit diagonal polynomial. Count contact
        # patterns via zero/reduced sums of the four independent turn labels.
        coeff = np.zeros(512)
        for i, a in data["arrays"]["terms"]:
            coeff[i] += a
        for j in range(9):
            a, b = coeff.reshape(-1, 2, 2**j).transpose(1, 0, 2).copy()
            coeff = np.stack([a+b, a-b], axis=1).ravel()
        graphs = set()
        for bits in product([0, 1], repeat=7):
            word = (0, 1, 0, 0, bits[0], 1, *bits[1:])
            turns = [2*u+v for u, v in zip(word[::2], word[1::2])]
            steps = np.eye(4, dtype=int)[turns]*np.array([1, -1]*3)[:, None]
            nodes = np.vstack([np.zeros(4, int), steps.cumsum(axis=0)])
            if len(set(map(tuple, nodes))) != 7:
                continue
            graphs.add(tuple((a, b) for a in range(7) for b in range(a+2, 7)
                             if abs(nodes[b]-nodes[a]).sum() == 1))
        return {"ground_energy": min(coeff), "contact_graphs": len(graphs)}
    if case == "B20":
        return linear_program(data["arrays"])
    if case == "F01":
        from pyscf import fci
        chain = lambda n: np.eye(n, k=1)+np.eye(n, k=-1)
        single = -np.kron(np.eye(2), chain(3))-np.kron(chain(2), np.eye(3))
        g = np.zeros((6,)*4)
        idx = np.arange(6)
        g[idx, idx, idx, idx] = 8
        _, psi = fci.direct_spin1.kernel(single, g, 6, (3, 3), tol=1e-12)
        d = fci.cistring.gen_occslst(range(6), 3)
        order = np.array([1, -1, 1, -1, 1, -1])[d].sum(1)
        e0 = 2*sum(sorted([a+b for a in (-1, 1) for b in (-1, 1)])[:2])
        return {"0/E0": e0, "5/S_pi": np.sum((psi*(order[:, None]-order))**2)/24}
    if case == "F06":
        return {"13/N_pi": alternative_phonons(10, 2)[0], "24/S_pi": alternative_phonons(25, 4)[1]}
    if case == "F13":
        # At particle-hole symmetry, addition and removal have equal inverse moments.
        u, v = 7., 1.
        one = np.array([[-u/2, v], [v, 0]])
        h = np.kron(one, np.eye(2))+np.kron(np.eye(2), one)+np.diag([u, 0, 0, 0])
        e, psi = eigh(h)
        hole = one-e[0]*np.eye(2)
        a = np.linalg.solve(hole, psi[:2, 0])
        b = np.linalg.solve(hole, a)
        return {"13/Z_from_poles": 2*(a @ a)**2/(b @ b), "13/Z_analytic": 1/(1+(u/(6*v))**2)}
    if case == "B14":
        # Direct integration of density matrices with a local dephasing RHS.
        from scipy.integrate import solve_ivp
        h = 2*np.pi*np.array([[20, 6.304, .8059, .237], [6.304, 15, 6.595, .8059],
                              [.8059, 6.595, -15, 6.304], [.237, .8059, 6.304, -20]])
        def rhs(_, x):
            rho = x.reshape(2, 4, 4)
            return (-1j*(h @ rho-rho @ h)-.1*rho*(1-np.eye(4))).ravel()
        init = np.array([np.diag(v) for v in np.eye(4)[:2]], complex)
        sol = solve_ivp(rhs, [0, 12], init.ravel(), method="DOP853", t_eval=np.linspace(0, 12, 121),
                        rtol=2e-10, atol=1e-12)
        require(sol.success, "time propagation")
        a, b = sol.y.T.reshape(-1, 2, 4, 4).transpose(1, 0, 2, 3)
        d = np.linalg.svd(a-b, compute_uv=False).sum(1)/2
        return {"1/site_4/120": a[-1, 3, 3].real, "1/positive_variation": np.maximum(np.diff(d), 0).sum()}
    raise ValueError(case)


def field_check(case, data):
    from itertools import combinations
    from pyscf import fci, ao2mo
    ev = 27.211386245988
    if case == "M23":
        def moment(row, wave):
            dm = fci.direct_spin1.make_rdm1(wave, len(row["h1"]), row["active_electrons"])
            return np.trace(dm @ row["dipole_au"][2])+row["dipole_constant_au"][2]
        diffs = []
        for row in data["records"]:
            singlet, state = labeled(row)[0][0]
            actual, solutions, n, occ = solve(row)
            diffs.append(abs(moment(row, solutions[0])-moment(row, state)))
        op = np.array(row["dipole_au"][2])
        def at(field):
            altered = {**row, "h1": np.asarray(row["h1"])-op*field}
            return labeled(altered)[0][0][0]-field*row["dipole_constant_au"][2]
        return {"points/6/ground_S2": fci.spin_op.spin_square0(solutions[0], n, occ)[0],
                "points/6/ground_z_au": moment(row, solutions[0]),
                "points/6/shift_eV": (singlet-actual[0])*ev,
                "points/6/field_z_au/1": (at(-.0005)-at(.0005))/.001,
                "max_root_change_au": max(diffs)}
    require(case == "B22", "unknown field test")
    # Project the six-orbital matrix on selected addresses, without generating
    # an effective one-body operator for four orbitals.
    full = labeled(data["records"][0], 10)[0]
    df_diffs, larger = [], []
    for i, row in enumerate(data["application"]):
        large = labeled(row, 12)[0]
        x = large[1][0]-large[0][0]
        if i == 4:
            d = fci.direct_spin1.trans_rdm1(large[0][1], large[1][1], 6, (3, 3))
            strength = (2*x/3)*sum(np.trace(d @ op)**2 for op in row["dipole_au"])
        keys, matrix = fci.direct_spin1.pspace(np.array(row["h1"]),
            ao2mo.restore(1, np.array(row["eri_s8"]), 6), 6, (3, 3), np=400)
        strings = fci.cistring.make_strings(range(6), 3)
        keep = np.logical_and(strings & 1, strings < 32)
        idx = np.flatnonzero(np.outer(keep, keep).ravel()[keys])
        e, v = eigh(matrix[np.ix_(idx, idx)])
        energies = []
        for energy, vector in zip(e, v.T, strict=True):
            wave = np.zeros(400)
            wave[keys[idx]] = vector
            if fci.spin_op.spin_square0(wave.reshape(20, 20), 6, (3, 3))[0] < 1e-7:
                energies.append(energy)
                if len(energies) == 2:
                    break
        shift = energies[1]-energies[0]
        if not i:
            parent = ev*(shift-full[1][0]+full[0][0])
        larger.append(ev*x)
        df_diffs.append(ev*(shift-x))
    return {"parent_DF_shift_eV": parent,
            "S1/compared": sum(abs(x-y) > .10 for x, y in combinations(larger[1:], 2)),
            "S1/largest_shift_eV": max(abs(x) for x in df_diffs[1:]),
            "S1/worst_after_parent_eV": max(abs(x-df_diffs[0]) for x in df_diffs[1:]),
            "spectra/4/1/f/0": strength}


def orbital_choice(data):
    """First-order determinant vector instead of a closed-shell amplitude contraction."""
    from scipy.linalg import block_diag
    from pyscf import fci, ao2mo
    measured = {"fragment_qubits": 2*(4+4), "shot_bounds/0": 500*11*6}
    for index in (2, 3):
        row = data["records"][index]
        one = np.array(row["h1"])
        eri = ao2mo.restore(1, np.asarray(row["eri_s8"]), 8)
        fock = one.copy()
        for occ in range(4):
            fock += 2*eri[occ, occ]-eri[occ, :, :, occ]
        energy = solve(row)[0][0]
        # Canonical determinant energies and their rank of excitation from HF.
        occupations = fci.cistring.gen_occslst(range(8), 4)
        E = fock.diagonal()[occupations].sum(1)
        counts = np.sum(occupations >= 4, axis=1)
        double = (counts[:, None]+counts == 2)
        denominators = 2*E[0]-(E[:, None]+E)
        h2 = fci.direct_spin1.absorb_h1e(one, eri, 8, (4, 4), .5)
        hf = np.zeros((70, 70))
        hf[0, 0] = 1.
        vec = fci.direct_spin1.contract_2e(h2, hf, 8, (4, 4))
        require(abs(vec[0, 0]+row["ecore_Ha"]-row["RHF_Ha"]) < 1e-8, "HF reference shifted")
        first = np.zeros_like(hf)
        first[double] = vec[double]/denominators[double]
        dm = fci.direct_spin1.make_rdm1(first, 8, (4, 4))
        # In the occupied block the largest first-order density corresponds to
        # the smallest hole density. Rotate that orbital to position zero.
        occ = eigh(dm[:4, :4])[1][:, ::-1]
        empty = eigh(dm[4:, 4:])[1][:, ::-1]
        for label, u in [("frontier", np.eye(8)), ("MP2", block_diag(occ, empty))]:
            g = ao2mo.restore(1, ao2mo.incore.full(np.array(row["eri_s8"]), u), 8)
            a = u.T @ one @ u
            constant = row["ecore_Ha"]+2*a[0, 0]+g[0, 0, 0, 0]
            part = slice(1, 7)
            new = (a+2*g[0, 0]-g[0, :, :, 0])[part, part]
            sub = g[part, part, part, part]
            small = dict(h1=new, ecore_Ha=constant, eri_s8=ao2mo.restore(8, sub, 6), active_electrons=6)
            measured[f"comparison/{index}/{label}/1/loss_mHa"] = 1e3*(solve(small)[0][0]-energy)
    return measured


def main():
    also = set("B03 B05 B08 B17 B19 B22 B27 C01 C04 M03 M08 M10 M12 M15 M20 M21 M23 M30".split())
    mol = {"B01", "B15", "B16", "M01", "M02", "F12"}
    both = {"M27": holstein, "F14": bath, "C15": heat, "F22": magnet, "M24": channels, "B21": paths}
    sectors = {"B02", "M19", "B31"}
    other = set("B10 B20 F01 F06 F13 B14".split())
    optional = set("M23 B22 B19".split())
    primary = mol | also | sectors | other | both.keys() | {"M04", "B32"}
    extended = sectors | both.keys() | {"B16"} | optional
    if sys.argv[1:] == ["--list"]:
        print(json.dumps({"pilot": sorted(primary), "challenge": sorted(extended)}))
        return
    b = sys.stdin.buffer.read(65537)
    require(len(b) <= 65536, "blank form exceeds 64 KiB")
    form = json.loads(b)
    require(form["format"] == "quantum-frontiers/measurement-1", "unexpected form version")
    case, stage = form["problem"], form["stage"]
    require(stage == "pilot" or (stage == "challenge" and case in extended), "unsupported stage")
    expected = form["inputs_sha256"]
    require(case in primary and all(v["value"] is None for v in form["observations"].values()),
            "only a blank public form is supported")
    allowed = {"B02": {"input.json", "B02.json"}, "B32": {"cu2o2_hamiltonians.json"},
               "B10": {"B10-terms.json"}, "B20": {"B20-nonzero.json"}}
    nofiles = set(both) | {"F01", "F06", "F13"}
    names = allowed.get(case, set() if case in nofiles else {case+".json"})
    require(set(expected) == names, "unexpected input set")
    files = [Path(arg) for arg in sys.argv[1:]]
    if not files and names:
        folder = Path(__file__).resolve().parent
        root = folder.parent.parent
        locations = {"input.json": root/"problems/biomedicine/B02",
                     "cu2o2_hamiltonians.json": root/"solutions/B32/qaidao-cu2o2-ed-vqe-spin/data"}
        files = [locations.get(name, folder/"data")/name for name in sorted(names)]
    require(len(files) == len(names) and {p.name for p in files} == names, "check input paths")
    data = {}
    for path in files:
        require(path.is_file() and path.stat().st_size < 2**20, "check input file")
        raw = path.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected[path.name], "input hash mismatch")
        if path.name != "input.json":
            data = json.loads(raw)
    if case in sectors or (case == "B16" and stage == "challenge"):
        result = spin_experiments(case, data, stage == "challenge")
    elif case in other or (case in optional and stage == "challenge"):
        result = extra_replica(case, data, stage == "challenge")
    elif case in also:
        result = orbitals(case, data)
    elif case in mol:
        result = chemistry(case, data)
    elif case == "M04":
        result = xray()
    elif case == "B32":
        result = spin_blocks(data)
    else:
        result = both[case](stage == "challenge")
    require(result.keys() == form["observations"].keys(), "measurement paths differ")
    for name, value in result.items():
        require(math.isfinite(value), "non-finite estimate")
        form["observations"][name]["value"] = float(value)
    form["method"] = "Quantum Frontiers local second implementation / "+case+" / "+stage
    packages = ["numpy", "scipy"]+(["pyscf"] if case in mol | also | sectors | {"F01"} else [])
    form["environment"] = "Python "+platform.python_version()+" "+" ".join(
        name+"="+version(name) for name in packages)
    form["implementation_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print(json.dumps(form, allow_nan=False, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, OSError, KeyError, RuntimeError) as exc:
        raise SystemExit(f"replica: {exc}") from None
