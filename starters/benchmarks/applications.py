"""Postprocess explicitly attributed numerical data, separate from synthetic controls."""
import json
import math
from collections import Counter

import numpy as np
from scipy.constants import physical_constants
from scipy.special import logsumexp

from common import require


def _table(inputs, k):
    return json.loads(inputs[k+".json"])["paper_rows"]


def rates(inputs, _):
    """Charge-transfer parameter swap on the same published frames. No MM sampling."""
    table = _table(inputs, "B33")
    a = np.array(table["values"])
    frame, g1, lam1, w, square, g0, lam0 = a.T
    require(len(frame) == 20 and np.all(np.diff(frame) > 0) and min(lam0.min(), lam1.min()) > 0,
            "帧或重组能错误")
    require(np.max(abs(w**2/square-1)) < 1e-5, "耦合与发表的平方不符")
    hbar = physical_constants["reduced Planck constant in eV s"][0]

    def evaluate(g, lam, v, temp):
        kbt = temp * physical_constants["Boltzmann constant in eV/K"][0]
        pref = 2*math.pi/hbar
        log_k = (np.log(pref)+2*np.log(np.abs(v))-.5*np.log(4*np.pi*lam*kbt)
                 -(g+lam)**2/(4*lam*kbt))
        direct = (pref*v**2/np.sqrt(4*np.pi*lam*kbt))*np.exp(-((g+lam)/2)**2/(lam*kbt))
        require(np.max(abs(np.exp(log_k)/direct-1)) < 1e-11, "对数与直接速率不一致")
        return log_k

    def pair(temp):
        idx = np.flatnonzero(frame == 2071)[0]
        return [np.exp(evaluate(g[idx], l[idx], w[idx], temp)) for g, l in ((g1, lam1), (g0, lam0))]

    control = pair(300.)
    print_err = np.max(abs(np.array(control)/np.array(table["s7_rates_per_s_2071"])-1))
    require(print_err < 1e-5, "附表 S7 回算超出舍入误差")
    reference = evaluate(g0, lam0, w, 298.)
    agg = []
    for method, g, lam in [("ROUCCSD", g0, lam0), ("HEA_dG", g1, lam0),
                           ("HEA_lambda", g0, lam1), ("HEA_both", g1, lam1)]:
        log_k = evaluate(g, lam, w, 298.)
        test = log_k[5:]
        diff = test-reference[5:]
        combined = np.exp(evaluate(g[5:].mean(), lam[5:].mean(), np.sqrt(np.mean(w[5:]**2)), 298.))
        agg.append({"parameters": method, "RMSE_decades": np.sqrt(np.mean(diff**2))/np.log(10),
                    "geometric_ratio": np.exp(diff.mean()),
                    "arithmetic_per_s": np.exp(test).mean(), "mean_parameters_per_s": combined,
                    "mean_rate_over_plug_in": np.exp(test).mean()/combined,
                    "log10_per_s_all_frames": log_k/np.log(10)})
    return {"comparison_298K_last_15": agg, "frame_2071_per_s_300K": control,
            "frame_2071_per_s_298K": pair(298.), "max_relative_error_S7_at_300K": print_err}


def vacancies(inputs, _):
    """Two triplet labels. Vertical excitation energies don't encode oscillator strengths."""
    table = _table(inputs, "M09")
    energies = {(system, scheme): np.array([a, e]) for system, scheme, a, e in table["values"]}
    out = {}
    for site in ("SiV0", "GeV0"):
        edc, hf = [energies[site, label] for label in ("EDC@G0W0", "HFDC")]
        delta = np.diff([edc, hf], axis=1).ravel()*1000
        # Folded spectrum with the EDC Eu prior and HFDC endpoints.
        distances = abs(hf-edc[1])*1000
        margin = distances[0]-distances[1]
        # Two rounded 0.001 eV entries give a +/-1 meV worst-case interval for their difference.
        out[site] = {"Eu_minus_A2u_meV": delta,
                     "folded_squared_meV2": distances**2,
                     "folded_Eu_margin_meV": margin,
                     "prior_resolves_Eu": bool(margin > 2+1e-9),
                     "resolved_opposite_signs": bool(delta[0]*delta[1] < 0 and min(abs(delta)) > 1+1e-10),
                     "max_change_eV": abs(edc-hf).max(),
                     "Eu_interval_meV": [[round(x-1, 6), round(x+1, 6)] for x in delta]}
    out["Ge_minus_Si_Eu_eV"] = [energies["GeV0", s][1]-energies["SiV0", s][1]
                                for s in ("EDC@G0W0", "HFDC")]
    return out


def salt(inputs, _):
    """Only matched configurations. A null reference does not enter a paired statistic."""
    raw = _table(inputs, "M11")["values"]
    require([r[0] for r in raw] == list(range(1, 10)), "构象缺失")
    pairs = {}
    for label, i, j in (("embedded_minus_molecular_CCSD", 2, 1), ("extSQD_minus_TCI", 3, 4)):
        vals = [None if a[i] is None or a[j] is None else round(a[i]-a[j], 8) for a in raw]
        obs = np.array([v for v in vals if v is not None])
        pairs[label] = {"pairs": len(obs), "per_geometry_kcal_mol": vals,
                        "number_within_1_kcal_mol": int(np.sum(abs(obs) <= 1)),
                        "MAE_kcal_mol": abs(obs).mean(), "min_signed_kcal_mol": obs.min(),
                        "max_signed_kcal_mol": obs.max()}
    require(pairs["embedded_minus_molecular_CCSD"]["pairs"] == 8, "未收敛行被错误纳入")
    return pairs


def iron(inputs, _):
    """Two electronic-energy panels. The common reference cancels in differences."""
    table = json.loads(inputs["M13.json"])["paper_subset"]
    matrices = []
    for group, size in zip(table["groups"], (40, 27), strict=True):
        ts = group["structures"]
        require(len({r["ts"] for r in ts}) == size == len(ts), "构型条数错误")
        for r in ts:
            require(Counter(a[0] for a in r["atoms"]) == dict(C=10, H=22, N=2, P=2, Fe=1, O=2)
                    and r["thermal"] is None, "组成或热校正状态与预期不符")
        matrices.append(np.array([[r["dft"], r["ccsd_t"]] for r in ts]))
    factor = physical_constants["Hartree energy"][0]*physical_constants["Avogadro constant"][0]/4184
    # Subtract one common numerical offset per electronic method for both groups.
    a, b = [(m-matrices[0][0])*factor for m in matrices]
    rt = 8.314462618*298/4184
    shifts = (a[:, 1]-a[:, 0])[:, None]-(b[:, 1]-b[:, 0])[None, :]
    idx = (np.argmin(a[:, 0]), np.argmin(b[:, 0]))
    data = {}
    for name, fn in (("minimum", lambda v: v.min(0)),
                     ("soft_minimum", lambda v: -rt*logsumexp(-v/rt, axis=0))):
        low, truth = fn(a)-fn(b)
        error = low+shifts-truth
        direct = fn(a[:, 0]+a[idx[0], 1]-a[idx[0], 0])-fn(b[:, 0]+b[idx[1], 1]-b[idx[1], 0])
        require(abs(direct-truth-error[idx]) < 1e-8, "锚点统一平移未回代")
        data[name] = {"low_difference_kcal_mol": low, "target_difference_kcal_mol": truth,
                      "lowest_anchor_error_kcal_mol": error[idx], "pairs": error.size,
                      "worst_abs_error_kcal_mol": np.max(abs(error)),
                      "median_abs_error_kcal_mol": np.median(abs(error)),
                      "within_0.3": int((abs(error) <= .3).sum())}
    data["lowest_anchor_ids"] = [table["groups"][j]["structures"][i]["ts"] for j, i in enumerate(idx)]
    return data
def oxygen(inputs, _):
    """Derived 51-atom cluster. Resolve one core hole and retain Cartesian interference."""
    example = json.loads(inputs["M05.json"])
    row = example["molecular_control"]["records"][0]
    atoms = row["geometry_A"]
    xyz = np.array([a[1:] for a in atoms])
    require(Counter(r[0] for r in atoms) == dict(Li=4, Mn=2, O=19, H=26)
            and np.max(abs(np.linalg.norm(xyz[row["O_index_for_H"]]-xyz[25:], axis=1)-.97)) < 1e-8,
            "簇组成或氢封端不符")
    tag, init, final, s2, edge, pole, cart = _core_lines(row)
    config = example["records"][0]
    q = np.array(config["directions"])
    eta = config["eta_Ha"]
    x = np.linspace(-.5, -.5+config["cutoff_Ha"], 3281)
    strength = (q @ cart)**2
    require(np.array_equal((-q @ cart)**2, strength), "反向动量谱不等价")
    kernel = eta/np.pi/((x[:, None]-pole)**2+eta**2)
    spec = strength @ kernel.T
    area = np.trapz(spec, x)
    analytic = strength @ ((np.arctan((x[-1]-pole)/eta)-np.arctan((x[0]-pole)/eta))/np.pi)
    require(min(area) > 0 and max(abs(area/analytic-1)) < 2e-6, "展宽谱积分不符")
    norm = spec/area[:, None]
    no_cross = (q**2 @ cart**2) @ kernel.T
    results = []
    # An ideal time record is exact for this finite matrix. Truncation can create negative lobes.
    for steps in (87, 348, 1392):
        dt = .096
        time = dt*np.arange(steps+1)
        z = (strength @ np.exp(-1j*np.outer(pole, time)))*np.exp(-eta*time)
        z[:, [0, -1]] *= .5
        measured = np.concatenate([(z @ np.exp(1j*np.outer(time, block))).real
                                   for block in np.array_split(x, 16)], axis=1)*dt/math.pi
        mass = np.trapz(measured, x)
        require(min(mass) > 0, "有限时窗总谱权不为正")
        signed = measured/mass[:, None]
        results.append({"steps": steps, "half_L1": np.trapz(abs(signed-norm), x)/2,
                        "negative_fraction": np.trapz(np.maximum(-signed, 0.), x),
                        "area_relative_error": abs(mass/area-1)})
    return {"S2_initial": s2, "dimension_M0": len(tag), "CVS_dimensions": [len(init), len(final)],
            "lowest_core_gap_Ha": edge, "area": area, "TV_vs_first": np.trapz(abs(norm-norm[0]), x)/2,
            "omitting_cross_terms_relative_error": np.trapz(no_cross, x)/area-1, "time_series": results}


def _core_lines(row):
    from active import _hamiltonian, _strings, _ladder, _units, arrays
    from scipy.linalg import eigh
    from pyscf import fci

    one, eri = arrays(row)
    words = np.array(_strings(7, 4))
    tag = ((words[:, None] & 1)+(words[None, :] & 1)).ravel()
    init, final = (np.flatnonzero(tag == i) for i in (2, 1))
    require(len(init) == 400 and len(final) == 600
            and np.array_equal(tag, row["core_count_alpha_major"]), "CVS 掩码不符")
    h = _hamiltonian(one, eri, 4, 4)
    probe = np.random.default_rng(143).normal(size=len(tag))
    h2 = fci.direct_spin1.absorb_h1e(one, eri, 7, (4, 4), .5)
    cross = fci.direct_spin1.contract_2e(h2, probe, 7, (4, 4))
    require(abs(h @ probe-cross.ravel()).max() < 1e-8, "核心投影前矩阵不符")
    e, v = eigh(h[init][:, init].toarray(), subset_by_index=[0, 1])
    require(e[1]-e[0] > 1e-9, "初态简并，需要处理整个简并空间")
    gs = np.zeros(len(tag))
    gs[init] = v[:, 0]
    s2 = np.linalg.norm(_ladder(7, 4, 4) @ gs)**2
    transition, states = eigh(h[final][:, final].toarray())
    edge = transition[0]-e[0]
    pole = transition-transition[0]
    dip = np.array(row["length_au"])
    vec = gs.reshape(35, 35)
    rays = []
    for element in dip:
        part = (element.ravel() @ _units(7, 4)).reshape(35, 35)
        rays.append((part @ vec+vec @ part.T).ravel()[final])
    cart = np.asarray(rays) @ states
    require(np.max(abs(cart @ cart.T-np.asarray(rays) @ np.asarray(rays).T)) < 1e-10, "跃迁强度不守恒")
    return tag, init, final, s2, edge, pole, cart
def core_window(inputs):
    """Project a 22e18o input into its nested 8e7o sector, then test a fixed window."""
    from active import EV, arrays, _strings
    from pyscf import ao2mo
    from transport import _window

    target = json.loads(inputs["M04.json"])["records"][0]
    h, g = arrays(target)
    n = target["core_orbital_zero_based"]
    selected = target["nested_zero_based"]
    require(len(h) == 18 and n == 7 and selected == list(range(7, 14))
            and target["active_electrons"] == 22, "母空间和子空间不匹配")

    def closed_shell(one, eri, k):
        return (2*np.trace(one[:k, :k])+2*np.einsum("iijj", eri[:k, :k, :k, :k])
                -np.einsum("ijij", eri[:k, :k, :k, :k]))

    freeze = target["ecore_Ha"]+closed_shell(h, g, n)
    h = h+2*np.einsum("pqii->pq", g[:, :, :n, :n])-np.einsum("piiq->pq", g[:, :n, :n, :])
    h = h[np.ix_(selected, selected)]
    g = g[np.ix_(*([selected]*4))]
    require(abs(freeze+closed_shell(h, g, 4)-target["SCF_Ha"]) < 1e-6, "二次冻结后参考常数不闭合")
    dip = np.array(target["length_au"])[:, selected][:, :, selected]
    count = [(i & 1)+(j & 1) for i in _strings(7, 4) for j in _strings(7, 4)]
    row = {"h1": h, "eri_s8": ao2mo.restore(8, g, 7), "length_au": dip, "core_count_alpha_major": count}
    _, _, _, s2, _, pole, cart = _core_lines(row)
    strength = np.sum(cart*cart, axis=0)
    weights = strength/strength.sum()
    energy = EV*(pole-pole[np.argmax(weights)])
    checks = []
    for eta in (.2, .4):
        time, kernel, _, leak, _ = _window(eta, 0)
        aligned = None
        for drift in (0., .1):
            v = energy-drift
            area = weights @ ((np.arctan((-.8-v)/eta)-np.arctan((-1.6-v)/eta))/np.pi)-leak
            if aligned is None:
                aligned = area
            corr = np.exp(-1j*np.outer(time, v)) @ weights
            grid = (kernel @ corr).real-leak
            checks.append({"eta_eV": eta, "drift_eV": drift, "window_area_minus_pure_peak": area,
                           "drift_bias": area-aligned, "ideal_time_grid_bias": grid-area})
    return {"dimension_22e18o_M0": math.comb(18, 11)**2, "S2_8e7o_initial": s2,
            "largest_line_weight": weights.max(), "windows": checks}
