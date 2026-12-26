"""Paper-scale or adjacent checks. All open controls run without a device."""
from itertools import combinations, product
from math import comb
import json

import numpy as np

from active import _hamiltonian, _sectors, arrays, records
from common import require


def auxiliary_spin(_, reference):
    """P14 Eq. 6, enumerate only the physical Z2 gauge sector in the X basis."""
    out = []
    for ref in reference:
        w, u = ref["width"], ref["U"]
        n = 2*w
        states = [sum(1 << i for i in row) for row in combinations(range(n), w)]
        # Even parity gives X=+1; singly occupied sites give X=−1.
        index = {(up | (dn << n), up ^ dn): k for k, (up, dn) in enumerate(product(states, repeat=2))}
        xy = np.array(list(product(range(2), range(w))))
        staggered = (-1.)**xy.sum(axis=1)
        nn = np.abs(xy[:, None]-xy).sum(axis=2) == 1
        bonds = np.argwhere(nn).tolist()
        h = np.zeros((len(index),)*2)
        spin, aux = [], []
        for (word, negative), k in index.items():
            x = np.array([1-2*((negative >> i) & 1) for i in range(n)])
            spin.append([.5*(((word >> i) & 1)-((word >> (n+i)) & 1)) for i in range(n)])
            aux.append(x/2)
            h[k, k] = u*x.sum()/4
            for i, j in bonds:
                for base in (0, n):
                    a, b = i+base, j+base
                    if ((word >> a) & 1) and not ((word >> b) & 1):
                        dest = word ^ ((1 << a) | (1 << b))
                        # Z_i Z_j flips both auxiliary X labels.
                        negative2 = negative ^ ((1 << i) | (1 << j))
                        mask = (1 << max(a, b))-(1 << (min(a, b)+1))
                        h[index[dest, negative2], k] -= (-1)**((word & mask).bit_count())
        require(np.allclose(h, h.T), "辅助自旋跃迁不对称")
        e, vec = np.linalg.eigh(h)
        density = np.mean(vec[:, abs(e-e[0]) < 1e-9]**2, axis=1)
        corr = np.array(spin).T @ (density[:, None]*spin)
        mapped = staggered @ corr @ staggered/n
        wrong = density @ (np.array(aux) @ staggered)**2/n
        error = max(abs(e[0]+u*n/4-ref["E0"]), abs(mapped-ref["S_pi"]), abs(corr[nn].mean()-ref["nn_zz"]))
        require(error < 1e-8, "辅助子空间未恢复电子模型")
        out.append({"width": w, "U": u, "sector_dimension": len(index), "energy_shift": u*n/4,
                    "physical_S_pi": mapped, "substituting_X_over_2": wrong,
                    "observable_bias": wrong-mapped, "max_control_error": error})
    return out


def dmft(_, reference):
    require(max(abs(v["Z_from_poles"]-v["Z_analytic"]) for v in reference) < 1e-8, "极点基线不符")
    result = []
    for u in [2., 4., *[i/20 for i in range(110, 131)], 7.]:
        d = (u/6)**2
        true = max(0., 1-d)
        for bias in (0., .001):
            root = .5*(1+bias-d+np.sqrt((1+bias-d)**2+4*bias*d))
            for v0 in (.2, 1.):
                x = v0**2
                history = [x]
                ok = False
                for j in range(1, 501):
                    x = x/(x+d)+bias
                    history.append(x)
                    if abs(history[-2]-x) < 1e-8:
                        ok = True
                        break
                if ok:
                    require(abs(x-root) < 2e-6, "两位点迭代与有偏固定点不符")
                result.append({"U": u, "bias": bias, "V_initial": v0,
                               "iterations": j, "converged": ok, "last_V_squared": x,
                               "sample_iterations": [(i, history[i]) for i in (1, 10, 100, 500) if i <= j],
                               "target": true, "asymptotic_V_squared": root,
                               "fixed_point_error": abs(root-true)})
    return {"runs": result, "unconverged": sum(not r["converged"] for r in result)}


def echo(_, reference):
    """Even classical bath. Pulse basis uses a finite causal covariance factor."""
    from scipy.linalg import toeplitz
    out = []
    for k, tau in enumerate((.5, 5.)):
        sigma, dt = .3, .125
        a = dt/tau
        corr = (sigma*tau*np.expm1(-a))**2*np.exp(-a*(np.arange(160)-1))
        corr[0] = 2*(sigma*tau)**2*(a+np.expm1(-a))
        chol = np.linalg.cholesky(toeplitz(corr))
        accum = np.vstack((np.zeros(160), np.cumsum(chol, axis=0)))
        controls = (accum[::2], 2*accum[:81]-accum[::2])
        true = [np.array(reference["curves"][2*k+i]["W"]) for i in (0, 1)]
        err = max(np.max(abs(np.exp(-.5*(x*x).sum(axis=1))-y)) for x, y in zip(controls, true))
        require(err < 1e-10, "积分协方差和解析滤波不符")
        candidates = []
        for chains in (1, 2, 4, 8, 16, 32):
            # Average the independent ±1 phase contributions exactly (no Monte Carlo).
            w = [np.prod(np.cos(x/np.sqrt(chains)), axis=1)**chains for x in controls]
            errors = [np.max(abs(val-y)) for val, y in zip(w, true)]
            candidates.append({"copies": chains, "max_Ramsey_error": errors[0], "max_Hahn_error": errors[1]})
        selected = next((r for r in candidates if r["max_Ramsey_error"] <= .02), None)
        out.append({"tau_us": tau, "max_covariance_error": err, "rows": candidates, "selected": selected})
    return out


def trials(inputs, _):
    from pyscf import fci
    row = json.loads(inputs["F12.json"])["chain"]["record"]
    h, g = arrays(row)
    solver = fci.direct_spin1.FCI()
    solver.verbose = 0
    solver.conv_tol = 1e-12
    solver.lindep = 1e-23
    solver.conv_tol_residual = 1e-9
    solver.max_cycle, solver.max_space = 200, 40
    val, state = solver.kernel(h, g, 10, (5, 5))
    h2 = solver.absorb_h1e(h, g, 10, (5, 5), .5)
    err = np.linalg.norm(solver.contract_2e(h2, state, 10, (5, 5))-val*state)
    require(err < 1e-7 and solver.converged and abs(solver.spin_square(state, 10, (5, 5))[0]) < 1e-6,
            "H₁₀ 参照未收敛")
    chain = {"FCI_Ha": val+row["ecore_Ha"], "RHF_error_mHa": 1e3*(row["RHF_Ha"]-val-row["ecore_Ha"]),
             "RHF_weight": state[0, 0]**2, "residual_Ha": err}
    tests = []
    for r in records(inputs):
        matrix = _hamiltonian(*arrays(r), 2, 2).toarray()
        _, e, vec, s2 = _sectors(r)
        j = np.flatnonzero(abs(s2) < 1e-7)[0]
        exact = vec[:, j]
        # Deliberately oracle-ranked, no claim of variational optimisation or a propagation run.
        order = np.argsort(-abs(exact), kind="stable")
        rows = []
        for m in (1, 4, 12, len(order)):
            subset = order[:m]
            norm = np.sum(exact[subset]**2)
            trial = np.zeros_like(exact)
            trial[subset] = exact[subset]/np.sqrt(norm)
            energy = trial @ matrix @ trial + r["ecore_Ha"]
            risk = np.sum(exact[abs(trial) < .001]**2)
            rows.append({"retained": m, "energy_error_mHa": (energy-e[j])*1000,
                         "overlap_squared": norm, "probability_small_overlap": risk})
        require(abs(rows[-1]["energy_error_mHa"]) < 1e-7, "全空间试态未回归")
        tests.append({"side_A": float(r["name"]), "rows": rows})
    return {"H10": chain, "H4": tests}


def placements(inputs, reference):
    """P18 Tables II and III. Only the alloy percentages come from the paper."""
    from zipfile import ZipFile
    from common import file_buffer
    from optimization import _cell_archive

    # Target size 32. Columns are parameters learnt on 12, 16, 24 atoms.
    fixed = np.array([2.1, 9.8, 18.6, 29., 27.6])
    transferred = np.array([[.30, .67, 6.5], [.29, 11.5, 6.6], [1.3, 14.1, 13.6],
                            [1., 14.2, 18.1], [4.9, 15.5, 17.5]])
    differences = transferred-fixed[:, None]
    out = []
    for cell, sectors in reference.items():
        if "data.zip" in inputs:
            with ZipFile(file_buffer(inputs)) as z:
                constant, fields, upper, cross = _cell_archive(z, cell)
        else:
            row = json.loads(inputs["M06-coefficients.json"])["cells"][cell]
            constant, fields, upper, cross = (row[k] for k in ("constant", "linear", "upper", "cross"))
        sym = np.block([[np.array(upper[0]), np.array(cross)], [np.zeros((16, 16)), np.array(upper[1])]])
        sym = np.asarray(sym+sym.T, dtype=np.int64)
        b = np.asarray(fields, dtype=np.int64).reshape(-1)

        def energy(x):
            return int(constant)+x @ b+((x @ sym)*x).sum(axis=1)//2

        for sector in sectors:
            count = sector["N_each"]
            optimum = round(1e5*sector["energy_eV_16FU"])
            rng = np.random.default_rng(619)
            pop = (np.argsort(rng.random((16, 2, 16)), axis=2) < count).astype(np.int64).reshape(-1, 32)
            index = np.arange(len(pop))
            current = energy(pop)
            best = current.copy()
            hits = []
            for step, t in enumerate(np.geomspace(.8, .002, 512), start=1):
                pool = rng.integers(0, 2, len(pop))*16
                ids = pool[:, None]+np.arange(16)
                live = pop[index[:, None], ids]
                drop = pool+np.argmax(rng.random(live.shape)*live, axis=1)
                add = pool+np.argmax(rng.random(live.shape)*(1-live), axis=1)
                new = pop.copy()
                new[index, drop] = 0
                new[index, add] = 1
                value = energy(new)
                accept = (value-current) <= (-1e5*t*np.log1p(-rng.random(len(pop))))
                pop[accept] = new[accept]
                current[accept] = value[accept]
                best = np.minimum(current, best)
                require(np.all(pop.reshape(-1, 2, 16).sum(axis=2) == count) and min(best) >= optimum,
                        "违反守数或精确能量下界")
                if step in (64, 256, 512):
                    hits.append(int((best == optimum).sum()))
            # Unit is 1e−5 eV per 16 formula units.
            err = (best-optimum)/1600
            out.append({"cell": cell, "N": count, "hits_64_256_512_of_16": hits, "seed_errors_meV_per_FU": err,
                        "median_meV_per_FU": np.median(err), "within_1_meV_of_16": int((err <= 1).sum())})
    return {"AuCu_transfer_minus_fixed_pp": differences, "AuCu_positive_of_15": int((differences > 0).sum()),
            "seed": 619, "temperatures_eV": [.8, .002], "LiFePO4": out}


def tail_score(inputs, reference):
    """Score distributions over an existing anonymous 9-bit cost spectrum."""
    from extracts import values
    from optimization import _contacts
    terms = values("B10", inputs)["terms"]
    # Matrix-free diagonal via Walsh transform, compared with the Pauli parity sum.
    coeff = np.zeros(512)
    for mask, val in terms:
        coeff[mask] += val
    for j in range(9):
        view = coeff.reshape(-1, 2, 2**j)
        a, b = view[:, 0].copy(), view[:, 1].copy()
        view[:, 0], view[:, 1] = a+b, a-b
    energy = np.array([sum(v*(-1)**((i & mask).bit_count()) for mask, v in terms) for i in range(512)])
    delta = abs(coeff-energy).max()
    require(delta < 1e-8, "代价谱回代不一致")
    target = abs(energy-reference["ground_energy"]) < 1e-8
    labels = [_contacts(format(i, "09b")) for i in range(512)]
    equiv = {labels[i] for i in np.flatnonzero(target)}
    success = np.array([label in equiv for label in labels])
    order = np.argsort(energy)
    out = []
    for beta in (0., .01, .1, 1.):
        p = np.exp(-beta*(energy-energy.min()))
        p /= p.sum()
        # CVaR uses a fractional contribution from the last occupied cost level.
        tail = np.diff(np.minimum(.1, np.r_[0., np.cumsum(p[order])]))
        out.append({"beta": beta, "mean": p @ energy, "lower_decile_CVaR": tail @ energy[order]/.1,
                    "word_mass": p[target].sum(), "class_mass": p[success].sum(),
                    "legal_mass": sum(w for w, label in zip(p, labels) if label is not None)})
    return {"max_cost_difference": delta, "rows": out}
