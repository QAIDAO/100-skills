"""Source-based controls. Each experiment declares the claim it can test."""
from collections import Counter
from itertools import product
import math

import numpy as np
from scipy.linalg import eigh
from scipy.special import logsumexp

from active import EV, _density, _sectors, _spectrum, _units, records
from common import require


def b03(inputs):
    output = []
    for row in records(inputs):
        result, _, vec, _ = _sectors(row)
        j = np.array(row["J_Ha"])
        c = row["c_Ha"]
        vals, u = eigh(j)
        q = vec[:, 0].reshape(6, 6)
        dm = _density(q, q, 4, 2)
        matrix = (j.ravel() @ _units(4, 2)).reshape(6, 6)
        full = np.sum(q*(matrix @ q+q @ matrix.T))+c
        populations = np.diag(u.T @ dm @ u)
        diagonal = vals @ populations+c
        require(abs(populations.sum()-4) < 1e-9 and abs(diagonal-full) < 1e-9, "读出基底旋转不变性失败")
        result.update({"field_energy_Ha": full, "eigenbasis_Ha": diagonal, "occupations": populations,
                       "constant_alone_Ha": c, "unrotated_diagonal_only_Ha": dm.diagonal() @ j.diagonal()+c})
        output.append(result)
    return {"difference_kcal_mol": (output[1]["field_energy_Ha"]-output[0]["field_energy_Ha"])*627.509474,
            "probes": output}


def b05(inputs):
    rows = []
    for row in records(inputs):
        result = _spectrum(row, 1)
        pts = np.array([a[1:] for a in row["geometry_A"]])
        z = np.linalg.norm(pts-pts[0], axis=1)
        result["proton_coordinate_A"] = z[1]-z[3]
        result["RHF_Ha"] = row["RHF_Ha"]
        rows.append(result)
    exact = np.array([r["singlet_Ha"][0] for r in rows])
    hf = np.array([r["RHF_Ha"] for r in rows])
    return {"frames": rows, "relative_kcal_mol": (exact-exact[0])*627.509474,
            "HF_peak_frame": hf.argmax()+1, "CASCI_peak_frame": exact.argmax()+1,
            "within_half_kcal_frames": np.flatnonzero((max(exact)-exact)*627.509474 <= .5)+1}


def b06(inputs):
    """Synthetic stress test. No conformations or forces are inferred from these samples."""
    rng = np.random.default_rng(8813)
    stages = []
    for width in (.25, 1.6):
        rows = []
        for row in records(inputs):
            thermal = row["thermal_kcal"]
            for arm in ("complex", "water"):
                scale = 2/min(row["distances_to_Zn_A"]) if arm == "complex" else 1.
                delta = scale*width*rng.normal(size=40)
                logw = -delta[20:]/thermal
                free = -thermal*(logsumexp(logw)-math.log(len(logw)))
                ess = np.exp(2*logsumexp(logw)-logsumexp(2*logw))
                w = np.exp(logw-max(logw))
                require(abs(ess-w.sum()**2/(w @ w)) < 1e-10, "有效样本数复核失败")
                rows.append({"ligand": row["ligand"], "arm": arm, "holdout_ess": ess,
                             "synthetic_shift_kcal_mol": free})
        a, b, c, d = [r["synthetic_shift_kcal_mol"] for r in rows]
        stages.append({"width_kcal_mol": width, "rows": rows, "synthetic_difference": (c-d)-(a-b),
                       "passes_ess": min(r["holdout_ess"] for r in rows) >= 10})
    return {"synthetic": True, "seed": 8813, "stages": stages}


def b07(inputs):
    data = records(inputs)
    atoms = []
    energy = []
    for row in data[:2]:
        for cutoff in (4, 6, 8):
            groups = [r for r in row["residues"] if r[0] <= cutoff]
            atoms.append({"pdb": row["pdb"], "cutoff_A": cutoff, "whole_residues": len(groups),
                          "heavy_atoms": sum(r[1] for r in groups)})
    for row in data[2:]:
        diff = math.fsum([row["bound"], -row["unbound"], -row["ligand"]])*627.509474
        energy.append({"case": row["case"], "interaction_kcal_mol": diff,
                       "difference_to_printed": diff-row["reported_BE_kcal"]})
    return {"shells": atoms, "printed_energy_control": energy}


def b25(inputs):
    data = records(inputs)
    table = {k: np.array([r[k] for r in data]) for k in data[0] if k != "state"}
    correction = table["active_VQE_Ha"]-table["active_CCSD_Ha"]
    embedded = (table["CCSD_Ha"]+correction)*2625.499639
    out = []
    for name, e in [("DFT", table["DFT_relative_kJ"]), ("active", table["active_relative_kJ"]),
                    ("embedded", embedded), ("published", table["embedded_relative_kJ"])]:
        first, second = e[1]-e[0], e[3]-e[2]
        out.append({"method": name, "barriers_kJ_mol": [first, second],
                    "second_minus_first_kJ_mol": second-first})
    return {"barriers": out, "max_rounding_difference_kJ_mol":
            max(abs(embedded-embedded[0]-table["embedded_relative_kJ"]))}


def b27(inputs):
    out = [_spectrum(row, 2) for row in records(inputs)]
    values = np.array([r["singlet_Ha"][0] for r in out])
    return {"stations": out, "relative_kcal_mol": 627.509474*(values-values[0]),
            "highest_grid_coordinate_A": float(out[values.argmax()]["name"])}


def m07(inputs):
    cells = []
    for row in records(inputs):
        a, b, c, beta = row["abc_A_beta_deg"]
        t = np.radians(beta)
        basis = np.array([[a, 0., 0.], [0., b, 0.], [c*np.cos(t), 0., c*np.sin(t)]])
        ions = row["fractional"]
        count = Counter(i[0] for i in ions)
        require(count["Fe"] == count["Si"] == 2 and count["O"] == 8, "晶胞计量不符")
        p = np.array([i[1:] for i in ions])
        offsets = np.array(list(product(range(-1, 2), repeat=3)))
        d = np.linalg.norm((p[:, None, None, :]-p[None, :, None, :]+offsets) @ basis, axis=-1)
        vol = abs(np.linalg.det(basis))
        require(abs(vol-a*b*c*np.sin(t)) < 1e-9, "体积不符")
        cells.append({"table": row["label"], "Li_per_formula": count["Li"]/2,
                      "volume_A3_per_formula": vol/2, "shortest_image_distance_A": d[d > 1e-8].min()})
    require(cells[0]["Li_per_formula"]-cells[1]["Li_per_formula"] == 1, "锂转移数错误")
    # Charges move by one electron per formula unit. Errors below refer to
    # the two bulk cells (Z=2) and a single atom of metal, in that order.
    probes = []
    for budget in ([1., 1., 1.], [.8, .8, .8]):
        weights = np.array([.5, -.5, 1])*EV*budget
        extreme = max(abs(weights @ signs) for signs in product((-1, 1), repeat=3))
        require(abs(extreme-sum(abs(weights))) < 1e-12, "符号穷举和误差上界矛盾")
        probes.append({"test_errors_mHa": budget, "worst_mV": extreme, "passes_50mV": extreme <= 50})
    return {"cells": cells, "test_budgets": probes}


def m10(inputs):
    data = records(inputs)
    ref = sum(_spectrum(r, 1)["singlet_Ha"][0] for r in data[:2])
    out = []
    for row in data[2:]:
        result, e, vec, spin = _sectors(row)
        i = np.flatnonzero(abs(spin) < 1e-7)[0]
        state = vec[:, i].reshape(6, 6)
        dm = _density(state, state, 4, 2)
        net = row["water_constant"]-np.sum(np.array(row["water_population_matrix"])*dm)
        result.update({"net_water_e": net, "interaction_eV": (e[i]-ref)*EV})
        out.append(result)
    return {"cluster": out, "drift_8_to_10_eV": out[-1]["interaction_eV"]-out[-2]["interaction_eV"]}


def m19(inputs):
    rows = records(inputs)
    ref = [i[0] for i in rows[0]["geometry_A"]]
    require(len(ref) == 87 and ref.count("Mo") == 1, "不是目标钼配合物")
    e = []
    distances = []
    for row in rows:
        names = [i[0] for i in row["geometry_A"]]
        require(Counter(names) == Counter(ref), "驻点计量不一致")
        r = np.array([i[1:] for i in row["geometry_A"]])
        distances.append(sorted(np.linalg.norm(r[np.array(names) == "N"]-r[names.index("Mo")], axis=1)))
        e.append(row["SCF_Ha"])
    return {"reference_order_preserved": all([a[0] for a in r["geometry_A"]] == ref for r in rows),
            "Mo_N_distances_A": distances, "closed_shell_relative_mHa": 1000*(np.array(e)-e[0]),
            "triplet_supplied": False}
