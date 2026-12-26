"""Run a public CPU experiment or compare a plain JSON measurement form."""
import argparse
import importlib
import json
import os
import platform
import subprocess
import sys
import tempfile
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from common import HERE, ROOT, load_inputs, require, requires_download
from review import digest, evaluate, read_form, source_hash, template, value_at

for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(variable, "1")

SOLVERS = json.loads((HERE / "solvers.json").read_text(encoding="utf-8"))
RUNNERS = {key: module for module, keys in SOLVERS.items() for key in keys}
EXTRA = json.loads((HERE / "challenges.json").read_text(encoding="utf-8"))


def catalog():
    require(len(RUNNERS) == sum(map(len, SOLVERS.values())), "题号重复注册")
    for module in SOLVERS:
        require(module.isidentifier() and (HERE / (module + ".py")).is_file(), "校准模块不存在")
    rows = {}
    for path in (ROOT / "problems").glob("*/*/problem.json"):
        data = path.read_bytes()
        case = json.loads(data)
        pilot = case.get("research", {}).get("pilot")
        if pilot:
            key = case["id"]
            require(key not in rows and key == path.parent.name, "题号重复或目录不匹配")
            require(pilot["download"] == requires_download(key), f"{key} 下载标记不符")
            require((key in EXTRA) == ("challenge" in case["research"]), f"{key} 扩展标记不符")
            rows[key] = (case, digest(data))
    require(rows.keys() == RUNNERS.keys() and EXTRA.keys() <= rows.keys(), "请核对校准程序和题面")
    return rows


def invoke(route, *args):
    module, name = route.split(".")
    require(module.isidentifier() and name.isidentifier(), "无效的求解器名称")
    solver = importlib.import_module(module)
    require(Path(solver.__file__).resolve().parent == HERE, "加载的求解器与校准目录不符")
    return getattr(solver, name)(*args)


def run(row, inputs, stage):
    import numpy as np
    case, _ = row
    key = case["id"]
    route = f"{RUNNERS[key]}.{key.lower()}"
    baseline = invoke(route, inputs)
    result = baseline if stage == "pilot" else invoke(EXTRA[key], inputs, baseline)

    def encode(value):
        if isinstance(value, (np.generic, np.ndarray)):
            return value.tolist()
        raise TypeError(type(value).__name__)

    # Normalise every result, including unscored fields, before comparing.
    data = json.loads(json.dumps(result, allow_nan=False, default=encode))
    form = template(row, inputs, stage)
    for path, obs in form["observations"].items():
        obs["value"] = value_at(data, path)
    runtime = platform.python_version()
    packages = {}
    for dist in ("numpy", "scipy", "pyscf", "h5py"):
        try:
            packages[dist] = version(dist)
        except PackageNotFoundError:
            continue
    form["method"] = route if stage == "pilot" else EXTRA[key]
    form["implementation_sha256"] = source_hash()
    form["environment"] = " ".join([platform.system(), platform.machine(), "Python", runtime] +
                                   [f"{k}={v}" for k, v in packages.items()])
    review = evaluate(row, inputs, stage, form)
    return {**form, "scope": case["research"][stage].get("scope") or case["research"][stage]["protocol"],
            "hardware_runs": 0, "python": runtime, "packages": packages,
            "solver_sha256": form["implementation_sha256"], "results": data,
            "comparison": review}, form


def output(record):
    print(json.dumps(record, allow_nan=False, ensure_ascii=False, indent=2))


def run_second(row, inputs, stage):
    """Run just our bundled alternate calculation against a blank template."""
    sheet = template(row, inputs, stage)
    program = (HERE / "replica.py").read_bytes()
    with tempfile.TemporaryDirectory(prefix="frontiers-") as path:
        base = Path(path)
        (base / "replica.py").write_bytes(program)
        command = [sys.executable, "-I", "-B", "replica.py"]
        for name, raw in inputs.items():
            require(Path(name).name == name and name.endswith(".json"), "复算输入路径错误")
            (base / name).write_bytes(raw)
            command.append(name)
        result = subprocess.run(command, cwd=base, capture_output=True,
                                input=json.dumps(sheet).encode("utf-8"))
    require(result.returncode == 0, result.stderr.decode("utf-8", "replace")[-1024:])
    form = json.loads(result.stdout)
    require(form["implementation_sha256"] == digest(program), "第二实现文件校验失败")
    report = evaluate(row, inputs, stage, form)
    return {**form, "comparison": report}, form


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    rows = catalog()
    parser.add_argument("problem", nargs="?", choices=sorted(rows))
    parser.add_argument("--challenge", action="store_true", help="运行题面中的扩展实验")
    parser.add_argument("--all", action="store_true", help="批量校验所选层次，仅输出比较记录")
    parser.add_argument("--second", action="store_true", help="用包内第二实现和空白数值表进行交叉核对")
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--input", type=Path, help="以本地原始文件目录代替项目摘录")
    sources.add_argument("--download", action="store_true", help="核对清单中的公开原档，按需联网")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="校验公开观测量，超差返回非零")
    action.add_argument("--template", action="store_true", help="导出未填数值的独立复算表")
    action.add_argument("--export", action="store_true", help="实际计算并导出填写后的数值表")
    action.add_argument("--compare", type=Path, metavar="JSON", help="只读比较一份数值表，不运行提交代码")
    args = parser.parse_args()
    if len(sys.argv) == 1:
        for key, (case, _) in sorted(rows.items()):
            pilot = case["research"]["pilot"]
            print(key, pilot["coverage"], "可扩展" if key in EXTRA else "校准", pilot["scope"])
        return 0
    stage = "challenge" if args.challenge else "pilot"
    if args.second and (args.input or args.download or args.template or args.compare):
        parser.error("--second 仅使用随附数据，不能和外部输入、空表或比较模式同时使用")
    run_selected = run_second if args.second else run
    selected = [key for key, (case, _) in sorted(rows.items())
                if stage in case["research"] and (not args.second or case["research"][stage].get("second"))]
    if args.all:
        if args.problem or args.input or args.download or not args.check:
            parser.error("--all 须与 --check 一起使用，限随附的离线输入")
        batch = {}
        if not selected:
            parser.error("当前题包没有对应实现")
        for key in selected:
            try:
                record, _ = run_selected(rows[key], load_inputs(key), stage)
                batch[key] = {k: v for k, v in record.items() if k != "results"}
            except (ValueError, ArithmeticError, ImportError, OSError) as exc:
                batch[key] = {"comparison": {"passed": False}, "error": str(exc)}
            print(key, "OK" if batch[key]["comparison"]["passed"] else "FAIL", file=sys.stderr, flush=True)
        passed = sum(bool(item["comparison"]["passed"]) for item in batch.values())
        output({"stage": stage, "total": len(batch), "passed": passed, "records": batch})
        return int(passed != len(batch))
    key = args.problem
    if key not in selected:
        parser.error("请指定该层次有对应实现的题号")
    row = rows[key]
    try:
        inputs = load_inputs(key, args.input, args.download)
        if args.template:
            output(template(row, inputs, stage))
            return 0
        if args.compare:
            form = read_form(args.compare)
            report = evaluate(row, inputs, stage, form)
            output({"problem": key, "stage": stage, "comparison": report})
            return int(not report["passed"])
        record, form = run_selected(row, inputs, stage)
        output(form if args.export else record)
        return int(not record["comparison"]["passed"])
    except (OSError, ValueError, OverflowError, RecursionError, ImportError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
