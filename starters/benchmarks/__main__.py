"""Run one calibration with a machine-readable, finite result on stdout."""
import argparse
import hashlib
import importlib
import json
import os
import sys
from importlib.metadata import version
from pathlib import Path

for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(variable, "1")

import numpy as np
import scipy

from common import HERE, ROOT, load_inputs, require, requires_download


SOLVERS = json.loads((HERE / "solvers.json").read_text(encoding="utf-8"))
RUNNERS = {key: module for module, keys in SOLVERS.items() for key in keys}


def catalog():
    require(len(RUNNERS) == sum(map(len, SOLVERS.values())), "题号重复注册")
    for module in SOLVERS:
        require(module.isidentifier() and (HERE / (module + ".py")).is_file(), "校准模块不存在")
    rows = {}
    for path in (ROOT / "problems").glob("*/*/problem.json"):
        case = json.loads(path.read_text(encoding="utf-8"))
        pilot = case.get("research", {}).get("pilot")
        if pilot:
            key = case["id"]
            require(pilot["download"] == requires_download(key), f"{key} 下载标记不符")
            rows[key] = (case, pilot, hashlib.sha256(path.read_bytes()).hexdigest())
    require(rows.keys() == RUNNERS.keys(), f"请核对校准程序和题面 {sorted(rows.keys() ^ RUNNERS.keys())}")
    return rows


def run(key, row, inputs):
    case, pilot, digest = row
    module = importlib.import_module(RUNNERS[key])
    require(Path(module.__file__).resolve().parent == HERE, "加载的求解器与校准目录不符")
    result = getattr(module, key.lower())(inputs)
    packages = {"numpy": np.__version__, "scipy": scipy.__version__}
    if key in ("C01", "C16"):
        packages["pyscf"] = version("pyscf")
    return {
        "problem": key, "version": case["version"], "problem_sha256": digest,
        "scope": pilot["scope"], "hardware_runs": 0,
        "packages": packages, "python": sys.version.split()[0],
        "solver_sha256": hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest(),
        "inputs_sha256": {k: hashlib.sha256(v).hexdigest() for k, v in inputs.items()},
        "results": result,
    }


def encode(value):
    if isinstance(value, (np.generic, np.ndarray)):
        return value.tolist()
    raise TypeError(type(value).__name__)


def main():
    rows = catalog()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", nargs="?", choices=sorted(rows))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--input", type=Path, help="本地目录，单文件题也可直接指定文件")
    group.add_argument("--download", action="store_true", help="只下载 inputs.json 中该题的文件至内存")
    if len(sys.argv) == 1:
        for key, (_, pilot, _) in sorted(rows.items()):
            print(key, "需输入" if requires_download(key) else "离线", pilot["scope"])
        return
    args = parser.parse_args()
    if not args.problem:
        parser.error("请指定题号")
    try:
        key = args.problem
        result = run(key, rows[key], load_inputs(key, args.input, args.download))
        print(json.dumps(result, allow_nan=False, ensure_ascii=False, indent=2, default=encode))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
