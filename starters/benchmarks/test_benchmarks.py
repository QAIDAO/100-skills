"""Offline tests, plus opt-in checks against already downloaded, pinned inputs."""
import io
import json
import math
import os
import subprocess
import sys
import unittest
from zipfile import ZipFile

import numpy as np

import electronic
import hubbard
import open_systems
import optimization
import spins
import transport
import vibrations
from common import HERE, INPUTS, ROOT, checked_bytes, load_inputs, requires_download

EXTERNAL = os.environ.get("BENCHMARK_INPUT_DIR")


class Controls(unittest.TestCase):
    def test_cli(self):
        cmd = [sys.executable, "-B", str(HERE)]
        listing = subprocess.check_output(cmd, text=True)
        ids = {line[:3] for line in listing.splitlines()}
        self.assertTrue(INPUTS.keys() <= ids)
        metadata = [json.loads(p.read_text()) for p in (ROOT/"problems").glob("*/*/problem.json")]
        self.assertEqual(ids, {c["id"] for c in metadata if c.get("research", {}).get("pilot")})
        item = json.loads(subprocess.check_output(cmd + ["C14"]))
        self.assertEqual(item["hardware_runs"], 0)
        self.assertEqual(item["results"][0]["first_passage"], "2199/8000")
        self.assertEqual(len(item["solver_sha256"]), 64)
        self.assertTrue(requires_download("C01"))
        self.assertFalse(requires_download("M06"))
        with self.assertRaises(ValueError):
            load_inputs("B11")
        with self.assertRaises(ValueError):
            load_inputs("B26", download=True)
        spec = INPUTS["B02"]["input.json"]
        payload = load_inputs("B02")["input.json"]
        for bad in (payload[1:], payload+b"!", b"x"+payload[1:]):
            with self.assertRaises(ValueError):
                checked_bytes(io.BytesIO(bad), spec)

    def test_phase_grid(self):
        data = electronic.b02(load_inputs("B02"))
        self.assertEqual([data[s]["modal_10pct_grid_bound_bits"] for s in ("water", "oxo")], [12, 20])
        for row in data.values():
            delta = abs(row["B_gap_Ha"])
            n = row["modal_10pct_grid_bound_bits"]
            self.assertTrue(2**-n <= .1*delta < 2**(1-n))

    def test_paths_and_groups(self):
        out = optimization.b21({})
        self.assertAlmostEqual(math.exp(-.2/out["channel_crossing_tau"]), .5)
        self.assertGreater(out["rows"][0]["B"], .5)
        self.assertLess(out["rows"][-1]["B"], .5)
        points = optimization.b23({})
        self.assertEqual(points["holdout_triples"], math.comb(32, 3))
        self.assertEqual(points["distinct_vectors"], 24)
        self.assertEqual(points["hypervolume_fraction"], "34/35")
        groups = optimization.b24({})[-1]
        self.assertEqual((groups["feasible"], groups["optimum"], groups["degeneracy"]), (6561, 7, 3))
        self.assertEqual([x["cost"] for x in optimization.c10({})], [24, 41, 38, 54, 26, 43, 38, 54])
        minimum = optimization.c09({})[0]
        self.assertAlmostEqual(minimum["discrete_min_eV"], -.431986694916)
        self.assertEqual(len(minimum["discrete_masks"]), 2)

    def test_lithium(self):
        cells = optimization.m06(load_inputs("M06"))
        for name, energy, count in (("1x2x2", [-4894.39413, -4831.69867, -4767.67717], [16, 8, 16]),
                                    ("1x4x1", [-4894.30370, -4831.27999, -4767.58538], [16, 4, 16])):
            self.assertEqual([r["energy_eV_16FU"] for r in cells[name]], energy)
            self.assertEqual([r["degeneracy"] for r in cells[name]], count)
            for r in cells[name]:
                self.assertGreater(r["gap_meV_per_FU"], 0)
                self.assertEqual(r["configurations"], math.comb(16, r["N_each"])**2)

    def test_spin_subspaces(self):
        exchange = spins.b26({})
        dim = sum((two_s+1)*mult for two_s, mult in exchange["multiplicities_by_2S"].items())
        self.assertEqual(dim, 4**3 * 5)
        rows = exchange["rows"]
        self.assertEqual([x["ground_2S"] for x in rows if x["edge"] is None], [5, 13])
        self.assertEqual(sum(x["ground_2S"] != 5 for x in rows if x["model"] == "1b"), 3)
        copper = spins.b32(load_inputs("B32"))
        self.assertLess(max(r["max_full_space_residual_Ha"] for r in copper), 1e-9)
        mixture = copper[-1]["mixtures"][-1]
        self.assertLess(abs(mixture["energy_error_mHa"]), 1.)
        self.assertGreater(abs(mixture["C_error_unpolarized"]), .01)
        self.assertLess(abs(mixture["C_error_M0"]), .01)

    def test_recombination(self):
        rows = spins.c07({})
        for row in rows:
            self.assertAlmostEqual(row["singlet"] + row["triplet"], 1.)
            err = abs(row["equal_rate_approximation"] - row["singlet"])
            if row["kT_over_kS"] == 1.:
                self.assertLess(err, 1e-9)
            else:
                self.assertGreater(err, .005)

    def test_spin_readouts(self):
        for row in spins.f05({}):
            p = row["right_up_distribution"]
            self.assertAlmostEqual(sum(p), 1.)
            self.assertGreaterEqual(min(p), 0.)
            if row["Jt"] == 0:
                self.assertAlmostEqual(p[0], 1.)
        for row in spins.f09({})["rows"]:
            if row["delta_Hz"]:
                otoc, x1, x2 = row["max_abs_change"]
                self.assertLess(otoc, 1e-10)
                self.assertGreater(min(x1, x2), 1e-4)
        for row in spins.f22({}):
            if not row["D_meV"]:
                peak, = row["peaks_before_broadening"]
                self.assertAlmostEqual(peak["gap_meV"], 1.)
                self.assertAlmostEqual(peak["weight"], 8/3)
        for a, b in zip(spins.f23({}), spins.f23({}, limit=192)):
            self.assertLess(a["p10_J"], a["p90_J"])
            for k in ("p10_J", "p90_J", "static_weight"):
                self.assertAlmostEqual(a[k], b[k], places=7)


class EnvironmentalControls(unittest.TestCase):
    def test_coherence_is_not_memory(self):
        unitary, markov, _ = open_systems.b14({})
        np.testing.assert_allclose(unitary["distance"], 1., atol=1e-10)
        self.assertGreater(markov["local_maxima"], 1)
        self.assertLess(markov["positive_variation"], 1e-9)
        self.assertLess(markov["distance"][-1], 1.)

    def test_ou_hierarchy(self):
        rows = open_systems.c03({})["rows"]
        for a, b in zip(rows[1::3], rows[2::3]):
            np.testing.assert_allclose(a["captured"], b["captured"], atol=1e-7)
        np.testing.assert_allclose(open_systems._capture(0., 10., 12), 0., atol=1e-9)

    def test_single_mode_rates(self):
        rows = open_systems.f08({})
        self.assertAlmostEqual(rows[-2]["rate_71_nodes"], .0131713276102, places=10)
        self.assertAlmostEqual(rows[-1]["rate_71_nodes"], .0131782898132, places=10)
        self.assertAlmostEqual(open_systems._rate(np.ones(71)), 0.)
        self.assertLess(abs(rows[-1]["rate_71_nodes"] - rows[-1]["rate_141_nodes"]), 1e-5)

    def test_optical_paths(self):
        out = open_systems.f18({})
        self.assertFalse(out["memory_cutoff_converged"])
        self.assertEqual(len(out["rows"]), 40)
        for row in out["rows"]:
            if row["J_eV"] == 0.:
                self.assertAlmostEqual(row["site_2_population"], 0.)
        time, spec, _ = open_systems._response(-.01, 1, [0])[0]
        self.assertAlmostEqual(time[0, 0], -4j)
        # Check the Fourier signs, shift and normalization by a direct 2-D sum.
        idx = np.arange(12)
        m = np.exp(-2j*np.pi*np.outer(np.arange(-18, 18), idx)/36)
        np.testing.assert_allclose(spec, m @ time @ m.conj().T/144, atol=1e-13)

    def test_vibronic_spectrum(self):
        inputs = load_inputs("F10")
        rows = vibrations.f10(inputs)
        self.assertEqual(len(rows), 8)
        for mol in json.loads(inputs["F10-modes.json"])["molecules"]:
            # Only the vacuum input gives independent Poisson counts under displacements.
            joint = vibrations._vibronic_probabilities(mol, "displacement", 40, 48)[0]
            poisson = [np.exp(-a*a)*np.cumprod(np.r_[1., a*a/np.arange(1, 40)]) for a in mol["alpha"]]
            np.testing.assert_allclose(joint, np.outer(*poisson), atol=1e-13)
        self.assertTrue(all(r["displacement"]["spectrum_TV"] > .02 for r in rows))
        self.assertEqual(sum(r["parallel"]["spectrum_TV"] <= .02 for r in rows), 2)
        so2 = next(r for r in rows if r["molecule"] == "SO2" and r["initial"] == [0, 0])
        self.assertEqual((so2["weak_bins"], so2["parallel"]["recalled"]), (6, 3))
        self.assertAlmostEqual(so2["parallel"]["spectrum_TV"], .01419, places=5)
        self.assertAlmostEqual(rows[0]["parallel"]["spectrum_TV"], .04150053859, places=9)
        self.assertAlmostEqual(rows[3]["negative_shift_mass"], .273092, places=5)

    def test_water_delta_fit(self):
        data = electronic.c16({})
        rows = data["curves_degrees"]
        self.assertEqual(sum(p["uniform_fit"] for curve in rows.values() for p in curve), 12)
        self.assertFalse(any(p["uniform_fit"] for p in rows[120]))
        self.assertEqual(data["energy_pairs_including_audit"], 5*52)
        for curve in rows.values():
            self.assertEqual(len(curve), 13)
            for p in curve:
                self.assertLess(p["E_Ha"][1], p["E_Ha"][0])
                self.assertLess(p["net_force_max_component_eV_per_A"], 1e-6)
                large, small = p["FD_minus_analytic_eV_per_A"]
                np.testing.assert_allclose(large/4, small, atol=2e-6)
        self.assertAlmostEqual(rows[120][3]["E_Ha"][1], -74.9957467547, places=8)
        self.assertAlmostEqual(rows[120][3]["Fr_eV_per_A"][1], 3.651797, places=5)
        scores = data["held_out_120deg"]
        self.assertGreater(scores["RHF"]["relative_MAE_kcal_per_mol"], 10)
        self.assertAlmostEqual(scores["energy"]["radial_RMSE_eV_per_A"], .01644263, places=5)
        self.assertAlmostEqual(scores["energy_and_force"]["relative_MAE_kcal_per_mol"], .032533, places=5)

    def test_pairing_probe(self):
        rows = spins.f19({})
        self.assertEqual(len(rows), 6)
        for row in rows:
            self.assertAlmostEqual(row["g"][0], .75 if row["flipped_site_0"] else 1.)
            self.assertLessEqual(max(row["g"]), 1 + 1e-10)
            self.assertGreater(row["positive_weight"], 0.)
            self.assertGreater(row["total_weight"], row["positive_weight"])
            self.assertTrue(all(v >= .01 for _, v in row["visible_EW_and_fraction"]))
        self.assertAlmostEqual(rows[2]["gap_EW"], .0188233)
        self.assertAlmostEqual(rows[2]["gap_EW"], rows[3]["gap_EW"])
        self.assertAlmostEqual(rows[2]["lowest_visible_EW"], .0630544)
        self.assertAlmostEqual(rows[3]["lowest_visible_EW"], .1317934)
        # A degenerate pair with destructive interference must remain dark
        # under rotations of its eigenbasis.
        for q in (np.eye(2), np.array([[1, 1], [-1, 1]]) / math.sqrt(2)):
            blocks = [(np.zeros(2), q), (np.array([1., 2.]), np.eye(2))]
            spec = spins._positive_lines(blocks, [np.array([[1., -1.], [1., 1.]])],
                                         [q.T @ np.ones(2) / math.sqrt(2)])
            self.assertAlmostEqual(spec["lowest_visible_EW"], 2.)
            self.assertAlmostEqual(spec["positive_weight"], 2.)

    def test_projectile_support(self):
        rows = transport.c05({})["rows"]
        self.assertAlmostEqual(rows[0]["retained_probability"], .00388141585713)
        self.assertEqual([r["K"] for r in rows if r["retained_probability"] >= .99], [32])
        self.assertEqual(rows[0]["physical_dimension"], 729)


class ModelControls(unittest.TestCase):
    def test_windows(self):
        for row in transport.m04({})["rows"]:
            self.assertLess(abs(row["finite_grid_bias"]), 5e-4)
            self.assertTrue(0 <= row["positive_batches_of_100"] <= 100)
            if row["weight"] == 0:
                self.assertEqual(row["true_corrected_area"], 0)
        widths = transport.m24({})[-1]
        self.assertLess(*widths["width_AB_meV"])
        self.assertGreater(*widths["two_nearest_AB_meV"])
        free = transport.m25({})[0]
        self.assertAlmostEqual(free["IPR"], 1/36)
        self.assertAlmostEqual(free["bright_overlap_squared"], 1.)
        self.assertAlmostEqual(free["E0_meV"], -6.)
        curves = transport.m28({})["curves"]
        for i in (0, 2):
            self.assertEqual(curves[i]["W"][0], 1.)
            self.assertTrue(np.all(curves[i]["W"] <= curves[i+1]["W"] + 1e-12))
        gaps = transport.m29({})
        self.assertAlmostEqual(gaps[0]["B_minus_A_meV"], 30.)
        self.assertLess(gaps[-1]["B_minus_A_meV"], 0.)

    def test_finite_grids(self):
        self.assertEqual(transport.first_passage(1, 4), 0)
        self.assertAlmostEqual(float(transport.first_passage(1, 2)), .3)
        self.assertEqual(transport.c14({})[1]["first_passage"], "20908917/400000000")
        heat = transport.c15({})
        self.assertAlmostEqual(heat["continuum_mean"], .41890422751)
        errors = [abs(r["signed_discretization_error"]) for r in heat["rows"]]
        self.assertTrue(all(x > y > 0 for x, y in zip(errors, errors[1:])))
        self.assertLess(max(r["relative_residual"] for r in heat["rows"]), 1e-10)

    def test_thermal_ed(self):
        free = hubbard.f01({})[0]
        self.assertEqual(free["degeneracy"], 4)
        self.assertAlmostEqual(free["S_pi"], .25)
        self.assertAlmostEqual(free["E0"], -4.)
        self.assertAlmostEqual(free["double_occupancy"], .25)
        for row in hubbard.f02({}):
            self.assertGreater(row["kappa"], 0.)
            self.assertAlmostEqual(row["m0"], 1.)
            self.assertTrue(all(0 < w < 1 for w in row["spectral_weights"].values()))
            if row["mu"] == 3.:
                self.assertAlmostEqual(row["density"], 1.)

    def test_impurity(self):
        for r in hubbard.f13({}):
            self.assertAlmostEqual(r["Z_from_poles"], r["Z_analytic"])
            self.assertEqual(r["Z_stable_fixed_point"] > 0, r["U"] < 6)
        for row in hubbard.f14({}):
            np.testing.assert_allclose(row["moments"], [1., 0., 5.], atol=1e-10)
            self.assertTrue(0. < row["window_weight"] < 1.)

    def test_anharmonicity(self):
        gaps = vibrations.f20({})
        self.assertAlmostEqual(gaps[0]["ratio_D_over_H"], 1/math.sqrt(2))
        for row in gaps:
            np.testing.assert_allclose(row["gaps_HD"], row["oscillator_gaps_HD"], atol=1e-7)
            np.testing.assert_allclose(row["parities"], [[1, -1], [1, -1]], atol=1e-7)
        modes = vibrations.c17({})
        self.assertAlmostEqual(modes[-1]["delta_F_II_minus_I_kJ_per_mol"], .1589226, places=6)
        for a, b in zip(modes[-6:-3], modes[-3:]):
            self.assertLess(abs(a["delta_F_II_minus_I_kJ_per_mol"] - b["delta_F_II_minus_I_kJ_per_mol"]), .001)
        for row in vibrations.m27({}):
            if row["V_over_t"] == 0.:
                np.testing.assert_allclose(row["sites"], [.25]*4, atol=1e-7)
            if row["g_over_t"] == 0.:
                self.assertAlmostEqual(row["density_displacement"], 0.)
                self.assertAlmostEqual(row["bare_overlap_squared"], row["displaced_overlap_squared"])
            for key, count in zip(("bare_overlap_squared", "displaced_overlap_squared"),
                                  row["ideal_attempts_95_bare_displaced"]):
                p = row[key]
                self.assertTrue(0 <= p <= 1 + 1e-9)
                self.assertTrue((1-p)**count <= .05 < (1-p)**(count-1))
            self.assertLess(row["residual"], 1e-8)

    def test_wavepacket(self):
        for rows, p0 in [(vibrations.b29({}), math.erfc(2)/2),
                         (vibrations.f07({}), math.erfc(1.5)*math.erf(.25)/2)]:
            n = len(rows)//2
            for a, b in zip(rows[:n], rows[n:]):
                if a["step"] == 0:
                    self.assertAlmostEqual(a["window"], p0)
                self.assertLess(abs(a["window"]-b["window"]), .002)
                self.assertTrue(0. <= b["window"] <= 1.)
                self.assertLess(b["last_two_levels_weight"], .001)


@unittest.skipUnless(EXTERNAL, "可设 BENCHMARK_INPUT_DIR 指向校验过的外部输入目录")
class PublicData(unittest.TestCase):
    def test_archive_matches_local_extract(self):
        extract = json.loads(load_inputs("M06")["M06-coefficients.json"])
        self.assertEqual(extract["source_sha256"], INPUTS["M06"]["data.zip"]["sha256"])
        with ZipFile(io.BytesIO(load_inputs("M06", EXTERNAL)["data.zip"])) as archive:
            for cell, row in extract["cells"].items():
                raw = optimization._cell_archive(archive, cell)
                for name, block in zip(("constant", "linear", "upper", "cross"), raw):
                    np.testing.assert_array_equal(row[name], block)

    def test_selected_ci(self):
        out = electronic.b04(load_inputs("B04", EXTERNAL))
        self.assertEqual((out["valid_shots"], out["unique_valid_words"]), (4033, 3967))
        self.assertEqual(len(out["rows"]), 18)
        rows = [r for r in out["rows"] if r["D"] == 48]
        self.assertTrue(all(r["spin_squared"] > .01 for r in rows if r["pool"] == "HF"))
        for row in rows:
            self.assertLess(row["penalty_residual_Ha"], 1e-7)
            if row["pool"] == "frequency" and row["penalty_Ha"] == .1:
                self.assertAlmostEqual(row["energy_Ha"], -116.20924248, places=7)
                self.assertLess(row["spin_squared"], .01)

    def test_contacts(self):
        row = optimization.b10(load_inputs("B10", EXTERNAL))
        self.assertEqual((row["terms"], row["legal"], row["contact_graphs"]), (77, 212, 3))
        self.assertAlmostEqual(row["ground_energy"], -1.425)
        self.assertEqual(row["uniform_word_ground_rate"], 2/512)
        self.assertEqual(row["uniform_word_ground_contact_rate"], 8/512)

    def test_sampling(self):
        out = optimization.b11(load_inputs("B11", EXTERNAL))
        self.assertEqual((out["max_size"], out["max_count"]), (8, 19))
        self.assertEqual(out["ideal_collision_free_four"]["subsets"], math.comb(24, 4))
        np.testing.assert_allclose(out["repaired_maximum_rate"], [.60195, .613025, .600225])
        self.assertLess(out["paired_simultaneous_95"][0, 1], 0)

    def test_qubo(self):
        out = optimization.b20(load_inputs("B20", EXTERNAL))
        self.assertAlmostEqual(out["uniform_mean"], 3846.7027559662)
        self.assertAlmostEqual(out["exact_min"], -226.5011309999)

    def test_geometry(self):
        row = electronic.c01(load_inputs("C01", EXTERNAL))
        self.assertFalse(row["TS_verified_by_frequencies_or_IRC"])
        self.assertAlmostEqual(row["O2_O3_A"], 1.4115176746)
        self.assertLess(max(map(abs, row["TS_star_minus_SI_microHa"].values())), 2.)
        self.assertAlmostEqual(row["relative_to_R_Ha"]["TS*"]["12,18,19"], .021311003, places=6)

    def test_schedule(self):
        inputs = load_inputs("C13", EXTERNAL)
        out = optimization.c13(inputs)
        self.assertEqual([len(row["expired_jobs"]) for row in out["checks"]], [3, 3, 1])
        self.assertEqual(out["checks"][0]["makespan"], 57)
        model = json.loads(next(iter(inputs.values())))
        with self.assertRaises(ValueError):
            optimization.check_schedule(model, out["table"][:-1], 2)

    def test_scattering(self):
        out = electronic.f17(load_inputs("F17", EXTERNAL))
        self.assertLess(out["residual"], 1e-10)
        self.assertAlmostEqual(sum(out["spectral_weights"]), 1.)
        np.testing.assert_allclose(out["energies_Ha"],
                                   [-1.03622922059, -.42403020131, -.02376289825, .12846905659, .74271905243],
                                   atol=1e-10, rtol=0)


if __name__ == "__main__":
    unittest.main()
