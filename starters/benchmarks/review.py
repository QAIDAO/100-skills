"""Numeric comparisons for the public controls. A match never attests authorship."""
import hashlib
import json
import math
import re

from common import HERE, require


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def source_hash():
    # Include the runner and shared helpers. The per-case routing is bound separately.
    files = {p.name: digest(p.read_bytes()) for p in sorted(HERE.glob("*.py"))
             if not p.name.startswith("test_") and p.name != "replica.py"}
    return digest(json.dumps(files, sort_keys=True).encode())


def finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def value_at(obj, path):
    try:
        for part in path.split("/"):
            obj = obj[int(part)] if isinstance(obj, list) and part.isdigit() else obj[part]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError(f"找不到观测量 {path}") from exc
    require(finite(obj), f"{path} 必须是有限数值")
    return obj


def template(row, inputs, stage):
    case, pin = row
    metrics = case["research"][stage]["checks"]
    return {
        "format": "quantum-frontiers/measurement-1",
        "problem": case["id"], "version": case["version"], "problem_sha256": pin, "stage": stage,
        "inputs_sha256": {name: digest(data) for name, data in sorted(inputs.items())},
        "method": "", "environment": "", "implementation_sha256": "",
        "observations": {m["path"]: {"label": m["label"], "value": None} for m in metrics},
    }


def evaluate(row, inputs, stage, submission):
    expected = template(row, inputs, stage)
    require(type(submission) is dict and submission.keys() == expected.keys(), "复算表字段缺失或多余")
    for key in ("format", "problem", "version", "problem_sha256", "stage", "inputs_sha256"):
        data = submission[key]
        require(type(data) is type(expected[key]) and data == expected[key], f"{key} 与本次输入不符")
    for key in ("method", "environment"):
        field = submission[key]
        require(isinstance(field, str) and 1 <= len(field.strip()) <= 2048, f"须填写 {key}")
    impl = submission["implementation_sha256"]
    require(isinstance(impl, str) and re.fullmatch("[0-9a-f]{64}", impl), "请给出实现的 SHA-256")
    observed = submission["observations"]
    require(type(observed) is dict and observed.keys() == expected["observations"].keys(), "观测量不匹配")
    report = []
    for m in row[0]["research"][stage]["checks"]:
        path = m["path"]
        value = observed[path]
        require(type(value) is dict and value.keys() == {"value", "label"} and value["label"] == m["label"],
                f"{path} 标签、单位或字段不匹配")
        x = value["value"]
        require(finite(x), f"{path} 需要有限数值")
        diff = abs(x - m["value"])
        require(finite(diff), f"{path} 差值溢出")
        report.append({**m, "observed": x, "abs_error": diff, "passed": diff <= m["atol"]})
    return {"passed": all(x["passed"] for x in report), "checks": report,
            "same_source_hash": impl == source_hash(), "external_review": "unverified"}


def read_form(path):
    def pairs(items):
        record = dict(items)
        require(len(record) == len(items), "复算表有重复字段")
        return record

    with path.open("rb") as fp:
        data = fp.read(65537)
    require(len(data) <= 65536, "只接收不超过 64 KiB 的数值表")
    return json.loads(data.decode("utf8"), object_pairs_hook=pairs)
