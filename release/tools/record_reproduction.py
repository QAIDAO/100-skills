#!/usr/bin/env python3
"""独立复现一份解法，并把复现记录追加到它的 review.json 与 REVIEW.md。

用法（仓库根目录，已激活装好 starters/requirements.txt 的 Python 3.12 环境）：
    python -B release/tools/record_reproduction.py solutions/B16/qaidao-vqe-shot-budget --reviewer "你的署名"

做的事：
1. 用当前解释器运行该解法主脚本的 `--check` 模式（判据由解法作者事先写在脚本里，不覆盖仓库存档），
   完整日志另存到临时目录；
2. 记录平台、Python 与 numpy/scipy/pyscf 版本、墙钟耗时与峰值内存；
3. 在 review.json 的 reviews 末尾追加一条 kind=reproduction 记录，在 REVIEW.md「复现记录」一节追加一段说明。

它不改 status：把状态升为 independently_reproduced 由维护者在核对记录后决定。
`--check` 失败（退出码非 0）同样会记录，within_tolerance=false，失败的复现也是有效结果。
加 --dry-run 只写临时目录中的日志与 reproduction.json，不改仓库；下载 ZIP 等没有 git/jj 记录的副本也能用，
此时提交号记为空，改由 solution_files_sha256 标识所跑的文件。写入 review.json 则须有仓库中查得到的提交号。
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import pilot_evidence as pilot  # noqa: E402
from check_submissions import COMMIT_RE, check_review, norm_identity  # noqa: E402

DEFAULT_ROOT = HERE.parents[1]
REPRO_HEADING = "## 复现记录"
EMPTY_REPRO_RE = re.compile(r"^暂无。.*$", re.M)
ENV_PROBE = (
    "import platform, sys\n"
    "parts = [platform.platform(), platform.machine(), 'Python ' + sys.version.split()[0]]\n"
    "for name in ('numpy', 'scipy', 'pyscf'):\n"
    "    try:\n"
    "        parts.append(name + ' ' + __import__(name).__version__)\n"
    "    except Exception as exc:\n"
    "        parts.append(name + ' 未安装（' + type(exc).__name__ + '）')\n"
    "print('；'.join(parts))\n"
)


def main_script(root: Path, solution: dict) -> Path:
    """reproducibility.code 中第一个支持 --check 的 Python 脚本。"""
    for rel in (solution.get("reproducibility") or {}).get("code") or []:
        if isinstance(rel, str) and rel.endswith(".py"):
            path = root / rel
            if path.is_file() and "--check" in path.read_text(encoding="utf-8"):
                return path
    raise SystemExit("这份解法的 reproducibility.code 里没有支持 --check 的 Python 脚本，请按 SOLUTION.md「复现」一节手动运行并手写记录。")


def solution_commit(root: Path, sol_dir: Path) -> str | None:
    """最后一次改动该解法目录的提交（被复现的版本），优先 git，回退 jj。"""
    rel = sol_dir.relative_to(root).as_posix()
    for cmd in (
        ["git", "-C", str(root), "log", "-1", "--format=%h", "--abbrev=12", "--", rel],
        ["jj", "--no-pager", "log", "--ignore-working-copy", "--no-graph", "-r", f"latest(::@- & files(\"{rel}\"))", "-T", "commit_id.short(12)"],
    ):
        try:
            out = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            continue
        if COMMIT_RE.match(out):
            return out
    return None


def commit_exists(root: Path, commit: str) -> bool:
    """手填的提交号能否在当前仓库中查到；没有 git/jj 记录时一律返回 False。"""
    for cmd in (
        ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}"],
        ["jj", "--no-pager", "log", "--ignore-working-copy", "--no-graph", "-r", f"commit_id({commit})", "-T", "commit_id"],
    ):
        try:
            out = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            continue
        if out.startswith(commit):
            return True
    return False


def file_hashes(root: Path, sol_dir: Path) -> dict[str, str]:
    """实际运行的解法文件摘要（换行统一为 LF），不含审核记录；没有提交号时供维护者比对版本。"""
    files = [sol_dir / "solution.json", *sorted(p for p in (sol_dir / "code").rglob("*.py"))]
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}


def resolve_commit(root: Path, sol_dir: Path, claimed: str | None, dry_run: bool) -> tuple[str | None, bool]:
    """返回（提交号，是否在仓库中核验过）。只有 --dry-run 接受缺失或未核验的提交号。"""
    if claimed and not COMMIT_RE.match(claimed):
        raise SystemExit("--solution-commit 须为 7–40 位小写十六进制提交哈希。")
    commit = claimed or solution_commit(root, sol_dir)
    verified = bool(commit) and (not claimed or commit_exists(root, claimed))
    if verified or dry_run:
        return commit, verified
    raise SystemExit(
        (f"当前仓库中查不到提交 {claimed}。" if claimed else "取不到被复现的提交哈希。")
        + "写入 review.json 须在完整的 git/jj 克隆中运行；下载的 ZIP 请加 --dry-run，用 Issue 提交报告。"
    )


def peak_rss_mb() -> float:
    """已结束子进程的峰值常驻内存（macOS 以字节计，Linux 以 KiB 计）；Windows 无此信息时返回 0。"""
    try:
        import resource
    except ImportError:
        return 0.0
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return rss / 2**20 if sys.platform == "darwin" else rss / 2**10


def build_record(*, reviewer: str, commit: str | None, environment: str, command: str, script_rel: str,
                 returncode: int, seconds: float, rss_mb: float, date: str) -> dict:
    ok = returncode == 0
    return {
        "reviewer": reviewer,
        "kind": "reproduction",
        "date": date,
        "solution_commit": commit,
        "environment": environment,
        "command": command,
        "wall_seconds": round(seconds, 1),
        "peak_memory_mb": round(rss_mb) if rss_mb else None,
        "exit_code": returncode,
        "results": [
            {
                "observable": f"{script_rel} --check 事先声明的全部验收判据",
                "tolerance": "按脚本内冻结的判据与容差（见 SOLUTION.md「复现」）",
                "within_tolerance": ok,
                "exit_code": returncode,
            }
        ],
        "notes": "由 release/tools/record_reproduction.py 生成；状态升级待维护者核对。" if ok
        else "--check 未通过，完整日志附在 PR 中；失败本身是有效复现结果。",
    }


def collect_evidence(record: dict, root: Path, target: str, out_json: Path, log_path: Path) -> bool:
    record["log_sha256"] = hashlib.sha256(log_path.read_bytes()).hexdigest()
    if target in pilot.PILOTS:
        try:
            evidence = pilot.binding(root, target, record["solution_commit"])
            measurements = json.loads(out_json.read_text(encoding="utf-8"))
            rows = pilot.metrics(root, target, measurements)
            record.update(evidence=evidence, measurements=measurements, results=rows)
        except pilot.BAD_REPORT as exc:
            record["results"][0]["within_tolerance"] = False
            record["notes"] = f"逐项证据不完整（{type(exc).__name__}），请核对日志并报告故障。"
            return False
    passed = record["exit_code"] == 0 and all(row["within_tolerance"] for row in record["results"])
    if not passed:
        record["notes"] = "复核未通过，保留本次尝试。请附脱敏日志。"
    return passed


def review_md_entry(record: dict, log_tail: str) -> str:
    rows = record["results"]
    passed = record["exit_code"] == 0 and all(row["within_tolerance"] for row in rows)
    verdict = f"全部 {len(rows)} 项通过" if passed else f"未通过（退出码 {record['exit_code']}）"
    mem = f"，峰值内存约 {record['peak_memory_mb']} MB" if record.get("peak_memory_mb") else ""
    tail = "\n".join(log_tail.strip().splitlines()[-8:])
    for directory, marker in ((tempfile.gettempdir(), "$TMPDIR"), (Path.home(), "$HOME")):
        for path in {str(directory), str(Path(directory).resolve())}:
            if len(path) > 1:
                tail = tail.replace(path, marker)
    tail = re.sub(r"/(?:Users|home)/[^/\s]+/", "$HOME/", tail)
    return (
        f"### {record['date']} · {record['reviewer']}\n\n"
        f"- 被复现版本：`{record['solution_commit']}`\n"
        f"- 环境：{record['environment']}\n"
        f"- 命令：`{record['command']}`\n"
        f"- 结果：{verdict}；墙钟 {record['wall_seconds']} 秒{mem}\n"
        f"- 输出末尾：\n\n```text\n{tail}\n```\n"
    )


def append_review_md(text: str, entry: str) -> str:
    start = text.find(REPRO_HEADING)
    if start < 0:
        return text.rstrip() + f"\n\n{REPRO_HEADING}\n\n{entry}"
    body_start = start + len(REPRO_HEADING)
    nxt = text.find("\n## ", body_start)
    end = len(text) if nxt < 0 else nxt + 1
    body = EMPTY_REPRO_RE.sub("", text[body_start:end]).strip()
    body = f"\n\n{body}\n\n{entry}\n" if body else f"\n\n{entry}\n"
    return text[:body_start] + body + text[end:]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("solution", type=Path, help="解法目录，如 solutions/B16/qaidao-vqe-shot-budget")
    parser.add_argument("--reviewer", required=True, help="你的署名（须与解法作者不同）")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="仓库根目录")
    parser.add_argument("--solution-commit", default=None, help="被复现的提交哈希（缺省自动取最后一次改动该目录的提交）")
    parser.add_argument("--dry-run", action="store_true", help="只运行并打印记录，不写 review.json / REVIEW.md")
    args = parser.parse_args()

    root = args.root.resolve()
    sol_dir = (args.solution if args.solution.is_absolute() else Path.cwd() / args.solution).resolve()
    sol_json, review_json, review_md = sol_dir / "solution.json", sol_dir / "review.json", sol_dir / "REVIEW.md"
    if not sol_json.is_file() or not review_json.is_file():
        raise SystemExit(f"{sol_dir} 不是解法目录（缺 solution.json 或 review.json）")
    solution = json.loads(sol_json.read_text(encoding="utf-8"))
    authors = [a for a in solution.get("authors") or [] if isinstance(a, str)]
    if norm_identity(args.reviewer) in {norm_identity(a) for a in authors}:
        raise SystemExit(f"复现者「{args.reviewer}」是这份解法的作者；独立复现须由作者以外的人完成。")

    commit, verified = resolve_commit(root, sol_dir, args.solution_commit, args.dry_run)
    if not commit:
        print("未取得提交号（这份副本没有 git/jj 记录）：继续运行，改记文件 SHA-256。报告中请写下载日期或链接。")
    elif not verified:
        print(f"注意：提交 {commit} 在当前副本中查不到，将标为未核验。")

    script = main_script(root, solution)
    script_rel = script.relative_to(root).as_posix()
    log_dir = Path(tempfile.mkdtemp(prefix="100skills-repro-"))
    out_json = log_dir / "check.json"
    log_path = log_dir / "run.log"
    cmd = [sys.executable, "-B", str(script), "--check", "--out", str(out_json)]
    shown = f"python -B {script_rel} --check --out \"${{TMPDIR:-/tmp}}/{sol_dir.parent.name.lower()}_check.json\""

    environment = subprocess.run([sys.executable, "-B", "-c", ENV_PROBE], capture_output=True, text=True).stdout.strip()
    print(f"环境：{environment}\n运行：{shown}\n（完整日志写入 {log_path}，首次运行需下载公开输入，请稍候）", flush=True)
    t0 = time.monotonic()
    with log_path.open("w", encoding="utf-8") as log:
        proc = subprocess.run(cmd, cwd=root, stdout=log, stderr=subprocess.STDOUT, text=True,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    seconds = time.monotonic() - t0
    log_text = log_path.read_text(encoding="utf-8", errors="replace")

    record = build_record(
        reviewer=args.reviewer, commit=commit, environment=environment, command=shown, script_rel=script_rel,
        returncode=proc.returncode, seconds=seconds, rss_mb=peak_rss_mb(), date=dt.date.today().isoformat(),
    )
    record["solution_commit_verified"] = verified
    record["solution_files_sha256"] = file_hashes(root, sol_dir)
    target = sol_dir.relative_to(root / "solutions").as_posix()
    passed = collect_evidence(record, root, target, out_json, log_path)
    attachment = log_dir / "reproduction.json"
    attachment.write_text(pilot.canonical(record) + "\n", encoding="utf-8")
    print("\n".join(log_text.strip().splitlines()[-8:]))
    if target in pilot.PILOTS:
        print(f"复现记录：{len(record['results'])} 项，完整 JSON 见报告附件。")
        for row in record["results"]:
            if not row["within_tolerance"]:
                print(f"未通过：{row['observable']}")
    else:
        print("\n复现记录：\n" + json.dumps(record, ensure_ascii=False, indent=2))

    if not args.dry_run:
        review = json.loads(review_json.read_text(encoding="utf-8"))
        review.setdefault("reviews", []).append(record)
        problems = check_review(review, authors, solution_dir=sol_dir)
        if problems:
            raise SystemExit("生成的记录未通过 review.json 校验，未写入：" + "；".join(problems))
        review_json.write_text(json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        md = review_md.read_text(encoding="utf-8") if review_md.is_file() else "# 审核记录\n"
        review_md.write_text(append_review_md(md, review_md_entry(record, log_text)), encoding="utf-8")
        print(f"\n已写入 {review_json.relative_to(root)} 与 {review_md.relative_to(root)}。")
        print("下一步：运行 python3 -I release/tools/check_submissions.py --root .，附上 run.log，用 git commit -s 提交并开 PR。")

    verdict = "通过" if passed else "未通过，请核对日志与逐项证据"
    print(f"\n复核{verdict}（--check 退出码 {proc.returncode}），墙钟 {seconds:.1f} 秒。")
    if not verified:
        print("提交号未核验：这份报告可以提交，维护者会按 solution_files_sha256 比对版本后再认定。")
    print(f"报告附件：{attachment}\n日志：{log_path}（提交前请脱敏）")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
