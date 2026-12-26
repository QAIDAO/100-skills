"""Matched paper controls and new application tests. Published answers are open controls."""
from itertools import combinations
import math
from math import comb

import numpy as np
from scipy.linalg import eigh, expm
from scipy.special import logsumexp

from active import EV, _hamiltonian, _ladder, _sectors, _strings, arrays, records
from bounds import copper
from common import require
from vibrations import _quartic_modes


def cofactor(inputs, reference):
    from pyscf import fci
    # P26, Table VII. FeMoco (Sm), fixed N_up = N_down = 27.
    parent = comb(54, 27)**2
    require(f"{parent:.2e}" == "3.79e+30", "母空间维数与表 VII 不符")
    row = records(inputs)[1]
    one, eri = arrays(row)
    out = []
    for count in ((5, 5), (6, 4)):
        solver = fci.direct_spin1.FCI()
        solver.verbose = 0
        solver.conv_tol = 1e-12
        solver.conv_tol_residual = 1e-9
        solver.lindep = 1e-23
        solver.max_cycle = 200
        solver.max_space = 35
        val, state = solver.kernel(one, eri, 10, count)
        s2 = solver.spin_square(state, 10, count)[0]
        h2 = solver.absorb_h1e(one, eri, 10, count, .5)
        residual = np.linalg.norm(solver.contract_2e(h2, state, 10, count)-val*state)
        require(solver.converged and residual < 1e-7, "CAS10 迭代未收敛")
        out.append({"electrons": count, "energy_Ha": val+row["ecore_Ha"], "S2": s2,
                    "dimension": state.size, "residual_Ha": residual})
    require(abs(out[0]["S2"])+abs(out[1]["S2"]-2) < 1e-6, "固定 Mₛ 最低根不对应指定自旋")
    return {"FeMoco_Sm_dimension_in_1e30": parent / 1e30,
            "CAS8_gap_mHa": reference["triplet_minus_singlet_mHa"], "CAS10": out,
            "CAS10_gap_mHa": 1e3*(out[1]["energy_Ha"]-out[0]["energy_Ha"])}


def catalyst(inputs, reference):
    # Single rank truncation of the pair-index matrix, not a compiled DF-QPE circuit.
    matrices = []
    for name, row in zip(("II", "II-III"), records(inputs), strict=True):
        h, g = arrays(row)
        require(row["name"] == name and row["active_electrons"] == 8 and len(h) == 6,
                "钌催化剂的两个驻点与表 IX 不符")
        val, u = eigh(g.reshape(36, 36))
        order = np.argsort(-abs(val))
        matrices.append((h, val[order], u[:, order], row["ecore_Ha"]))
    rows = []
    for rank in (4, 8, 12, 16, 20, 21):
        bias, norms = [], []
        for (h, val, u, const), ref in zip(matrices, reference["stations"]):
            eri = (u[:, :rank]*val[:rank]) @ u[:, :rank].T
            m = _hamiltonian(h, eri.reshape((6,)*4), 4, 4).toarray()
            require(m.shape == (225, 225), "表 IX 的固定扇区维数不符")
            e, v = eigh(m, subset_by_index=[0, 0])
            require(np.linalg.norm(_ladder(6, 4, 4) @ v) < 1e-7, "截断后不是单重态")
            bias.append((e[0]+const-ref["singlet_Ha"][0])*1e3)
            norms.append(np.linalg.norm(val[rank:]))
        observed = bias[1]-bias[0]
        bound = sum(abs(x) for x in bias)
        rows.append({"rank": rank, "dimension": len(m), "signed_bias_mHa": bias, "absolute_sum_mHa": bound,
                     "difference_mHa": observed, "frobenius_tail_Ha": norms,
                     "cancellation_only": abs(observed) <= 1.6 < bound})
    require(rows[-1]["absolute_sum_mHa"] < 1e-6, "全秩不回归")
    return rows


def _kagome(n):
    edges = [(0, 1), (1, 2), (0, 2)] if n == 3 else [
        pair for i in range(6) for pair in ((i, (i+1) % 6), (i, i+6), ((i+1) % 6, i+6))]
    fields = []
    for count in range(n+1):
        words = np.array(_strings(n, count))
        h = np.zeros((len(words), len(words)))
        for i, j in edges:
            mismatch = np.flatnonzero(((words >> i) ^ (words >> j)) & 1)
            h[mismatch, mismatch] -= 2
            h[mismatch, np.searchsorted(words, words[mismatch] ^ ((1 << i)+(1 << j)))] += 2
        h += len(edges)*np.eye(len(words))
        energy, vec = eigh(h, subset_by_index=[0, min(len(h)-1, 4)])
        ground = vec[:, energy < energy[0]+1e-9]
        corr = (1-2*((words ^ (words >> 1)) & 1))*.25
        fields.append((energy[0], np.linalg.eigvalsh((ground.T*corr) @ ground)))
    lowest = min(z[0] for z in fields)
    block = np.concatenate([v for e, v in fields if abs(e-lowest) < 1e-9])
    return {"spins": n, "edges": len(edges), "ground_energy": lowest, "ground_dimension": len(block),
            "bond_C_range": [min(block), max(block)]}


def spin_interval(inputs, reference):
    benchmark = [_kagome(n) for n in (3, 12)]
    require(abs(benchmark[0]["ground_energy"]+3)+abs(benchmark[1]["ground_energy"]+18) < 1e-8,
            "论文自旋归一化不符")
    return {"paper_cells": benchmark, "copper": copper(inputs, reference)}


def _benzene():
    # Eq. (1)-(4), half filling. V is diagonal in the occupation basis.
    n = 6
    hop = -2.4*(np.roll(np.eye(n), 1, axis=1)+np.roll(np.eye(n), -1, axis=1))
    kinetic = _hamiltonian(hop, np.zeros((n,)*4), 3, 3).toarray()
    occ = ((np.array(_strings(n, 3))[:, None] >> np.arange(n)) & 1)
    density = (occ[:, None, :]+occ[None, :, :]).reshape(-1, n)
    u = 11.13
    r = 2*1.4*np.sin(np.pi*np.subtract.outer(np.arange(n), np.arange(n))/6)
    v = np.triu(u/np.sqrt(1+.6117*r*r), 1)
    potential = u*np.sum(density == 2, axis=1)+np.sum(((density-1) @ v)*(density-1), axis=1)
    e, vec = eigh(kinetic+np.diag(potential))
    s2 = np.sum((_ladder(6, 3, 3) @ vec)**2, axis=0)
    ix = [np.flatnonzero(abs(s2) < 1e-7)[0], np.flatnonzero(abs(s2) < 1e-7)[1],
          np.flatnonzero(abs(s2-2) < 1e-7)[0]]
    dt = .01
    require(abs(e).max()*dt < np.pi, "相位窗口折叠")
    factor = np.exp(-.5j*dt*potential)
    propagator = factor[:, None]*expm(-1j*dt*kinetic)*factor[None, :]
    # The symmetric product has commuting cosine and sine. Diagonalise
    # the monotone sine branch and compare the ordered low levels.
    require(abs(e).max()*dt < np.pi/2, "超出单调区")
    approx = np.arcsin(np.linalg.eigvalsh(-propagator.imag))/dt
    bias = (approx[ix]-e[ix])/dt**2
    return {"states": ["S0", "S1", "T1"], "energies_eV": e[ix], "step_inv_eV": dt,
            "coefficient_eV3": bias, "gap_coefficient_eV3": bias[1:]-bias[0]}


def dynamics(inputs, reference):
    data = _benzene()
    out = []
    for row, truth in zip(records(inputs), reference["rows"]):
        h = _hamiltonian(*arrays(row), 2, 2).toarray()
        diag = h.diagonal()
        pop = (np.array(_strings(4, 2)) >> 2) & 1
        occupation = (pop[:, None]+pop).ravel()
        for steps in (1, 2, 4):
            dt = .5/steps
            d = np.exp(-.5j*dt*diag)
            step = d[:, None]*expm(-1j*dt*(h-np.diag(diag)))*d[None, :]
            psi = np.eye(len(h))[:, 0]
            series = []
            for i in range(41):
                series.append(occupation @ (abs(psi)**2))
                psi = np.linalg.matrix_power(step, steps) @ psi
            require(abs(np.linalg.norm(psi)-1) < 1e-9, "传播非幺正")
            out.append({"name": row["name"], "dt": dt,
                        "max_population_error": max(abs(np.array(series)-truth["LUMO_occupancy"]))})
    return {"PPP": data, "split_control": out}


def fragments(inputs, reference):
    # HCNO, source Table 1. A shot-depth product is a circuit proxy only.
    depth = np.array([34, 389, 365, 343])
    shots = np.full(4, 10000)
    proportional = np.sqrt(1/depth)
    equal_variance = np.floor(proportional*40000/proportional.sum()).astype(int)
    equal_variance[0] += 40000-sum(equal_variance)
    rng = np.random.default_rng(473)
    rows, endpoint = [], []
    for row in records(inputs):
        h = _hamiltonian(*arrays(row), 2, 2).toarray()
        e, vec = eigh(h, subset_by_index=[0, 0])
        p = vec[:, 0]**2
        # Importance sampling target here is the diagonal part only. The
        # off-diagonal remainder is treated as an exact classical constant.
        val = 627.509474*h.diagonal()
        val -= p @ val
        endpoint.append((val, p, np.sqrt(p @ val**2)))
    for i, ref in enumerate(reference):
        x, y = endpoint[2*i:2*i+2]
        best = round(10000*x[2]/(x[2]+y[2]))
        for name, count in (("equal", 5000), ("oracle", best)):
            require(0 < count < 10000, "零分配")
            error = (rng.multinomial(10000-count, y[1], 512) @ y[0]/(10000-count)
                     - rng.multinomial(count, x[1], 512) @ x[0]/count)
            rows.append({"ligand": ref["ligand"], "allocation": name, "vacuum_shots": count,
                         "analytic_RMSE_kcal_mol": math.sqrt(x[2]**2/count+y[2]**2/(10000-count)),
                         "sample_RMSE_kcal_mol": np.sqrt(np.mean(error**2))})
    return {"HCNO_qubits": [4, 20, 20, 20], "depth": depth, "uniform_shot_depth": shots @ depth,
            "example_shots": equal_variance, "example_shot_depth": equal_variance @ depth,
            "seed": 473, "diagonal_measurement_only": rows}


def levels(_, reference):
    # ViBra Tables 3 & 4, author version. No reconstruction of the force field.
    n = np.array([2, 3, 4, 5, 6])
    states = [comb(12+int(t), int(t)) for t in n]
    e0 = np.array([11191.4056, 11129.7226, 11127.0028, 11126.7737, 11125.5159])
    e1 = np.array([12036.0327, 12034.6711, 11959.2915, 11953.6805, 11952.9510])
    gaps = e1-e0
    selected = np.array([11955.2475-11127.0820, 11953.8296-11126.7083, 11953.4153-11126.3749])
    out = []
    for d in (32, 64):
        spectrum = .0119626565638697*np.array([_quartic_modes(d, w) for w in ((40, 85), (32, 95))])
        for temp in (0., 150., 298.15):
            full = next(r for r in reference if r["levels_per_mode"] == d and r["T_K"] == temp)
            for keep in (2, 8, 20, 64):
                rt = .00831446261815324*temp
                free = (spectrum[:, 0] if not temp else -rt*logsumexp(-spectrum[:, :keep]/rt, axis=1))
                diff = .30+free[1]-free[0]
                out.append({"levels_per_mode": d, "T": temp, "kept": keep,
                            "delta_F_kJ_mol": diff, "bias_kJ_mol": diff-full["delta_F_II_minus_I_kJ_per_mol"]})
    return {"ethylene_states": states, "gap_cm1": gaps, "selected_50_100_300_gap_error_cm1": selected-gaps[-1],
            "synthetic_modes": out}


def defect_roots(inputs, reference):
    """Compare subspaces, not the arbitrary labelling of nearly degenerate roots."""
    from pyscf import ao2mo, gto, scf
    mol = gto.M(atom="H 0 0 0; H 0 0 0.74", basis="sto-3g", verbose=0)
    mf = scf.RHF(mol).run(conv_tol=1e-12)
    require(mf.converged, "氢分子参照不收敛")
    c = mf.mo_coeff
    h2 = ao2mo.restore(1, ao2mo.kernel(mol, c), 2)
    e = np.linalg.eigvalsh(_hamiltonian(c.T @ mf.get_hcore() @ c, h2, 1, 1).toarray())
    small, large = records(inputs)
    active = [12, 16, 17, 18]
    require(np.max(abs(arrays(large)[1][np.ix_(*([active]*4))]-arrays(small)[1])) < 1e-9,
            "四轨道顺序无法嵌回母空间")
    core = [i for i in range(19) if i not in active]
    embed = np.zeros((19, 4))
    for j, occ in enumerate(_strings(4, 3)):
        occupied = core+[p for k, p in enumerate(active) if occ >> k & 1]
        inv = sum(x > y for x, y in combinations(occupied, 2))
        word = sum(1 << i for i in occupied)
        embed[_strings(19, 18).index(word), j] = (-1)**inv
    lift = np.kron(embed, embed)
    rows = []
    for field in (0., -.01, .01, -.03, .03):
        cols = []
        for row in (small, large):
            offset = np.zeros(len(row["h1"]))
            offset[-2:] = field/EV, -field/EV
            _, energy, u, spin = _sectors(row, shifted=np.diag(offset), roots=8)
            singlet = np.flatnonzero(abs(spin) < 1e-7)[:2]
            cols.append((u[:, singlet], EV*(energy[singlet]-energy[0])))
        s = np.linalg.svd(cols[1][0].T @ lift @ cols[0][0], compute_uv=False)
        error = abs(cols[0][1]-cols[1][1])
        ref = [r for r in reference if r["opposite_shift_eV"] == field]
        require(abs(error[0]-abs(ref[0]["singlet_triplet_eV"]-ref[1]["singlet_triplet_eV"])) < 1e-8,
                "与原能隙参照不符")
        rows.append({"field_eV": field, "gap_errors_eV": error, "singular_values_squared": s**2})
    return {"H2_zero_noise_M0_Ha": e+mol.energy_nuc(), "NV": rows}
