"""Numerical controls on explicitly labelled geometries, in addition to synthetic tests."""
from itertools import combinations
import json
import math

import numpy as np

from active import EV, _density, _hamiltonian, _sectors, arrays, records
from common import require


def p450(inputs, reference):
    manifest = json.loads(inputs["input.json"])
    cases = json.loads(inputs["B02.json"])["records"]
    # Table VIII fixes the parent high-spin sector. Other spin roots are
    # resolved in a common M_s = 1/2 sector on each of these orbital sets.
    targets = {"oxo-A": (5, 5, 0), "oxo-B": (8, 8, 3),
               "water-A": (5, 5, 0), "water-B": (8, 7, 2)}
    require(len(cases) == 4 and {r["name"] for r in cases} == targets.keys(), "模型清单不符")
    spectra = {}
    for row in cases:
        n, up, down = targets[row["name"]]
        require(len(row["h1"]) == n and row["active_electrons"] == up+down, "表 VIII 活性空间不符")
        info = manifest["members"][row["member"]]
        require(row["parent_sha256"] == info["sha256"] and abs(row["ecore_Ha"]-info["ecore_Ha"]) < 1e-10,
                "自旋轨道文件或常数不符")
        metrics, energies, vec, s2 = _sectors(row, roots=32)
        roots = {}
        for spin in (1, 3, 5):
            idx = np.flatnonzero(abs(s2-spin*(spin+2)/4) < 1e-6)
            require(len(idx) > 0, "未找到指定总自旋")
            j = idx[0]
            require(abs(energies[j]-info["reference_Ha"][str(spin)]) < 1e-8, "归档自旋根不符")
            roots[str(spin)] = float(energies[j])
        spectra[row["name"]] = {"dimension_high_spin": math.comb(n, up)*math.comb(n, down),
                                "lowest_Ha_by_2S": roots, "residual_Ha": metrics["residual_Ha"],
                                "max_action_difference_Ha": metrics["max_action_difference_Ha"]}
    response = {}
    for ligand, ref in reference.items():
        i, j = ref["pair_2S"]
        small, large = [spectra[ligand+"-"+label]["lowest_Ha_by_2S"] for label in ("A", "B")]
        gap = large[j]-large[i]
        require(abs(gap-ref["B_gap_Ha"]) < 1e-8, "B 能隙归档不符")
        estimates = []
        # A sufficient event: at least one estimate on each root comes within 5% of the gap.
        # Oracle tagging is assumed. States outside the target subspace do not count.
        for bits in (12, 16, 20):
            size = 2**bits
            for offset in (0, .5):
                origin = ref["origin_Ha"]+offset/size
                modes, success = [], []
                for spin in (i, j):
                    z = (large[spin]-origin)*size
                    delta = .05*abs(gap)*size
                    lo, hi = math.ceil(z-delta), math.floor(z+delta)
                    require(0 <= z < size and 0 <= lo and hi < size, "相位窗口回绕")
                    modes.append(round(z))
                    diff = z-np.arange(lo, hi+1)
                    success.append(float(np.sum((np.sinc(diff)/np.sinc(diff/size))**2)))
                bound = [math.ceil(math.log(.025)/math.log1p(-.25*p)) if p else None for p in success]
                estimates.append({"bits": bits, "origin_shift_bins": offset,
                                  "modal_gap_microHa": 1e6*(modes[1]-modes[0])/size,
                                  "single_root_probability_given_exact_state": success,
                                  "sufficient_trials_each_if_overlap_0.25_and_tagged": bound})
        response[ligand] = {"gap_microHa": 1e6*gap,
                            "relative_model_bias": abs((small[j]-small[i])/gap-1), "estimates": estimates}
    return {"spectra": spectra, "phase": response}


def _geometry(inputs):
    return json.loads(next(iter(inputs.values())))["molecular_control"]


def opening(inputs, _):
    control = _geometry(inputs)
    rows = control["records"]
    surface = np.zeros((4, 4))
    audits = []
    for row in rows:
        xyz = np.asarray([atom[1:] for atom in row["geometry_A"]])
        d = [np.linalg.norm(xyz[a]-xyz[b]) for a, b in (control["C5_C5prime"], control["C6_C6prime"])]
        shift = .3*np.array([row["i"], row["j"]])
        require(max(abs(np.array(d)-shift-rows[0]["CC_target_A"])) < 1e-9, "桥键几何不符")
        spec, e, vec, s2 = _sectors(row)
        roots = np.where(abs(s2-.75) < 1e-7)[0]
        require(len(roots) > 0, "未得到双重态")
        k = roots[0]
        surface[row["i"], row["j"]] = e[k]
        audits.append({"ij": [row["i"], row["j"]], "doublet_Ha": e[k], "S2": s2[k],
                       "residual_Ha": spec["residual_Ha"], "reference_weight": vec[0, k]**2})
    v = (surface-surface[0, 0])*EV
    paths = [[], []]
    for ordering in combinations(range(6), 3):
        a = np.zeros(6, int)
        a[list(ordering)] = 1
        y = v[a.cumsum(), (1-a).cumsum()]
        paths[1-a[0]].append(float(max(0., y.max())))
    for k in range(2):
        prices = np.full_like(v, np.inf)
        prices[0, 0] = 0.
        for i, j in np.ndindex(v.shape):
            if i+j == 0 or (i+j == 1 and (i, j)[k] == 0):
                continue
            best = min(prices[i-1, j] if i else np.inf, prices[i, j-1] if j else np.inf)
            prices[i, j] = max(v[i, j], best)
        require(abs(prices[-1, -1]-min(paths[k])) < 1e-10, "路径最小峰高不一致")
    return {"relative_eV": v, "fixed_geometry_bottlenecks_eV": list(map(min, paths)),
            "first_move_eV": [v[1, 0], v[0, 1]], "all_paths_eV": paths, "points": audits}


def tension(inputs, _):
    x = _geometry(inputs)
    energies = {}
    for row in x["records"]:
        a, b = x["terminal_C_zero_based"]
        geom = np.asarray([atom[1:] for atom in row["geometry_A"]])
        require(abs(np.linalg.norm(geom[a]-geom[b])-row["R_A"]) < 1e-9, "甲基碳间距不符")
        _, e, _, s2 = _sectors(row)
        require(abs(s2[0]) < 1e-7, "基态不是单重态")
        energies[row["dR_A"]] = e[0]*EV
    rows = []
    for step in (.01, .005):
        slope = (energies[step]-energies[-step])/(2*step)
        k = (energies[step]-2*energies[0]+energies[-step])/step**2
        rows.append({"step_A": step, "slope_nN": slope*1.602176634, "curvature_eV_per_A2": k,
                     "slope_after_force_nN": [slope*1.602176634-f for f in (0., .5, 1., 1.5)]})
    return {"center_R_A": x["records"][0]["R_A"], "rows": rows,
            "extrapolated_slope_nN": (4*rows[1]["slope_nN"]-rows[0]["slope_nN"])/3}


def torsion(inputs, _):
    x = _geometry(inputs)
    rows = []
    for row in x["records"]:
        xyz = np.asarray([a[1:] for a in row["geometry_A"]])
        u, v, w = np.diff(xyz[x["dihedral_zero_based"]], axis=0)
        a, b = np.cross(u, v), np.cross(v, w)
        angle = np.rad2deg(np.arctan2(np.linalg.norm(np.cross(a, b)), a @ b))
        require(abs(row["theta_deg"]-angle) < 1e-5, "二面角不符")
        spec, e, _, s2 = _sectors(row)
        s = np.flatnonzero(abs(s2) < 1e-7)
        t = np.flatnonzero(abs(s2-2) < 1e-7)
        require(len(s) >= 2 and len(t) >= 2, "缺少指定自旋的本征根")
        rows.append({"theta_deg": row["theta_deg"], "min_nonbonded_A": row["min_nonbonded_A"],
                     "S1_T1_T2_eV": (e[[s[1], t[0], t[1]]]-e[s[0]])*EV,
                     "S1_minus_T1_eV": (e[s[1]]-e[t[0]])*EV, "residual_Ha": spec["residual_Ha"]})
    return {"rows": rows, "min_abs_gap_deg": min(rows, key=lambda r: abs(r["S1_minus_T1_eV"]))["theta_deg"]}


def fluorine(inputs, reference):
    out = []
    for row, ref in zip(records(inputs), reference):
        _, e, vec, s2 = _sectors(row)
        root = np.flatnonzero(abs(s2) < 1e-7)[0]
        require(abs(e[root]-ref["singlet_Ha"][0]) < 1e-8, "单重态参考不符")
        gs = vec[:, root].reshape(6, 6)
        dm = _density(gs, gs, 4, 2)
        values = np.linalg.eigvalsh(dm)
        require(abs(values.sum()-4) < 1e-8 and values[0] >= -1e-8 and values[-1] <= 2+1e-8, "自然占据不符")
        if row["ratio"] == 1:
            require(min(row["equilibrium"]["frequency_cm1"]) > 0, "起点有虚频")
            prev = None
            base = e[root]
            hf = row["RHF_Ha"]
        else:
            prev = np.linalg.svd(np.array(row["overlap_from_previous"]), compute_uv=False)[-1]
        h = _hamiltonian(*arrays(row), 2, 2)
        require(abs(h[0, 0]+row["ecore_Ha"]-row["RHF_Ha"]) < 1e-7, "HF 参考行列式不符")
        out.append({"name": row["name"], "reference_weight": gs[0, 0]**2,
                    "natural_occupations": values[::-1], "min_singular_from_previous": prev,
                    "lowdin_active_population_C_F": np.einsum("kij,ji->k", row["lowdin_C_F"], dm),
                    "singlet_relative_eV": EV*(e[root]-base),
                    "HF_relative_error_eV": EV*(row["RHF_Ha"]-hf-e[root]+base)})
    return out
def metal_scan(inputs, _):
    """Two explicitly different capped structures. No inference about mechanism."""
    from active import _units
    from pyscf import fci
    model = _geometry(inputs)
    rows = []
    for row in model["records"]:
        xyz = np.asarray([a[1:] for a in row["geometry_A"]])
        u, v = model["axis"]
        require(abs(np.linalg.norm(xyz[u]-xyz[v])-row["R_A"]) < 1e-8, "金属模型的扫描坐标不符")
        ne = row["active_electrons"]
        na, nb = (ne+1)//2, ne//2
        roots = (0., 2.) if ne == 8 else (.75, 3.75)
        result, e, vec, s2 = _sectors(row, roots=48)
        lower, upper = [np.flatnonzero(abs(s2-r) < 1e-6) for r in roots]
        require(len(lower) >= 2 and len(upper) >= 1, "扫描点的自旋根不全")
        pop = []
        for j in (lower[0], lower[1], upper[0]):
            ci = vec[:, j].reshape(math.comb(7, na), math.comb(7, nb))
            dm = (_units(7, na) @ (ci @ ci.T).ravel() + _units(7, nb) @ (ci.T @ ci).ravel()).reshape(7, 7)
            ref = fci.direct_spin1.make_rdm1(ci, 7, (na, nb))
            require(abs(dm-ref).max() < 1e-8, "两种约化密度矩阵不符")
            occupations = np.linalg.eigvalsh(dm)[::-1]
            require(abs(occupations.sum()-ne) < 1e-8 and max(occupations) < 2+1e-8
                    and min(occupations) > -1e-8, "自然占据错误")
            pop.append(occupations)
        # For the stored orbital ordering, doubly occupied then singly occupied.
        h, g = arrays(row)
        doubles = (ne-row["two_Ms"])//2
        spin_orbs = [range(doubles+row["two_Ms"]), range(doubles)]
        ref_energy = row["ecore_Ha"]+sum(h[i, i] for s in spin_orbs for i in s)
        for s in spin_orbs:
            for t in spin_orbs:
                ref_energy += .5*sum(g[i, i, j, j]-(s is t)*g[i, j, j, i] for i in s for j in t)
        require(abs(ref_energy-row["SCF_Ha"]) < 1e-6, "参考能量没有闭合")
        rows.append({"distance_A": row["R_A"], "higher_spin_minus_lower_eV": (e[upper[0]]-e[lower[0]])*EV,
                     "lowest_S2": s2[0], "lower_spin_minus_ground_eV": (e[lower[0]]-e[0])*EV,
                     "higher_spin_minus_ground_eV": (e[upper[0]]-e[0])*EV,
                     "lower_spin_excitation_eV": (e[lower[1]]-e[lower[0]])*EV, "natural_occupations": pop,
                     "energy_Ha": e[lower[0]], "spin_squared": s2[[lower[0], lower[1], upper[0]]],
                     "min_overlap_from_previous": min(row["subspace_singular"]) if row["subspace_singular"] else None,
                     "residual_Ha": result["residual_Ha"]})
    return rows
