"""Change the chemical model while keeping the solver and observable fixed."""
import json
from itertools import combinations

import numpy as np
from pyscf import ao2mo

from active import EV, _paired, _sectors, _spectrum, arrays, records
from common import require


def _rhf(h, g, offset, count):
    v = g[:count, :count, :count, :count]
    return (offset + 2*h[:count, :count].trace() + 2*np.einsum("iijj", v)
            - np.einsum("ijji", v))


def _nested(row, n):
    """Freeze the deepest occupied orbitals. Retain n occupied and n virtual."""
    one, two = arrays(row)
    count = row["active_electrons"]//2
    a = count-n
    require(0 <= a < count and len(one) == 2*count, "仅适用于等数目的占据和空轨道")
    select = slice(a, count+n)
    const = _rhf(one, two, row["ecore_Ha"], a)
    core = 2*np.einsum("pqii->pq", two[:, :, :a, :a])-np.einsum("piiq->pq", two[:, :a, :a, :])
    h = (one+core)[select, select]
    g = two[select, select, select, select]
    require(abs(_rhf(h, g, const, n)-_rhf(one, two, row["ecore_Ha"], count)) < 1e-8,
            "子空间回缩时闭壳层能量不守恒")
    sub = dict(name=row["name"], h1=h, eri_s8=ao2mo.restore(8, g, 2*n),
               active_electrons=2*n, ecore_Ha=const)
    if "dipole_au" in row:
        sub.update(dipole_au=np.asarray(row["dipole_au"])[:, select, select],
                   dipole_constant_au=np.zeros(3))
    return sub


def molybdenum(inputs, reference):
    rows = json.loads(inputs["M19.json"])["application"]
    paths = {}
    for method in ("frontier", "chemical"):
        block = [row for row in rows if row["selection"] == method]
        require([r["station"] for r in block] == ["RC", "TS", "PC"], "驻点次序不符")
        for n in ([2, 3, 4] if method == "frontier" else [4]):
            energies, weights, overlaps = [], [], []
            for row in block:
                parent = np.array(row["parent_overlap"])
                require(parent.shape == (31, 8) and
                        np.max(abs(parent.T @ parent-np.eye(8))) < 1e-8, "轨道投影不正交")
                if "adjacent_singular_values" in row:
                    overlaps.append(min(row["adjacent_singular_values"]))
                sub = _nested(row, n)
                require(abs(_rhf(*arrays(sub), sub["ecore_Ha"], n)-row["DF_RHF_Ha"]) < 1e-7,
                        "闭壳层能量与 AVAS 母空间不符")
                _, e, v, s2 = _sectors(sub, roots=12)
                ids = [np.flatnonzero(abs(s2-j) < 1e-7) for j in (0, 2)]
                require(all(len(t) for t in ids), "未找到单、三重态")
                energies.append([e[idx[0]] for idx in ids])
                weights.append(v[0, ids[0][0]]**2)
            s, t = np.asarray(energies).T
            envelope = np.minimum(s, t)
            path = (s[1:]-s[0])*627.509474
            lowest = (envelope[1:]-envelope[0])*627.509474
            paths[method+str(2*n)] = dict(
                singlet_Ha=s, triplet_Ha=t, triplet_minus_singlet_mHa=(t-s)*1000,
                singlet_kcal_mol=path, envelope_kcal_mol=lowest, change_kcal_mol=lowest-path,
                singlet_HF_weight=weights, min_adjacent_overlap_8o=min(overlaps))
    return dict(paths=paths, selection_shift_kcal_mol=(
        paths["chemical8"]["envelope_kcal_mol"]-paths["frontier8"]["envelope_kcal_mol"]))
def dyes(inputs, reference):
    rows = json.loads(inputs["B22.json"])["application"]
    require([x["candidate"] for x in rows] == list(range(1, 7)), "候选缺失")
    spectra = []
    for row in rows:
        require(abs(_rhf(*arrays(row), row["ecore_Ha"], 3)-row["RHF_Ha"]) < 1e-7,
                "母空间 RHF 重建错误")
        pair = []
        for n in (2, 3):
            data = _spectrum(_nested(row, n), 3)
            gaps = EV*(data["singlet_Ha"][1:]-data["singlet_Ha"][0])
            f = data["oscillator_strength"]
            bright = int(np.argmax(f))
            pair.append(dict(gaps_eV=gaps, f=f, brighter=bright+1, bright_gap_eV=gaps[bright]))
        spectra.append(pair)
    s1 = np.array([[x["gaps_eV"][0] for x in pair] for pair in spectra])
    bright = np.array([[x["bright_gap_eV"] for x in pair] for pair in spectra])
    changed = [i+1 for i, (a, b) in enumerate(spectra) if a["brighter"] != b["brighter"]]

    def rank(matrix):
        eligible, reversed_pairs = [], []
        for i, j in combinations(range(1, 6), 2):
            a, b = matrix[i]-matrix[j]
            if abs(b) > .1:
                eligible.append([i+1, j+1])
                if a*b <= 0:
                    reversed_pairs.append([i+1, j+1])
        residual = matrix[:, 0]-matrix[:, 1]
        return dict(eligible=eligible, compared=len(eligible), reversed=reversed_pairs,
                    worst_after_parent_eV=max(abs(residual[1:]-residual[0])),
                    largest_shift_eV=max(abs(residual[1:])))

    full = reference["singlet_Ha"]
    return dict(spectra=spectra, order=["CAS4", "CAS6"], changed_bright_roots=changed,
                parent_DF_shift_eV=s1[0, 0]-(full[1]-full[0])*EV,
                S1=rank(s1), bright=rank(bright))
def _ozone_singlet(row):
    from pyscf import fci
    h, g = arrays(row)
    solver = fci.direct_spin0.FCI()
    solver.verbose = 0
    solver.max_cycle = 180
    solver.max_space = 30
    solver.conv_tol = 1e-13
    solver.conv_tol_residual = 2e-8
    solver.lindep = 1e-18
    e, ci = solver.kernel(h, g, 12, 18)
    h2 = fci.direct_spin1.absorb_h1e(h, g, 12, 18, .5)
    residual = np.linalg.norm(fci.direct_spin1.contract_2e(h2, ci, 12, 18)-ci*e)
    s2 = fci.spin_op.spin_square0(ci, 12, 18)[0]
    require(solver.converged and residual < 1e-7 and abs(s2) < 1e-7,
            f"未获得收敛的单重态 {solver.converged}, r={residual}, S²={s2}")
    return e+row["ecore_Ha"], residual


def ozone(inputs, reference):
    anchor = records(inputs)[0]
    rows = json.loads(inputs["M20.json"])["application"]
    require(rows[0]["integrals_from"] == "records[0]", "缺原角积分")
    rows[0] = {**anchor, **rows[0]}
    methods = ["RHF", "paired", "CASCI"]
    rel, values, overlaps = {}, [], []
    for mode in ("cage", "free", "ghost"):
        results = []
        for row in rows:
            if row["environment"] != mode:
                continue
            coords = np.array(row["oxygen_A"])
            require(abs(coords-np.array(rows[len(results)]["oxygen_A"])).max() < 1e-9,
                    "两套几何没有对齐")
            a, b = coords[[0, 2]]-coords[1]
            angle = np.rad2deg(np.arccos((a @ b)/np.linalg.norm(a)/np.linalg.norm(b)))
            require(abs(angle-row["angle_deg"]) < 1e-7, "角度不符")
            if results:
                overlaps.append(min(row["adjacent_overlap_singular_values"]))
            hf = _rhf(*arrays(row), row["ecore_Ha"], 9)
            require(abs(hf-row["RHF_Ha"]) < 1e-7, "DF-RHF 能量不符")
            pair = _paired(row)["paired_Ha"]
            exact, residual = _ozone_singlet(row)
            require(exact <= pair+1e-7 and pair <= hf+1e-7, "变分界限不符")
            results.append([hf, pair, exact])
            values.append(dict(name=row["name"], angle_deg=angle, residual_Ha=residual,
                               energies_Ha=results[-1]))
        energies = np.array(results)
        require(energies.shape == (4, 3), "构型不全")
        rel[mode] = (energies[1:]-energies[0])*627.509474
    require(abs(values[0]["energies_Ha"][1]-reference["paired_Ha"]) < 1e-8, "原角配对能量不符")
    delta = rel["cage"]-rel["free"]
    shift = rel["free"]-rel["ghost"]
    return dict(methods=methods, points=values, min_adjacent_overlap=min(overlaps),
                single_kcal_mol=rel, double_kcal_mol=delta, ghost_kcal_mol=delta+shift,
                basis_shift_kcal_mol=shift, pair_error_kcal_mol=delta[:, 1]-delta[:, 2])
def _bridge_state(frame, delta, anchor=None):
    """Central wavefunction in an occupied/virtual Procrustes-aligned orbital gauge."""
    from pyscf import fci, gto, mcscf, scf
    xyz = np.array([atom[1:] for atom in frame["geometry_A"]])
    direction = xyz[3]-xyz[1]
    xyz[0] += delta*direction/np.linalg.norm(direction)
    mol = gto.M(atom=[(a[0], p) for a, p in zip(frame["geometry_A"], xyz, strict=True)],
                unit="Angstrom", charge=-1, basis="sto-3g", spin=0, verbose=0)
    mf = scf.RHF(mol)
    mf.max_cycle = 90
    mf.conv_tol = 1e-10
    mf.kernel()
    require(mf.converged, "质子桥未收敛")
    cas = mcscf.CASCI(mf, 6, 6)
    c = mf.mo_coeff.copy()
    active = c[:, cas.ncore:cas.ncore+6]
    require(cas.ncore == 7, "冻结空间不符")
    minimum = 1.
    if anchor:
        overlaps = anchor[1].T @ gto.intor_cross("int1e_ovlp", anchor[0], mol) @ active
        for part in (slice(0, 3), slice(3, 6)):
            left, sv, right = np.linalg.svd(overlaps[part, part])
            active[:, part] = active[:, part] @ right.T @ left.T
            minimum = min(minimum, min(sv))
    h, core = cas.get_h1eff(c)
    g = cas.get_h2eff(c)
    e, ci = fci.direct_spin0.kernel(h, g, 6, 6, tol=1e-12)
    h2 = fci.direct_spin1.absorb_h1e(h, g, 6, 6, .5)
    action = lambda x: fci.direct_spin1.contract_2e(h2, x, 6, 6)
    require(abs(fci.spin_op.spin_square0(ci, 6, 6)[0]) < 1e-8 and
            np.linalg.norm(action(ci)-ci*e) < 2e-7, "质子桥根不符")
    if anchor is None:
        return mol, active, ci, e+core
    frozen = np.vdot(anchor[2], action(anchor[2])).real
    require(frozen+1e-8 >= e, "中心态变分检查失败")
    return np.array([e+core, frozen+core]), minimum


def bridge(inputs, reference):
    frames = []
    for frame, ref in zip(records(inputs), reference["frames"], strict=True):
        anchor = _bridge_state(frame, 0)
        require(abs(anchor[3]-ref["singlet_Ha"][0]) < 1e-6, "原始坐标中心能量不符")
        rows = []
        for d in (.01, .005):
            plus, right = _bridge_state(frame, d, anchor)
            minus, left = _bridge_state(frame, -d, anchor)
            full, reuse = -(plus-minus)/(2*d)
            rows.append(dict(step_A=d, optimized_Ha_A=full, reuse_Ha_A=reuse,
                             bias_mHa_A=1e3*(reuse-full), smallest_overlap=min(right, left)))
        frames.append(rows)
    error = np.array([[x["bias_mHa_A"] for x in pair] for pair in frames])
    rms = np.sqrt((error**2).mean(axis=0))
    return dict(frames=frames, rms_mHa_A=rms, worst_frame=int(abs(error[:, 1]).argmax()+1),
                peak_error_mHa_A=max(abs(error[:, 1])),
                min_overlap=min(x["smallest_overlap"] for pair in frames for x in pair))
def dipole(inputs, reference):
    """The field derivative is within a frozen projection. Track spin explicitly."""
    from active import _density
    points = []
    for row, ref in zip(records(inputs), reference, strict=True):
        n, m = len(row["h1"]), row["active_electrons"]//2
        op = np.array(row["dipole_au"])[2]
        offset = row["dipole_constant_au"][2]
        _, e, v, spin = _sectors(row)
        gs = v[:, 0].reshape(int(np.sqrt(len(v))), -1)
        unrestricted = np.trace(op @ _density(gs, gs, n, m))+offset
        target = ref["lowest_singlet_mu_au"][2]
        estimates = []
        for step in (.001, .0005):
            energies = []
            for field in (-step, step):
                _, levels, _, s2 = _sectors(row, shifted=-field*op)
                energies.append(min(levels[abs(s2) < 1e-7])-field*offset)
            estimates.append((energies[0]-energies[1])/(2*step))
        points.append(dict(name=row["name"], ground_S2=spin[0], ground_z_au=unrestricted,
                           singlet_z_au=target, field_z_au=estimates,
                           shift_eV=(ref["singlet_Ha"][0]-e[0])*EV,
                           field_error_au=abs(np.array(estimates)-target)))
    return dict(points=points, max_field_error_au=np.max([p["field_error_au"] for p in points], axis=0),
                max_root_change_au=max(abs(p["singlet_z_au"]-p["ground_z_au"]) for p in points))
