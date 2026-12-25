"""Fixed-geometry references and measurement diagnostics. Energies are in hartree."""
from collections import Counter, defaultdict
from itertools import combinations, product
import io
import json
import math
import re
import subprocess
from zipfile import ZipFile

import numpy as np
from scipy.sparse.linalg import eigsh

from common import file_buffer, require


def c01(inputs):
    """Regenerate geometric hypotheses from the SI, without distributing its coordinates."""
    from pyscf import fci, gto, mcscf, scf

    text = subprocess.run(
        ["pdftotext", "-layout", "-f", "3", "-l", "4", "-", "-"],
        input=file_buffer(inputs).read(), capture_output=True, check=True, timeout=30,
    ).stdout.decode("utf-8")
    coord = r"([-+]?\d+\.\d+)"
    matches = re.findall(r"(?m)^\s*(LI[14]|O[2356])\s+" + r"\s+".join([coord] * 3), text)
    require([row[0] for row in matches] == ["LI1", "O2", "O3", "LI4", "O5", "O6"] * 3,
            "没有找到 SI 中按 R、TS、P 排列的 18 行坐标")
    r, ts, p = np.array([row[1:] for row in matches], float).reshape(3, 6, 3)
    require(np.array_equal(ts[1], ts[2]) and ts[2, 2] == 0.7057588373, "TS 输入与已知重合点不符")
    candidate = ts.copy()
    candidate[2, 2] *= -1
    geometries = {"R": r, "P": p, "TS*": candidate}
    for offset in (-0.02, 0.02):
        shifted = candidate.copy()
        shifted[2, 2] += offset
        geometries[f"TS*{offset:+.2f}"] = shifted
    energies = {}
    for name, xyz in geometries.items():
        mol = gto.M(atom=list(zip(("Li", "O", "O", "Li", "O", "O"), xyz)),
                    unit="Angstrom", basis="6-311++g(d,p)", spin=0, charge=0, verbose=0)
        mf = scf.RHF(mol).run(conv_tol=1e-11, max_cycle=120)
        require(mf.converged and mol.nelectron == 38, f"{name} 的 RHF 未收敛或电子数错误")
        row = {}
        for orbitals in ([18, 19], [12, 19], [12, 18, 19]):
            calc = mcscf.CASCI(mf, len(orbitals), 2 * (len(orbitals) - 1))
            calc.fcisolver = fci.direct_spin0.FCI(mol)
            active = calc.sort_mo(orbitals, base=0)
            energy = calc.kernel(active)[0]
            spin2 = calc.fcisolver.spin_square(calc.ci, calc.ncas, calc.nelecas)[0]
            require(calc.converged and abs(spin2) < 1e-7, f"{name} 的 CASCI 根或自旋需要核查")
            row[",".join(map(str, orbitals))] = energy
        energies[name] = row
    delta = {name: {k: v - energies["R"][k] for k, v in row.items()} for name, row in energies.items()}
    printed = {"18,19": -314.192613, "12,19": -314.247749, "12,18,19": -314.249582}
    return {"O2_O3_A": float(np.linalg.norm(candidate[1] - candidate[2])),
            "TS_star_minus_SI_microHa": {k: 1e6 * (energies["TS*"][k] - v) for k, v in printed.items()},
            "canonical_zero_based_CASCI_Ha": energies, "relative_to_R_Ha": delta,
            "TS_verified_by_frequencies_or_IRC": False}


def b02(inputs):
    """A grid-resolution diagnostic from the recorded eigenvalues, not a fresh FCI run."""
    manifest = json.loads(inputs["input.json"])
    models = {}
    for name, meta in manifest["members"].items():
        system, model = name.split("/")[2], name.split("/")[-1][0]
        models[system, model] = meta["reference_Ha"]
    results = {}
    for ligand in ("water", "oxo"):
        a, b = models[ligand, "A"], models[ligand, "B"]
        pair = min(combinations(sorted(b), 2), key=lambda ij: abs(b[ij[1]] - b[ij[0]]))
        i, j = pair
        gap = b[j] - b[i]
        # Fixed 1-Ha windows with integer origins. Half-bin error per root at the modal outcome.
        origin = math.floor(min(b.values()))
        require(max(b.values()) < origin + 1, "能窗折叠")
        grids = []
        for bits in (8, 12, 16, 20, 24):
            scale = 2 ** bits
            modes, probabilities = [], []
            for spin in pair:
                z = (b[spin] - origin) * scale
                m = round(z)
                require(0 <= m < scale, "众数落在折叠点")
                modes.append(m)
                probabilities.append((np.sinc(z - m) / np.sinc((z - m) / scale)) ** 2)
            grids.append({"bits": bits, "modal_gap_Ha": (modes[1] - modes[0]) / scale,
                          "joint_modal_probability_pure_eigenstates": math.prod(probabilities),
                          "evolution_calls_two_roots": 2 * (scale - 1)})
        results[ligand] = {"pair_2S": pair, "B_gap_Ha": gap, "A_gap_same_labels_Ha": a[j] - a[i],
                           "origin_Ha": origin, "modal_10pct_grid_bound_bits": math.ceil(-math.log2(0.1 * abs(gap))),
                           "grids": grids}
    return results


def f17(inputs):
    """Independently build the inner block in an ordered spin-orbital determinant basis."""
    with ZipFile(file_buffer(inputs)) as archive:
        def integrals(name):
            path, = [f for f in archive.namelist() if f.endswith("/data/" + name)]
            for line in archive.read(path).decode("ascii").splitlines():
                *indices, value = line.split()
                yield tuple(int(i) - 1 for i in indices), float(value)

        h, g = np.zeros((6, 6)), np.zeros((6, 6, 6, 6))
        for (i, j), v in integrals("1el_ints"):
            h[i, j] = h[j, i] = v
        for (i, j, k, l), v in integrals("2el_ints"):
            for a, b in ((i, j), (j, i)):
                for c, d in ((k, l), (l, k)):
                    g[a, b, c, d] = g[c, d, a, b] = v

    # Original orbital order, zero-based: target 0 and 3, continuum 1 and 4.
    # M=-1/2, B1u, with at most one electron in the continuum. Spin projection
    # removes the quartet from the six determinants including the three open shells.
    active = (0, 1, 2, 3, 6, 7, 9)
    dets = [x for x in combinations(active, 3) if sum(i % 2 for i in x) == 2
            and sum(i >= 6 for i in x) % 2 == 1 and sum(i in (2, 3, 9) for i in x) <= 1]
    require(len(dets) == 6, "内区行列式数不符")
    # Slater-Condon via deletion minors. Two-body integral convention (pq|rs).
    mat = np.eye(6) * 0.7137539936876182
    for a, left in enumerate(dets):
        for b, right in enumerate(dets):
            for i, p in enumerate(left):
                for j, q in enumerate(right):
                    sign = (-1) ** (i + j)
                    if p % 2 == q % 2 and left[:i] + left[i+1:] == right[:j] + right[j+1:]:
                        mat[a, b] += sign * h[p // 2, q // 2]
                    if p == q:  # spectator
                        x, y = left[:i] + left[i+1:]
                        z, w = right[:j] + right[j+1:]
                        for r, s, parity in ((z, w, 1), (w, z, -1)):
                            if x % 2 == r % 2 and y % 2 == s % 2:
                                mat[a, b] += sign * parity * g[x // 2, r // 2, y // 2, s // 2]
    quartet = np.array([len({i // 2 for i in x}) == 3 for x in dets], float)
    quartet /= np.linalg.norm(quartet)
    projector = np.eye(6) - np.outer(quartet, quartet)
    require(np.linalg.norm(projector @ mat @ quartet) < 1e-10, "多重态混合")
    basis = np.linalg.eigh(projector)[1][:, 1:]
    values, vectors = np.linalg.eigh(basis.T @ mat @ basis)
    probe = dets.index((0, 1, 9))
    weights = np.square((basis @ vectors)[probe])
    require(abs(sum(weights) - 1) < 1e-12, "谱重不完整")
    return {"energies_Ha": values, "probe_spin_orbitals_zero_based": dets[probe],
            "spectral_weights": weights, "residual": np.linalg.norm(mat @ basis @ vectors - (basis @ vectors) * values)}


def _selected_operators(bits, h, g):
    """Spin-conserving Slater-Condon contractions in a selected half-string space."""
    n, d = len(h), len(bits)
    one_minus, two_minus = defaultdict(list), defaultdict(list)
    for a, word in enumerate(bits):
        occupied = [p for p in range(n) if (word >> p) & 1]
        for i, p in enumerate(occupied):
            one_minus[word ^ (1 << p)].append((a, p, (-1) ** i))
            for j in range(i):
                q = occupied[j]
                two_minus[word ^ (1 << p) ^ (1 << q)].append((a, q, p, (-1) ** (i + j - 1)))
    # Group by the spectator determinant. This includes exchanges via states
    # outside the selected set, unlike multiplying projected spin generators.
    e = np.zeros((d, d, n, n))
    for group in one_minus.values():
        for (a, p, x), (b, q, y) in product(group, repeat=2):
            e[a, b, p, q] = x * y
    same = np.einsum("ijpq,pq->ij", e, h)
    for group in two_minus.values():
        for (a, p, r, x), (b, q, s, y) in product(group, repeat=2):
            same[a, b] += x * y * (g[p, q, r, s] - g[p, s, r, q])
    rows, cols = np.nonzero(e.any(axis=(2, 3)))
    packed = e[rows, cols].reshape(len(rows), -1)
    idx = (rows[:, None] * d + rows, cols[:, None] * d + cols)
    ham = np.kron(same, np.eye(d)) + np.kron(np.eye(d), same)
    ham[idx] += packed @ g.reshape(n*n, n*n) @ packed.T
    spin = np.eye(d*d) * bits[0].bit_count()
    spin[idx] -= packed @ e[cols, rows].reshape(len(rows), -1).T
    require(np.allclose(ham, ham.T, atol=1e-10, rtol=0) and np.allclose(spin, spin.T), "投影矩阵非对称")
    return ham, spin


def b04(inputs):
    """Run 18 fixed subspace solves. The saved samples came from a classical MPS."""
    manifest = json.loads(inputs["input.json"])
    h, g = (np.load(io.BytesIO(inputs[name]), allow_pickle=False) for name in sorted(inputs)
            if name.endswith(".npy"))
    hist = [Counter(), Counter()]
    count = unique = 0
    for hexdigits, multiplicity in manifest["counts_hex"].items():
        word = int(hexdigits, 16)
        halves = (word & (2**20 - 1), word >> 20)
        if all(x.bit_count() == 15 for x in halves):
            count += multiplicity
            unique += 1
            for x in halves:
                hist[0][x] += multiplicity
                hist[1][x] += 1
    require((count, unique) == (4033, 3967), "样本数不符")
    ref = 2**15 - 1
    results = []
    for d in (24, 48):
        pools = {"HF": manifest["hf_first_order"][str(d)]}
        for name, weights in zip(("frequency", "unique"), hist):
            best = sorted(weights.keys() - {ref}, key=lambda x: (-weights[x], x))
            pools[name] = [ref] + best[:d-1]
        for name, bits in pools.items():
            ham, spin = _selected_operators(bits, h, g)
            require(abs(ham[0, 0] + 116.2058161097) < 1e-8, "HF 能量校验失败")
            for penalty in (0.0, 0.01, 0.1):
                mat = ham + penalty * spin
                start = np.random.default_rng(631).normal(size=d*d)
                values, vectors = eigsh(mat, k=1, which="SA", v0=start, tol=1e-12)
                psi = vectors[:, 0]
                hpsi = ham @ psi
                energy = psi @ hpsi
                residual = np.linalg.norm(mat @ psi - values[0] * psi)
                require(residual < 1e-7, "受罚本征残差不合格")
                results.append({"D": d, "pool": name, "penalty_Ha": penalty, "energy_Ha": energy,
                                "spin_squared": psi @ spin @ psi, "penalty_residual_Ha": residual,
                                "projected_H_residual_Ha": np.linalg.norm(hpsi - energy * psi)})
    return {"valid_shots": count, "unique_valid_words": unique, "rows": results}


def _water_point(angle, distance, gradients):
    """The last H moves radially in the molecular plane. No frozen core."""
    from pyscf import fci, gto, mcscf, scf
    from pyscf.data.nist import BOHR, HARTREE2EV

    theta = math.radians(angle)
    unit = np.array([math.cos(theta), math.sin(theta), 0.])
    mol = gto.M(atom=[("O", (0, 0, 0)), ("H", (.96, 0, 0)), ("H", distance * unit)],
                unit="Angstrom", basis="sto-3g", verbose=0)
    mf = scf.RHF(mol).run(conv_tol=1e-13)
    require(mf.converged and mol.nao_nr() == 7, "水单体 RHF 未收敛或基组不符")
    cas = mcscf.CASCI(mf, 7, 10)
    cas.fcisolver = fci.direct_spin0.FCI(mol)
    cas.fcisolver.conv_tol = 1e-13
    cas.kernel()
    require(cas.converged and cas.e_tot < mf.e_tot, "水单体全 CI 检验失败")
    energies = np.array([mf.e_tot, cas.e_tot])
    if not gradients:
        return energies
    forces = -np.array([m.nuc_grad_method().kernel() for m in (mf, cas)]) * HARTREE2EV / BOHR
    residual = np.max(abs(forces.sum(axis=1)))
    require(residual < 1e-6, "水单体总受力不为零")
    return energies, forces[:, 2] @ unit, residual


def _water_controls(rows):
    """Twelve fixed centers. Extrapolate only the correction, never the FCI labels."""
    from pyscf.data.nist import HARTREE2EV
    from scipy.interpolate import CubicHermiteSpline, CubicSpline

    ref = rows[120]
    grid = np.array([point["r_A"] for point in ref])
    angles = np.cos(np.deg2rad([90, 100, 110]))
    target = math.cos(math.radians(120))
    weights = [math.prod((target-x)/(a-x) for x in angles if x != a) for a in angles]
    fit = [rows[angle][::4] for angle in (90, 100, 110)]
    # Quadratic interpolation in cos(theta) commutes with radial interpolation.
    de = np.dot(weights, [[np.diff(p["E_Ha"])[0] for p in curve] for curve in fit])
    df = np.dot(weights, [[np.diff(p["Fr_eV_per_A"])[0] for p in curve] for curve in fit])
    x = grid[::4]
    energy_only = CubicSpline(x, de)
    with_force = CubicHermiteSpline(x, de, -df/HARTREE2EV)
    zero = int(np.flatnonzero(grid == .95)[0])
    controls = {}
    for name, spline in (("RHF", None), ("energy", energy_only), ("energy_and_force", with_force)):
        err_e = np.array([p["E_Ha"][0] - p["E_Ha"][1] for p in ref])
        err_f = np.array([p["Fr_eV_per_A"][0] - p["Fr_eV_per_A"][1] for p in ref])
        if spline is not None:
            err_e += spline(grid)
            err_f -= HARTREE2EV * spline(grid, 1)
        controls[name] = {"relative_MAE_kcal_per_mol": 627.509474 * np.mean(abs(err_e - err_e[zero])),
                          "radial_RMSE_eV_per_A": np.sqrt(np.mean(err_f**2))}
    return controls


def c16(_):
    """Public offline labels. The 120-degree curve never contributes to the fit."""
    from pyscf.data.nist import HARTREE2EV

    rows = {}
    for angle in (90, 100, 110, 120):
        rows[angle] = []
        for i in range(13):
            r = (80 + 5*i) / 100
            energies, radial, residual = _water_point(angle, r, True)
            errors = []
            for delta in (.001, .0005):
                fd = (_water_point(angle, r-delta, False) - _water_point(angle, r+delta, False))
                errors.append(HARTREE2EV * fd / (2*delta) - radial)
            require(max(abs(errors[1])) < .0001, "解析径向力与中心差分不符")
            rows[angle].append({"r_A": r, "E_Ha": energies, "Fr_eV_per_A": radial,
                                "net_force_max_component_eV_per_A": residual,
                                "FD_minus_analytic_eV_per_A": errors,
                                "uniform_fit": angle != 120 and i % 4 == 0})
    return {"method_order": ["RHF", "FCI"], "steps_A": [.001, .0005],
            "energy_pairs_including_audit": 260, "held_out_120deg": _water_controls(rows),
            "curves_degrees": rows}
