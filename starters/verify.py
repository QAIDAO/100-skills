"""离线重跑历史热身，或单独访问上游核对输入。不会读取或覆盖用户的结果文件。"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import runpy
import subprocess
import sys
import tarfile
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _common import (
    fetch_inputs,
    metric_errors,
    read_metrics,
    reference_specs,
    verified_bytes,
)

# 固定历史范围，避免删除脚本或降低必需项数后 CI 仍然全绿。
COUNTS = {"B14": (4, 5), "B16": (4, 7), "B22": (7, 9), "C07": (13, 14), "F16": (7, 14)}

# 只在热身子进程检查 Python 网络调用，个人环境与手动核源不受影响。
OFFLINE = """
import runpy, sys
def offline(event, args):
    if event in {"urllib.Request", "socket.connect", "socket.getaddrinfo"}:
        raise RuntimeError("热身程序尝试联网，请改用本地输入")
sys.addaudithook(offline)
del sys.argv[0]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def audit_source(folder: Path, source: Path) -> None:
    """外部文件只当数据解析。run_path 加载的始终是本仓库内的热身模块。"""
    if folder.name == "B16":
        module = runpy.run_path(str(folder / "run.py"))
        blocks = dict(re.findall(r'^(geom_\w+)\s*=\s*"""(.*?)"""', source.read_text("utf-8"),
                                 re.MULTILINE | re.DOTALL))
        local = module["load_geometries"]()
        for species, key in module["SPECIES"].items():
            if blocks[key].split() != local[species].split():
                raise ValueError(f"原始坐标不匹配 {species}")
    elif folder.name == "F16":
        module = runpy.run_path(str(folder / "run.py"))
        raw = module["parse_lsth_fortran"](source.read_text("utf-8"))
        local = module["local_parameters"]()
        if raw["scalars"] != local["scalars"] or set(raw["arrays"]) != set(local["arrays"]):
            raise ValueError("LSTH 常数或样条列名不匹配")
        for key, values in raw["arrays"].items():
            if values.tolist() != local["arrays"][key].tolist():
                raise ValueError(f"LSTH 样条列不匹配 {key}")
    elif folder.name == "C07":
        with tarfile.open(source, "r:gz") as archive:
            if not any(member.name.endswith(".tex") and member.isfile() for member in archive):
                raise ValueError("原始论文包缺少 TeX 文件")
    elif not source.read_bytes().startswith(b"%PDF-"):
        raise ValueError("原始附件不是 PDF")


def reproduce(folder: Path, out: Path, profile: str) -> int:
    if out.exists():
        raise ValueError("临时输出路径已有文件，拒绝复用")
    expected = folder / "expected.json"
    specs = reference_specs(expected, profile)
    count = sum(profile in s.get("profiles", ("quick", "full")) for s in specs.values())
    if count != COUNTS[folder.name][int(profile == "full")]:
        raise ValueError(f"{profile} 必需项数变化，请复核历史参照")
    cmd = [sys.executable, "-I", "-B", "-c", OFFLINE, str(folder / "run.py"), "--out", str(out)]
    if profile == "full":
        cmd.append("--all")
    # 子进程只拿到计算所需的环境设置。临时目录是空的，不能复用以前的 results.json。
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "TMPDIR", "TMP", "TEMP", "LANG") if k in os.environ}
    env.update(HOME=str(out.parent), OMP_NUM_THREADS="4", OPENBLAS_NUM_THREADS="1",
               VECLIB_MAXIMUM_THREADS="1", MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")
    proc = subprocess.run(cmd, cwd=out.parent, env=env, text=True, capture_output=True, check=False,
                          timeout=900 if profile == "quick" else None)
    if not out.is_file():
        reason = proc.stderr.strip().splitlines()
        raise ValueError(reason[-1] if reason else f"没有产生新结果，退出码 {proc.returncode}")
    data = read_metrics(out)
    errors = metric_errors(data, specs, profile)
    if errors:
        raise ValueError(", ".join(f"{key} {reason}" for key, reason in errors.items()))
    if proc.returncode:
        raise ValueError(f"进程退出码 {proc.returncode}")
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--all", action="store_true", help="重跑历史 full，含 B16 大体系，可能需要数小时")
    mode.add_argument("--sources", action="store_true", help="重新下载并核对五份原始来源，跳过数值回归")
    mode.add_argument("--source-dir", type=Path, help="只读检查指定目录内的原始文件，缺失时不会联网")
    args = parser.parse_args()
    sources = args.sources or args.source_dir is not None
    profile = "full" if args.all else "quick"
    actual = {p.parent.name for p in HERE.glob("*/run.py")}
    if actual != set(COUNTS):
        print("热身脚本与登记范围不同", sorted(actual ^ set(COUNTS)), file=sys.stderr)
        return 1
    failures, total = [], 0
    for name in COUNTS:
        folder = HERE / name
        try:
            with tempfile.TemporaryDirectory(prefix=f"starter-{name}-") as temp:
                if sources:
                    if args.sources:
                        source, = fetch_inputs(folder, cache_dir=Path(temp)).values()
                    else:
                        spec, = json.loads((folder / "inputs.json").read_bytes())
                        source = args.source_dir / spec["name"]
                        verified_bytes(source, spec["sha256"])
                    audit_source(folder, source)
                    print(f"{name} 原始来源及 SHA-256 通过", flush=True)
                else:
                    count = reproduce(folder, Path(temp) / "fresh.json", profile)
                    total += count
                    print(f"{name} 历史 {profile} 通过 {count} 项", flush=True)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, ImportError, SystemExit,
                http.client.HTTPException, tarfile.TarError, EOFError, zlib.error, subprocess.SubprocessError) as exc:
            failures.append(name)
            kind = "核源" if sources else "热身"
            print(f"{name} {kind}未通过 · {exc}", file=sys.stderr, flush=True)
    if failures:
        print("未通过题号", ", ".join(failures), file=sys.stderr)
        return 1
    if not sources:
        print(f"{len(COUNTS)} 道历史热身共 {total} 项通过。未评定研究题答案。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
