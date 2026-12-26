#!/usr/bin/env python3
"""从仓库内的公开源确定性地生成题库的说明页与索引。只读本仓库，不读私有目录、不读时钟、不联网。

每题目录 problems/<领域>/<题号>/ 里：
  源（可以直接改，改动走 PR）：problem.json、BACKGROUND.md、REFERENCE.md、BENCHMARK.md、input.json、*.svg
  生成物（勿手改）：PROBLEM.md
另生成 problems/INDEX.md、problems/RESEARCH.md、各领域索引与 release/stats.json。

用法：
  python3 -I release/tools/build_problems.py           # 校验源并更新生成物，只写有变化的文件
  python3 -I release/tools/build_problems.py --check   # 只校验：源不合规或生成物过期时退出码为 1
改了一道题的源要把 problem.json 的 version 加 1，CI 会对照 PR 的基线检查（--base）。
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import ast  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from datetime import date  # noqa: E402
from pathlib import Path  # noqa: E402

DOMAINS = {
    "biomedicine": ("B", "生物医药"),
    "applied-materials": ("M", "应用材料"),
    "model-dynamics": ("F", "材料模型与动力学"),
    "extensions": ("C", "交叉方向与算法"),
}
STATEMENT = (
    ("system", "研究体系"),
    ("observable", "可观测量"),
    ("classical_baseline", "经典基线"),
    ("quantum_role", "量子方法的角色"),
    ("decision", "研发决策"),
)
ACCEPTANCE_GATES = (
    ("accuracy_target", "目标精度"),
    ("physical_checks", "物理与收敛检验"),
    ("resource_ledger", "资源账本"),
)
BOUNTY_URL = "https://qaidao.github.io/100-skills/frontiers/#p/{}/bounty"
GATE_KEYS = {k for k, _ in ACCEPTANCE_GATES}
RESEARCH_WINDOW = ("2026-08-25", "2026-12-25")
APPLICATIONS = ("材料计算", "生物医药")
EVIDENCE = {
    "abstract": "出版摘要", "data_note": "摘要与数据声明", "published_text": "出版正文",
    "author_text": "作者版正文", "earlier_text": "摘要与同组早期稿",
    "supplement": "出版摘要与补充材料", "records": "出版摘要与作者数据",
}
REQUIRED = ("id", "version", "title", "domain", "subdomain", *(k for k, _ in STATEMENT), "track", "area", "has_reference")
LEVELS = ("热身", "进阶", "前沿")
BACKGROUNDS = ("量子化学", "凝聚态与动力学", "优化与算法")
METHODS = (
    "QPE",
    "VQE",
    "SQD",
    "动力学/模拟",
    "量子退火/QAOA",
    "振幅估计/采样",
    "线性求解/QLSA",
    "量子嵌入/混合",
)
SOURCE_FILES = ("problem.json", "BACKGROUND.md", "REFERENCE.md", "BENCHMARK.md", "input.json")
STATUS_LABEL = {"incomplete": "未完成（incomplete）"}
INPUT_KIND_LABEL = {"public": "公开", "substitute": "替代", "self_build": "自建"}
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)[^)]*\)")
HEADING_RE = re.compile(r"^(#{1,4}) ", re.MULTILINE)
FORBIDDEN = ("本地证据，未随题库发布",)
TO_ROOT = "../../.."
INPUT_LEAD = {
    "public": "解法默认使用下列输入，以便与现有参照和其他解法直接比较；改用其他输入时请说明理由。",
    "substitute": "原文输入没有完全公开。下表是参照运行实际使用的替代输入，解法可以沿用以便直接比较；"
    "取得原文输入或改用其他输入时请说明理由。",
    "self_build": "原文输入没有公开，也没有可直接运行的替代输入，解法需要自建模型并写明来源与哈希。"
    "下表只列出已知的公开材料。",
}


class SourceError(Exception):
    pass


def cell(text: object) -> str:
    return str(text or "").replace("|", "\\|").replace("\n", " ")


def dump_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def strip_code(text: str) -> str:
    return INLINE_CODE_RE.sub("", FENCE_RE.sub("", text))


def pilot_command(case: dict) -> str:
    flag = " --download" if case["research"]["pilot"]["download"] else ""
    return f"python -B starters/benchmarks {case['id']}{flag} --check"


def byline(paper: dict) -> str:
    return paper["first_author"] + (" 等" if paper["author_count"] > 1 else "")


def evidence_text(paper: dict) -> str:
    level = EVIDENCE[paper["access_level"]]
    return f"{level} · {paper['locator']}" if paper.get("locator") else level


def evidence_markdown(paper: dict) -> str:
    text = evidence_text(paper)
    return f"[{text}]({paper['evidence_url']})" if paper.get("evidence_url") else text


def research_card(case: dict) -> dict:
    """两个展示页和题面从同一份来源记录取题名、证据和 DOI。"""
    research = case["research"]
    paper = next(p for p in case["sources"] if p["id"] == research["source"])
    card = dict(research, size=case["scale"], paper=paper,
                byline=byline(paper), evidence=evidence_text(paper))
    if "pilot" in research:
        card["command"] = pilot_command(case)
    if "challenge" in research:
        card["challenge_command"] = pilot_command(case) + " --challenge"
    return card


def validate_research(case: dict) -> list[str]:
    def filled(item: dict, keys: tuple[str, ...]) -> bool:
        return all(isinstance(item.get(k), str) and item[k].strip() for k in keys)

    spec = case.get("research")
    if not isinstance(spec, dict) or not filled(spec, ("source", "gap", "setup", "test")):
        return ["research 须说明论文来源、问题、输入和留出测试"]
    errors = []
    if spec.get("application") not in APPLICATIONS or spec.get("relation") not in ("方法迁移", "直接延伸"):
        errors.append("研究题须标明应用领域和与论文的关系")
    if not case.get("acceptance_gates") or not case.get("reference_input"):
        errors.append("研究题须有定量标准和基准输入")
    tags = case.get("tags")
    if (not filled(case, ("scale",)) or not isinstance(tags, list) or not tags
            or not all(isinstance(t, str) and t.strip() for t in tags)):
        errors.append("研究题须标明计算规模和可检索的关键词")
    pilot = spec.get("pilot")
    if (not isinstance(pilot, dict) or not filled(pilot, ("scope", "next"))
            or pilot.get("origin") not in ("公开数据", "派生输入", "题设模型", "合成对照")
            or pilot.get("coverage") not in ("固定模型输入齐备", "部分输入", "仅方法对照")
            or pilot.get("download") is not False):
        errors.append("研究题须提供离线校准、输入类型、覆盖范围和下一项可检验实验")
    for layer in ("pilot", "challenge"):
        if layer not in spec:
            continue
        control = spec[layer]
        if not isinstance(control, dict):
            errors.append(f"{layer} 应为实验对象")
            continue
        if "second" in control:
            if layer == "pilot" and not filled(control, ("second",)):
                errors.append("第二实现须给出交叉核对方法")
            if layer == "challenge" and (control["second"] is not True or not isinstance(pilot, dict)
                                          or not pilot.get("second")):
                errors.append("扩展实验标记第二实现时必须包含对应的基础校准")
        if layer == "challenge" and (not filled(control, ("title", "protocol", "result"))
                                     or ("paper_control" in control and not filled(control, ("paper_control",)))):
            errors.append("扩展实验须给出问题、计算约定和有边界的结果")
        if "data_source" in control:
            origin = control["data_source"]
            if (not isinstance(origin, dict) or not filled(origin, ("label", "url"))
                    or re.search(r"[\[\]\r\n]", origin["label"])
                    or not re.fullmatch(r"https://[a-zA-Z0-9.-]+/[^\s<>\"'()]+", origin["url"])):
                errors.append("数值输入来源须含说明与 HTTPS 链接")
        checks = control.get("checks")
        if not isinstance(checks, list) or not checks:
            errors.append(f"{layer} 缺少可复核观测量")
            continue
        paths = set()
        for m in checks:
            if (not isinstance(m, dict) or not filled(m, ("path", "label")) or m["path"] in paths
                    or any(p in ("", ".", "..") for p in m["path"].split("/"))
                    or any(type(m.get(k)) not in (int, float) or not math.isfinite(m[k]) for k in ("value", "atol"))
                    or m["atol"] < 0):
                errors.append(f"{layer} 核对值须有唯一路径、标签、有限数值和非负绝对容差")
                break
            paths.add(m["path"])
    sources = case.get("sources")
    papers = [s for s in sources if isinstance(s, dict) and s.get("id") == spec["source"]] if isinstance(sources, list) else []
    if len(papers) != 1 or not filled(papers[0], ("journal", "title", "published_online", "doi", "url", "supports")):
        return errors + ["research.source 须唯一指向一篇有在线发表日、刊物、DOI 和证据说明的论文"]
    p = papers[0]
    extra = spec.get("challenge")
    if isinstance(extra, dict) and ("paper_control" in extra or "paper_level" in extra):
        if (not filled(extra, ("paper_control",))
                or extra.get("paper_level") not in ("数据核算", "同模型对照", "公式检验")
                or p.get("access_level") not in ("author_text", "published_text", "supplement", "records")
                or (p.get("access_level") == "records" and extra.get("paper_level") != "数据核算")):
            errors.append("原文对照须有同篇正文、补充材料或原始数据并声明核对范围。只读作者数据时仅支持数据核算")
    try:
        published = date.fromisoformat(p["published_online"])
        if (published.isoformat() != p["published_online"] or p.get("year") != published.year
                or not RESEARCH_WINDOW[0] <= published.isoformat() <= RESEARCH_WINDOW[1]):
            raise ValueError
    except ValueError:
        errors.append("论文正式在线发表日无效、年份不符或超出本期窗口")
    if not re.fullmatch(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", p["doi"]) or p["url"] != "https://doi.org/" + p["doi"]:
        errors.append("DOI 与正式链接不符")
    if not filled(p, ("first_author",)) or type(p.get("author_count")) is not int or p["author_count"] < 1:
        errors.append("须标明第一作者姓氏和作者人数")
    if (p.get("type") not in ("期刊论文", "会议论文")
            or not isinstance(p.get("access_level"), str) or p["access_level"] not in EVIDENCE):
        errors.append("须标明发表类型及证据范围")
    if p.get("access_level") == "abstract":
        if "locator" in p or "evidence_url" in p:
            errors.append("只查出版摘要时不能附加正文定位")
    elif (not filled(p, ("evidence_url", "locator"))
          or not re.fullmatch(r"https://[a-zA-Z0-9.-]+/[^\s<>\"'()]+", p["evidence_url"])):
        errors.append("须给出查阅的正文或数据声明的 HTTPS 来源与位置")
    elif p.get("access_level") == "records" and not re.search(
        r"/blob/[a-f0-9]{40}/.+\.json$", p["evidence_url"]
    ):
        errors.append("核算作者数据时须固定原记录及其版本")
    elif p.get("access_level") == "supplement" and not re.fullmatch(
        re.escape("https://doi.org/" + str(p.get("doi"))) + r"\.s\d{3}", p["evidence_url"]
    ):
        errors.append("补充材料需对应本篇论文的独立 DOI")
    elif "arxiv.org/" in p["evidence_url"] and not re.fullmatch(
        r"https://arxiv\.org/abs/\d{4}\.\d{4,5}v[1-9]\d*", p["evidence_url"]
    ):
        errors.append("作者版 arXiv 来源应标明用于定位页码的具体版本")
    return errors


def research_intro(case: dict) -> list[str]:
    if "research" not in case:
        return []
    r = research_card(case)
    p = r["paper"]
    return [
        f"## {r['application']} · {r['relation']}", "",
        f"[{p['title']}]({p['url']})", "",
        f"{r['byline']} · {p['journal']} · {p['published_online']} 在线发表 · {evidence_markdown(p)}", "",
        f"**论文结果**　{p['supports']}", "",
        f"**待检验的问题**　{r['gap']}", "",
        f"[共同评测约定]({TO_ROOT}/problems/RESEARCH.md#评测约定) · "
        f"[按应用浏览研究题]({TO_ROOT}/problems/RESEARCH.md#{r['application']})", "",
    ]


def historical_test(case: dict) -> list[str]:
    spec = case.get("benchmark", {})
    if "archived_version" not in spec:
        return []
    return [
        f"### 历史测试 · v{spec['archived_version']}", "",
        f"{spec['question']}　[原测试说明](BENCHMARK.md) · [输入清单](input.json)", "",
        f"输入 SHA-256 为 `{spec['sha256']}`。以下门限仅用于核对旧版。", "",
        *[f"- **{name}**　{spec['acceptance_gates'][k]}" for k, name in ACCEPTANCE_GATES], "",
    ]


def demote(text: str) -> str:
    """原案例说明并入「现有参照」节，标题整体降两级。"""
    return HEADING_RE.sub(lambda m: "#" * min(len(m.group(1)) + 2, 6) + " ", text)


def checks_table(control: dict) -> list[str]:
    return ["| 核对量 | 公开值 | 绝对容差 |", "|---|---:|---:|",
            *(f"| {cell(m['label'])} | {m['value']:.15g} | {m['atol']:g} |" for m in control["checks"]), ""]


def reference_input(case: dict) -> list[str]:
    spec = case.get("reference_input")
    if not spec:
        return [
            "本题尚未指定基准输入。请在「模型对应」中写明所用结构、参数或数据的来源与哈希；"
            "如能找到权威的公开输入，欢迎在 issue 中提出，采纳后写入后续版本。",
        ]
    rows = ["| 项目 | 内容 | 出处 |", "|---|---|---|"]
    for item in spec["items"]:
        where = f"[{item['origin']}]({item['url']})" if item.get("url") else item["origin"]
        rows.append(f"| {cell(item['label'])} | {cell(item['value'])} | {where} |")
    if "research" in case:
        lines = [case["research"]["setup"], "", "**对照与留出测试**　" + case["research"]["test"], ""]
        if "pilot" in case["research"]:
            pilot = case["research"]["pilot"]
            cmd = pilot_command(case)
            lines += [
                f"### 可复核实验 · {pilot['coverage']}", "",
                f"**{pilot['origin']}**　{pilot['scope']}", "",
                "```bash", cmd, "```", "", *checks_table(pilot),
            ]
            if "challenge" in case["research"]:
                extra = case["research"]["challenge"]
                lines += [f"### 扩展实验 · {extra['title']}", ""]
                if "paper_control" in extra:
                    lines += [f"**原文对照 · {extra['paper_level']}**　" + extra["paper_control"], ""]
                if "data_source" in extra:
                    origin = extra["data_source"]
                    lines += [f"**计算数据来源**　[{origin['label']}]({origin['url']})", ""]
                lines += ["**新增检验**　" + extra["protocol"], "",
                          "**本地 CPU 结果**　" + extra["result"], "",
                          "```bash", cmd + " --challenge", "```", "", *checks_table(extra)]
            if "second" in pilot:
                levels = [cmd + " --second"]
                if case["research"].get("challenge", {}).get("second"):
                    levels.append(cmd + " --challenge --second")
                lines += ["### 第二实现", "", pilot["second"] + "仅以空白观测表和随附数值输入执行，"
                          "用于本地算法交叉核对，外部复现需另行验证。", "", "```bash", *levels, "```", ""]
            lines += ["**下一项检验**　" + pilot["next"], "",
                      f"[环境与输入清单]({TO_ROOT}/starters/benchmarks/README.md) · "
                      f"[提交独立复算或差异]({TO_ROOT}/starters/benchmarks/REVIEW.md)", "",
                      "以上容差只检验指定计算能否复现。公开值可用于回算，应用判断另按下文验收标准执行。", ""]
        kind = INPUT_KIND_LABEL[spec["kind"]]
        lines += [f"### 原案例输入 · {kind}", "", "下表说明既有资料的来源。新增参数与留出划分以上文为准。", "", *rows]
    else:
        lead = INPUT_LEAD[spec["kind"]]
        lines = [lead + "「原文」指作者或原论文公开的材料，「参照」指本项目参照运行自行冻结的选择。", "", *rows]
    if spec.get("gaps"):
        label = "原案例的限制" if "research" in case else "尚未公开或需注意："
        lines += ["", f"**{label}**" + ("　" if "research" in case else "") + spec["gaps"]]
    return lines


def benchmark_label(pdir: Path, case: dict) -> str:
    """Only the exact reviewed source files carry approval into the three sites."""
    if archived := case.get("benchmark", {}).get("archived_version"):
        return f"历史测试 · v{archived}"
    draft = "悬赏测试（评审稿）"
    ledger = pdir.parents[1] / "benchmark_reviews.json"
    if not ledger.is_file():
        return draft
    entry = json.loads(ledger.read_text(encoding="utf-8"))["approved"].get(case["id"])
    if not entry or entry["version"] != case["version"]:
        return draft
    for name in ("problem.json", "BENCHMARK.md", "input.json"):
        if hashlib.sha256((pdir / name).read_bytes()).hexdigest() != entry["sha256"][name]:
            return draft
    return "悬赏测试（题面已审核）"


def benchmark_md(case: dict, protocol: str) -> str:
    """悬赏单独成篇。保留互动站读取的基准输入和五项开放题规则。"""
    spec = case["benchmark"]
    gates = case["acceptance_gates"]
    inputs = case.get("reference_input") or {}
    sources = [f"[{item['label']}]({item['url']})" for item in inputs.get("items", []) if item.get("url")]
    sources.append("[研究背景与图解](BACKGROUND.md)")
    if case["has_reference"]:
        sources.append("[现有参照](REFERENCE.md)")
    lines = [
        "<!-- 由 release/tools/build_problems.py 从 problem.json 和 BENCHMARK.md 生成，勿手改 -->",
        "",
        f"# {spec['question']}", "",
        f"## {spec['label']} · {case['id']} v{case['version']}", "",
        protocol.strip(), "",
        "### 定量验收与资源门限", "",
        *[f"- **{label}**　{gates[key].strip()}" for key, label in ACCEPTANCE_GATES], "",
        "### 提交与复核", "",
        f"可全程用 CPU。在[本题悬赏页]({BOUNTY_URL.format(case['id'])})提交公开 HTTPS 链接，包含以下三项。"
        "页面显示「暂无悬赏」或未在接收作品时，表示现在不能参赛。"
        f"此时仍可按[贡献指南]({TO_ROOT}/CONTRIBUTING.md)开 PR 提交解法，但不计入悬赏。", "",
        "1. **复算方法**　题面版本、题库提交哈希、输入 SHA-256、代码、依赖版本和一条生成全部结果的命令。",
        "2. **结果表**　提供 CSV 或 JSON，保留未舍入值、单位、与参照的差值、判定及理由。",
        "3. **运行日志**　记录硬件、线程、总耗时、峰值内存与随机种子。确定性计算说明数值误差来源。"
        "另做真机实验时，单列设备、线路、采样次数和费用。", "",
        "- **完成**　同预算对照齐全，数值检查通过。非作者独立复算，各项在容差内且判定一致。"
        "有证据的负结果同样有效。",
        "- **部分完成**　只提供了部分有效对照。",
        "- **补件**　缺少输入、代码或日志，或结果含 NaN、无穷值。", "",
        ""
        "未收敛、换模型或照抄参照值不能作为负结果。"
        "评分和同分处理以悬赏页公布的条款为准。", "",
        f"input.json 的 SHA-256　`{spec['sha256']}`", "",
        "---", "",
        "## 完整开放题（选读，不计入悬赏）", "",
        f"**{case['title']}**　{case['decision']}", "",
        "## 基准输入（选读）", "",
        inputs.get("gaps") or "采用题库列出的基准输入。更换输入时请说明来源和理由。", "",
        " · ".join(sources), "",
        "## 什么算解（选读）", "",
        f"1. **模型对应**　说明建模假设及简化。研究对象为 {case['system']}。",
        f"2. **可观测量**　注明单位和不确定度。关注{case['observable']}。",
        f"3. **经典对照**　在同一模型或数据上至少选一种对照。可选 {case['classical_baseline']}。",
        "4. **可复现**　提供代码、环境、种子、输入来源与哈希、计算成本及真机设备与采样次数（如适用）。",
        f"5. **研发决策**　说明证据支持哪些结论、还缺什么。按[贡献指南]({TO_ROOT}/CONTRIBUTING.md)提交研究解法。",
    ]
    return "\n".join(lines) + "\n"


def acceptance(case: dict) -> list[str]:
    gate_lines: list[str] = []
    gates = case.get("acceptance_gates")
    if "research" in case:
        return [
            "### 定量验收与资源门限", "",
            "以下阈值由题库提出。未达标也可提交，请给出误差来源以及能推翻或缩小原结论的证据。", "",
            *[f"- **{label}**　{gates[key]}" for key, label in ACCEPTANCE_GATES], "",
            "### 交付与复核", "",
            "1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。",
            f"2. **可观测量**　报告{case['observable']}，给出逐例数据和不确定度。",
            f"3. **经典对照**　在相同输入上比较{case['classical_baseline']}，写明调参和评测预算。",
            "4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。",
            f"5. **研发决策**　{case['decision']}",
            "",
            "按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。",
        ]
    if isinstance(gates, dict) and gates:
        gate_lines = [
            "**定量验收与资源门限：**",
            "",
            *[f"- **{label}**：{gates[key].strip()}" for key, label in ACCEPTANCE_GATES],
            "",
        ]
    return [
        *gate_lines,
        "一份解法满足以下五点即可提交审核。负结果同样接受，只要过程可复现、结论有依据。",
        "",
        f"1. **模型对应**：说明所用模型或数据如何对应「{case['system']}」，列出简化与近似。",
        f"2. **可观测量**：报告「{case['observable']}」，附单位与不确定度。",
        "3. **经典对照**：" + case.get("comparison_rule", f"在同一模型或数据上，与「{case['classical_baseline']}」中至少一种方法比较。"),
        "4. **可复现**：提供代码、环境、随机种子、输入来源与哈希，以及计算资源和成本；用到 QPU 时注明设备与 shots。",
        f"5. **研发决策**：说明结果能否支撑「{case['decision']}」，以及还缺什么证据。",
        "",
        "本题的细化标准欢迎在 issue 中讨论；被采纳的讨论结论会写入后续版本。",
    ]


def start_here(case: dict, track: dict) -> list[str]:
    """热身题在题面之前给出入门入口：有 starter 的给命令，没有的邀请认领。"""
    if track["level"] != "热身":
        return []
    starter = track.get("starter")
    if "research" in case and starter:
        return [
            "## 从这里开始", "",
            f"先按[热身说明]({TO_ROOT}/{starter['path']}/README.md)运行 `python {starter['path']}/run.py`。"
            f"{starter['reproduces']}。这一步验证原参照，新问题还需完成下面的留出测试。", "",
        ]
    if starter is None:
        return [
            "## 从这里开始",
            "",
            "这是一道热身题：输入公开，笔记本能跑，参照里有可以直接对照的数字。它还没有 starter，"
            f"为它写一个本身就是一份很好的第一份贡献，做法见 [入门轨道]({TO_ROOT}/starters/README.md)。",
            "",
        ]
    return [
        "## 从这里开始",
        "",
        f"这是一道热身题。装好 [入门轨道]({TO_ROOT}/starters/README.md) 的环境后运行：",
        "",
        "```bash",
        f"python {starter['path']}/run.py",
        "```",
        "",
        f"{starter['runtime']}。复现的内容：{starter['reproduces']}。"
        f"脚本逐项对照参照数字并打印 ✓ 或 ✗；之后可以从 [{starter['path']}/README.md]({TO_ROOT}/{starter['path']}/README.md) 里的「下一步」挑一个方向往下做。",
        "",
    ]


def check_links(path: Path, root: Path) -> list[str]:
    """源 Markdown 里的相对链接必须指向仓库中存在的文件，不能指向未公开的东西。"""
    text = path.read_text(encoding="utf-8")
    errors = [f"{path.relative_to(root)}：含「{word}」，未公开的内容请直接删去或改写" for word in FORBIDDEN if word in text]
    root_resolved = root.resolve()
    for target in LINK_RE.findall(strip_code(text)):
        if re.match(r"^(https?:|mailto:|#)", target):
            continue
        clean = target.partition("#")[0]
        if not clean:
            continue
        resolved = (path.parent / clean).resolve()
        if (resolved != root_resolved and root_resolved not in resolved.parents) or not resolved.exists():
            errors.append(f"{path.relative_to(root)}：链接 {target} 指向的文件不存在")
    return errors


def load_case(pdir: Path, domain: str, prefix: str, root: Path) -> tuple[dict, list[str]]:
    errors: list[str] = []
    where = pdir.relative_to(root).as_posix()
    try:
        case = json.loads((pdir / "problem.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SourceError(f"{where}/problem.json 读不了：{exc}") from exc
    missing = [k for k in REQUIRED if case.get(k) in (None, "", [])]
    if missing:
        errors.append(f"{where}/problem.json 缺少或为空：{missing}")
    if case.get("id") != pdir.name or not pdir.name.startswith(prefix):
        errors.append(f"{where}/problem.json 的 id 应为目录名 {pdir.name}，且以 {prefix} 开头")
    if case.get("area") != domain:
        errors.append(f"{where}/problem.json 的 area 应为 {domain}")
    if not isinstance(case.get("version"), int) or isinstance(case.get("version"), bool) or case["version"] < 1:
        errors.append(f"{where}/problem.json 的 version 须为正整数")
    track = case.get("track") or {}
    if track.get("level") not in LEVELS or track.get("background") not in BACKGROUNDS:
        errors.append(f"{where}/problem.json 的 track 须含 level（{LEVELS}）与 background（{BACKGROUNDS}）")
    methods = track.get("methods")
    if not isinstance(methods, list) or not methods or any(m not in METHODS for m in methods):
        errors.append(f"{where}/problem.json 的 track.methods 须为非空列表且元素属于 {METHODS}")
    starter = track.get("starter")
    if starter and not (root / starter.get("path", "") / "run.py").is_file():
        errors.append(f"{where}/problem.json 的 track.starter.path 下没有 run.py")
    ref_input = case.get("reference_input")
    if ref_input is not None:
        if not isinstance(ref_input, dict) or ref_input.get("kind") not in INPUT_LEAD:
            errors.append(f"{where}/problem.json 的 reference_input 须显式指定合法 kind（{tuple(INPUT_LEAD)}）")
    gates = case.get("acceptance_gates")
    if gates is not None:
        if (
            not isinstance(gates, dict)
            or set(gates.keys()) != GATE_KEYS
            or any(not isinstance(gates.get(k), str) or not gates[k].strip() for k, _ in ACCEPTANCE_GATES)
        ):
            errors.append(
                f"{where}/problem.json 的 acceptance_gates 须为包含非空字符串键 {tuple(k for k, _ in ACCEPTANCE_GATES)} 的对象"
            )
    if "research" in case:
        errors += [f"{where}/problem.json：{e}" for e in validate_research(case)]
    if "frozen_inputs" in case:
        spec = case["frozen_inputs"]
        folder = pdir / "inputs"
        expected = {}
        for point, digest in spec["points"].items():
            if not re.fullmatch(r"R[0-9]{3}", point):
                errors.append(f"{where}：非法输入编号")
                continue
            expected[f"{point}.sha256"] = digest
            lines = []
            for ext in ("xyz", "FCIDUMP", "orbitals.csv"):
                f = folder / f"{point}.{ext}"
                if f.is_file() and not f.is_symlink():
                    lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n")
            manifest = folder / f"{point}.sha256"
            if len(lines) != 3 or not manifest.is_file() or manifest.read_bytes() != "".join(lines).encode():
                errors.append(f"{where}：{point} 的三项输入与清单不一致")
        total = folder / "SHA256SUMS"
        rows = "".join(f"{v}  {k}\n" for k, v in sorted(expected.items()))
        if not expected or not total.is_file() or total.read_bytes() != rows.encode():
            errors.append(f"{where}：总清单不一致")
        for name, digest in dict(expected, SHA256SUMS=spec["sha256"]).items():
            f = folder / name
            if not f.is_file() or f.is_symlink() or hashlib.sha256(f.read_bytes()).hexdigest() != digest:
                errors.append(f"{where}：{name} SHA-256 校验失败")
        errors += check_links(pdir / "INPUTS.md", root)
    if "benchmark" in case or (pdir / "BENCHMARK.md").exists():
        spec = case.get("benchmark")
        protocol = pdir / "BENCHMARK.md"
        data = pdir / "input.json"
        if not isinstance(spec, dict) or not str(spec.get("question") or "").strip() or not gates:
            errors.append(f"{where}：悬赏测试须有问题和定量验收标准")
        elif not data.is_file() or hashlib.sha256(data.read_bytes()).hexdigest() != spec.get("sha256"):
            errors.append(f"{where}：input.json 缺失或 SHA-256 不符")
        if not protocol.is_file() or not protocol.read_text(encoding="utf-8").strip():
            errors.append(f"{where}：缺少悬赏测试说明 BENCHMARK.md")
        else:
            errors += check_links(protocol, root)
        if isinstance(spec, dict) and "archived_version" in spec:
            ledger = json.loads((root / "problems/benchmark_reviews.json").read_text(encoding="utf-8"))
            old = ledger["approved"].get(pdir.name, {})
            limits = spec.get("acceptance_gates")
            if (spec["archived_version"] != old.get("version") or not isinstance(limits, dict)
                    or set(limits) != GATE_KEYS or not all(isinstance(v, str) and v.strip() for v in limits.values())
                    or any(not (pdir / f).is_file() or hashlib.sha256((pdir / f).read_bytes()).hexdigest() != old["sha256"][f]
                           for f in ("BENCHMARK.md", "input.json"))):
                errors.append(f"{where}：历史版号、测试说明、校验和或门限不完整")
    if case.get("has_reference") != (pdir / "REFERENCE.md").is_file():
        errors.append(f"{where}：has_reference 与 REFERENCE.md 是否存在不一致")
    if not (pdir / "BACKGROUND.md").is_file():
        errors.append(f"{where}：缺少 BACKGROUND.md")
    for name in ("BACKGROUND.md", "REFERENCE.md"):
        if (pdir / name).is_file():
            errors += check_links(pdir / name, root)
    return case, errors


def problem_md(case: dict, label: str, background: str, has_reference: bool, protocol: str = "") -> str:
    if protocol and "archived_version" not in case["benchmark"]:
        return benchmark_md(case, protocol)
    track = case["track"]
    fields = list(STATEMENT)
    if "research" in case:
        fields.insert(1, ("scale", "计算规模"))
    statement = ["| 环节 | 内容 |", "|---|---|"] + [f"| {name} | {cell(case.get(key))} |" for key, name in fields]
    if case.get("review_reference"):
        status = [case["review_reference"], "", "[读取统一输入及校验和](INPUTS.md)"]
    elif not case["has_reference"]:
        status = ["本题暂无本项目的数值执行记录，下面只有文献整理。"]
    else:
        value = case.get("original_target_status")
        status = [
            "本项目已有数值执行记录（经典计算机上的计算与模拟），供对照与复用，不代表最优解。",
            "",
            f"- 原应用目标：{STATUS_LABEL.get(value, value) if value else '状态未记录'}",
        ]
        if has_reference:
            status.append("- 最新研究报告：[REFERENCE.md](REFERENCE.md)")
    if "research" in case:
        status = (
            ["[历史参照](REFERENCE.md) 记录先前的输入、计算或审计。新问题按本页的留出条件单独评测。"]
            if has_reference else ["原案例没有独立的数值参照报告。请把校准模型与完整应用的结果分开。"]
        )
    lines = [
        "<!-- 由 release/tools/build_problems.py 自同目录的 problem.json 与 BACKGROUND.md 生成，勿手改；改题请改这两个文件 -->",
        "",
        f"# {case['id']} · {case['title']}",
        "",
        f"> 开放题 · {label} · {case.get('subdomain', '')} · 题面版本 v{case['version']}"
        + (" ·" if "research" in case else ""),
        f"> {'起步难度' if 'research' in case else '难度'}：{track['level']}（[分级说明]({TO_ROOT}/starters/README.md#难度分级)） · 背景：{track['background']} · 方法：{' / '.join(track['methods'])}",
        "",
        *research_intro(case),
        *start_here(case, track),
        "## 题面",
        "",
        *statement,
        "",
        "## 基准输入",
        "",
        *reference_input(case),
        "",
        "## 什么算解",
        "",
        *acceptance(case),
        "",
        "## 现有参照",
        "",
        *status,
        "",
        *historical_test(case),
        "### 原案例说明",
        "",
        *(["以下保留早期研究背景和当时的资料状态。新增问题的输入、证据与验收要求以上文为准。", ""] if "research" in case else []),
        demote(background).strip(),
        "",
        "## 如何提交",
        "",
        f"按 [CONTRIBUTING.md]({TO_ROOT}/CONTRIBUTING.md) 把解法放在 `solutions/{case['id']}/<你的名字>-<短名>/`，"
        f"格式见 [解法模板]({TO_ROOT}/solutions/_template/SOLUTION.md)。被采纳的解法会按 "
        f"[沉淀规则]({TO_ROOT}/skills/README.md) 提炼为可复用的 skill。",
    ]
    return "\n".join(lines) + "\n"


def domain_index(label: str, cases: list[dict]) -> str:
    out = [
        f"# {label} · 开放题",
        "",
        f"共 {len(cases)} 题。每题有题面、验收标准和现有参照；提交方式见 [CONTRIBUTING.md](../../CONTRIBUTING.md)。"
        "第一次参与建议从「热身」题开始，见 [入门轨道](../../starters/README.md)。",
        "",
        "| 题号 | 题目 | 难度 | 背景 | 量子方法 | 原案例输入 | 子领域 | 现有参照 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for case in cases:
        if case["has_reference"]:
            value = case.get("original_target_status")
            ref = f"有参照报告，原应用目标{STATUS_LABEL.get(value, value) if value else '状态未记录'}"
        else:
            ref = "无原参照报告"
        if case.get("research", {}).get("pilot"):
            ref += " · " + case["research"]["pilot"]["coverage"]
            if "challenge" in case["research"]:
                ref += " · 有扩展实验"
        track = case["track"]
        methods = " / ".join(track["methods"])
        kind = INPUT_KIND_LABEL.get((case.get("reference_input") or {}).get("kind", ""), "未指定")
        out.append(
            f"| [{case['id']}]({case['id']}/PROBLEM.md) | {cell(case['title'])} | {track['level']} | {track['background']} "
            f"| {cell(methods)} | {kind} | {cell(case.get('subdomain'))} | {ref} |"
        )
    return "\n".join(out) + "\n"


def research_index(cases: list[dict]) -> tuple[str, dict]:
    """按应用找题、按正式 DOI 反查复用同一篇论文的题。"""
    papers: dict[str, dict] = {}
    used: dict[str, list[str]] = defaultdict(list)
    ordered = sorted((c for c in cases if "research" in c), key=lambda c: c["id"])
    focus = Counter(c["research"]["application"] for c in ordered)
    relations = Counter(c["research"]["relation"] for c in ordered)
    for c in ordered:
        p = research_card(c)["paper"]
        key = p["doi"].lower()
        if key in papers and papers[key] != p:
            raise SourceError(f"{c['id']} 与 {used[key][0]} 的同一篇论文元数据或证据不一致：{key}")
        papers[key] = p
        used[key].append(c["id"])
    dates = sorted(papers.values(), key=lambda p: (p["published_online"], p["doi"]), reverse=True)
    numbers = {p["doi"]: f"P{i:02}" for i, p in enumerate(dates, 1)}
    pilots = [c for c in ordered if "pilot" in c["research"]]
    offline = sum(not c["research"]["pilot"]["download"] for c in pilots)
    extras = [c for c in pilots if "challenge" in c["research"]]
    paired = [c for c in extras if "paper_control" in c["research"]["challenge"]]
    controls = Counter(c["research"]["challenge"]["paper_level"] for c in paired)
    sources = {research_card(c)["paper"]["doi"].lower() for c in paired}
    second = [c for c in pilots if c["research"]["pilot"].get("second")]
    second_extra = [c for c in extras if c["research"]["challenge"].get("second")]
    coverage = Counter(c["research"]["pilot"]["coverage"] for c in pilots)
    checks = sum(len(c["research"][layer]["checks"]) for c in pilots for layer in ("pilot", "challenge")
                 if layer in c["research"])
    stats = {
        "window": list(RESEARCH_WINDOW), "problems": len(ordered), "papers": len(papers),
        "applications": dict(focus), "relations": dict(relations),
        "publication_types": dict(Counter(p["type"] for p in dates)), "local_calibrations": len(pilots),
        "offline_calibrations": offline, "coverage": dict(coverage), "checks": checks,
        "challenges": len(extras), "paper_controls": len(paired), "controlled_papers": len(sources),
        "paper_control_types": dict(controls),
        "second_calibrations": len(second), "second_challenges": len(second_extra),
        "challenge_data_sources": sum("data_source" in c["research"]["challenge"] for c in extras),
        "evidence": dict(Counter(p["access_level"] for p in dates)),
    }
    paths = {c["id"]: f"{c['area']}/{c['id']}/PROBLEM.md" for c in ordered}
    out = [
        "# Quantum Frontiers · 从科学问题到可复核实验", "",
        "以真实科学问题为牵引、以可复核计算实验为核心的量子计算应用开放研究平台。", "",
        f"本期收录 {len(ordered)} 道研究题，对应 {len(papers)} 篇正式论文。"
        f"材料计算 {focus['材料计算']} 题，生物医药 {focus['生物医药']} 题。"
        "其他题请查[全库索引](INDEX.md)。", "",
        "[扩展实验](#扩展实验) · [材料计算](#材料计算) · [生物医药](#生物医药) · [论文与题号](#论文与题号) · [评测约定](#评测约定)", "",
        "## 怎么选题", "",
        f"- **直接延伸**　{relations['直接延伸']} 题。在同一体系、模型或数据上增加留出条件、成本对照或新的可观测量。",
        f"- **方法迁移**　{relations['方法迁移']} 题。把论文的方法、误差诊断或对照设计引入另一项计算，应用效果有待检验。",
        "- **先选一个可能改变判断的量。** 例如比较铜原子之间的自旋关联、两种晶型的自由能差，或固定预算下找到候选结构的概率。"
        "题面把论文证据和新增实验分开，精度门槛由题库提出。", "",
    ]
    if pilots:
        out += [
            f"**输入覆盖**　{coverage['固定模型输入齐备']} 题备齐固定模型输入，"
            f"{coverage['部分输入']} 题给出部分输入，{coverage['仅方法对照']} 题仅有方法对照。"
            "输入齐备只说明可以开始指定实验。完整的材料或生物医药应用需要另外验证。", "",
            f"**复核**　安装依赖后可离线运行 {offline} 道 CPU 校准，连同扩展实验共 {checks} 个数值核对项。"
            "[运行说明](../starters/benchmarks/README.md) · [独立复算与差异报告](../starters/benchmarks/REVIEW.md)", "",
        ]
    if second:
        refs = "、".join(f"[{c['id']}]({paths[c['id']]}#第二实现)" for c in second)
        out += [f"**第二实现**　{len(second)} 题可用另一套程序复核公开校准，其中 {len(second_extra)} 题还支持扩展实验。"
                "第二实现仅接收空白表和数值输入。外部独立复现仍待验证。", "", refs, ""]
    if extras:
        out += ["## 扩展实验", "",
                f"以下 {len(extras)} 个实验提供可复查的计算结果。其中 {len(paired)} 个另含原文对照，"
                f"按 DOI 去重覆盖 {len(sources)} 篇论文。"
                "新增结果均来自题库的经典计算，未宣称外部独立复现或量子优势。", "",
                f"- **数据核算**　{controls['数据核算']} 题。核对已发表的表格、数据或规模，未重新执行原实验。",
                f"- **同模型对照**　{controls['同模型对照']} 题。按原文模型计算指定观测量，参数和规模的差别逐题说明。",
                f"- **公式检验**　{controls['公式检验']} 题。取出一项算子、公式或数值步骤，检查成立条件与误差。", "",
                "| 题号 | 可检验的问题 | 本地结果与限制 |", "|---|---|---|"]
        for c in extras:
            x = c["research"]["challenge"]
            kind = " · " + x["paper_level"] if "paper_control" in x else ""
            out.append(f"| [{c['id']}]({paths[c['id']]}#基准输入){kind} | {cell(x['title'])} | {cell(x['result'])} |")
        out.append("")
    out += [
        "## 评测约定", "",
        "1. **先冻结，再比较。** 在接触留出结果前固定输入哈希、模型、符号、训练与评测划分、主指标、预算、随机种子及停止条件。"
        "公开答案可用于回算，已知答案的测试不称盲测。对同一数据改名、重采样或重排只考查稳定性。",
        "2. **把三层误差分开。** 先在小规模同一哈密顿量或目标函数上核对求解器，再改变模型截断或表示，最后与独立的材料或生物数据比较。"
        "缺输入、无真值或未收敛时标出结论的上限，不用一个小模型替整条链验收。",
        "3. **先配对，再算区间。** 对同一构型、实例、轨迹或批次算方法差。默认给出 95% 区间和独立单元数，"
        "有自相关的时间点按轨迹或时间块处理。单独报告最差例、无效率和样本不足。多个主终点需说明同时覆盖或校正办法。",
        "4. **给经典方法同等机会。** 区分用于判分的昂贵真值与同预算竞争者。"
        "一张表固定任务精度比较总成本，另一张表固定预算比较误差或命中率。计入输入处理、调参、制态、失败、缓解、重试、解码和经典后处理。",
        "5. **限定结论。** 分开报告模拟、设备运行与容错估算。明确决策阈值和能推翻结论的控制实验。"
        "若无法分辨，请给出误差上界、反例或必要的下一项测量。一次有效负结果也可以提交。", "",
        "建议逐例保留题号与版本、输入哈希、划分、方法、独立重复编号、参照值、估计值、单位、区间、成本、是否有效和原因。"
        "按[贡献指南](../CONTRIBUTING.md)提交，原有解法仍以各自锁定的题面版本为准。", "",
    ]
    for app in APPLICATIONS:
        out += [f"## {app}", "", "| 题号 | 要回答的问题 | 论文依据 | 关系 | 本地校准 |", "|---|---|---|---|---|"]
        for c in ordered:
            r = research_card(c)
            if r["application"] != app:
                continue
            p = r["paper"]
            label = "—"
            if "pilot" in r:
                kind = r["pilot"]["coverage"]
                label = f"[{kind}]({paths[c['id']]}#基准输入)"
            paper_id = numbers[p["doi"]]
            out.append(f"| [{c['id']}]({paths[c['id']]}) | {cell(c['title'])} | "
                       f"[{paper_id}](#{paper_id.lower()}) | {r['relation']} | {label} |")
        out.append("")
    out += [
        "## 论文与题号", "",
        f"按 Crossref 正式在线发表日（published-online）筛选 {RESEARCH_WINDOW[0]} 至 {RESEARCH_WINDOW[1]}，含首尾。"
        "按量子化学、量子模拟、量子优化、材料和药物应用等题名检索，逐项复核 DOI 与发表日期。"
        "按正式 DOI 去重，预印本日期不计入窗口。各题另列原案例早期的模型和输入来源。"
        "这是选题用的文献集，没有穷尽相关工作，也未证明所有新任务在全球尚无人完成。", "",
        "**核对范围**　" + "，".join(f"{name} {stats['evidence'][level]} 篇"
                                     for level, name in EVIDENCE.items() if level in stats["evidence"]) + "。"
        "页码按链接版本的 PDF 顺序，作者版和早期稿的参数可能与终稿有别。只核到摘要的条目，不据此推断全文没有做过某项对照。", "",
    ]
    for p in dates:
        key = p["doi"]
        links = " · ".join(f"[{pid}]({paths[pid]})" for pid in used[key])
        out += [
            f"### {numbers[key]}", "",
            f"{byline(p)} · {p['published_online']} · {p['journal']} · {p['type']} · {evidence_markdown(p)}", "",
            f"[{p['title']}]({p['url']})", "",
            f"{p['supports']}　{links}", "",
        ]
    return "\n".join(out), stats


def check_calibrations(root: Path, cases: list[dict]) -> None:
    """只读检查题面里的命令，不导入求解器、不运行外部代码、不下载数据。"""
    folder = root / "starters" / "benchmarks"
    pilots = {c["id"]: c["research"]["pilot"] for c in cases if "pilot" in c.get("research", {})}
    if not pilots and not folder.exists():
        return

    def check_file(spec: dict, key: str, filename: str) -> None:
        if (not isinstance(spec, dict) or not re.fullmatch(r"[a-f0-9]{64}", str(spec.get("sha256", "")))
                or type(spec.get("bytes")) is not int or spec["bytes"] <= 0):
            raise SourceError(f"{key} 的 {filename} 缺少有效 SHA-256 或文件长度")
        if "path" in spec:
            path = (root / spec["path"]).resolve()
            if (not path.is_relative_to(root.resolve()) or path.name != filename or "url" in spec
                    or not path.is_file() or path.stat().st_size != spec["bytes"]
                    or hashlib.sha256(path.read_bytes()).hexdigest() != spec["sha256"]):
                raise SourceError(f"{key} 本地校准输入与清单不符：{filename}")
        elif not str(spec.get("url", "")).startswith("https://"):
            raise SourceError(f"{key} 外部校准输入需要 HTTPS 地址：{filename}")

    try:
        solvers = json.loads((folder / "solvers.json").read_text(encoding="utf-8"))
        inputs = json.loads((folder / "inputs.json").read_text(encoding="utf-8"))
        challenges = json.loads((folder / "challenges.json").read_text(encoding="utf-8"))
        expected = {c["id"] for c in cases if "challenge" in c.get("research", {})}
        if not isinstance(challenges, dict) or challenges.keys() != expected:
            raise SourceError("题面和扩展实验入口不一致")
        for key, target in challenges.items():
            if not isinstance(target, str) or not re.fullmatch("[a-z_]+[.][a-z_0-9]+", target):
                raise SourceError(f"{key} 的扩展入口格式不符")
            mod, name = target.split(".")
            tree = ast.parse((folder / (mod + ".py")).read_text(encoding="utf-8"))
            if sum(isinstance(n, ast.FunctionDef) and n.name == name for n in tree.body) != 1:
                raise SourceError(f"{key} 缺少扩展实验函数")
        if not isinstance(solvers, dict) or not isinstance(inputs, dict):
            raise SourceError("校准程序和输入清单均应为 JSON 对象")
        for path in folder.glob("*.py"):
            ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
        seen = set()
        for module, keys in solvers.items():
            if not module.isidentifier() or not isinstance(keys, list) or not keys:
                raise SourceError(f"无效校准模块或空题号表：{module}")
            src = folder / (module + ".py")
            tree = ast.parse(src.read_text(encoding="utf-8"), filename=src.name)
            defs = Counter(n.name for n in tree.body if isinstance(n, ast.FunctionDef))
            for key in keys:
                if key in seen or key not in pilots or defs[key.lower()] != 1:
                    raise SourceError(f"校准题号重复、缺少题面或求解函数：{module} / {key}")
                seen.add(key)
        if seen != pilots.keys() or not inputs.keys() <= seen:
            raise SourceError(f"校准程序、输入清单和题面不一致：{sorted((seen ^ pilots.keys()) | (inputs.keys() - seen))}")
        for key, pilot in pilots.items():
            files = inputs.get(key, {})
            if not isinstance(files, dict):
                raise SourceError(f"{key} 的校准输入须按文件名索引")
            download = False
            for name, spec in files.items():
                if Path(name).name != name or name in ("", ".", ".."):
                    raise SourceError(f"{key} 校准文件名不能包含路径：{name}")
                check_file(spec, key, name)
                if "extract" in spec:
                    local = spec["extract"]
                    if "url" not in spec or not isinstance(local, dict) or "path" not in local:
                        raise SourceError(f"{key} 摘录须绑定原始数据和本地副本")
                    check_file(local, key, Path(local["path"]).name)
                elif "url" in spec:
                    download = True
            if download != pilot["download"]:
                raise SourceError(f"{key} 的下载标记与校准输入不一致")
    except (OSError, TypeError, SyntaxError, ValueError) as exc:
        raise SourceError(f"校准清单或模块无法解析：{exc}") from exc


def render(root: Path) -> dict[Path, str]:
    """读全部公开源，返回 生成物路径 → 内容。源不合规时抛 SourceError，列出全部问题。"""
    problems = root / "problems"
    if not problems.is_dir():
        raise SourceError(f"找不到 {problems}")
    outputs: dict[Path, str] = {}
    errors: list[str] = []
    by_domain: dict[str, list[dict]] = {}
    for domain, (prefix, label) in DOMAINS.items():
        cases = []
        for pdir in sorted(p for p in (problems / domain).iterdir() if p.is_dir()) if (problems / domain).is_dir() else []:
            case, found = load_case(pdir, domain, prefix, root)
            errors += found
            if found:
                continue
            background = (pdir / "BACKGROUND.md").read_text(encoding="utf-8")
            protocol = (pdir / "BENCHMARK.md").read_text(encoding="utf-8") if case.get("benchmark") else ""
            if protocol:
                case["benchmark"]["label"] = benchmark_label(pdir, case)
            outputs[pdir / "PROBLEM.md"] = problem_md(case, label, background, (pdir / "REFERENCE.md").is_file(), protocol)
            cases.append(case)
        by_domain[domain] = cases
    stray = [p.name for p in problems.iterdir() if p.is_dir() and p.name not in DOMAINS]
    if stray:
        errors.append(f"problems/ 下有未知领域目录：{stray}")
    if errors:
        raise SourceError("\n".join(errors))

    every = [c for cases in by_domain.values() for c in cases]
    check_calibrations(root, every)
    outputs[problems / "RESEARCH.md"], research_stats = research_index(every)
    stats: dict = {
        "total_problems": len(every),
        "research": research_stats,
        "with_reference": 0,
        "with_starter": 0,
        "levels": {},
        "backgrounds": {},
        "methods": {},
        "reference_inputs": {},
        "domains": {},
    }
    for case in every:
        track = case["track"]
        level = track["level"]
        bg = track["background"]
        stats["levels"][level] = stats["levels"].get(level, 0) + 1
        stats["backgrounds"][bg] = stats["backgrounds"].get(bg, 0) + 1
        if track.get("starter"):
            stats["with_starter"] += 1
        for method in track["methods"]:
            stats["methods"][method] = stats["methods"].get(method, 0) + 1
        kind = (case.get("reference_input") or {}).get("kind")
        if kind:
            stats["reference_inputs"][kind] = stats["reference_inputs"].get(kind, 0) + 1

    overview = [
        "# 开放题总索引",
        "",
        f"{len(every)} 道量子计算与科学计算研究问题，分 4 个领域。提交方式见 [CONTRIBUTING.md](../CONTRIBUTING.md)。",
        "",
        "[从新论文选题](RESEARCH.md) · [评测约定](RESEARCH.md#评测约定) · [论文与题号](RESEARCH.md#论文与题号)",
        "",
        "| 领域 | 目录 | 题数 | 有参照报告 |",
        "|---|---|---|---|",
    ]
    for domain, (_, label) in DOMAINS.items():
        cases = by_domain[domain]
        outputs[problems / domain / "INDEX.md"] = domain_index(label, cases)
        statuses: dict[str, int] = {}
        for case in cases:
            if case["has_reference"]:
                key = case.get("original_target_status") or "未记录"
                statuses[key] = statuses.get(key, 0) + 1
        with_ref = sum(c["has_reference"] for c in cases)
        stats["domains"][domain] = {"problems": len(cases), "with_reference": with_ref, "original_target_status": statuses}
        stats["with_reference"] += with_ref
        overview.append(f"| {label} | [{domain}]({domain}/INDEX.md) | {len(cases)} | {with_ref} |")

    method_parts = [f"{m} {stats['methods'].get(m, 0)} 题" for m in METHODS if stats["methods"].get(m, 0)]
    bg_parts = [f"{b} {stats['backgrounds'].get(b, 0)} 题" for b in BACKGROUNDS]
    in_parts = [
        f"{label}（`{kind}`）{stats['reference_inputs'].get(kind, 0)} 题"
        for kind, label in INPUT_KIND_LABEL.items()
    ]
    overview += [
        "",
        "## 统计概览",
        "",
        f"- **量子方法族（可多标）**：{' · '.join(method_parts)}。",
        f"- **学科背景**：{' · '.join(bg_parts)}。",
        f"- **基准输入就绪度**：{' · '.join(in_parts)}。",
        "",
        "## 第一次参与：热身题",
        "",
        "难度分三级：热身、进阶、前沿（[分级说明](../starters/README.md#难度分级)）。"
        f"现有 {stats['levels'].get('热身', 0)} 道热身题（其中 {stats['with_starter']} 道已配 starter），输入公开、笔记本能跑；带 starter 的题一条命令就能复现参照数字。",
        "",
        "| 题号 | 题目 | 背景 | 量子方法 | starter |",
        "|---|---|---|---|---|",
    ]
    for case in sorted((c for c in every if c["track"]["level"] == "热身"), key=lambda c: c["id"]):
        t = case["track"]
        starter = f"[{t['starter']['path']}](../{t['starter']['path']}/README.md)" if "starter" in t else "欢迎认领"
        methods = " / ".join(t["methods"])
        overview.append(
            f"| [{case['id']}]({case['area']}/{case['id']}/PROBLEM.md) | {cell(case['title'])} | {t['background']} | {cell(methods)} | {starter} |"
        )
    outputs[problems / "INDEX.md"] = "\n".join(overview) + "\n"
    outputs[root / "release" / "stats.json"] = dump_json(stats)
    return outputs


def stale_outputs(root: Path, outputs: dict[Path, str]) -> tuple[list[Path], list[Path]]:
    """返回（内容过期或缺失的生成物，没有对应源的多余 PROBLEM.md）。"""
    changed = [p for p, text in outputs.items() if not p.is_file() or p.read_text(encoding="utf-8") != text]
    orphans = [p for p in (root / "problems").glob("*/*/PROBLEM.md") if p not in outputs]
    return changed, orphans


def version_errors(root: Path, base: str) -> list[str]:
    """与基线提交相比，源有改动的题 version 必须变大；新题从 1 开始。"""
    out = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-only", base, "--", "problems"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    touched = sorted({Path(p).parent for p in out if Path(p).name in SOURCE_FILES or p.endswith(".svg")})
    errors = []
    for pdir in touched:
        meta = root / pdir / "problem.json"
        if not meta.is_file():
            continue
        now = json.loads(meta.read_text(encoding="utf-8")).get("version")
        old = subprocess.run(
            ["git", "-C", str(root), "show", f"{base}:{pdir.as_posix()}/problem.json"],
            capture_output=True,
            text=True,
        )
        before = json.loads(old.stdout).get("version") if old.returncode == 0 else 0
        if not isinstance(now, int) or now <= (before or 0):
            errors.append(f"{pdir.as_posix()} 的源有改动，problem.json 的 version 应从 {before} 加 1（现为 {now}）")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[2]), help="仓库根目录（测试用）")
    parser.add_argument("--check", action="store_true", help="只校验，不写文件")
    parser.add_argument("--base", help="对照这个提交检查改过的题是否升了 version（CI 用 PR 的基线）")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    try:
        outputs = render(root)
    except SourceError as exc:
        print(f"题库源不合规，未写任何文件：\n{exc}", file=sys.stderr)
        return 1
    errors = version_errors(root, args.base) if args.base else []
    changed, orphans = stale_outputs(root, outputs)
    if args.check:
        errors += [f"{p.relative_to(root)} 与源不同步，请运行 build_problems.py 并提交结果" for p in changed]
        errors += [f"{p.relative_to(root)} 没有对应的 problem.json" for p in orphans]
        for error in errors:
            print(error, file=sys.stderr)
        print("题库源合规，生成物与源一致。" if not errors else f"\n{len(errors)} 处问题。")
        return 1 if errors else 0
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    for path in changed:  # 全部渲染成功后才写，且只写有变化的文件
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(outputs[path], encoding="utf-8")
    for path in orphans:
        path.unlink()
    print(f"共 {len(outputs)} 个生成物，更新 {len(changed)} 个，删除 {len(orphans)} 个多余 PROBLEM.md。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
