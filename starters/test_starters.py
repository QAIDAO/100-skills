"""热身判定与研究自检的标准库回归测试。研究题只用临时构造的边界数据。"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _common
import research
import verify


class Scratch(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)


class Warmup(Scratch):
    def test_required_metrics(self):
        for name, counts in verify.COUNTS.items():
            path = HERE / name / "expected.json"
            for profile, count in zip(("quick", "full"), counts):
                specs = _common.reference_specs(path, profile)
                data = {k: v["value"] for k, v in specs.items() if profile in v["profiles"]}
                self.assertEqual(len(data), count)
                self.assertFalse(_common.metric_errors(data, specs, profile))
                for key in data:
                    short = data.copy()
                    del short[key]
                    self.assertIn(key, _common.metric_errors(short, specs, profile))

    def test_corrupt_reference_and_wrong_mode(self):
        path = self.root / "expected.json"
        baseline = {"value": 1, "tol": 0}
        with redirect_stdout(io.StringIO()):
            for change in ({"tol": -1}, {"tol": float("inf")}, {"tol": True}, {"value": float("nan")},
                           {"profiles": []}, {"profiles": ["full"]}, {"profiles": ["quik"]},
                           {"profiles": "quick"}, {"profiles": ["quick", "quick"]}):
                path.write_text(json.dumps({"values": {"x": {**baseline, **change}}}))
                self.assertFalse(_common.check({"x": 1}, path))
            path.write_text(json.dumps({"values": {"x": baseline}}))
            self.assertFalse(_common.check({"x": 1}, path, "quik"))
            for value in (True, None, "1", float("nan"), float("inf"), 10**500):
                self.assertFalse(_common.check({"x": value}, path))
            self.assertFalse(_common.check({"x": 1, "extra": float("nan")}, path))
            self.assertTrue(_common.check({"x": 1.0}, path))
            path.write_text('{"values":{"x":{"value":0,"tol":1,"tol":2}}}')
            self.assertFalse(_common.check({"x": 1}, path))

    def test_local_inputs_fail_closed(self):
        for name, file in (("B14", "B14-model.json"), ("F16", "F16-lsth.json"),
                           ("B22", "bodipy1.xyz"), ("B16", "sources.json")):
            folder = self.root / "starters" / name
            src = _common.problem_file(HERE / name)
            dst = self.root / "problems" / "test" / name
            (dst / "inputs").mkdir(parents=True)
            shutil.copy(src, dst)
            expected = _common.question_input(HERE / name, file)
            target = dst / "inputs" / file
            with self.assertRaises(FileNotFoundError):
                _common.question_input(folder, file)
            target.write_bytes(expected + b" ")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                _common.question_input(folder, file)
            target.write_bytes(expected)
            self.assertEqual(_common.question_input(folder, file), expected)
        for name, file in (("B14", "B14-model.json"), ("F16", "F16-lsth.json")):
            self.assertEqual(_common.offline_model(HERE / name, file)["id"], name)

    def test_batch_does_not_accept_stale_or_partial_output(self):
        folder = self.root / "C07"
        folder.mkdir()
        path = folder / "expected.json"
        shutil.copy(HERE / "C07" / path.name, path)
        sentinel = folder / "results.json"
        sentinel.write_text("participant")
        script = folder / "run.py"
        out = self.root / "fresh.json"
        for code, reason in (("pass", "没有产生新结果"),
                             ("import socket; socket.getaddrinfo('localhost', 80)", "尝试联网"),
                             ("import sys; open(sys.argv[-1], 'w').write('{}')", "缺少必需指标")):
            script.write_text(code)
            with self.assertRaisesRegex(ValueError, reason):
                verify.reproduce(folder, out, "quick")
        self.assertEqual(sentinel.read_text(), "participant")
        with self.assertRaisesRegex(ValueError, "拒绝复用"):
            verify.reproduce(folder, sentinel, "quick")
        self.assertEqual(sentinel.read_text(), "participant")

    def test_source_failure_cannot_turn_into_success(self):
        with (patch.object(sys, "argv", ["verify.py", "--sources"]),
              patch.object(verify, "fetch_inputs", side_effect=TimeoutError) as fetch,
              redirect_stderr(io.StringIO())):
            self.assertEqual(verify.main(), 1)
            self.assertEqual(fetch.call_count, len(verify.COUNTS))
            self.assertTrue(all(call.kwargs["cache_dir"] != _common.CACHE for call in fetch.call_args_list))

    def test_mirror_only_on_connection_errors(self):
        original = b"example input"
        sha = hashlib.sha256(original).hexdigest()
        mirror = {"url": "https://mirror.invalid/file", "source": "test"}
        with (patch.object(_common, "_download_bytes", side_effect=[b"changed", original]) as download,
              redirect_stdout(io.StringIO()), self.assertRaises(SystemExit)):
            _common.fetch("https://primary.invalid", sha, "input", cache_dir=self.root, mirror=mirror)
        self.assertEqual(download.call_count, 1)
        self.assertFalse((self.root / "input").exists())
        with (patch.object(_common, "_download_bytes", side_effect=[TimeoutError, original]),
              redirect_stdout(io.StringIO())):
            output = _common.fetch("https://primary.invalid", sha, "input", cache_dir=self.root, mirror=mirror)
        self.assertEqual(output.read_bytes(), original)

    def test_archive_mirror_checks_both_digests(self):
        original = b"test data"
        encoded = zlib.compress(original)[2:-4]
        mirror = {"url": "https://mirror.invalid/example.zip", "source": "test", "member": "input",
                  "deflate_range": [100, 99 + len(encoded)], "compressed_sha256": hashlib.sha256(encoded).hexdigest()}
        good = hashlib.sha256(original).hexdigest()
        for block, digest, err in ((b"!" * len(encoded), good, ValueError), (encoded, "0" * 64, SystemExit)):
            with (patch.object(_common, "_download_bytes", side_effect=[TimeoutError, block]),
                  redirect_stdout(io.StringIO()), self.assertRaises(err)):
                _common.fetch("https://primary.invalid", digest, "input", cache_dir=self.root, mirror=mirror)
            self.assertFalse((self.root / "input").exists())
        with (patch.object(_common, "_download_bytes", side_effect=[TimeoutError, encoded]) as download,
              redirect_stdout(io.StringIO())):
            output = _common.fetch("https://primary.invalid", good, "input", cache_dir=self.root, mirror=mirror)
        self.assertEqual(output.read_bytes(), original)
        download.assert_called_with(mirror["url"], tuple(mirror["deflate_range"]))


class Research(Scratch):
    def invoke(self, name, file, code, reason=""):
        output = io.StringIO()
        with (patch.object(sys, "argv", ["research.py", name, "--data", str(file)]),
              redirect_stdout(output), redirect_stderr(output)):
            result = research.main()
        self.assertEqual(result, code, output.getvalue())
        self.assertIn(reason, output.getvalue())

    def blank(self, name):
        file = self.root / (name + ".csv")
        research.template(name, file)
        with file.open(newline="") as f:
            return list(csv.reader(f))

    def data(self, name, rows, code, reason=""):
        file = self.root / "numbers.csv"
        with file.open("w", newline="") as f:
            csv.writer(f).writerows(rows)
        before = file.read_bytes()
        self.invoke(name, file, code, reason)
        self.assertEqual(file.read_bytes(), before)

    def test_templates_have_no_results(self):
        for name, n in (("B14", 2), ("B16", 256), ("B22", 320), ("C07", 27), ("F16", 1)):
            rows = self.blank(name)
            self.assertEqual(len(rows), n + 1)
            width = 2 + len(research.layout(name)[1][0])
            self.assertTrue(all(not any(row[width:]) for row in rows[1:]))
            self.invoke(name, self.root / (name + ".csv"), 2)
            with self.assertRaises(FileExistsError):
                research.template(name, self.root / (name + ".csv"))

    def test_problems_and_versions(self):
        rows = self.blank("B14")
        for row in rows[1:]:
            row[3:] = [0] * 6 + [100, 0]
        self.data("B14", rows[:-1], 2, "缺少")
        self.data("B14", rows + rows[1:], 2, "重复")
        for col, text in ((0, "C07"), (1, "7"), (2, "invalid"), (3, "NaN"), (3, "Infinity"),
                          (3, "1e999999999"), (3, "1_0"), (3, ""), (3, "未计算")):
            original = rows[1][col]
            rows[1][col] = text
            self.data("B14", rows, 2)
            rows[1][col] = original
        with patch.dict(research.VERSIONS, B14=1), self.assertRaisesRegex(ValueError, "版本变化"):
            research.layout("B14")

    def test_b14_threshold_and_controls(self):
        rows = self.blank("B14")
        for row in rows[1:]:
            row[3:] = [0, 0, ".002", 0, 0, ".01", 100, 5]
        self.data("B14", rows, 0)
        for index, val, code, reason in ((-1, 6, 1, "误报率"), (-2, 99, 2, "100"),
                                         (-2, 100.5, 2, "计数"), (5, ".00200001", 1, "布居"),
                                         (8, ".011", 1, "回流量")):
            old = rows[1][index]
            rows[1][index] = val
            self.data("B14", rows, code, reason)
            rows[1][index] = old

    def test_b16_paired_energy_differences(self):
        rows = self.blank("B16")
        for row in rows[1:]:
            row[5:] = [0] * 5 + [".0016", 0, 0, 0, 0]
        self.data("B16", rows, 0)
        self.data("B16", rows[:-1], 2, "缺少")
        rows[1][-1] = "-.001"
        self.data("B16", rows, 1, "反应能")
        rows[1][-1] = 0
        rows[1][-4] = "-.001"
        self.data("B16", rows, 1, "能垒")
        rows[1][5] = ".001"
        self.data("B16", rows, 2, "同空间基线")

    def test_b22_hash_rmse_and_order(self):
        rows = self.blank("B22")
        for row in rows[1:]:
            row[5:] = [f"{int(row[2]):064x}", 0, ".05"]
        self.data("B22", rows, 0, "参照对 0")
        rows[1][-1] = ".050001"
        self.data("B22", rows, 1, "RMSE")
        rows[1][-1] = ".05"
        for row in rows[1:]:
            if row[2] == "5":
                row[-2] = ".10"
        self.data("B22", rows, 0, "参照对 0")
        for row in rows[1:]:
            if row[2] == "5":
                row[-2] = ".10001"
        self.data("B22", rows, 1, "未保序")
        rows[1][5] = "f" * 64
        self.data("B22", rows, 2, "不一致")
        for row in rows[1:]:
            row[5] = "f" * 64
        self.data("B22", rows, 2, "不同几何")

    def test_c07_pointwise_and_contrast(self):
        rows = self.blank("C07")
        for row in rows[1:]:
            row[4:] = [0, ".005", ".995"]
        self.data("C07", rows, 0)
        rows[1][4:] = [0, ".002", ".998"]
        self.data("C07", rows, 0)
        rows[1][4:] = [0, ".001", ".999"]
        self.data("C07", rows, 1, "极差")
        rows[1][4:] = [0, ".006", ".994"]
        self.data("C07", rows, 1, "单重产率")
        rows[1][4:] = [0, 0, ".99"]
        self.data("C07", rows, 1, "总产率")
        self.data("C07", rows[:-1], 2, "缺少")

    def test_f16_exclusive_window(self):
        rows = self.blank("F16")
        rows[1][3:] = [1, 10, 20, 0, ".03"]
        self.data("F16", rows, 2, "单点")
        rows.append([*rows[1][:3], 2, 1, 20, "", ""])
        rows.append([*rows[1][:3], 3, 10, 2, "", ""])
        self.data("F16", rows, 0, "1/3")
        rows[1][-1] = ".03000001"
        self.data("F16", rows, 1, "概率误差")
        rows[1][3] = "2.0"
        self.data("F16", rows, 2, "重复")
        self.data("F16", [rows[0], *rows[2:]], 2, "严格高于")
        rows[2][2] = 200
        self.data("F16", [rows[0], *rows[2:]], 2, "测试条件")


if __name__ == "__main__":
    unittest.main(verbosity=2)
