"""The exchange format is a read-only measurement record, never executable input."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import subprocess
import sys

from common import HERE, ROOT, load_inputs
from review import digest, evaluate, read_form, source_hash, template, value_at


class Measurements(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = "M09"
        data = next(ROOT.glob(f"problems/*/{cls.key}/problem.json")).read_bytes()
        cls.row = json.loads(data), digest(data)
        cls.inputs = load_inputs(cls.key)
        cls.blank = template(cls.row, cls.inputs, "challenge")
        cls.filled = deepcopy(cls.blank)
        cls.filled.update(method="Test fixture", environment="Unit test", implementation_sha256="a"*64)
        for item in cls.row[0]["research"]["challenge"]["checks"]:
            cls.filled["observations"][item["path"]]["value"] = item["value"]
        cls.metric = next(iter(cls.filled["observations"]))

    def compare(self, form):
        return evaluate(self.row, self.inputs, "challenge", form)

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(HERE), self.key, "--challenge", *args],
                              cwd=HERE, text=True, capture_output=True, timeout=40)

    def test_form_is_blank_and_hashes_bind_bytes(self):
        self.assertTrue(self.inputs)
        self.assertTrue(all(x["value"] is None for x in self.blank["observations"].values()))
        self.assertEqual(json.loads(self.cli("--template").stdout), self.blank)
        with self.assertRaises(ValueError):
            self.compare(self.blank)
        stale = {k: v+b" " for k, v in self.inputs.items()}
        with self.assertRaises(ValueError):
            evaluate(self.row, stale, "challenge", self.filled)

    def test_the_two_authorship_states_do_not_certify_a_match(self):
        for identity, same in ((source_hash(), True), ("0"*64, False)):
            result = self.compare(dict(self.filled, implementation_sha256=identity))
            self.assertTrue(result["passed"])
            self.assertIs(result["same_source_hash"], same)
            self.assertEqual(result["external_review"], "unverified")

    def test_bad_fields(self):
        for k, bad in (("problem", "B13"), ("version", 0), ("version", True),
                       ("problem_sha256", "1"*64), ("stage", "pilot"), ("method", " \t "),
                       ("environment", "x"*2049), ("implementation_sha256", "not a hash"),
                       ("observations", {}), ("notes", []), ("inputs_sha256", {})):
            with self.subTest(k=k), self.assertRaises(ValueError):
                self.compare(dict(self.filled, **{k: bad}))
        for bad in (float("nan"), float("inf"), -float("inf"), True, "1", [], None):
            form = deepcopy(self.filled)
            form["observations"][self.metric]["value"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.compare(form)
        form = deepcopy(self.filled)
        form["observations"][self.metric]["label"] += " / wrong unit"
        with self.assertRaises(ValueError):
            self.compare(form)

    def test_shape_and_read_limits(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"result.json"
            for raw in [b'{"a":{"a":1,"a":2}}', b'{"a":1,"\\u0061":2}', b"{" + b" "*65535 + b"}", b"\xff"]:
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    read_form(path)
        self.assertEqual(value_at({"x": [{"z": 1}]}, "x/0/z"), 1)
        for key in ("x/1/z", "x/-1/z", "x/0/no", "x/0", "x", "x/0/z/no"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                value_at({"x": [{"z": 1}]}, key)

    def test_command_return_codes_and_export(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"measurements.json"
            exported = self.cli("--export")
            self.assertEqual(exported.returncode, 0, exported.stderr)
            form = json.loads(exported.stdout)
            for expected in (0, 1, 2):
                if expected == 1:
                    form["observations"][self.metric]["value"] += 1
                elif expected == 2:
                    form["version"] -= 1
                path.write_text(json.dumps(form), encoding="utf-8")
                completed = self.cli("--compare", str(path))
                self.assertEqual(completed.returncode, expected, completed.stderr)
                if expected != 2:
                    result = json.loads(completed.stdout)["comparison"]
                    self.assertEqual(result["passed"], expected == 0)
                    self.assertEqual(result["external_review"], "unverified")

    def test_every_research_problem_has_an_offline_form(self):
        seen = set()
        for path in ROOT.glob("problems/*/*/problem.json"):
            data = path.read_bytes()
            spec = json.loads(data)
            if "research" not in spec:
                continue
            k = spec["id"]
            seen.add(k)
            files = load_inputs(k)
            self.assertEqual(len(files), len({Path(f).name for f in files}))
            for stage in ("pilot", "challenge"):
                if stage not in spec["research"]:
                    continue
                form = template((spec, digest(data)), files, stage)
                self.assertTrue(form["observations"])
                self.assertEqual(len(form["observations"]), len(spec["research"][stage]["checks"]))
        self.assertEqual(seen, {k for keys in json.loads((HERE/"solvers.json").read_bytes()).values() for k in keys})
