#!/usr/bin/env python3
"""新建一份解法目录：复制模板，填好题号、作者、标题、方法族与公开输入信息，并生成初始审核记录文件。

用法：python3 -I release/tools/new_solution.py <题号> <名字>-<短名> [--author 署名] [--title 标题] [--family 方法族] [--type 贡献类型] [--root 仓库根]
例如：python3 -I release/tools/new_solution.py B16 alice-shot-budget --author "Alice Wang"
目录名只用 ASCII 字母、数字、点、下划线和连字符；中文署名放在 --author。
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from check_submissions import COMMIT_RE, CONTRIBUTIONS, DIR_RE, METHOD_FAMILIES, METHOD_MAP, NON_NUMERIC  # noqa: E402

DEFAULT_ROOT = HERE.parents[1]


def load_problem(root: Path, pid: str) -> dict | None:
    for path in sorted((root / "problems").glob(f"*/{pid}/problem.json")):
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def head_commit(root: Path) -> str | None:
    """当前检出的提交短哈希，优先尝试 jj @-，再回退 git rev-parse。"""
    for cmd in (
        ["jj", "--no-pager", "log", "-r", "@-", "--no-graph", "-T", "commit_id.short(12)"],
        ["git", "-C", str(root), "rev-parse", "--short=12", "HEAD"],
    ):
        try:
            out = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=True)
        except (OSError, subprocess.CalledProcessError):
            continue
        rev = out.stdout.strip()
        if COMMIT_RE.match(rev):
            return rev
    return None


def default_family(problem: dict) -> str:
    methods = (problem.get("track") or {}).get("methods") or []
    for m in methods:
        if m in METHOD_MAP:
            return METHOD_MAP[m]
    return METHOD_FAMILIES[0]


def prefill_inputs(root: Path, pid: str, problem: dict) -> list[dict] | None:
    starter_inputs = root / "starters" / pid / "inputs.json"
    if starter_inputs.is_file():
        items = json.loads(starter_inputs.read_text(encoding="utf-8"))
        if items:
            return [{"name": s["name"], "url": s["url"], "sha256": s["sha256"]} for s in items]
    ref_input = problem.get("reference_input") or {}
    items = [it for it in (ref_input.get("items") or []) if isinstance(it, dict) and it.get("url")]
    if items:
        return [
            {
                "name": it.get("label") or f"{pid}-input-{idx + 1}",
                "url": it["url"],
                "sha256": it.get("sha256") or "<待填64位小写sha256>",
            }
            for idx, it in enumerate(items)
        ]
    return None


def initial_review_md(pid: str, slug: str) -> str:
    return (
        f"# {pid} · {slug} 审核记录\n\n"
        "## 状态\n\n"
        "- 审核状态：unreviewed。PR 合并只经过格式检查，尚无独立复现，也没有采纳任何命题。\n"
        "- 原题状态：open。\n\n"
        "## 复现记录\n\n"
        "暂无。欢迎认领独立复现：按 SOLUTION.md「复现」一节在干净环境运行，把结果与容差写在这里，并更新 review.json。\n\n"
        "## 采纳范围\n\n"
        "暂无。\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("problem", help="题号，如 B16")
    parser.add_argument("name", help="目录名 <你的名字>-<短名>，只用 ASCII，如 alice-shot-budget")
    parser.add_argument("--author", default=None, help="署名，可以是中文；缺省取目录名第一段")
    parser.add_argument("--title", default=None, help="解法标题，可以之后再改")
    parser.add_argument("--family", choices=METHOD_FAMILIES, default=None, help="主量子方法族；缺省按题目 track.methods 自动映射")
    parser.add_argument("--type", dest="contrib_type", choices=sorted(CONTRIBUTIONS), default=None, help="贡献类型；缺省留模板占位符")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="仓库根目录（测试用）")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    template = root / "solutions" / "_template"
    pid = args.problem.upper()
    problem = load_problem(root, pid)
    if problem is None:
        print(f"找不到题号 {pid}，题号列表见 problems/INDEX.md", file=sys.stderr)
        return 1
    if not DIR_RE.match(args.name):
        print(
            "目录名须为 <你的名字>-<短名>，只用字母、数字、点、下划线和连字符，例如 alice-shot-budget；中文署名请用 --author",
            file=sys.stderr,
        )
        return 1
    dest = root / "solutions" / pid / args.name
    if dest.exists():
        print(f"{dest.relative_to(root)} 已存在，换一个短名", file=sys.stderr)
        return 1

    author = args.author or args.name.split("-", 1)[0]
    sol_title = args.title or "<解法标题>"
    family = args.family or default_family(problem)

    (dest / "code").mkdir(parents=True)
    md = (template / "SOLUTION.md").read_text(encoding="utf-8")
    md = md.replace("<题号>", pid, 1).replace("<解法标题>", sol_title, 1).replace("<你的名字>", author, 1)
    (dest / "SOLUTION.md").write_text(md, encoding="utf-8")

    data = json.loads((template / "solution.json").read_text(encoding="utf-8"))
    data["problem"] = pid
    data["title"] = sol_title
    data["authors"] = [author]
    data["method"]["family"] = family
    if args.contrib_type:
        data["contribution_type"] = args.contrib_type
        if args.contrib_type in NON_NUMERIC:
            data["results"] = []
            data["baseline_comparison"] = []
    if data.get("baseline_comparison"):
        for item in data["baseline_comparison"]:
            if isinstance(item, dict) and "unit" not in item:
                item["unit"] = "<单位>"
    revision = head_commit(root)
    if revision:
        data["problem_revision"] = revision
    inputs = prefill_inputs(root, pid, problem)
    if inputs is not None:
        data["reproducibility"]["inputs"] = inputs
    (dest / "solution.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    review_tpl = template / "review.json"
    review_data = (
        json.loads(review_tpl.read_text(encoding="utf-8"))
        if review_tpl.is_file()
        else {"schema_version": 1, "status": "unreviewed", "application_status": "open", "accepted_claims": [], "reviews": []}
    )
    (dest / "review.json").write_text(json.dumps(review_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (dest / "REVIEW.md").write_text(initial_review_md(pid, args.name), encoding="utf-8")

    rel = dest.relative_to(root)
    print(f"已建好 {rel}/（{pid} · {problem['title']} · 默认方法族 {family}）")
    print("接下来：")
    print(f"  1. 把代码放进 {rel}/code/（单文件 ≤ 5MB；大型数据只填 URL 与 SHA-256）")
    print("  2. 填写 SOLUTION.md 的五节，替换 solution.json 里所有 <...> 占位符（不填完校验不会通过）")
    print("  3. 重建内嵌解法清单的两个展示页，把 release/ 的改动一起提交：")
    print("     python3 -I release/tools/build_promo.py --out release/promo")
    print("     python3 -I release/tools/build_showcase.py --out release/showcase")
    print("  4. python3 -I release/tools/check_submissions.py --root .")
    print("  5. 提交时附 DCO 签名（Signed-off-by: Name <email>，如 git commit -s），然后开 PR")
    print("通过校验只说明格式与证据齐全；独立复现与采纳由非作者审核者另开 PR 更新 review.json 与 REVIEW.md。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
