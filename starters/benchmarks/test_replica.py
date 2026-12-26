"""Separate numerical programs consume empty forms, not previous answers."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from common import HERE, ROOT


class Alternate(unittest.TestCase):
    def command(self, *args, raw=None, file=None):
        return subprocess.run([sys.executable, "-B", str(file or HERE), *args],
                              input=raw, capture_output=True, timeout=60)

    def test_exact_coverage(self):
        index = {"pilot": [], "challenge": []}
        for path in ROOT.glob("problems/*/*/problem.json"):
            research = json.loads(path.read_bytes()).get("research", {})
            for stage in index:
                if research.get(stage, {}).get("second"):
                    index[stage].append(path.parent.name)
        registered = self.command("--list", file=HERE / "replica.py")
        self.assertEqual(registered.returncode, 0, registered.stderr)
        self.assertEqual(json.loads(registered.stdout), {k: sorted(v) for k, v in index.items()})

    def test_round_trip(self):
        result = self.command("M24", "--challenge", "--second", "--export")
        self.assertEqual(result.returncode, 0, result.stderr)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "measurement.json"
            path.write_bytes(result.stdout)
            check = self.command("M24", "--challenge", "--compare", str(path))
            self.assertEqual(check.returncode, 0, check.stderr)
            report = json.loads(check.stdout)["comparison"]
            self.assertTrue(report["passed"])
            self.assertFalse(report["same_source_hash"])
            self.assertEqual(report["external_review"], "unverified")
        # Blank forms only. A filled answer isn't an input to the second solver.
        self.assertNotEqual(self.command(file=HERE / "replica.py", raw=result.stdout).returncode, 0)

    def test_modes_are_exclusive(self):
        for args in (("M24", "--template"), ("M24", "--compare", "missing.json"),
                     ("M04", "--challenge"), ("M24", "--input", "."), ("M04", "--download")):
            with self.subTest(args=args):
                self.assertEqual(self.command("--second", *args).returncode, 2)
