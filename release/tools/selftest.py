#!/usr/bin/env python3
"""校验工具自身的回归测试：坏样例必须被拒绝，好样例必须通过。只用标准库，不跑科学计算。

用法：python3 -I release/tools/selftest.py [--root <仓库根>]
覆盖：
  - check_submissions（证据完整性、受控方法族、基线单位、审核状态、相对链接与 check_skills）
  - new_solution（脚手架生成与填充后通过 check_submissions 闭环）
  - starters/_common.check（必需指标与异常数值）
  - build_problems（公开源重建、确定性、acceptance_gates、相对链接与版本号）
  - build_promo / build_showcase（--check 与确定性）
  - 仓库规范文档与模板 Markdown 相对链接完整性
全部通过时退出码为 0。
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import copy  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from contextlib import redirect_stdout  # noqa: E402
from pathlib import Path  # noqa: E402

TOOLS_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = TOOLS_DIR.parents[1]
sys.path.insert(0, str(TOOLS_DIR))
sys.path.insert(0, str(DEFAULT_ROOT / "starters"))
import check_submissions as cs  # noqa: E402
import pilot_evidence as pilot  # noqa: E402
import build_promo as promo  # noqa: E402
import record_reproduction as rr  # noqa: E402
from _common import check  # noqa: E402

failures: list[str] = []


def expect(name: str, ok: bool) -> None:
    print(f"  {'✓' if ok else '✗'} {name}")
    if not ok:
        failures.append(name)


def solution_cases(root: Path) -> None:
    print("check_submissions：")
    good = root / "solutions" / "B16" / "qaidao-vqe-shot-budget"
    base = json.loads((good / "solution.json").read_text(encoding="utf-8"))
    problems = cs.known_problems(root)

    def errors(mutate) -> list[str]:
        data = copy.deepcopy(base)
        mutate(data)
        return cs.check_json(data, "B16", problems, root)

    expect("现有 B16 示例通过", errors(lambda d: None) == [])
    expect("非受控 method.family 被拒绝", bool(errors(lambda d: d["method"].update(family="vqe-custom"))))
    expect("8 类受控 method.family 全部可接受", all(errors(lambda d, f=fam: d["method"].update(family=f)) == [] for fam in cs.METHOD_FAMILIES))
    expect("baseline_comparison 缺 unit 被拒绝", bool(errors(lambda d: d["baseline_comparison"][0].pop("unit"))))
    expect("缺 inputs 被拒绝", bool(errors(lambda d: d["reproducibility"].pop("inputs"))))
    expect("输入哈希格式错被拒绝", bool(errors(lambda d: d["reproducibility"]["inputs"][0].update(sha256="abc"))))
    expect("缺 wall_time 被拒绝", bool(errors(lambda d: d["compute"].pop("wall_time"))))
    expect("缺 command 被拒绝", bool(errors(lambda d: d["reproducibility"].pop("command"))))
    expect("代码路径不存在被拒绝", bool(errors(lambda d: d["reproducibility"].update(code=["missing-file.py"]))))
    expect("无种子且无说明被拒绝", bool(errors(lambda d: d["reproducibility"].update(seeds=[]))))
    expect("无误差且无说明被拒绝", bool(errors(lambda d: d["reproducibility"].pop("uncertainty_note"))))
    expect("results.value 为 null 且无原因被拒绝", bool(errors(lambda d: d["results"][0].update(value=None))))
    expect(
        "null 带 status 与 reason 可通过",
        errors(
            lambda d: d["results"].append(
                {"observable": "x", "value": None, "unit": "Ha", "status": "not_evaluable", "reason": "大体系未运行"}
            )
        )
        == [],
    )
    expect("基线 value 为对象被拒绝", bool(errors(lambda d: d["baseline_comparison"][0].update(value={"a": 1}))))
    expect(
        "复数与向量可通过",
        errors(lambda d: d["results"].append({"observable": "z", "value": [{"re": 1.0, "im": -0.5}], "unit": "a.u."})) == [],
    )
    expect("NaN 被拒绝", bool(errors(lambda d: d["results"][0].update(value=float("nan")))))
    expect("solution.json 自填审核状态被拒绝", bool(errors(lambda d: d.update(review_status="accepted"))))
    expect("旧 self_assessment 被拒绝", bool(errors(lambda d: d.update(self_assessment="pass"))))
    expect("文献类贡献可没有数值结果", errors(lambda d: d.update(contribution_type="literature", results=[], baseline_comparison=[])) == [])
    expect("复现类贡献不能没有结果", bool(errors(lambda d: d.update(results=[]))))

    authors = base["authors"]
    repro = {
        "reviewer": "bob",
        "kind": "reproduction",
        "date": "2026-11-03",
        "solution_commit": "d0540d2",
        "environment": "Python 3.12.13; numpy 1.26.4",
        "command": "python run.py",
        "results": [{"observable": "E", "tolerance": "1e-6 Ha", "within_tolerance": True}],
    }
    review = {"schema_version": 1, "status": "unreviewed", "application_status": "open", "accepted_claims": [], "reviews": []}
    good_review_md = "# 审核记录\n\n## 状态\n\n- 审核状态：accepted\n\n## 复现记录\n\n已独立复现。\n\n## 采纳范围\n\n- 采纳命题一。\n"
    expect("unreviewed 记录通过", cs.check_review(review, authors) == [])
    expect("review.json 缺 schema_version 被拒绝", bool(cs.check_review({"status": "unreviewed", "application_status": "open", "reviews": []}, authors)))
    expect("无复现记录却标 independently_reproduced 被拒绝", bool(cs.check_review({**review, "status": "independently_reproduced"}, authors)))
    self_rep = {**repro, "reviewer": f"@{authors[0].upper()}"}
    expect("作者自己（忽略大小写与 @）复现不能升级状态", bool(cs.check_review({**review, "status": "independently_reproduced", "reviews": [self_rep]}, authors)))
    expect("非作者复现可升级为 independently_reproduced", cs.check_review({**review, "status": "independently_reproduced", "reviews": [repro]}, authors, good_review_md) == [])
    expect("非 unreviewed 时 REVIEW.md 残留 <...> 被拒绝", bool(cs.check_review({**review, "status": "reviewed", "reviews": [{**repro, "kind": "format"}]}, authors, good_review_md + "\n<未填占位>\n")))
    expect("非 unreviewed 时 REVIEW.md 缺章节被拒绝", bool(cs.check_review({**review, "status": "reviewed", "reviews": [{**repro, "kind": "format"}]}, authors, "# 审核\n\n## 状态\n\n仅一节\n")))
    expect("accepted 缺 accepted_claims 被拒绝", bool(cs.check_review({**review, "status": "accepted", "reviews": [repro]}, authors)))
    expect(
        "未采纳时不能标原题完成",
        bool(cs.check_review({**review, "status": "reviewed", "application_status": "completed", "reviews": [{**repro, "kind": "format"}]}, authors)),
    )


def skill_and_scaffold_cases(root: Path) -> None:
    print("new_solution 与 check_skills：")
    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp)
        for sub in ("biomedicine/B16", "biomedicine/B22", "applied-materials/M01"):
            src = root / "problems" / sub
            dst = fake / "problems" / sub
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst)
        shutil.copytree(root / "solutions" / "_template", fake / "solutions" / "_template")
        shutil.copytree(root / "skills", fake / "skills")
        shutil.copytree(root / "starters" / "B16", fake / "starters" / "B16", ignore=shutil.ignore_patterns("results.json"))

        new_sol = TOOLS_DIR / "new_solution.py"
        r1 = subprocess.run(
            [sys.executable, "-I", "-B", str(new_sol), "M01", "alice-qpe-bench", "--author", "Alice", "--title", "M01 资源基准", "--root", str(fake)],
            capture_output=True,
            text=True,
        )
        expect("new_solution 支持无 starter 题目并自动映射 family", r1.returncode == 0)
        scaf = fake / "solutions" / "M01" / "alice-qpe-bench"
        scaf_json = json.loads((scaf / "solution.json").read_text(encoding="utf-8"))
        expect("new_solution 生成 code/、review.json、REVIEW.md 并映射 qpe", (scaf / "code").is_dir() and (scaf / "review.json").is_file() and (scaf / "REVIEW.md").is_file() and scaf_json["method"]["family"] == "qpe")
        expect("未填完占位符的新解法被 check_solution 拒绝", bool(cs.check_solution(scaf, cs.known_problems(fake), fake)))

        # 填充完整后可通过 check_solution，同时验证 SOLUTION.md 断链拦截
        (scaf / "code" / "run.py").write_text("print('ok')\n", encoding="utf-8")
        scaf_json.update(
            {
                "problem_revision": "fb614215",
                "contribution_type": "baseline",
                "scope": "仅覆盖 II 驻点 DF 截断验证",
                "method": {"family": "qpe", "quantum_component": "DF-QPE 逻辑成本估算"},
                "results": [{"observable": "lambda", "value": 120.5, "unit": "Ha"}],
                "baseline_comparison": [{"method": "RHF", "value": -7317.95, "unit": "Ha"}],
                "reproducibility": {
                    "code": ["solutions/M01/alice-qpe-bench/code/run.py"],
                    "command": "python solutions/M01/alice-qpe-bench/code/run.py",
                    "environment": "Python 3.12",
                    "seeds": [],
                    "seeds_note": "确定性张量分解",
                    "uncertainty_note": "解析上界无抽样方差",
                    "inputs": [{"name": "FCIDUMP.II", "url": "https://zenodo.org/records/4769113", "sha256": "a" * 64}],
                },
                "compute": {"hardware": "CPU", "qpu": False, "wall_time": "5s"},
                "claims": {"conclusion": "inconclusive", "milestone_status": "partial"},
            }
        )
        (scaf / "solution.json").write_text(json.dumps(scaf_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        clean_sol_md = (
            "# M01 · M01 资源基准\n\n## 方法\n\n使用 [run.py](code/run.py) 计算。\n\n"
            "## 结果\n\nλ = 120.5 Ha。\n\n## 经典对照\n\n与同空间 RHF 对照。\n\n"
            "## 复现\n\n运行 `python solutions/M01/alice-qpe-bench/code/run.py`。\n\n## 局限\n\n不含溶剂校正。\n"
        )
        (scaf / "SOLUTION.md").write_text(clean_sol_md, encoding="utf-8")
        expect("填完占位符且链接有效的新解法通过 check_solution", cs.check_solution(scaf, cs.known_problems(fake), fake) == [])
        (scaf / "SOLUTION.md").write_text(clean_sol_md + "\n断链 [不存在](code/missing.py)\n", encoding="utf-8")
        expect("SOLUTION.md 含无效相对链接时被拒绝", bool(cs.check_solution(scaf, cs.known_problems(fake), fake)))
        (scaf / "SOLUTION.md").write_text(clean_sol_md, encoding="utf-8")

        # 构造两份 accepted 同 family 解法测试 check_skills
        sol2 = fake / "solutions" / "B16" / "bob-qpe-test"
        shutil.copytree(scaf, sol2)
        s2 = copy.deepcopy(scaf_json)
        s2["problem"] = "B16"
        s2["authors"] = ["Bob"]
        s2["reproducibility"]["code"] = ["solutions/B16/bob-qpe-test/code/run.py"]
        s2["reproducibility"]["inputs"] = [{"name": "B16-in", "url": "https://example.com/in", "sha256": "b" * 64}]
        (sol2 / "solution.json").write_text(json.dumps(s2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        acc_review = {
            "schema_version": 1,
            "status": "accepted",
            "application_status": "open",
            "accepted_claims": ["DF 截断阈值验证通过"],
            "reviews": [
                {
                    "reviewer": "charlie",
                    "kind": "reproduction",
                    "date": "2026-11-29",
                    "solution_commit": "fb614215",
                    "environment": "Python 3.12",
                    "command": "python run.py",
                    "results": [{"observable": "lambda", "tolerance": "1e-6 Ha", "within_tolerance": True}],
                }
            ],
        }
        acc_md = "# 审核\n\n## 状态\n\naccepted\n\n## 复现记录\n\nCharlie 独立复现通过。\n\n## 采纳范围\n\n- DF 截断阈值验证通过。\n"
        for d in (scaf, sol2):
            (d / "review.json").write_text(json.dumps(acc_review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            (d / "REVIEW.md").write_text(acc_md, encoding="utf-8")

        skill_dir = fake / "skills" / "qpe-df-resource"
        skill_dir.mkdir(parents=True)
        good_skill = (
            "---\nname: qpe-df-resource\ndescription: 双因子化 QPE 逻辑比特与 Toffoli 资源账本估算\n---\n\n"
            "# 双因子化 QPE 资源估算\n\n## 何时使用\n\n适用于活性空间积分已公开的分子电子结构问题。\n\n"
            "## 输入要求\n\n固定 FCIDUMP 与 SHA-256。\n\n## 步骤\n\n1. 对照 RHF/CCSD(T)；2. 扫描 DF 阈值。\n\n"
            "## 验证方法\n\n在留出驻点积分上核验能差偏差 ≤ 1.6 mHa。\n\n## 失败条件\n\n初态重叠过低或母空间不平衡时失效。\n\n"
            "## 来源解法\n\n"
            "- [M01/alice-qpe-bench](../../solutions/M01/alice-qpe-bench/SOLUTION.md)\n"
            "- [B16/bob-qpe-test](../../solutions/B16/bob-qpe-test/SOLUTION.md)\n"
        )
        (skill_dir / "SKILL.md").write_text(good_skill, encoding="utf-8")
        rep, cnt = cs.check_skills(fake)
        expect("满足沉淀条件的合法 SKILL.md 通过 check_skills", cnt == 1 and rep == {})

        # 破坏性负例
        (skill_dir / "SKILL.md").write_text(good_skill.replace("name: qpe-df-resource", "name: wrong-name"), encoding="utf-8")
        expect("skill frontmatter name 与目录不一致被拒绝", bool(cs.check_skills(fake)[0]))

        (skill_dir / "SKILL.md").write_text(good_skill + "\n残留 <未填占位符>\n", encoding="utf-8")
        expect("SKILL.md 含 <...> 占位符被拒绝", bool(cs.check_skills(fake)[0]))

        only_one = good_skill.splitlines()
        (skill_dir / "SKILL.md").write_text("\n".join(only_one[:-1]) + "\n", encoding="utf-8")
        expect("来源解法不足 2 份被拒绝", bool(cs.check_skills(fake)[0]))
        (skill_dir / "SKILL.md").write_text(good_skill, encoding="utf-8")

        s2["method"]["family"] = "vqe"
        (sol2 / "solution.json").write_text(json.dumps(s2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        expect("来源解法 method.family 不一致被拒绝", bool(cs.check_skills(fake)[0]))
        s2["method"]["family"] = "qpe"
        (sol2 / "solution.json").write_text(json.dumps(s2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        unrev = {**acc_review, "status": "unreviewed", "accepted_claims": [], "reviews": []}
        (sol2 / "review.json").write_text(json.dumps(unrev, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        expect("来源解法未 accepted 时被 check_skills 拒绝", bool(cs.check_skills(fake)[0]))


def reproduction_record_cases(root: Path) -> None:
    print("record_reproduction：")
    sol = root / "solutions" / "B16" / "qaidao-vqe-shot-budget"
    authors = json.loads((sol / "solution.json").read_text(encoding="utf-8"))["authors"]
    review = json.loads((sol / "review.json").read_text(encoding="utf-8"))
    kw = dict(commit="abc1234", environment="macOS；Python 3.12.13", command="python -B x.py --check",
              script_rel="solutions/B16/qaidao-vqe-shot-budget/code/shot_budget.py", seconds=30.0, rss_mb=512.0, date="2026-12-05")
    ok_rec = rr.build_record(reviewer="Alice", returncode=0, **kw)
    bad_rec = rr.build_record(reviewer="Alice", returncode=1, **kw)
    expect("脚本主文件可从 reproducibility.code 找到", rr.main_script(root, json.loads((sol / "solution.json").read_text(encoding="utf-8"))).name == "shot_budget.py")
    passing = {**review, "status": "independently_reproduced", "reviews": [ok_rec]}
    expect("通过的非作者复现记录满足 independently_reproduced 校验", not cs.check_review(passing, authors))
    failing = {**review, "status": "independently_reproduced", "reviews": [bad_rec]}
    expect("未通过的复现记录不能支撑 independently_reproduced", bool(cs.check_review(failing, authors)))
    expect("unreviewed 状态下追加失败记录仍是合法 review.json", not cs.check_review({**review, "reviews": [bad_rec]}, authors))
    md = (sol / "REVIEW.md").read_text(encoding="utf-8")
    new_md = rr.append_review_md(md, rr.review_md_entry(ok_rec, "line <x>\n验收判据全部满足。"))
    expect("REVIEW.md 追加后保留三节、去掉「暂无」占位并写入记录",
           not cs.check_sections(new_md, cs.REVIEW_SECTIONS, "REVIEW.md") and "### 2026-12-05 · Alice" in new_md
           and "暂无。欢迎认领" not in new_md and new_md.index("### 2026-12-05") < new_md.index("## 采纳范围"))
    redacted = rr.review_md_entry(ok_rec, f"{Path.home()}/test.py {tempfile.gettempdir()}/run.log /Users/private-name/x")
    expect("复现日志自动隐去主目录和临时目录", all(x not in redacted for x in (str(Path.home()), tempfile.gettempdir(), "private-name")))
    expect("日志尾部放进代码块，不触发占位符检查", not cs.PLACEHOLDER_RE.search(cs.strip_code(new_md)))
    with tempfile.TemporaryDirectory() as td:
        bare = Path(td).resolve()
        copied = bare / "solutions" / "B16" / sol.name
        shutil.copytree(sol, copied)

        def refused(claimed) -> bool:
            try:
                rr.resolve_commit(bare, copied, claimed, dry_run=False)
            except SystemExit:
                return True
            return False

        expect("无版本记录的副本可 --dry-run，提交号留空", rr.resolve_commit(bare, copied, None, dry_run=True) == (None, False))
        expect("查不到的手填提交号标为未核验", rr.resolve_commit(bare, copied, "4eb4a05abcde", dry_run=True) == ("4eb4a05abcde", False))
        expect("缺失或查不到的提交号不能写入 review.json", refused(None) and refused("4eb4a05abcde"))
        hashes = rr.file_hashes(bare, copied)
        expect("文件摘要覆盖 solution.json 与主脚本", hashes == rr.file_hashes(root, sol) and len(hashes) >= 2)
        expect("缺提交号的记录不能支撑晋级", bool(cs.check_review({**passing, "reviews": [{**ok_rec, "solution_commit": None}]}, authors)))


def portability_cases(root: Path) -> None:
    print("跨平台命令与表单：")
    docs = [p for pat in ("*/*/SOLUTION.md", "*/*/solution.json", "*/*/code/*.py") for p in (root / "solutions").glob(pat)]
    expect("解法命令在未设置 TMPDIR 时仍有默认目录", not [p for p in docs if "$TMPDIR" in p.read_text(encoding="utf-8")])
    expect("mise 任务不依赖 bash 专有的 pipefail", "pipefail" not in (root / "mise.toml").read_text(encoding="utf-8"))


def pilot_cases(root: Path) -> None:
    print("试点复现证据：")
    # B16 的两份试点解法会导入热身程序。几何变化必须使旧证据失效。
    with tempfile.TemporaryDirectory() as td:
        copy_root = Path(td)
        for folder in ("solutions/B16", "starters", "problems/biomedicine/B16"):
            shutil.copytree(root / folder, copy_root / folder,
                            ignore=shutil.ignore_patterns(".cache", "__pycache__", "results.json"))
        geometry = copy_root / "starters" / "B16" / "geometries.json"
        geometry.write_bytes(geometry.read_bytes() + b" ")
        for key in (pilot.BUDGET, pilot.ADAPTIVE):
            expect(f"{key} 复现证据绑定本地坐标",
                   pilot.binding(copy_root, key, "abc1234") != pilot.binding(root, key, "abc1234"))
    for target, (script, reference, profile) in pilot.PILOTS.items():
        sol = root / "solutions" / target
        authors = json.loads((sol / "solution.json").read_text(encoding="utf-8"))["authors"]
        report = json.loads((sol / "data" / f"{reference}.json").read_text(encoding="utf-8"))
        if target == pilot.C07:
            # Convert the archived historical-32 fixture to the full branch-wise test protocol.
            report["full17_sampling"] = profile
            report["shots_drawn"] = dict.fromkeys(("full17", "povm", "spectral"), 94_556_160)
            report["shots_drawn"]["discrete"] = 14_053_376
            for sample in report["continuous_readout_comparison_M8192"]:
                case = sample["spin_convention"], sample["hbar_J_s"]
                sample["full17_median_max_error"] = pilot.BRANCH_MEDIANS[case]

        def errors(entry: dict, status="independently_reproduced") -> list[str]:
            review = {"schema_version": 1, "status": status, "reviews": [entry],
                      "application_status": "open", "accepted_claims": ["仅验指定预算"]}
            return cs.check_review(review, authors, solution_dir=sol)

        rel = f"solutions/{target}/code/{script}.py"
        entry = rr.build_record(reviewer="Bob", commit="abc1234", environment="test",
                                command=f"python -B {rel} --check --out check.json", script_rel=rel,
                                returncode=0, seconds=1, rss_mb=128, date="2026-12-12")
        expect(f"{script} 旧汇总可保留但不能晋级", not errors(entry, "unreviewed") and bool(errors(entry)))
        with tempfile.TemporaryDirectory() as td:
            result, log = Path(td) / "check.json", Path(td) / "run.log"
            result.write_text(json.dumps(report), encoding="utf-8")
            log.write_text("synthetic fixture", encoding="utf-8")
            ok = rr.collect_evidence(entry, root, target, result, log)
            expect(f"{script} 逐项证据可通过", ok and not errors(json.loads(pilot.canonical(entry)), "accepted"))
            result.write_text("{}", encoding="utf-8")
            broken = copy.deepcopy(entry)
            expect(f"{script} 不完整输出保留失败记录",
                   not rr.collect_evidence(broken, root, target, result, log)
                   and not errors(broken, "unreviewed") and bool(errors(broken)))
        rows = entry["results"]
        evidence = entry["evidence"]
        for case, updates in (
            ("缺指标", {"results": rows[:-1]}),
            ("重复", {"results": rows + [rows[0]]}),
            ("自审", {"reviewer": "@" + authors[0].upper()}),
            ("旧提交", {"solution_commit": "decade7"}),
            ("过期代码", {"evidence": {**evidence, "version_sha256": "0" * 64}}),
            ("错输入", {"evidence": {**evidence, "input_sha256": ["0" * 64]}}),
            ("热身", {"evidence": {**evidence, "profile": "quick"}}),
            ("失败退出码", {"exit_code": 1}),
            ("缺日志摘要", {"log_sha256": ""}),
            ("NaN", {"measurements": {**report, "unexpected": math.nan}}),
            ("伪造通过", {"results": [{**rows[0], "observed": -999}, *rows[1:]]}),
        ):
            expect(f"{script} 拒绝{case}", bool(errors({**entry, **updates}, "accepted")))
        if target == pilot.C07:
            report["shots_drawn"]["full17"] -= 1
        elif target == pilot.BUDGET:
            report["species"]["5"]["scan"].pop()
        else:
            report["species"]["5"]["budgets"].pop()
        rows = pilot.metrics(root, target, report)
        expect(f"{script} 拒绝缺少预算的实测",
               not all(r["within_tolerance"] for r in rows) and bool(errors({**entry, "measurements": report, "results": rows})))


def starter_cases(root: Path) -> None:
    print("starters/_common.check：")
    path = root / "starters" / "B16" / "expected.json"
    values = {k: v["value"] for k, v in json.loads(path.read_text(encoding="utf-8"))["values"].items()}
    quick = {k: values[k] for k in ("E_CAS2[H2O]", "E_CAS2[5]", "E_VQE[H2O]", "E_VQE[5]")}

    def run(results: dict, profile: str = "quick") -> bool:
        with redirect_stdout(io.StringIO()):
            return check(results, path, profile)

    expect("空结果失败", not run({}))
    expect("quick 四项齐全通过", run(quick))
    expect("缺一项必需指标失败", not run({k: v for k, v in quick.items() if k != "E_VQE[5]"}))
    expect("NaN 失败", not run({**quick, "E_VQE[5]": float("nan")}))
    expect("Infinity 失败", not run({**quick, "E_VQE[5]": float("inf")}))
    expect("超差失败", not run({**quick, "E_VQE[5]": quick["E_VQE[5]"] + 1e-5}))
    expect("full 模式缺额外指标失败", not run(quick, "full"))
    expect("full 模式齐全通过", run(values, "full"))
    expect("未知运行模式失败", not run(quick, "quik"))
    tests = root / "starters" / "test_starters.py"
    result = subprocess.run([sys.executable, "-I", "-B", str(tests)], capture_output=True, text=True)
    if result.returncode:
        print(result.stderr)
    expect("离线输入、历史回归和研究题自检（仅合成数据）", result.returncode == 0)


def build_cases(root: Path) -> None:
    print("build_problems：")
    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp)
        shutil.copytree(root / "problems", fake / "problems")
        shutil.copytree(root / "starters", fake / "starters", ignore=shutil.ignore_patterns(".cache", "__pycache__", "results.json"))
        (fake / "release" / "tools").mkdir(parents=True)
        shutil.copy(root / "release" / "stats.json", fake / "release")
        tool = fake / "release" / "tools" / "build_problems.py"
        shutil.copy(TOOLS_DIR / "build_problems.py", tool)

        def build(*extra: str) -> int:
            return subprocess.run([sys.executable, "-I", "-B", str(tool), "--root", str(fake), *extra], capture_output=True, cwd=fake).returncode

        def snapshot() -> dict[str, bytes]:
            return {p.relative_to(fake).as_posix(): p.read_bytes() for p in fake.rglob("*") if p.is_file() and ".git" not in p.parts}

        expect("仅凭公开文件即可重建且与已提交生成物一致", build("--check") == 0)
        before = snapshot()
        build()
        build()
        expect("连续两次构建结果逐字节一致", snapshot() == before)

        b04 = fake / "problems" / "biomedicine" / "B04"
        # 互动站逐题提取五条编号规则和第一段输入说明，历史测试不再占用新版标题。
        for pid in ("B02", "B04", "B13", "C02", "M17"):
            case_dir = next((fake / "problems").glob(f"*/{pid}"))
            text = (case_dir / "PROBLEM.md").read_text(encoding="utf-8")
            rules = text.split("## 什么算解", 1)[1].split("\n## ", 1)[0]
            expect(f"{pid} 保留互动站五项规则和输入说明",
                   sum(line.startswith(f"{i}. **") for line in rules.splitlines() for i in range(1, 6)) == 5
                   and "## 基准输入" in text)
            if pid in ("B02", "B04"):
                expect(f"{pid} 保留题设输入，隔离旧版测试与参照",
                       "REFERENCE.md" not in text and "](BENCHMARK.md)" not in text
                       and text.count("](input.json)") == 1 and "/bounty" not in text
                       and "## 生物医药 · " in text)
                continue
            if pid != "B13":
                continue
            expect(f"{pid} 悬赏要求只列一次，保留互动站五项规则和材料入口",
                   text.index("## 悬赏测试") < text.index("## 完整开放题")
                   and text.count("定量验收与资源门限") == 1
                   and text.count("](input.json)") == 1 and "](BACKGROUND.md)" in text
                   and f"https://qaidao.github.io/100-skills/frontiers/#p/{pid}/bounty" in text
                   and "### 原案例说明" not in text)
        cases = [json.loads(p.read_text(encoding="utf-8")) for p in (fake / "problems").glob("*/*/problem.json")]
        expect("除本期保留的三题外，每题有论文依据、留出测试和独立验收",
               {c["id"] for c in cases if "research" not in c} == {"B13", "C02", "M17"}
               and all(c.get("acceptance_gates") for c in cases))
        studies = [p for p in cases if "research" in p]
        for p in studies:
            brief = (fake / "problems" / p["area"] / p["id"] / "PROBLEM.md").read_text(encoding="utf-8")
            assert p["research"]["setup"] in brief and p["research"]["test"] in brief
            assert not any(marker in brief for marker in ("REFERENCE.md", "本地 CPU 结果", "校准数值", "starters/benchmarks"))
        expect("研究题保留完整题设、验收与来源，隔离求解器和历史结果", len(studies) == 97)
        for name in ("F10", "M06", "B32"):
            folder = next((fake / "problems").glob(f"*/{name}/inputs"))
            fixture = next(folder.glob("*.json"))
            content = fixture.read_bytes()
            fixture.write_bytes(b"{}")
            expect(f"题设输入 {name} 损坏时拒绝构建", build() != 0)
            fixture.write_bytes(content)
        with tempfile.TemporaryDirectory(dir=folder):
            expect("未登记的随题目录不进入公开题包", build() != 0)
        with tempfile.TemporaryDirectory(dir=fake) as tmpdir:
            scratch = Path(tmpdir)
            bench = fake / "starters" / "benchmarks"
            scratch.rename(bench)
            try:
                expect("旧版求解目录回流时阻止发布", build() != 0)
            finally:
                bench.rename(scratch)
        for name in ("input.json", "BENCHMARK.md"):
            fixture = b04 / name
            content = fixture.read_bytes()
            fixture.write_bytes(b"")
            expect(f"悬赏材料 {name} 损坏时拒绝构建", build() != 0)
            fixture.write_bytes(content)

        meta = fake / "problems" / "biomedicine" / "B16" / "problem.json"
        previous = meta.read_bytes()
        entry = json.loads(previous)
        entry["research"]["gap"] += "补充一个待检验问题。"
        meta.write_text(json.dumps(entry), encoding="utf-8")
        build()
        after = snapshot()
        changed = sorted(k for k in after if after[k] != before.get(k))
        expect("改一个待检验问题只改该题源与它的 PROBLEM.md",
               changed == ["problems/biomedicine/B16/PROBLEM.md", "problems/biomedicine/B16/problem.json"])
        meta.write_bytes(previous)
        build()

        # acceptance_gates 校验与渲染测试
        meta = fake / "problems" / "biomedicine" / "B14" / "problem.json"
        good = meta.read_text(encoding="utf-8")
        data = json.loads(good)
        for key, value in (("published_online", "2026-08-24"), ("published_online", "2026-09-31"),
                           ("url", "https://doi.org/10.1000/wrong"), ("type", "预印本"), ("supports", ""),
                           ("author_count", 0), ("first_author", ""), ("locator", ""),
                           ("evidence_url", "https://arxiv.org/abs/2607.19467"), ("access_level", "abstract")):
            broken = json.loads(good)
            paper = next(p for p in broken["sources"] if p["id"] == broken["research"]["source"])
            paper[key] = value
            meta.write_text(json.dumps(broken), encoding="utf-8")
            expect(f"无效研究来源 {key}={value!r} 阻止写入", build() != 0)
        for key, value in (("scale", ""), ("tags", []), ("tags", [" "])):
            broken = json.loads(good)
            broken[key] = value
            meta.write_text(json.dumps(broken), encoding="utf-8")
            expect(f"缺少规模或关键词 {key}={value!r} 阻止写入", build() != 0)
        for key, value in (("test", ""), ("source", "unknown"), ("application", "未分类"), ("pilot", {}),
                           ("extension", {"title": "题目", "protocol": "比较", "result": "泄漏"}),
                           ("inputs", [{"file": "../leak.json", "label": "数据", "sha256": "x"}])):
            broken = json.loads(good)
            broken["research"][key] = value
            meta.write_text(json.dumps(broken), encoding="utf-8")
            expect(f"缺失或错误的研究题字段 {key} 阻止写入", build() != 0)
        data["acceptance_gates"] = {"accuracy_target": "≤ 0.002"}
        meta.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        expect("缺键的 acceptance_gates 被拒绝", build("--check") != 0)
        data["acceptance_gates"] = {
            "accuracy_target": "布居误差 ≤ 0.002",
            "physical_checks": "迹守恒与半正定性",
            "resource_ledger": "门深与轨迹数分开计账",
        }
        meta.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        expect("合法 acceptance_gates 构建通过并写入 PROBLEM.md", build() == 0 and "定量验收与资源门限" in (fake / "problems" / "biomedicine" / "B14" / "PROBLEM.md").read_text(encoding="utf-8"))
        meta.write_text(good, encoding="utf-8")
        build()

        data = json.loads(good)
        data.pop("system")
        meta.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        frozen = snapshot()
        expect("源不合规时非零退出", build() != 0)
        expect("源不合规时不写任何生成物", snapshot() == frozen)
        meta.write_text(good, encoding="utf-8")

        data = json.loads(good)
        data["reference_input"].pop("kind")
        meta.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        expect("缺 reference_input.kind 被拒绝", build("--check") != 0)
        data = json.loads(good)
        data["track"]["methods"] = ["未知方法"]
        meta.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        expect("非法 track.methods 被拒绝", build("--check") != 0)
        meta.write_text(good, encoding="utf-8")

        bg14 = fake / "problems" / "biomedicine" / "B14" / "BACKGROUND.md"
        original = bg14.read_text(encoding="utf-8")
        bg14.write_text(original + "\n见 [原始结果](results/raw.json)。\n", encoding="utf-8")
        expect("指向不存在文件的链接被拒绝", build("--check") != 0)
        bg14.write_text(original, encoding="utf-8")

        git = ["git", "-C", str(fake), "-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "base"], check=True)
        bg14.write_text(original + "\n改了一句。\n", encoding="utf-8")
        build()
        expect("改了源却没升 version 被拒绝", build("--check", "--base", "HEAD") != 0)
        data = json.loads(good)
        data["version"] += 1
        meta.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        build()
        expect("升 version 后通过", build("--check", "--base", "HEAD") == 0)


def promo_and_showcase_cases(root: Path) -> None:
    print("build_promo 与 build_showcase：")
    promo_tool = TOOLS_DIR / "build_promo.py"
    showcase_tool = TOOLS_DIR / "build_showcase.py"

    def run_promo(*extra: str) -> int:
        return subprocess.run([sys.executable, "-I", "-B", str(promo_tool), "--root", str(root), *extra], capture_output=True, cwd=root).returncode

    def run_showcase(*extra: str) -> int:
        return subprocess.run([sys.executable, "-I", "-B", str(showcase_tool), "--root", str(root), *extra], capture_output=True, cwd=root).returncode

    expect("已提交 promo 展示页与题库源一致", run_promo("--out", str(root / "release" / "promo"), "--check") == 0)
    expect("已提交 showcase 展示页与题库源一致", run_showcase("--out", str(root / "release" / "showcase"), "--check") == 0)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "promo"
        out.mkdir()
        expect("缺失 promo 时 --check 失败", run_promo("--out", str(out), "--check") != 0)
        expect("缺失时 --check 不写文件", not (out / "index.html").exists())
        (out / "index.html").write_text("stale", encoding="utf-8")
        expect("过期 promo 时 --check 失败", run_promo("--out", str(out), "--check") != 0)
        expect("过期时 --check 不覆写文件", (out / "index.html").read_text(encoding="utf-8") == "stale")

        sout = Path(td) / "showcase"
        expect("showcase 可向空目录完整生成并紧接通过 --check", run_showcase("--out", str(sout)) == 0 and run_showcase("--out", str(sout), "--check") == 0)
        (sout / "index.html").write_text("stale", encoding="utf-8")
        expect("过期 showcase 时 --check 失败", run_showcase("--out", str(sout), "--check") != 0)


def stale_page_cases(root: Path) -> None:
    print("新增解法后的展示页同步：")
    expect("当前仓库展示页未过期", cs.stale_pages(root) == [])
    with tempfile.TemporaryDirectory() as td:
        fake = Path(td)
        ignore = shutil.ignore_patterns(".cache", "__pycache__")
        for sub in ("problems", "solutions", "milestones", "skills", "starters", "release/promo", "release/showcase"):
            shutil.copytree(root / sub, fake / sub, ignore=ignore)
        shutil.copy(root / "release" / "stats.json", fake / "release")
        shutil.copy(root / "CHANGELOG.md", fake)
        checker = [sys.executable, "-I", "-B", str(TOOLS_DIR / "check_submissions.py"), "--root", str(fake)]
        before = subprocess.run(checker, capture_output=True, text=True)
        expect("复制的仓库通过 check_submissions", before.returncode == 0)
        source = fake / "solutions" / "C07" / "qaidao-kraus-step-vs-eigenreadout"
        shutil.copytree(source, source.with_name("alice-new-solution"))
        after = subprocess.run(checker, capture_output=True, text=True)
        expect("新增解法未重建展示页时 check_submissions 失败并给出两条命令",
               after.returncode == 1 and all(f"build_{n}.py --out release/{n}" in after.stdout for n in ("promo", "showcase")))
        for name in ("promo", "showcase"):
            subprocess.run([sys.executable, "-I", "-B", str(TOOLS_DIR / f"build_{name}.py"), "--root", str(fake),
                            "--out", str(fake / "release" / name)], capture_output=True, check=True)
        expect("按提示重建后 check_submissions 通过", subprocess.run(checker, capture_output=True).returncode == 0)
    for rel in ("CONTRIBUTING.md", "CONTRIBUTING.en.md", "release/tools/new_solution.py"):
        text = (root / rel).read_text(encoding="utf-8")
        expect(f"{rel} 的提交流程包含重建展示页", text.find("build_showcase.py") != -1
               and text.find("build_showcase.py") < text.find("check_submissions.py --root ."))


def repo_markdown_links(root: Path) -> None:
    print("规范文档与模板相对链接：")
    targets: list[Path] = [
        root / "README.md",
        root / "CHANGELOG.md",
        root / "CONTRIBUTING.md",
        root / "CONTRIBUTING.en.md",
    ]
    for folder in ("skills", "solutions/_template", "starters", "milestones", "release"):
        base = root / folder
        if base.is_dir():
            targets.extend(sorted(p for p in base.rglob("*.md") if ".cache" not in p.parts))
    link_errors: list[str] = []
    for md in targets:
        if md.is_file():
            errs = cs.check_md_links(md, root)
            link_errors.extend(f"{md.relative_to(root)}: {e}" for e in errs)
    if link_errors:
        for err in link_errors:
            print(f"    ! {err}")
    expect(f"全仓 {len(targets)} 份社区规范与模板 Markdown 零断链", link_errors == [])


def event_cases(root: Path) -> None:
    print("活动入口与任务板：")
    problems, stats = promo.load_problems(root)
    section = promo.pilot_section(problems, stats)
    for name in ("promo", "showcase"):
        page = (root / "release" / name / "index.html").read_text(encoding="utf-8")
        expect(f"{name} 使用相同的四项活动入口", page.count(section) == 1)
    for file in ("README.md", "starters/FIRST-30-MIN.md", "solutions/REPRODUCE.md"):
        text = (root / file).read_text(encoding="utf-8")
        expect(f"{file} 可直接打开报告表单", "issues/new?template=reproduction.yml" in text)
    board = (root / "milestones/README.md").read_text(encoding="utf-8")
    for problem in problems:
        for m in problem["milestones"]:
            match = [line for line in board.splitlines() if line.startswith(f'| [{m["id"]}](')]
            expect(f'{m["id"]} 状态与任务板一致', len(match) == 1 and f'| {m["status"]} |' in match[0])
    pair = next(p for p in problems if p["id"] == "B16")
    pair["solutions"] = [dict(s, status="accepted") for s in pair["solutions"][:2]]
    stats = promo.community_stats(root, [pair])
    expect("同题两份采纳只点亮一格", stats["accepted_solutions"] == 2 and stats["accepted_problems"] == 1
           and promo.board([pair], {**stats, "total_problems": 1}).count("has-sol accepted") == 1)
    expect("已采纳从待复现列表移除", all(s["slug"] not in promo.pilot_section(problems, stats) for s in pair["solutions"]))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="仓库根目录（测试用）")
    root = Path(parser.parse_args().root).resolve()

    solution_cases(root)
    skill_and_scaffold_cases(root)
    reproduction_record_cases(root)
    portability_cases(root)
    pilot_cases(root)
    event_cases(root)
    starter_cases(root)
    build_cases(root)
    promo_and_showcase_cases(root)
    stale_page_cases(root)
    repo_markdown_links(root)
    if failures:
        print(f"\n{len(failures)} 项失败：{failures}")
        return 1
    print("\n全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
