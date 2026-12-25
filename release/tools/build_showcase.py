#!/usr/bin/env python3
"""从公开仓库源确定性生成「科学能力与 100 案例图文展示」页面、外置 SVG 机制图与 SHA-256 清单。

彻底脱离未公开目录与已退役文件，只读取：
  - problems/*/*/problem.json、mechanism.svg（若有）、REFERENCE.md（若有）
  - solutions/*/*/solution.json、review.json（若有）
  - milestones/*.md、CHANGELOG.md
  - release/tools/showcase_assets.py（公开标识与图示标题标签）

用法：
  python3 -I release/tools/build_showcase.py [--out release/showcase] [--root .]
  python3 -I release/tools/build_showcase.py --out release/showcase --check
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import html  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_problems import benchmark_label, research_card  # noqa: E402
from build_promo import RESEARCH_CSS, RESEARCH_JS, research_select, research_totals  # noqa: E402
from build_promo import EVENT_CSS, community_stats, pilot_section  # noqa: E402
from build_promo import BACKGROUNDS, DOMAINS, LEVELS, METHODS, SKIP, reference, release_version, scan_milestones, scan_solutions  # noqa: E402
from showcase_assets import LOGO_PNG_B64, VISUAL_META  # noqa: E402

DEFAULT_ROOT = HERE.parents[1]
REPO = "https://github.com/QAIDAO/100-skills"
BLOB = f"{REPO}/blob/main"
PAGES_PROMO = "https://qaidao.github.io/100-skills/"

PALETTE = {
    "#2563eb": "#8250cf",
    "#7c3aed": "#9c71cf",
    "#087e81": "#587e78",
    "#14213d": "#38264f",
    "#536887": "#685775",
    "#dce5f3": "#dfd5ea",
    "#f8faff": "#f5f0fb",
    "#f4f7ff": "#f5f0fb",
    "#eef2ff": "#ece4fa",
}

EXTRAS_SPEC: dict[str, tuple] = {
    "B25": ("氢化酶活性中心与嵌入环境", ["蛋白环境", "Fe 活性中心", "局域求解"], "embedding"),
    "C13": ("资源约束下的作业调度", ["工序依赖", "设备资源", "候选排程"], "schedule"),
    "C14": ("跨介质轨迹与到达概率", ["区域 A", "区域 B", "到达事件"], "transport"),
    "C15": ("空间温度分布与热传导", ["温度分布", "空间离散", "边界条件"], "heat"),
    "M22": ("腔模与分子态耦合", ["腔模", "分子态", "混合态"], "coupling"),
    "M30": ("钛基催化中心与链增长", ["Ti 中心", "单体接近", "聚合链"], "polymer"),
    "B28": ("Co–C 键均裂与自由基生成", ["Co–C 键", "均裂", "自由基态"], "reaction", ("Co", "C", "Co", "C·")),
    "B29": ("视黄醛光异构化的势能面交叉", ["激发态面", "锥形交叉", "异构化产物"], "surfaces"),
    "B30": ("光解酶的电子转移修复", ["嘧啶二聚体", "电子转移", "修复产物"], "reaction", ("T", "T", "T", "T")),
    "M24": ("量子点中的多激子与俄歇通道", ["导带电子", "价带空穴", "俄歇复合"], "levels", ("CB", "VB")),
    "M25": ("异质结中的层间激子", ["上层", "下层", "层间激子"], "bilayer"),
    "M26": ("单三重态能隙与反向系间窜越", ["S₁", "T₁", "反向系间窜越"], "levels", ("S₁", "T₁")),
    "M28": ("缺陷自旋与晶格声子", ["缺陷自旋", "声子", "退相干"], "lattice", "spin"),
    "F20": ("氢亚晶格中的电子—声子耦合", ["氢亚晶格", "电子—声子", "核量子效应"], "lattice", "hydride"),
    "F21": ("莫尔超晶格中的关联态", ["莫尔势", "平带", "关联态竞争"], "bilayer"),
    "C18": ("外力下的断键势垒", ["外力", "断键势垒", "反应分支"], "reaction", ("C", "C", "C", "C")),
    "B33": ("色氨酸链上的空穴转移", ["TrpB⁺ / TrpC", "空穴转移", "TrpB / TrpC⁺"], "levels", ("TrpB⁺ / TrpC", "TrpB / TrpC⁺")),
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def esc(text: object) -> str:
    return html.escape(str(text or ""), quote=True)


def conceptual_svg(cid: str, fallback_title: str) -> tuple[dict, str]:
    spec = EXTRAS_SPEC.get(cid)
    if spec is None:
        meta = VISUAL_META.get(cid)
        spec = (meta["title"], meta["labels"], meta["kind"]) if meta else (
            fallback_title, ["研究体系", "量子方法", "观测目标"], "embedding"
        )
    title, labels, kind, *opt = spec
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 509 306" role="img"><title>{title} · 概念示意</title><g font-family="sans-serif" stroke-linecap="round">'

    def line(x, y, u, v, dash=""):
        return f'<path d="M{x} {y}L{u} {v}" stroke="#bba5d0" stroke-width="3" {dash}/>'

    def node(x, y, t, col="#8250cf", r=24):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/><text x="{x}" y="{y+5}" text-anchor="middle" fill="white" font-size="15">{t}</text>'

    def label(x, y, t, size=18, ink="#514064"):
        return (f'<text x="{x}" y="{y}" fill="{ink}" text-anchor="middle" '
                f'font-size="{size}" font-weight="600">{esc(t)}</text>')

    def arrow(x, y, u, v, ink="#587e78"):
        angle = math.degrees(math.atan2(v-y, u-x))
        return (f'<path d="M{x} {y}L{u} {v}" stroke="{ink}" stroke-width="3"/>'
                f'<path d="M-11 -6L0 0L-11 6" transform="translate({u} {v}) rotate({angle:.2f})" '
                f'stroke="{ink}" stroke-width="3" fill="none"/>')

    if kind == "exchange":
        corners = [(112, 75), (395, 75), (395, 232), (112, 232)]
        for i, xy in enumerate(corners):
            for j in range(i+1, 4):
                s += line(*xy, *corners[j])
        for i, (x, y) in enumerate(corners):
            s += node(x, y, f"Mn{i+1}", "#587e78" if i == 3 else "#8250cf", 29)
            s += label(x, y+53 if i > 1 else y-40, "S = 2" if i == 3 else "S = 3/2")
    elif kind == "aquation":
        for x, y, ligand in [(96, 84, "NH₃"), (96, 219, "NH₃"), (298, 84, "Cl"), (359, 250, "Cl")]:
            leaving = x == 359
            s += line(197, 152, x, y, 'stroke-dasharray="6 7"' if leaving else "")
            s += node(x, y, ligand, "#587e78" if ligand == "Cl" else "#9c71cf", 27)
        s += line(197, 152, 427, 150, 'stroke-dasharray="6 7"')
        s += node(197, 152, "Pt", r=32) + node(427, 150, "H₂O", "#587e78", 30)
        s += arrow(383, 122, 335, 122) + arrow(336, 202, 373, 225)
    elif kind == "dioxygen":
        s += line(88, 179, 199, 120) + line(308, 120, 419, 179) + line(199, 120, 308, 120)
        s += node(88, 179, "Fe", r=34) + node(419, 179, "Cu", r=34)
        for x in (199, 308):
            s += node(x, 120, "O", "#587e78", 24)
        s += arrow(242, 75, 174, 75) + arrow(265, 75, 333, 75)
        s += label(254, 249, "r(O–O)", 22)
    elif kind == "dicopper":
        for x in (114, 395):
            for y in (78, 212):
                s += line(x, 145, 254, y)
        s += node(114, 145, "Cu₁", r=34) + node(395, 145, "Cu₂", r=34)
        for y in (78, 212):
            s += node(254, y, "O", "#587e78", 24)
        s += arrow(114, 96, 114, 50) + arrow(395, 50, 395, 96)
        s += label(254, 281, "C = ⟨S₁ᶻ S₂ᶻ⟩", 21)
    elif kind == "procurement":
        for y, block, dest in [(48, "A + B", 99), (118, "C", 99), (188, "2 A", 210), (258, "B + C", 210)]:
            for token, origin in (("A", 66), ("B", 153), ("C", 240)):
                if token in block:
                    s += line(112, origin, 210, y)
            s += line(300, y, 414, dest)
            s += f'<rect x="204" y="{y-22}" width="102" height="44" rx="9" fill="#ece4fa"/>'
            s += label(255, y+6, block)
        for i, count in enumerate([3, 4, 4]):
            s += node(97, 66+87*i, "ABC"[i], r=25)
            s += label(40, 72+87*i, f"≤{count}")
        s += node(423, 99, "X", "#587e78", 26) + node(423, 210, "Y", "#587e78", 26)
    elif kind == "water_grid":
        for j in range(4):
            y = 55 + 52*j
            s += label(55, y+6, f"{90+10*j}°")
            for i in range(13):
                x = 108 + 29*i
                color = "#587e78" if j == 3 else "#8250cf" if i % 4 == 0 else "#d9cde7"
                s += node(x, y, "", color, 10 if j == 3 or i % 4 == 0 else 5)
        s += label(108, 265, "0.80") + label(282, 265, "r(O–H) / Å") + label(456, 265, "1.40")
    elif kind == "crystal_modes":
        for y, t, pair in ((92, "I", (40, 85)), (205, "II", (32, 95))):
            s += label(50, y+6, t, 22) + line(79, y, 467, y)
            for v in pair:
                x = int(80 + 3.8*v)
                s += f'<path d="M{x} {y}v-40" stroke="#8250cf" stroke-width="9"/>'
                s += label(x, y+27, str(v))
        s += label(256, 278, "ν̃ / cm⁻¹", 20)
    elif kind == "spin_pair":
        s += line(139, 142, 370, 142) + label(255, 123, "J", 23)
        for i, x in enumerate((139, 370)):
            s += node(x, 142, "S = 1", r=35)
            s += arrow(x, 91 if not i else 43, x, 43 if not i else 91)
        s += label(139, 232, "S₁ˣ − S₂ˣ", 21) + label(370, 232, "S₁ᶻ − S₂ᶻ", 21)
        s += label(255, 268, "D / J = −0.2, 0, 0.2", 17)
    elif kind == "periodic_chain":
        sites = [(round(255 + 170*math.cos(i*math.pi/4)), round(150 + 102*math.sin(i*math.pi/4)))
                 for i in range(8)]
        for i, xy in enumerate(sites):
            s += line(*xy, *sites[i-1])
        for i, (x, y) in enumerate(sites):
            s += node(x, y, str(i), "#587e78" if i % 2 else "#8250cf", 20)
        s += label(255, 141, "L = 8", 21) + label(255, 177, "q = π, π/2", 18)
    elif kind == "stretch":
        s += line(110, 80, 252, 80) + node(110, 80, "H", "#587e78") + node(252, 80, "Li", r=28)
        s += label(383, 86, "LiH")
        s += line(95, 234, 179, 184) + line(179, 184, 405, 184, 'stroke-dasharray="6 6"')
        s += node(95, 234, "H", "#587e78") + node(179, 184, "S", "#587e78", 28)
        s += node(405, 184, "Li", r=28) + arrow(202, 237, 398, 237)
        s += label(300, 266, "S → Li", 17)
    elif kind == "holstein":
        sites = [(144, 74), (366, 74), (366, 231), (144, 231)]
        for i, xy in enumerate(sites):
            s += line(*xy, *sites[i-1])
        for i, (x, y) in enumerate(sites):
            direction = 1 if x > 250 else -1
            pts = ' '.join(f"{x + direction*(n*9+32)},{y + (0 if n in (0, 8) else (-1)**n*10)}" for n in range(9))
            s += f'<polyline points="{pts}" stroke="#9c71cf" stroke-width="3" fill="none"/>'
            s += node(x, y, str(i), "#8250cf" if i else "#587e78", 22)
        s += label(144, 38, "−V") + label(255, 57, "−t")
        s += label(255, 158, "ℏω = t", 23)
    elif kind == "two_blocks":
        for x, title, values, coupling in [(134, "A", ("0.00", "0.40"), "0.05 λ"),
                                            (375, "B", ("0.03", "0.13"), "0.12 λ")]:
            s += label(x, 50, title, 24)
            s += f'<rect x="{x-98}" y="71" width="196" height="143" rx="12" fill="#eee6f7"/>'
            for i, entry in enumerate((values[0], coupling, coupling, values[1])):
                s += label(x-45+i%2*90, 122+54*(i//2), entry, 18, "#36695e" if i in (1, 2) else "#514064")
        s += label(255, 266, "E₀(B) − E₀(A)   /   eV", 20)
    elif kind in ("embedding", "polymer"):
        s += '<ellipse cx="250" cy="151" rx="173" ry="105" fill="#eee6f7" stroke="#cfbddf" stroke-dasharray="5 7"/>'
        pts = [(173, 109), (270, 76), (333, 152), (260, 220), (163, 195)]
        for i, (x, y) in enumerate(pts):
            u, v = pts[(i + 1) % len(pts)]
            s += line(x, y, u, v) + line(x, y, 250, 151)
        for x, y in pts:
            lbl = "L" if kind == "polymer" else "·"
            s += node(x, y, lbl, "#a990bd", 18)
        center_lbl = "Ti" if kind == "polymer" else "Fe"
        s += node(250, 151, center_lbl, r=30)
    elif kind == "schedule":
        for i in range(4):
            s += f'<text x="43" y="{85+i*48}" fill="#685775" font-size="13">M{i+1}</text>' + line(85, 92 + i * 48, 456, 92 + i * 48)
            for j in range(3):
                s += f'<rect x="{90+j*115+(i%2)*18}" y="{66+i*48}" width="{75+(j%2)*25}" height="24" rx="5" fill="{["#8250cf","#b7a2cd","#d3c5e0"][(i+j)%3]}"/>'
    elif kind == "transport":
        s += '<rect x="40" y="49" width="211" height="206" rx="12" fill="#eee6f7"/><rect x="253" y="49" width="211" height="206" rx="12" fill="#e1d4ed"/><path d="M252 49V255" stroke="#a58abd" stroke-dasharray="4 6"/><path d="M64 214L137 117L207 183L310 99L438 159" fill="none" stroke="#8250cf" stroke-width="4"/>'
        for x, y in [(64, 214), (137, 117), (207, 183), (310, 99), (438, 159)]:
            s += node(x, y, "", r=7)
    elif kind == "heat":
        for j in range(6):
            for i in range(11):
                idx = (i + j) // 3 if (i + j) // 3 < 6 else 5
                s += f'<rect x="{59+i*36}" y="{50+j*35}" width="31" height="30" rx="5" fill="{["#6d3fad","#8250cf","#a47ad4","#c0a1df","#dac7ee","#eae1f5"][idx]}"/>'
    elif kind == "coupling":
        s += '<path d="M81 56Q34 150 81 250M426 56Q473 150 426 250" fill="none" stroke="#a38cbb" stroke-width="7"/><path d="M90 153Q115 85 140 153T190 153T240 153T290 153T340 153T390 153" fill="none" stroke="#b79bd3" stroke-width="3"/>' + node(254, 153, "M", r=32)
    elif kind == "reaction":
        a, b, c, d = opt[0] if opt else ("S", "S", "S", "S")
        s += node(111, 161, a) + node(166, 161, b) + line(132, 161, 144, 161) + node(364, 134, c) + node(422, 198, d)
        s += '<path d="M221 159H298m-13-8 13 8-13 8" fill="none" stroke="#8250cf" stroke-width="2"/><path d="M378 151L405 182" stroke="#bba5d0" stroke-dasharray="5 7" stroke-width="2"/>'
        if opt and opt[0][0] == "C":
            s += '<path d="M80 161H36m12-9-12 9 12 9M180 140L212 108m-14 1 14-1-1 14" fill="none" stroke="#587e78" stroke-width="3"/><text x="40" y="140" fill="#685775" font-size="13">F</text>'
    elif kind == "surfaces":
        s += '<path d="M50 250Q240 30 460 210" fill="none" stroke="#bba5d0" stroke-width="4"/><path d="M50 70Q250 300 460 60" fill="none" stroke="#8250cf" stroke-width="4"/>' + node(252, 158, "", r=10)
        s += '<path d="M100 120V230m-8-12 8 12 8-12" fill="none" stroke="#587e78" stroke-width="2"/><text x="112" y="180" fill="#685775" font-size="14">hν</text>'
    elif kind == "levels":
        up, lo = opt[0]
        for y, t in [(80, up), (226, lo)]:
            s += f'<rect x="80" y="{y-14}" width="350" height="28" rx="6" fill="#eee6f7"/><text x="92" y="{y+5}" fill="#685775" font-size="14">{t}</text>'
        for x in [190, 250, 310]:
            s += node(x, 80, "", r=9) + node(x, 226, "", "#bba5d0", 9)
        s += '<path d="M250 210V96" stroke="#8250cf" stroke-width="2" stroke-dasharray="5 6"/><path d="M380 80Q440 40 410 30" fill="none" stroke="#587e78" stroke-width="2"/>'
    elif kind == "bilayer":
        for j, (y, col) in enumerate([(100, "#8250cf"), (200, "#bba5d0")]):
            for i in range(9):
                s += line(60 + i * 48 + j * 14, y, 84 + i * 48 + j * 14, y) + node(60 + i * 48 + j * 14, y, "", col, 8)
        s += '<ellipse cx="254" cy="150" rx="70" ry="62" fill="none" stroke="#587e78" stroke-width="2" stroke-dasharray="6 6"/>' + node(240, 100, "e", r=13) + node(268, 200, "h", "#a990bd", 13) + line(240, 113, 268, 187, 'stroke-dasharray="3 5"')
    elif kind == "lattice":
        for j in range(5):
            for i in range(8):
                dx = 8 if (i, j) == (3, 2) else 0
                s += node(
                    80 + i * 50 + dx + (6 if j % 2 else 0),
                    60 + j * 46,
                    "",
                    "#bba5d0" if (i, j) != (3, 2) else "#8250cf",
                    9 if (i, j) != (3, 2) else 16,
                )
        s += '<circle cx="238" cy="152" r="52" fill="none" stroke="#587e78" stroke-width="2" stroke-dasharray="5 6"/>'
        v = opt[0] if opt else ""
        if v == "spin":
            s += '<path d="M238 175V120m-9 13 9-13 9 13" fill="none" stroke="white" stroke-width="3"/><path d="M60 270Q100 245 140 270T220 270T300 270T380 270T460 270" fill="none" stroke="#587e78" stroke-width="2"/>'
        if v == "hydride":
            for j in range(4):
                for i in range(7):
                    s += node(105 + i * 50 + (6 if j % 2 else 0), 83 + j * 46, "", "#587e78", 4)
    else:
        raise ValueError(f"未定义 {cid} 的示意图类型 {kind}")
    s += "</g></svg>"
    return {"kind": kind, "title": title, "labels": labels, "insight": title}, s


def lattice_svg() -> str:
    pts = []
    for z in range(4):
        for y in range(5):
            for x in range(5):
                px = 310 + (x - 2) * 55 + (z - 1.5) * 34
                py = 245 + (y - 2) * 52 - (z - 1.5) * 29
                pts.append((x, y, z, px, py))
    s = (
        '<svg viewBox="0 0 620 500" role="img" aria-label="晶格与局部活性中心概念示意">'
        '<defs><radialGradient id="atom"><stop stop-color="#ffffff"/><stop offset=".3" stop-color="#d6b9ff"/><stop offset="1" stop-color="#68518c"/></radialGradient>'
        '<radialGradient id="hot"><stop stop-color="#fff7de"/><stop offset=".3" stop-color="#edc692"/><stop offset="1" stop-color="#a46747"/></radialGradient></defs>'
    )
    for x, y, z, px, py in pts:
        for xx, yy, zz, qx, qy in pts:
            if (xx - x, yy - y, zz - z) in [(1, 0, 0), (0, 1, 0), (0, 0, 1)]:
                s += f'<path d="M{px} {py}L{qx} {qy}" stroke="#bba6d8" stroke-opacity=".24" stroke-width="1.3"/>'
    s += (
        '<ellipse cx="310" cy="255" rx="211" ry="65" fill="none" stroke="#dbc5fb" stroke-opacity=".45" transform="rotate(-27 310 255)"/>'
        '<ellipse cx="310" cy="255" rx="219" ry="91" fill="none" stroke="#dbc5fb" stroke-opacity=".22" transform="rotate(32 310 255)"/>'
    )
    for x, y, z, px, py in sorted(pts, key=lambda p: p[2]):
        hot = x == 2 and y == 2
        s += f'<circle cx="{px}" cy="{py}" r="{9 if hot else 5+z*.65}" fill="url(#{"hot" if hot else "atom"})"/>'
    s += (
        '<path d="M327 228L435 115H545" fill="none" stroke="#d7bfef" stroke-width="1"/>'
        '<text x="444" y="99" fill="#eee1ff" font-size="14">局部活性空间</text>'
        '<path d="M180 355L119 418H36" fill="none" stroke="#a58cbe"/>'
        '<text x="37" y="443" fill="#cdbedc" font-size="13">经典环境与参考</text></svg>'
    )
    return s


def scene_svg(kind: str) -> str:
    s = f'<svg viewBox="0 0 520 300" role="img" aria-label="{kind}概念示意">'
    if kind == "bio":
        for strand, col in [(0, "#a789d5"), (math.pi, "#dec9f7")]:
            ps = [(260 + 75 * math.sin(t / 14 + strand), 28 + t) for t in range(245)]
            s += '<polyline points="' + " ".join(f"{x:.1f},{y}" for x, y in ps) + f'" fill="none" stroke="{col}" stroke-width="17" stroke-linecap="round"/>'
        for t in range(0, 245, 15):
            x = 260 + 75 * math.sin(t / 14)
            q = 260 - 75 * math.sin(t / 14)
            s += f'<path d="M{x:.3f} {28+t}H{q:.3f}" stroke="#877299" stroke-width="3" opacity=".5"/>'
        for i in range(22):
            a = i * 2.4
            r = 95 + (i % 4) * 12
            x = 260 + r * math.cos(a)
            y = 155 + r * 0.8 * math.sin(a)
            s += f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{3+i%3}" fill="#cba268" opacity=".6"/>'
    elif kind == "materials":
        for j in range(5):
            for i in range(8):
                x = 56 + i * 54 + j * 10
                y = 64 + j * 42
                if i < 7:
                    s += f'<path d="M{x} {y}l54 0" stroke="#9c83bd"/>'
                if j < 4:
                    s += f'<path d="M{x} {y}l10 42" stroke="#9c83bd"/>'
                s += f'<circle cx="{x}" cy="{y}" r="{8 if (i+j)%2 else 6}" fill="{"#cba268" if (i+j)%2 else "#bba0e7"}"/>'
    elif kind == "dynamics":
        for k in range(9):
            ps = [(35 + t, 240 - k * 20 - 42 * math.sin(t / 32 + k * 0.5) * math.exp(-(((t - 210) / 170) ** 2))) for t in range(450)]
            s += '<polyline points="' + " ".join(f"{x},{y:.2f}" for x, y in ps) + f'" fill="none" stroke="{["#d7bfef","#b28dd7","#d2ae7d"][k%3]}" stroke-width="2" opacity=".8"/>'
    else:
        p = [(165, 130), (235, 87), (304, 130), (304, 210), (234, 250), (165, 210), (375, 90), (405, 170), (95, 90)]
        for a, b in [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (2, 6), (6, 7), (0, 8)]:
            x, y = p[a]
            u, v = p[b]
            s += f'<path d="M{x} {y}L{u} {v}" stroke="#a68bbd" stroke-width="5"/>'
        for i, (x, y) in enumerate(p):
            s += f'<circle cx="{x}" cy="{y}" r="{14 if i%3 else 19}" fill="{"#cba268" if i%3==0 else "#c4a9e7"}" stroke="#e6d5fc" stroke-width="2"/>'
    return s + "</svg>"


def load_public_data(root: Path) -> tuple[list[dict], dict[str, dict], dict[str, bytes], dict]:
    sols_by_id = scan_solutions(root)
    ms_by_id = scan_milestones(root)
    cases: list[dict] = []
    visuals: dict[str, dict] = {}
    svg_files: dict[str, bytes] = {}
    domain_counts: dict[str, int] = {}
    method_counts: dict[str, int] = {}
    bg_counts: dict[str, int] = {}
    level_counts: dict[str, int] = {}
    with_ref = 0
    with_starter = 0

    for area, (domain_label, _cls) in DOMAINS.items():
        area_count = 0
        for pjson in sorted((root / "problems" / area).glob("*/problem.json")):
            data = json.loads(pjson.read_text(encoding="utf-8"))
            cid = data["id"]
            pdir = pjson.parent
            mech = pdir / "mechanism.svg"
            if mech.is_file():
                svg_raw = mech.read_text(encoding="utf-8")
                for a, b in PALETTE.items():
                    svg_raw = svg_raw.replace(a, b)
                thumb_str = re.sub(
                    r"<svg[^>]*>",
                    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="24 98 509 306" role="img">',
                    svg_raw,
                    count=1,
                )
                full_str = svg_raw
                meta = VISUAL_META.get(
                    cid,
                    {"title": data["title"], "labels": ["研究体系", "量子角色", "目标观测量"], "insight": data["title"], "kind": "diagram"},
                )
                origin = "项目机制图"
            else:
                gen_meta, thumb_str = conceptual_svg(cid, data["title"])
                full_str = thumb_str
                meta = VISUAL_META.get(cid, gen_meta)
                origin = "概念机制图"

            thumb_bytes = thumb_str.encode("utf-8")
            full_bytes = full_str.encode("utf-8")
            thumb_rel = f"visuals/{sha256_bytes(thumb_bytes)[:16]}.svg"
            full_rel = f"visuals/{sha256_bytes(full_bytes)[:16]}.svg"
            svg_files[thumb_rel] = thumb_bytes
            svg_files[full_rel] = full_bytes
            visuals[cid] = {
                "thumb": thumb_rel,
                "full": full_rel,
                "title": meta["title"],
                "labels": meta["labels"],
                "insight": meta["insight"],
                "kind": meta["kind"],
                "origin": origin,
            }

            ref = reference(pdir / "REFERENCE.md")
            sources = []
            for s in data.get("sources") or []:
                if isinstance(s, dict) and s.get("title"):
                    sources.append(
                        {
                            "title": s["title"],
                            "url": s.get("url") if str(s.get("url") or "").startswith("https://") else "",
                            "year": s.get("year") or "",
                        }
                    )
            track = data.get("track") or {}
            clean_tags = [
                t
                for t in (data.get("tags") or [])
                if t not in {"第二轮扩展", "重点储备", "近期验证", "缺口补充"}
            ]
            cases.append(
                {
                    "id": cid,
                    "area": area,
                    "domain": domain_label,
                    "subdomain": data.get("subdomain") or "",
                    "title": data["title"],
                    "system": data.get("system") or "",
                    "observable": data.get("observable") or "",
                    "classical_baseline": data.get("classical_baseline") or "",
                    "quantum_role": data.get("quantum_role") or "",
                    "decision": data.get("decision") or "",
                    "has_reference": bool(data.get("has_reference")),
                    "reference": ref,
                    "reference_input": data.get("reference_input"),
                    "acceptance_gates": data.get("acceptance_gates"),
                    "track": track,
                    "tags": clean_tags,
                    "sources": sources,
                    "solutions": sols_by_id.get(cid, []),
                    "milestones": ms_by_id.get(cid, []),
                }
            )
            if "review_reference" in data:
                cases[-1]["review_reference"] = data["review_reference"]
            if "research" in data:
                cases[-1]["research"] = research_card(data)
            if "benchmark" in data and "archived_version" not in data["benchmark"]:
                cases[-1]["benchmark"] = dict(data["benchmark"], label=benchmark_label(pdir, data))
            area_count += 1
            if data.get("has_reference"):
                with_ref += 1
            if track.get("starter"):
                with_starter += 1
            lv = track.get("level") or ""
            bg = track.get("background") or ""
            level_counts[lv] = level_counts.get(lv, 0) + 1
            bg_counts[bg] = bg_counts.get(bg, 0) + 1
            for m in track.get("methods") or []:
                method_counts[m] = method_counts.get(m, 0) + 1
        domain_counts[area] = area_count

    stats = {
        "total": len(cases),
        "with_reference": with_ref,
        "with_starter": with_starter,
        "problems_with_solutions": len(sols_by_id),
        **community_stats(root, cases),
        "domains": domain_counts,
        "methods": method_counts,
        "backgrounds": bg_counts,
        "levels": level_counts,
        "version": release_version(root),
    }
    return cases, visuals, dict(sorted(svg_files.items())), stats


CSS = """
:root{
  --paper:#f8f5fe;--paper-dim:#eee8f7;--ink:#2d1d42;--muted:#584768;--purple:#7442c4;--purple-ink:#582ba1;
  --line:#ded5e9;--line-strong:#c9bad9;--deep:#221636;--bright:#cfb4fa;--surface:#ffffff;--card-well:#f5f0fb;
  --warm:#1d7a52;--warm-bg:#e3f4ec;--warm-line:#bfe6d2;--gold:#d8b587;
  --backdrop:rgba(27,17,42,.62)
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --paper:#120d1a;--paper-dim:#191224;--ink:#f1ebf8;--muted:#c3b5d4;--purple:#c8aaf8;--purple-ink:#dcc6fc;
  --line:rgba(255,255,255,.11);--line-strong:rgba(255,255,255,.2);--deep:#0a0710;--bright:#dac2fc;--surface:#1b1327;--card-well:#f3edf9;
  --warm:#8ee3bc;--warm-bg:rgba(111,211,165,.15);--warm-line:rgba(111,211,165,.32);
  --backdrop:rgba(6,4,10,.76)
}}
:root[data-theme="dark"]{
  --paper:#120d1a;--paper-dim:#191224;--ink:#f1ebf8;--muted:#c3b5d4;--purple:#c8aaf8;--purple-ink:#dcc6fc;
  --line:rgba(255,255,255,.11);--line-strong:rgba(255,255,255,.2);--deep:#0a0710;--bright:#dac2fc;--surface:#1b1327;--card-well:#f3edf9;
  --warm:#8ee3bc;--warm-bg:rgba(111,211,165,.15);--warm-line:rgba(111,211,165,.32);
  --backdrop:rgba(6,4,10,.76)
}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:92px}
body{margin:0;background:var(--paper);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Noto Sans SC","Microsoft YaHei",sans-serif;line-height:1.7;-webkit-font-smoothing:antialiased}
button,input{font:inherit;color:inherit}button,a{touch-action:manipulation}button{cursor:pointer;border:0}a{color:inherit;text-decoration:none}
button:focus-visible,a:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--purple);outline-offset:3px;border-radius:3px}
svg{display:block;width:100%;height:auto}h1,h2,h3,p{margin:0}h1,h2,h3{line-height:1.25}
section{scroll-margin-top:84px}main *{min-width:0}
.wrap{max-width:1280px;margin:auto;padding:0 44px}
.eyebrow{font:600 11px/1.6 ui-monospace,"SF Mono",SFMono-Regular,Menlo,monospace;letter-spacing:1.8px;text-transform:uppercase;color:var(--purple-ink);margin-bottom:16px}
.muted{color:var(--muted)}.tiny{font-size:12px;color:var(--muted)}
.skip{position:fixed;top:-100px;left:12px;background:var(--deep);color:#fff;padding:10px 14px;border-radius:6px;z-index:99}.skip:focus{top:12px}

header{position:sticky;top:0;z-index:25;background:var(--paper);border-bottom:1px solid var(--line)}
.nav{height:74px;display:flex;align-items:center;justify-content:space-between;gap:20px}
.brand{display:flex;align-items:center;gap:10px;flex:none}
.brand .original-logo{width:158px;height:auto;display:block;border-radius:4px;padding:3px 6px;background:#fff}
.navlinks{display:flex;gap:24px;font-size:13px;margin-left:auto;align-items:center}
.navlinks a{color:var(--muted);white-space:nowrap}
@media(hover:hover){.navlinks a:hover{color:var(--ink)}}
.nav-right{display:flex;align-items:center;gap:10px;flex:none}
.theme-btn{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line-strong);background:var(--surface);color:var(--muted);padding:7px 12px;border-radius:20px;font:500 12px/1 ui-monospace,monospace;white-space:nowrap}
.nav-cta{font-size:12px;font-weight:600;border:1px solid var(--line-strong);background:var(--surface);padding:9px 16px;border-radius:30px;white-space:nowrap}
@media(hover:hover){.theme-btn:hover,.nav-cta:hover{border-color:var(--purple);color:var(--purple-ink)}}

.hero{padding:68px 0 52px;position:relative}
.hero-grid{display:grid;grid-template-columns:1.06fr 1fr;align-items:center;gap:34px}
.hero h1{font-size:clamp(38px,4.3vw,60px);letter-spacing:-1.5px;line-height:1.22;font-weight:600}
.hero h1 em{font-style:normal;color:var(--purple-ink)}
.hero p{max-width:520px;font-size:16px;line-height:1.85;margin:22px 0 26px;color:var(--muted)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:14px;padding:12px 22px;border-radius:8px;background:var(--purple);color:#fff;font-size:13px;font-weight:600}
:root[data-theme="dark"] .btn:not(.secondary){color:#120d1a}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]) .btn:not(.secondary){color:#120d1a}}
.btn.secondary{background:var(--surface);color:var(--ink);border:1px solid var(--line-strong)}
.actions{display:flex;flex-wrap:wrap;gap:12px}
.hero-art{background:radial-gradient(ellipse at 55% 40%,#57406c,#221636 75%);border-radius:48% 48% 14px 14px;position:relative;overflow:hidden;box-shadow:0 24px 50px rgba(34,22,54,.18)}
.art-top{position:absolute;top:30px;left:50%;transform:translateX(-50%);white-space:nowrap;font:10px ui-monospace,monospace;color:#e0d1f3;letter-spacing:1px}
.art-bottom{display:flex;justify-content:space-between;padding:0 28px 20px;color:#d6c6ea;font-size:11px;gap:12px}
.hero-bottom{display:flex;gap:18px;margin-top:32px;align-items:center;font:500 11px/1.4 ui-monospace,monospace;letter-spacing:.8px;color:var(--muted)}
.hero-bottom:before{content:'';width:28px;height:1px;background:var(--purple)}

.stats{border-top:1px solid var(--line);border-bottom:1px solid var(--line);display:grid;grid-template-columns:1.25fr repeat(5,minmax(0,1fr));padding:26px 0;gap:20px}
.stat-intro{font-size:13px;align-self:center}
.stat-intro b{display:block;font-size:17px;margin-bottom:4px}
.stat{border-left:1px solid var(--line);padding-left:20px}
.stat b{display:block;font:600 34px/1.1 ui-monospace,"SF Mono",monospace;font-variant-numeric:tabular-nums;letter-spacing:-1px}
.stat span{display:block;font-size:12px;margin-top:7px;color:var(--muted)}

.section{padding:80px 0}
.section-head{display:flex;align-items:flex-end;justify-content:space-between;gap:40px;margin-bottom:32px}
.section-head h2{font-size:clamp(28px,3.2vw,36px);font-weight:600;letter-spacing:-.6px}
.section-head>p{max-width:430px;color:var(--muted);font-size:14px}

.cap-tabs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-bottom:1px solid var(--line);margin-bottom:28px}
.cap-tabs button{padding:16px 10px;background:transparent;text-align:left;border-bottom:2px solid transparent;display:flex;gap:12px;align-items:center;font-size:16px;color:var(--muted)}
.cap-tabs button small{font:600 11px ui-monospace,monospace;color:var(--muted)}
.cap-tabs button[aria-selected=true]{color:var(--purple-ink);border-bottom-color:var(--purple);font-weight:600}
.cap-panel{display:grid;grid-template-columns:1fr 1fr;gap:44px;background:var(--surface);border:1px solid var(--line);padding:36px;border-radius:14px}
.cap-panel h3{font-size:25px;margin:12px 0 16px}
.pill{display:inline-flex;padding:4px 10px;font-size:11px;border:1px solid var(--line-strong);border-radius:20px;color:var(--muted)}
.cap-panel p{font-size:14px;color:var(--muted)}
.cap-panel dl{margin:12px 0 0}
.cap-panel dl>div{border-top:1px solid var(--line);display:grid;grid-template-columns:68px 1fr;gap:16px;padding:12px 0;font-size:13px}
.cap-panel dt{color:var(--purple-ink);font-weight:600}
.cap-panel dd{margin:0}
.cap-graphic{min-height:220px;display:flex;flex-direction:column;justify-content:center}

.scenario-bg{background:var(--paper-dim);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.scene-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.scene-card{border:1px solid var(--line-strong);border-radius:12px;background:var(--surface);text-align:left;padding:0;overflow:hidden;transition:border-color .2s,transform .2s}
@media(hover:hover){.scene-card:hover{transform:translateY(-3px)}}
.scene-card[aria-pressed=true]{border-color:var(--purple);box-shadow:0 0 0 1px var(--purple)}
.scene-image{background:#221636;height:152px;overflow:hidden;display:flex;align-items:center}
.scene-image svg{height:100%;width:100%}
.scene-copy{padding:18px 20px}
.scene-copy small{font:600 10px ui-monospace,monospace;letter-spacing:1px;color:var(--purple-ink)}
.scene-copy h3{font-size:19px;margin:8px 0}
.scene-copy p{font-size:12px;color:var(--muted);min-height:42px}
.scene-bottom{display:flex;justify-content:space-between;margin-top:20px;font-size:11px;color:var(--muted)}
.scene-detail{margin-top:24px;display:grid;grid-template-columns:1fr 1fr;gap:44px;border-top:1px solid var(--line-strong);padding-top:24px}
.scene-detail h3{font-size:22px;margin:8px 0 10px}
.scene-detail p{font-size:14px;color:var(--muted)}
.scene-cases{display:flex;flex-direction:column;gap:6px}
.case-link{padding:11px 0;background:transparent;border-bottom:1px solid var(--line);display:flex;align-items:center;text-align:left;gap:14px;font-size:13px}
.case-link span{font:600 12px ui-monospace,monospace;color:var(--purple-ink);flex:none}
.case-link i{margin-left:auto;font-style:normal;color:var(--purple-ink)}

.evidence{display:grid;grid-template-columns:.88fr 1.12fr;gap:50px;align-items:start}
.evidence h2{font-size:34px;line-height:1.32;margin-bottom:20px}
.evidence p{font-size:14px;color:var(--muted)}
.evidence .badge{display:inline-block;margin-top:20px;background:var(--paper-dim);border:1px solid var(--line-strong);color:var(--purple-ink);padding:7px 12px;border-radius:6px;font:600 11px ui-monospace,monospace}
.chart{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:28px}
.chart h3{font-size:17px;margin-bottom:5px}
.chart-legend{display:flex;gap:18px;font-size:11px;color:var(--muted);margin:14px 0 22px;flex-wrap:wrap}
.chart-legend span:before{content:'';display:inline-block;width:9px;height:9px;background:#7442c4;margin-right:6px;border-radius:2px}
.chart-legend span:last-child:before{background:#ccbadd}
.chart-row{display:grid;grid-template-columns:36px 1fr;gap:12px;margin:20px 0;font-size:13px;align-items:center}
.bars{display:grid;gap:8px}
.bar{height:26px;position:relative;background:#7442c4;border-radius:0 4px 4px 0;display:flex;align-items:center;justify-content:flex-end;padding-right:8px;color:#fff;font:600 11px ui-monospace,monospace}
.bar.light{background:#dfd4ef;color:#2d1d42}
.chart-note{font-size:12px;color:var(--muted);border-top:1px solid var(--line);padding-top:16px;line-height:1.75}
.text-btn{background:transparent;padding:0;color:var(--purple-ink);border-bottom:1px solid var(--purple);margin-top:18px;font-size:13px;font-weight:600}

.atlas{background:var(--surface);border-top:1px solid var(--line)}
.atlas-tools{display:grid;gap:12px;padding:18px 20px;border:1px solid var(--line);border-radius:12px;background:var(--paper)}
.tool-line{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.tlabel{font:600 11px/1 ui-monospace,monospace;color:var(--muted);padding-right:4px;white-space:nowrap}
.filters{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.filters button{background:var(--surface);border:1px solid var(--line-strong);border-radius:20px;padding:6px 13px;font-size:12px;color:var(--muted)}
.filters button .num{font:500 11px ui-monospace,monospace;margin-left:4px;opacity:.85}
.filters button[aria-pressed=true]{background:var(--ink);color:var(--paper);border-color:var(--ink);font-weight:600}
.search-row{display:flex;gap:12px;flex-wrap:wrap;align-items:center;justify-content:space-between}
.search{flex:1 1 300px;display:flex;align-items:center;gap:8px;border:1px solid var(--line-strong);border-radius:8px;padding:7px 12px;background:var(--surface)}
.search>span{flex:none;white-space:nowrap;color:var(--muted)}
.search input{width:100%;border:0;outline:none;background:none;font-size:13px;color:var(--ink)}
.result-info{font-size:12px;color:var(--muted);margin:18px 0}

.catalog{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px}
.catalog-card{display:flex;flex-direction:column;gap:0;padding:0;border:1px solid var(--line);border-radius:16px;background:var(--surface);overflow:hidden;text-align:left;transition:transform .18s,border-color .18s;position:relative}
@media(hover:hover){.catalog-card:hover{transform:translateY(-4px);border-color:var(--purple)}}
.case-art{display:block;width:100%;background:var(--card-well);color:#38264f;position:relative;border-bottom:1px solid var(--line);padding:30px 20px 12px}
.case-art img{display:block;width:100%;height:184px;object-fit:contain;mix-blend-mode:multiply}
.case-number{position:absolute;left:18px;top:12px;font:600 11px ui-monospace,monospace;letter-spacing:.8px;color:#6d39ba}
.case-level{position:absolute;right:16px;top:10px;font:600 10px/1 ui-monospace,monospace;padding:4px 7px;border-radius:5px;color:#4f3d63;background:#fff;border:1px solid #dfd4ec}
.case-level.warm{color:#186341;background:#e3f4ec;border-color:#bfe6d2}
.case-art-caption{display:flex;justify-content:space-between;align-items:center;gap:10px;padding-top:8px;font-size:11px;color:#554468}
.case-art-caption span:last-child{font-size:10px;white-space:nowrap;color:#625075}
.case-content{padding:20px 22px 16px;display:flex;flex:1;flex-direction:column;width:100%}
.case-domain{font-size:11px;font-weight:600;letter-spacing:.4px;color:var(--purple-ink);margin-bottom:8px;display:block}
.catalog-card .case-title{font-size:19px;font-weight:600;line-height:1.45;color:var(--ink);display:block}
.case-question{font-size:13px;color:var(--muted);line-height:1.72;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin-top:10px;min-height:44px}
.case-chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:14px;margin-bottom:18px}
.case-chips span{border:1px solid var(--line-strong);border-radius:5px;font:500 11px/1.2 ui-monospace,monospace;color:var(--muted);padding:3px 7px;background:var(--paper)}
.case-chips span.method-chip{color:var(--purple-ink);border-color:color-mix(in srgb,var(--purple) 40%,var(--line))}
.case-foot{margin-top:auto;padding-top:12px;border-top:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;gap:10px;font-size:11px;color:var(--muted)}
.case-foot .case-evidence{display:flex;align-items:center;gap:6px}
.case-evidence:before{content:'';height:6px;width:6px;border-radius:50%;background:var(--purple)}
.case-open{color:var(--purple-ink);font-weight:600;white-space:nowrap}
.case-open i{font-style:normal;margin-left:6px}
.more{display:block;margin:28px auto 0;padding:11px 34px;border:1px solid var(--line-strong);background:var(--paper);border-radius:8px;font-size:13px;font-weight:600}
.empty{grid-column:1/-1;padding:34px;text-align:center;color:var(--muted)}

.closing{background:var(--deep);color:#f3edf9;padding:64px 0}
.closing .wrap{display:flex;align-items:center;justify-content:space-between;gap:34px}
.closing h2{font-size:31px;line-height:1.38}
.closing p{color:#cfc2e0;font-size:14px;margin-top:14px;max-width:680px}
.closing .eyebrow{color:var(--bright)}
.closing .btn{background:var(--bright);color:#1b1229;flex:none}

footer{padding:28px 0 36px;font-size:12px;color:var(--muted);background:var(--paper);border-top:1px solid var(--line)}
.footer-row{display:flex;justify-content:space-between;gap:24px;flex-wrap:wrap}
footer details{margin-top:16px;border-top:1px solid var(--line);padding-top:14px}
footer summary{cursor:pointer;font-weight:600;color:var(--ink)}
footer p{margin-top:10px;max-width:960px;line-height:1.75}
footer a{color:var(--purple-ink);text-decoration:underline}
footer code{font:11px ui-monospace,monospace;overflow-wrap:anywhere}

dialog{border:1px solid var(--line-strong);border-radius:16px;padding:0;max-width:780px;width:calc(100% - 28px);max-height:88vh;color:var(--ink);background:var(--paper)}
dialog::backdrop{background:var(--backdrop);backdrop-filter:blur(5px)}
.dialog-head{position:sticky;top:0;background:var(--paper);padding:16px 26px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;gap:16px;z-index:2}
.dialog-head span{font:600 11px ui-monospace,monospace;color:var(--purple-ink)}
.close{width:34px;height:34px;border-radius:50%;font-size:20px;background:var(--paper-dim);color:var(--ink)}
.dialog-body{padding:24px 28px 34px}
.dialog-body .detail-overline{font:600 11px ui-monospace,monospace;letter-spacing:.6px;color:var(--purple-ink);margin-bottom:8px}
.dialog-body h2{font-size:25px;line-height:1.42;margin-bottom:18px}
.dialog-body h3{font-size:13px;font-weight:600;margin:22px 0 8px;color:var(--purple-ink)}
.dialog-body p,.dialog-body li{font-size:14px;color:var(--muted);line-height:1.82}
.dialog-body ul{padding-left:20px;margin:8px 0}
.dialog-body a{color:var(--purple-ink);border-bottom:1px solid var(--line-strong);overflow-wrap:anywhere}
.detail-visual{margin:0 0 24px;background:var(--card-well);color:#38264f;border:1px solid var(--line);border-radius:12px;overflow:hidden}
.detail-visual img{display:block;width:100%;height:232px;object-fit:contain;padding:10px 20px;mix-blend-mode:multiply}
.detail-visual.expanded img{height:auto;padding:8px}
.detail-visual figcaption{padding:14px 18px;background:var(--surface);color:var(--ink);border-top:1px solid var(--line)}
.detail-visual strong{display:block;font-size:14px;line-height:1.55}
.visual-labels{display:flex;gap:12px;flex-wrap:wrap;margin-top:8px}
.visual-labels span{font-size:12px;color:var(--muted)}
.visual-labels em{font-style:normal;font-weight:600;color:var(--purple-ink);margin-right:4px}
.diagram-expand{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;padding:11px 18px;border-top:1px solid var(--line);background:var(--paper-dim);text-align:left;font-size:12px;color:var(--muted)}
.diagram-expand b{color:var(--purple-ink);font-weight:600}
.boundary{padding:15px 18px;background:var(--paper-dim);border:1px solid var(--line-strong);border-radius:10px;margin-top:20px}
.boundary h3{margin:0 0 6px}
.join-box{margin:22px 0 8px;padding:16px 18px;border:1px solid var(--warm-line);border-radius:12px;background:var(--warm-bg)}
.join-box h3{margin-top:0;color:var(--warm)}
.detail-chips{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:16px}
.detail-chips span{font:600 11px ui-monospace,monospace;padding:4px 8px;border-radius:5px;background:var(--paper-dim);color:var(--purple-ink);border:1px solid var(--line-strong)}

[hidden]{display:none!important}
@media(max-width:1100px){
  .catalog{grid-template-columns:repeat(2,minmax(0,1fr))}
  .stats{grid-template-columns:repeat(3,minmax(0,1fr))}
  .stat-intro{grid-column:1/-1}
}
@media(max-width:950px){
  .wrap{padding:0 26px}
  .navlinks{display:none}.nav-right{margin-left:auto}
  .hero-grid{grid-template-columns:1fr;gap:28px}
  .scene-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
  .cap-panel,.scene-detail,.evidence{grid-template-columns:1fr;gap:26px}
}
@media(max-width:650px){
  .wrap{padding:0 18px}
  .nav{height:64px}.brand .original-logo{width:132px}.nav-cta{display:none}
  .hero{padding:40px 0 34px}.hero h1{font-size:36px}
  .stats{grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.stat{padding-left:12px}.stat b{font-size:28px}
  .section{padding:54px 0}.section-head{display:block;margin-bottom:22px}.section-head>p{margin-top:12px}
  .cap-tabs button{display:block;font-size:13px;padding:12px 6px}.cap-tabs button small{display:block;margin-bottom:4px}
  .cap-panel{padding:20px}.scene-grid{grid-template-columns:1fr}
  .catalog{grid-template-columns:1fr;gap:18px}
  .closing .wrap{display:block}.closing .btn{margin-top:22px}
  .dialog-head{padding:14px 18px}.dialog-body{padding:18px}
}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*:before,*:after{transition:none!important}}
"""

JS = RESEARCH_JS + """
const visuals = JSON.parse(document.getElementById('visual-data').textContent);
const cases = JSON.parse(document.getElementById('case-data').textContent);
const REPO = JSON.parse(document.getElementById('repo-url').textContent);
const PROMO = JSON.parse(document.getElementById('promo-url').textContent);
const byId = Object.fromEntries(cases.map(c => [c.id, c]));
const INPUT_LABELS = {public: '公开输入', substitute: '替代输入', self_build: '自建模型'};
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

for (const c of cases) {
  const inKind = c.reference_input?.kind || '';
  c._haystack = [
    c.id, c.domain, c.subdomain, c.title, c.system, c.observable, c.classical_baseline, c.quantum_role, c.decision,
    c.track?.level, c.track?.background, ...(c.track?.methods || []), ...(c.tags || []),
    inKind, INPUT_LABELS[inKind] || '', researchTerms(c.research)
  ].join(' ').toLowerCase();
}

const caps = [
  {
    status: '量子嵌入与局域关联',
    name: '把关键局部，算到能比较。',
    desc: '在金属酶、药物配体或表面活性位点中划出决定机理的活性中心，冻结结构与嵌入势，在同一模型上与强经典参考比较能量差、自旋关联或转移速率。',
    input: '公开结构与构象、QM/MM 或 DMET/活性空间划分、计算与采样预算',
    output: '同模型能量差或自旋观测量、截断与噪声归因、是否扩大量子核心的判断',
    anchor: 'B06 Thermolysin 结合自由能 / B32 血蓝蛋白双铜氧桥 / B33 隐花色素电子转移',
    steps: [['划定局部', '活性中心 · 构象 · 嵌入环境'], ['同模型对照', 'ED / DMRG / CCSD(T) vs 量子组件'], ['评价与决策', '精度门限 · 误差归因 · 资源账本']]
  },
  {
    status: '电子结构与容错资源账本',
    name: '让能量差，经得起比较。',
    desc: '在公开轨道积分或活性空间模型上建立强经典基线，系统核验冻结芯自洽、双因子化截断误差与块编码 1-范数，给出可审计的精度与逻辑资源账本。',
    input: '公开 FCIDUMP / 分子哈密顿量、电子态与自旋扇区、化学精度门限',
    output: '同空间能垒或吸附能对照、1-范数 λ 与逻辑比特 / Toffoli 门数预算',
    anchor: 'M01 Ru–Triphos 催化驻点 / M17 Fe-MOF-74 两级活性空间审计 / B01 FeMoco',
    steps: [['冻结模型', '公开积分 · 电子数 · 平衡空间'], ['求解与对照', '强经典基线 / 变分或相位估计'], ['可解释账本', '化学精度 · 截断误差 · 逻辑成本']]
  },
  {
    status: '开放系统动力学与散射观测',
    name: '从可观测量，追问机制。',
    desc: '围绕开放量子通道、波包散射与动态结构因子设计基准对照。严格区分时间步离散误差、有限时间窗截断与有限 shots 统计波动。',
    input: '闭合动力学模型、通道算符或网格约定、步长与采样预算',
    output: '布居/产率/谱函数对比、系统偏差与统计方差分离诊断',
    anchor: 'B14 光合激子网络 / C07 自由基对自旋化学 / F16 H + H₂ 反应散射',
    steps: [['定义观测', '通道产率 · 关联函数 · 散射谱'], ['检验收敛', '步长细化 · 时间窗 · 测量分配'], ['形成判断', '物理可辨识性 / 下一步协议']]
  }
];

function setCap(n, focus = false) {
  document.querySelectorAll('[data-cap]').forEach((b, i) => {
    b.setAttribute('aria-selected', String(i === n));
    b.tabIndex = i === n ? 0 : -1;
    if (i === n && focus) b.focus();
  });
  const c = caps[n], panel = document.getElementById('cap-panel');
  panel.setAttribute('aria-labelledby', 'tab' + n);
  panel.innerHTML = `<div><span class="pill">${esc(c.status)}</span><h3>${esc(c.name)}</h3><p>${esc(c.desc)}</p><dl><div><dt>输入</dt><dd>${esc(c.input)}</dd></div><div><dt>产出</dt><dd>${esc(c.output)}</dd></div></dl><p class="tiny" style="margin-top:12px">代表题目：${esc(c.anchor)}</p></div><div class="cap-graphic" aria-label="能力工作流"><svg viewBox="0 0 470 252" role="img" aria-label="三步科学工作流">${c.steps.map((s, i) => `<g id="step-${n}-${i}"><title>${esc(s[0])}：${esc(s[1])}</title>${i ? `<path d="M24 ${i * 86 - 20}v18" stroke="#8250cf" stroke-width="1.5"/>` : ''}<rect x="1" y="${i * 86 + 1}" width="468" height="63" rx="8" fill="${i === 2 ? '#221636' : '#f8f5fe'}" stroke="#d5c8e6"/><text x="20" y="${i * 86 + 38}" fill="${i === 2 ? '#f8f5fe' : '#2d1d42'}" font-size="14" font-weight="600">${esc(s[0])}</text><text x="448" y="${i * 86 + 38}" text-anchor="end" fill="${i === 2 ? '#cfb4fa' : '#584768'}" font-size="12">${esc(s[1])}</text></g>`).join('')}</svg></div>`;
}
document.querySelectorAll('[data-cap]').forEach((b, i) => {
  b.onclick = () => setCap(i);
  b.onkeydown = e => {
    let n;
    if (e.key === 'ArrowRight') n = (i + 1) % 3;
    else if (e.key === 'ArrowLeft') n = (i + 2) % 3;
    else if (e.key === 'Home') n = 0;
    else if (e.key === 'End') n = 2;
    else return;
    e.preventDefault();
    setCap(n, true);
  };
});
setCap(0);

const scenes = [
  {name: '生物医药：把算力聚焦到活性局部', question: '金属辅因子、光敏剂与自由基中间体中，哪些电子态与自旋关联决定反应路径？', ids: ['B01', 'B16', 'B32'], note: '局域活性空间结果不等同完整酶催化周转率、溶剂自由能或体内药效。'},
  {name: '应用材料：从活性位点理解催化与吸附', question: '催化剂驻点、MOF 碳捕集位点与电解液分解能垒，何时真正需要超越经典耦合簇？', ids: ['M01', 'M15', 'M17'], note: '必须先保证活性空间轨道平衡与冻结芯自洽，再评估量子精度与资源预算。'},
  {name: '材料模型与动力学：关联谱学与反应散射', question: '强关联晶格激发谱、非绝热演化与态到态散射截面，如何分离离散步长与截断偏差？', ids: ['F01', 'F15', 'F16'], note: '有限晶格尺寸、有限时间窗与边界条件会直接改变谱峰分辨率与通道分支比。'},
  {name: '交叉方向与算法：开放通道、采样与组合调度', question: '开放量子系统读出、量子退火排程与线性求解在同预算下能否优于精确经典基线？', ids: ['C07', 'C08', 'C13'], note: '必须与同目标 MILP/CP-SAT、精确 Liouvillian 或经典数值求解器做公平同预算对照。'}
];
function setScene(n) {
  document.querySelectorAll('[data-scene]').forEach((b, i) => b.setAttribute('aria-pressed', String(n === i)));
  const s = scenes[n];
  document.getElementById('scene-detail').innerHTML = `<div><span class="tiny">SELECTED / 0${n + 1}</span><h3>${esc(s.name)}</h3><p>${esc(s.question)}</p><p class="tiny" style="margin-top:12px">证据边界：${esc(s.note)}</p></div><div class="scene-cases">${s.ids.map(id => { const c = byId[id]; return `<button class="case-link" data-case="${id}"><span>${id}</span>${esc(c.title.split('：')[0])}<i>↗</i></button>`; }).join('')}</div>`;
}
document.querySelectorAll('[data-scene]').forEach((b, i) => { b.onclick = () => setScene(i); });
setScene(0);

let areaFilter = 'all', methodFilter = 'all', limit = 12;
const chips = {starter: false, solution: false, ref: false, pilot: false};
const search = document.getElementById('search');

function matches(c) {
  if (areaFilter !== 'all' && c.area !== areaFilter) return false;
  if (methodFilter !== 'all' && !(c.track?.methods || []).includes(methodFilter)) return false;
  if (chips.starter && !c.track?.starter) return false;
  if (chips.solution && !(c.solutions && c.solutions.length)) return false;
  if (chips.ref && !c.has_reference) return false;
  if (!hitResearch(c.research) || (chips.pilot && !c.research?.pilot)) return false;
  const q = search.value.trim().toLowerCase();
  if (!q) return true;
  return byId[q.toUpperCase()] ? c.id === q.toUpperCase() : c._haystack.includes(q);
}

function render() {
  const found = cases.filter(matches);
  document.getElementById('catalog').innerHTML = found.length ? found.slice(0, limit).map(c => {
    const v = visuals[c.id];
    const methods = (c.track?.methods || []).slice(0, 2);
    const extraTags = (c.tags || []).filter(t => !methods.includes(t)).slice(0, 2);
    const refLabel = c.solutions?.length ? `示例解法 ${c.solutions.length}` :
      c.research?.pilot ? '本地校准' : c.has_reference ? '含现有参照' : c.review_reference ? '统一输入' : '研究题';
    return `<button class="catalog-card" data-case="${c.id}" aria-label="查看 ${c.id} ${esc(c.title)}"><span class="case-art"><span class="case-number">${c.id} · ${esc(c.track.background)}</span><span class="case-level${c.track.level === '热身' ? ' warm' : ''}">${esc(c.track.level)}</span><img src="${esc(v.thumb)}" alt="${esc(v.title)}，概念示意" loading="lazy" width="509" height="306"><span class="case-art-caption"><span>${esc(v.labels[0] || '')}</span><span>机制示意 · 非实测</span></span></span><span class="case-content"><span class="case-domain">${esc(c.domain)} · ${esc(c.subdomain)}</span><strong class="case-title">${esc(c.title.split('：')[0])}</strong><span class="case-question">${esc(c.decision)}</span><span class="case-chips">${methods.map(m => `<span class="method-chip">${esc(m)}</span>`).join('')}${extraTags.map(t => `<span>${esc(t)}</span>`).join('')}</span><span class="case-foot"><span class="case-evidence">${esc(refLabel)}</span><span class="case-open">研究详情<i>↗</i></span></span></span></button>`;
  }).join('') : '<p class="empty">未找到匹配案例。试试其他关键词（如 VQE、QPE、动力学、M01），或重置筛选条件。</p>';
  document.getElementById('result-info').textContent = `找到 ${found.length} 道开放题 · 当前显示 ${Math.min(limit, found.length)} 道`;
  const moreBtn = document.getElementById('more');
  moreBtn.hidden = limit >= found.length;
  moreBtn.textContent = `继续浏览 · 还有 ${Math.max(0, found.length - limit)} 道 ↓`;
}

document.querySelectorAll('[data-area]').forEach(b => {
  b.onclick = () => {
    areaFilter = b.dataset.area; limit = 12;
    document.querySelectorAll('[data-area]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    render();
  };
});
document.querySelectorAll('[data-method]').forEach(b => {
  b.onclick = () => {
    methodFilter = b.dataset.method; limit = 12;
    document.querySelectorAll('[data-method]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    render();
  };
});
document.querySelectorAll('[data-chip]').forEach(b => {
  b.onclick = () => {
    const k = b.dataset.chip;
    chips[k] = !chips[k]; limit = 12;
    b.setAttribute('aria-pressed', String(chips[k]));
    render();
  };
});
search.oninput = () => { limit = 12; render(); };
researchFilter.onchange = () => { limit = 12; render(); };
document.getElementById('more').onclick = () => { limit += 12; render(); };
render();

const dialog = document.getElementById('detail');
let returnFocus = null;
function show(meta, bodyHtml) {
  returnFocus = document.activeElement;
  document.getElementById('dialog-meta').textContent = meta;
  document.getElementById('dialog-body').innerHTML = bodyHtml;
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
  document.querySelector('.close').focus();
  document.body.style.overflow = 'hidden';
}
function closeDialog() {
  if (dialog.open) dialog.close();
}
document.querySelector('.close').onclick = closeDialog;
dialog.addEventListener('close', () => {
  document.body.style.overflow = '';
  if (location.hash.startsWith('#case-')) history.replaceState(null, '', location.pathname + location.search);
  returnFocus?.focus?.();
});
dialog.addEventListener('click', e => {
  if (e.target === dialog) {
    const r = dialog.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) closeDialog();
  }
});

function openCase(id) {
  const c = byId[id];
  if (!c) return;
  const v = visuals[id];
  const inKind = c.reference_input?.kind;
  const inBadge = inKind && INPUT_LABELS[inKind] ? `<span>${esc(INPUT_LABELS[inKind])}</span>` : '';
  const gateHeading = c.benchmark
    ? `${esc(c.benchmark.label)} · ${esc(c.benchmark.question)} <a href="${REPO}/blob/main/problems/${c.area}/${c.id}/PROBLEM.md" target="_blank" rel="noopener">材料与判据 ↗</a>`
    : '定量验收与资源门限';
  const gatesHtml = c.acceptance_gates ? `<div class="boundary"><h3>${gateHeading}</h3><p><b>目标精度：</b>${esc(c.acceptance_gates.accuracy_target)}</p><p><b>物理与收敛检验：</b>${esc(c.acceptance_gates.physical_checks)}</p><p><b>资源账本：</b>${esc(c.acceptance_gates.resource_ledger)}</p></div>` : '';
  const refHtml = c.reference
    ? `<h3>本项目现有参照（${c.has_reference ? '经典计算与模拟记录' : '文献整理'}）</h3><p><b>${esc(c.reference.title)}</b></p><p>${esc(c.reference.summary)}</p><p><a href="${REPO}/blob/main/problems/${c.area}/${c.id}/REFERENCE.md" target="_blank" rel="noopener">阅读完整 REFERENCE.md ↗</a></p>`
    : c.review_reference ? `<h3>统一基准输入与评审参照</h3><p>${esc(c.review_reference)}</p>`
    : `<h3>现有参照状态</h3><p>暂无历史参照报告。${c.research?.pilot ? '本地校准可核对部分指标，完整开放题需另行评测。' : '可从题面参数和公开文献入手。'}</p>`;
  const starterLink = c.track?.starter
    ? `<p>可运行基准：<a href="${REPO}/tree/main/${esc(c.track.starter.path)}" target="_blank" rel="noopener">${esc(c.track.starter.path)}/run.py ↗</a>（${esc(c.track.starter.runtime || '')}）</p>`
    : '';
  const solsHtml = (c.solutions && c.solutions.length)
    ? `<p>已提交示例解法：${c.solutions.map(s => `<a href="${REPO}/blob/main/solutions/${c.id}/${esc(s.slug)}/SOLUTION.md" target="_blank" rel="noopener">${esc(s.title)}（${esc(s.family)}）↗</a>`).join(' · ')}</p>`
    : '';
  const msHtml = (c.milestones && c.milestones.length)
    ? `<p>可认领小任务：${c.milestones.map(m => `<a href="${REPO}/blob/main/milestones/${esc(m.id)}.md" target="_blank" rel="noopener">${esc(m.id)}（${esc(m.status)}）↗</a>`).join(' · ')}</p>`
    : '';
  const srcList = (c.sources && c.sources.length)
    ? `<h3>公开文献来源</h3><ul>${c.sources.map(s => `<li>${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)} ↗</a>` : esc(s.title)}${s.year ? ' · ' + esc(s.year) : ''}</li>`).join('')}</ul>`
    : '';

  history.replaceState(null, '', '#case-' + id);
  show(
    `${c.id} · ${c.domain} · ${c.track.level}`,
    `<p class="detail-overline">${esc(c.subdomain)} · ${esc(c.track.background)}</p>
     <h2 id="dialog-title">${esc(c.title)}</h2>
     <div class="detail-chips">${(c.track.methods || []).map(m => `<span>${esc(m)}</span>`).join('')}${inBadge}</div>
     <figure class="detail-visual"><img id="detail-image" src="${esc(v.thumb)}" alt="${esc(v.title)}，概念示意"><figcaption><strong>${esc(v.title)}</strong><div class="visual-labels">${v.labels.map((l, i) => `<span><em>${String(i + 1).padStart(2, '0')}</em>${esc(l)}</span>`).join('')}</div></figcaption><button class="diagram-expand" data-visual="${id}" aria-expanded="false"><span>${esc(v.origin)} · 教学概念示意，非实测数据</span><b>展开完整图示 ↗</b></button></figure>
     <h3>01 · 研究体系与可观测量</h3>
     <p><b>体系：</b>${esc(c.system)}</p>
     <p><b>可观测量：</b>${esc(c.observable)}</p>
     <h3>02 · 经典基线与量子方法的角色</h3>
     <p><b>经典基线：</b>${esc(c.classical_baseline)}</p>
     <p><b>量子角色：</b>${esc(c.quantum_role)}</p>
     <h3>03 · 支撑的研发决策</h3>
     <p>${esc(c.decision)}</p>
     ${researchMarkup(c.research)}
     ${gatesHtml}
     ${refHtml}
     <div class="join-box"><h3>公开题面与参与入口</h3>
     <p><a href="https://qaidao.github.io/100-skills/frontiers/#p/${c.id}">进入本题 · 讨论与悬赏 ↗</a></p>
     ${starterLink}${solsHtml}${msHtml}
     <p><a href="${REPO}/blob/main/problems/${c.area}/${c.id}/PROBLEM.md" target="_blank" rel="noopener">GitHub 完整题面（PROBLEM.md）↗</a> · <a href="${PROMO}#p-${c.id}" target="_blank" rel="noopener">在开放题库页打开 ↗</a> · <a href="${REPO}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener">提交解法指南 ↗</a></p></div>
     ${srcList}`
  );
}
window.openCase = openCase;

document.addEventListener('click', e => {
  const b = e.target.closest('[data-case]');
  if (b) openCase(b.dataset.case);
});
document.addEventListener('click', e => {
  const b = e.target.closest('[data-visual]');
  if (!b) return;
  const expanded = b.getAttribute('aria-expanded') !== 'true';
  const v = visuals[b.dataset.visual];
  b.setAttribute('aria-expanded', String(expanded));
  b.closest('figure').classList.toggle('expanded', expanded);
  document.getElementById('detail-image').src = expanded ? v.full : v.thumb;
  b.querySelector('b').textContent = expanded ? '收起完整图示 ↑' : '展开完整图示 ↗';
});

document.getElementById('r152-open').onclick = () => show(
  'M01 · 公开参照与容错资源基准',
  `<h2 id="dialog-title">M01 Ru–Triphos 催化驻点：公开积分上的变分与双因子化 QPE 账本</h2>
   <p>基于 Zenodo 公开的中间体 <code>II (34e,26o)</code> 与过渡态 <code>TS (38e,29o)</code> 完整轨道积分，项目完成了成对 UCJ 有限参数优化（R152）与双因子化（DF）容错资源核验。</p>
   <h3>成对 UCJ 有限一维优化（R152，K16 验证）</h3>
   <p>II 能量：<code>-7318.004236210681 Ha</code>（较同模型 RHF 降低 <code>51.17 mEh</code>，仍高于 CCSD <code>30.04 mEh</code>、高于 M256 <code>37.06 mEh</code>）。<br>TS 能量：<code>-7317.988297194258 Ha</code>（较同模型 RHF 降低 <code>59.50 mEh</code>，仍高于 CCSD <code>18.06 mEh</code>、高于 M256 <code>20.13 mEh</code>）。</p>
   <h3>双因子化 QPE 截断与逻辑成本尺度</h3>
   <p>在同一 26o / 29o 公开积分上，经典 CCSD(T) 与 DMRG 能垒差已小于 <code>0.5 mHa</code>，可作为精确校准尺；DF 阈值需收紧至 <code>1e-4</code> 方可将能垒截断偏差压入化学精度（<code>1.6 mHa</code>），结合对称粒子数移位可在零硬件开销下显著压缩块编码 1-范数 λ（约 <code>2,287 / 2,537</code> 逻辑比特，<code>10⁹</code> 级 Toffoli 门）。真正超出经典能力的目标在于 62o / 65o 大活性空间档位。</p>
   <div class="boundary"><h3>证据边界</h3><p>上述记录全部在经典计算机上完成，不包含量子真机实验或量子优势声明；有限活性空间电子能差不等同完整溶剂化反应自由能垒。</p></div>
   <h3>公开可追溯来源</h3>
   <p><a href="${REPO}/blob/main/problems/applied-materials/M01/PROBLEM.md" target="_blank" rel="noopener">problems/applied-materials/M01/PROBLEM.md ↗</a> · <a href="${REPO}/blob/main/problems/applied-materials/M01/REFERENCE.md" target="_blank" rel="noopener">problems/applied-materials/M01/REFERENCE.md ↗</a></p>`
);

document.getElementById('workflow-open').onclick = () => show(
  '100-SKILLS → REUSABLE SKILLS',
  `<h2 id="dialog-title">从开放题与复现实验到可复用科学计算 Skill</h2>
   <p>100 道开放题代表真实研发问题广度；可复用的 Skill 只从社区经独立复现并采纳（<code>accepted</code>）的解法中提炼，绝不凭空编写。</p>
   <h3>01 · 公开输入与同模型基线</h3>
   <p>固定公开输入 URL 与 SHA-256 哈希，在同一哈密顿量或数据集上先跑通强经典基线（如 CASCI、DMRG、CCSD(T)、精确 Liouvillian 或 MILP）。</p>
   <h3>02 · 非作者独立复现审核</h3>
   <p>提交解法经 CI 结构与证据完整性检查后，由作者以外的审核者在独立环境复跑并记录容差核验结果（<code>review.json</code>）。</p>
   <h3>03 · 沉淀至 skills/ 并保留失败边界</h3>
   <p>同一受控量子方法族积累至少 2 份已采纳解法、覆盖多题或独立输入并明确记录失效条件后，提炼为标准 <code>SKILL.md</code> 并在留出输入上验证，署名全部来源作者。</p>
   <div class="boundary"><h3>当前状态</h3><p>沉淀规则与校验器已公开上线，见 <a href="${REPO}/blob/main/skills/README.md" target="_blank" rel="noopener">skills/README.md ↗</a> 与 <a href="${REPO}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener">CONTRIBUTING.md ↗</a>。</p></div>`
);

/* 主题切换 */
const themeBtn = document.getElementById('theme-toggle');
function effectiveTheme() {
  const manual = document.documentElement.dataset.theme;
  if (manual === 'dark' || manual === 'light') return manual;
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}
function syncTheme() {
  const cur = effectiveTheme();
  themeBtn.textContent = cur === 'dark' ? '浅色主题' : '深色主题';
  themeBtn.setAttribute('aria-pressed', String(cur === 'dark'));
}
try {
  const saved = localStorage.getItem('100skills-theme');
  if (saved === 'dark' || saved === 'light') document.documentElement.dataset.theme = saved;
} catch (_) {}
syncTheme();
themeBtn.addEventListener('click', () => {
  const next = effectiveTheme() === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem('100skills-theme', next); } catch (_) {}
  syncTheme();
});
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', syncTheme);

function openFromHash() {
  const m = location.hash.match(/^#case-([A-Za-z][0-9]+)$/);
  if (m && byId[m[1].toUpperCase()]) openCase(m[1].toUpperCase());
}
window.addEventListener('hashchange', openFromHash);
openFromHash();
"""


def build_html(cases: list[dict], visuals: dict[str, dict], stats: dict) -> str:
    total = stats["total"]
    with_ref = stats["with_reference"]
    n_studies, n_papers, n_pilots = research_totals(cases)
    warm_n = stats["levels"].get("热身", 0)
    dom = stats["domains"]
    scenes_meta = [
        ("bio", "BIO / 01", "生物医药", "金属酶、共价前药与光生物物理", f"{dom['biomedicine']} 道开放题"),
        ("materials", "MATTER / 02", "应用材料", "催化驻点、MOF 吸附与电池界面", f"{dom['applied-materials']} 道开放题"),
        ("dynamics", "DYNAMICS / 03", "材料模型与动力学", "强关联晶格、激发谱与反应散射", f"{dom['model-dynamics']} 道开放题"),
        ("chem", "ALGORITHMS / 04", "交叉方向与算法", "开放系统通道、组合调度与采样", f"{dom['extensions']} 道开放题"),
    ]
    scenes_html = "".join(
        f'<button class="scene-card" data-scene="{i}" aria-pressed="{str(i == 0).lower()}">'
        f'<div class="scene-image">{scene_svg(kind)}</div>'
        f'<div class="scene-copy"><small>{sub}</small><h3>{title}</h3><p>{desc}</p>'
        f'<div class="scene-bottom"><span>{foot}</span><span>↗</span></div></div></button>'
        for i, (kind, sub, title, desc, foot) in enumerate(scenes_meta)
    )

    area_buttons = [f'<button type="button" aria-pressed="true" data-area="all">全部<span class="num">{total}</span></button>'] + [
        f'<button type="button" aria-pressed="false" data-area="{area}">{esc(label)}<span class="num">{dom[area]}</span></button>'
        for area, (label, _cls) in DOMAINS.items()
    ]
    method_buttons = ['<button type="button" aria-pressed="true" data-method="all">全部</button>'] + [
        f'<button type="button" aria-pressed="false" data-method="{esc(m)}">{esc(m)}<span class="num">{stats["methods"].get(m, 0)}</span></button>'
        for m in METHODS
    ]
    chip_buttons = [
        f'<button type="button" aria-pressed="false" data-chip="pilot">本地校准<span class="num">{n_pilots}</span></button>',
        f'<button type="button" aria-pressed="false" data-chip="starter">有 starter<span class="num">{stats["with_starter"]}</span></button>',
        f'<button type="button" aria-pressed="false" data-chip="solution">有示例解法<span class="num">{stats["problems_with_solutions"]}</span></button>',
        f'<button type="button" aria-pressed="false" data-chip="ref">含现有参照<span class="num">{with_ref}</span></button>',
    ]

    vis_json = json.dumps(visuals, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    case_json = json.dumps(cases, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    repo_json = json.dumps(REPO, ensure_ascii=False)
    promo_json = json.dumps(PAGES_PROMO, ensure_ascii=False)

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="洽道量子 100-skills 科学计算图文图谱：{total} 道开放题、4 大领域、8 类量子方法族与可复核参照记录。">
<title>洽道量子 · 100-skills 科学能力与案例图谱</title>
<style>{CSS}{EVENT_CSS}{RESEARCH_CSS}</style>
</head>
<body>
<a class="skip" href="#main">跳至正文</a>
<header><div class="wrap nav">
<a href="#" class="brand" aria-label="洽道量子首页"><img class="original-logo" alt="QAIDAO 长三角洽道量子" src="data:image/png;base64,{LOGO_PNG_B64}"></a>
<nav class="navlinks" aria-label="主导航">
<a href="#capabilities">科学能力</a><a href="#scenarios">研究场景</a><a href="#evidence">实证边界</a><a href="#atlas">案例图谱</a><a href="{PAGES_PROMO}" target="_blank" rel="noopener">开放题库 ↗</a>
</nav>
<div class="nav-right">
<button type="button" class="theme-btn" id="theme-toggle" aria-pressed="false" aria-label="切换深浅色主题">深色主题</button>
<a class="nav-cta" href="#atlas">探索 {total} 道题 ↗</a>
</div>
</div></header>
<main id="main">
<section class="hero"><div class="wrap"><div class="hero-grid">
<div>
<div class="eyebrow">100-SKILLS · {esc(stats["version"])} · SCIENCE INTO DECISIONS</div>
<h1>从微观世界，<br>找到研发的<br><em>下一步。</em></h1>
<p>用量子计算研究材料与生物医药问题。<br>本期从 {n_papers} 篇论文延伸出 {n_studies} 道研究题。沿着机制图找到关键观测量，再用经典对照检验量子方法能否改变判断。</p>
<div class="actions">
<a class="btn" href="#atlas">浏览机制图谱 <span>↗</span></a>
<a class="btn secondary" href="#pilot">第一次参与？选一项挑战</a>
<a class="btn secondary" href="https://qaidao.github.io/100-skills/frontiers/">Quantum Frontiers · 互动解题 ↗</a>
</div>
<div class="hero-bottom"><span>QUANTUM × CLASSICAL BASELINES × OPEN BENCHMARKS</span></div>
</div>
<figure class="hero-art" style="margin:0"><div class="art-top">01 / THE ACTIVE SPACE</div>{lattice_svg()}<figcaption class="art-bottom"><span>把量子算力聚焦于强关联关键局部</span><span>概念示意 · 非实算结构</span></figcaption></figure>
</div></div></section>

<div class="wrap"><div class="stats" aria-label="四领域与参照统计">
<div class="stat-intro"><b>{n_pilots} 题可在本地校准</b><span class="tiny">{with_ref} 题有历史参照 · {stats["with_starter"]} 个热身程序</span></div>
<div class="stat"><b>{total}</b><span>开放研究题</span></div>
<div class="stat"><b>{dom["biomedicine"]}</b><span>生物医药</span></div>
<div class="stat"><b>{dom["applied-materials"]}</b><span>应用材料</span></div>
<div class="stat"><b>{dom["model-dynamics"]}</b><span>材料模型与动力学</span></div>
<div class="stat"><b>{dom["extensions"]}</b><span>交叉方向与算法</span></div>
</div></div>

{pilot_section(cases, stats)}

<section id="capabilities" class="section"><div class="wrap">
<div class="section-head"><div><div class="eyebrow">01 / SCIENTIFIC CAPABILITIES</div><h2>让研究方法，成为可复用的能力。</h2></div><p>从 100 道开放题与复现基准提炼三条方法主线。<br>每项能力均按公开输入、同模型基线与误差门限独立验证。</p></div>
<div class="cap-tabs" role="tablist" aria-label="科学能力方向">
<button role="tab" id="tab0" aria-selected="true" aria-controls="cap-panel" tabindex="0" data-cap="0"><small>01</small>局域嵌入与活性中心</button>
<button role="tab" id="tab1" aria-selected="false" aria-controls="cap-panel" tabindex="-1" data-cap="1"><small>02</small>电子结构与资源账本</button>
<button role="tab" id="tab2" aria-selected="false" aria-controls="cap-panel" tabindex="-1" data-cap="2"><small>03</small>开放动力学与散射观测</button>
</div>
<div class="cap-panel" id="cap-panel" role="tabpanel" aria-labelledby="tab0" tabindex="0"></div>
</div></section>

<section id="scenarios" class="section scenario-bg"><div class="wrap">
<div class="section-head"><div><div class="eyebrow">02 / RESEARCH LANDSCAPES</div><h2>四个领域入口，直达代表问题。</h2></div><p>对齐公开题库四大领域分类（31 / 30 / 23 / 16）。<br>点选场景查看代表案例与科学证据边界。</p></div>
<div class="scene-grid">{scenes_html}</div>
<div class="scene-detail" id="scene-detail" aria-live="polite"></div>
<p class="tiny" style="margin-top:20px">科学插图均为概念机制示意，不代表实算分子几何、晶胞或实验测量曲线。</p>
</div></section>

<section id="evidence" class="section"><div class="wrap evidence">
<div>
<div class="eyebrow">03 / EVIDENCE IN FOCUS</div>
<h2>结果的价值，<br>也在于知道它的边界。</h2>
<p>以 M01（Ru–Triphos 催化 CO₂ 加氢制甲醇）为例，项目在公开的 II (34e,26o) 与 TS (38e,29o) 完整活性空间积分上完成了成对 UCJ 有限参数优化（R152）与双因子化 QPE 逻辑资源核验。</p>
<div class="badge">M01 · R152 变分验证与 R153 双因子化资源账本</div>
<p style="margin-top:18px">成对 UCJ 能量稳定低于同模型 RHF，但距 CCSD 与 M256 基线仍有明确差距；双因子化阈值收紧至 1e-4 方可满足化学精度预算。负结果与边界如实公开。</p>
<button class="text-btn" id="r152-open">查看 M01 公开参照数值与资源边界 ↗</button>
</div>
<div class="chart">
<h3>相对同模型 RHF 的能量降低（M01 · R152 K16）</h3>
<p class="tiny">单位 mEh · 数值越大表示相对 RHF 能量降低越多</p>
<div class="chart-legend"><span>成对 UCJ（R152 优化验证）</span><span>同模型 M256 参考</span></div>
<div class="chart-row"><b>II</b><div class="bars"><div class="bar" style="width:58.00%">51.17</div><div class="bar light" style="width:100%">88.23</div></div></div>
<div class="chart-row"><b>TS</b><div class="bars"><div class="bar" style="width:74.72%">59.50</div><div class="bar light" style="width:90.25%">79.63</div></div></div>
<p class="chart-note">两组柱形使用同一比例尺，起点均为 0。数据取自公开报告 <code>problems/applied-materials/M01/REFERENCE.md</code>（R152）：II 降低 51.17 mEh（高于 M256 37.06 mEh），TS 降低 59.50 mEh（高于 M256 20.13 mEh）。CCSD 与有限键维 M256 均为同模型经典参照，不代表原催化应用已解决。</p>
</div>
</div></section>

<section id="atlas" class="section atlas"><div class="wrap">
<div class="section-head"><div><div class="eyebrow">04 / THE RESEARCH ATLAS</div><h2>{total} 道开放题，每一道都可追溯。</h2></div><p>按应用、量子方法或论文 DOI 找题。选「本地校准」可查看复算命令。<br>第一次参与，推荐从标有「热身」的 {warm_n} 道题切入。</p></div>
<div class="atlas-tools">
<div class="tool-line"><span class="tlabel">领域</span><div class="filters" role="group" aria-label="按研究领域筛选">{''.join(area_buttons)}</div></div>
<div class="tool-line"><span class="tlabel">方法族</span><div class="filters" role="group" aria-label="按量子方法族筛选">{''.join(method_buttons)}</div></div>
<div class="search-row">
<div class="filters" role="group" aria-label="快捷筛选"><span class="tlabel">快捷</span>{''.join(chip_buttons)}</div>
{research_select(cases)}
<label class="search"><span aria-hidden="true">⌕</span><input type="search" id="search" placeholder="搜索题号、体系、方法或 DOI" aria-label="搜索案例"></label>
</div>
</div>
<div class="result-info" id="result-info" role="status"></div>
<div class="catalog" id="catalog"></div>
<button class="more" id="more">显示更多案例 ↓</button>
<p class="tiny" style="margin-top:24px">全部卡片与弹窗直接生成自公开仓库 <code>problems/</code>、<code>solutions/</code> 与 <code>milestones/</code>；现有参照（{with_ref}/{total}）均为经典计算机上的计算与模拟记录，原应用完成数 0/{total}。</p>
</div></section>

<section class="closing"><div class="wrap">
<div>
<div class="eyebrow">OPEN PROBLEMS → REPRODUCIBLE SOLUTIONS → SKILLS</div>
<h2>让每一次可复现的研究积累，<br>沉淀为社区共享的能力。</h2>
<p>从公开输入与 starter 出发，经非作者独立复现采纳后提炼为标准 Skill，保留全部适用条件与失败边界，并署名每一位来源贡献者。</p>
</div>
<button class="btn" id="workflow-open">查看 Skill 沉淀机制 ↗</button>
</div></section>
</main>

<footer><div class="wrap">
<div class="footer-row">
<span>QAIDAO / 洽道量子 · 100-skills 科学能力与案例图谱（{esc(stats["version"])}）</span>
<span><a href="{PAGES_PROMO}" target="_blank" rel="noopener">双栏开放题库</a> · <a href="{REPO}" target="_blank" rel="noopener">GitHub 仓库</a> · 紫晶银雾主题</span>
</div>
<details>
<summary>公开数据源、证据口径与许可说明</summary>
<p>本页由 <code>release/tools/build_showcase.py</code> 直接从本仓库公开文件确定性生成：<code>problems/*/*/problem.json</code>、<code>problems/*/*/REFERENCE.md</code>、<code>problems/*/*/mechanism.svg</code>、<code>solutions/</code> 与 <code>milestones/</code>，不依赖任何未公开目录。共 {total} 道开放题（生物医药 {dom["biomedicine"]}、应用材料 {dom["applied-materials"]}、材料模型与动力学 {dom["model-dynamics"]}、交叉方向与算法 {dom["extensions"]}），其中 {with_ref} 道附有经典计算或模拟参照记录（含负结果），原应用目标完成数为 0/{total}，不声称量子优势。</p>
<p>题面、图示与文档采用 <a href="{BLOB}/LICENSE-CONTENT" target="_blank" rel="noopener">CC BY 4.0</a>，代码采用 <a href="{BLOB}/LICENSE" target="_blank" rel="noopener">Apache-2.0</a>。所有机制插图均为教学/概念示意，不含未公开实测几何或实验曲线。</p>
</details>
</div></footer>

<dialog id="detail" aria-labelledby="dialog-title">
<div class="dialog-head"><span id="dialog-meta"></span><button class="close" aria-label="关闭详情">×</button></div>
<div class="dialog-body" id="dialog-body"></div>
</dialog>

<script id="visual-data" type="application/json">{vis_json}</script>
<script id="case-data" type="application/json">{case_json}</script>
<script id="repo-url" type="application/json">{repo_json}</script>
<script id="promo-url" type="application/json">{promo_json}</script>
<script>{JS}</script>
</body>
</html>
"""


def expected_manifest(files: dict[str, bytes], out_dir: Path) -> dict:
    hashed = {rel: sha256_bytes(data) for rel, data in sorted(files.items())}
    preview = out_dir / "preview.png"
    if preview.is_file():
        hashed["preview.png"] = sha256_bytes(preview.read_bytes())
    return {
        "generator": "release/tools/build_showcase.py",
        "files": dict(sorted(hashed.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="仓库根目录（测试用）")
    parser.add_argument("--out", default="release/showcase", help="输出目录（默认 release/showcase）")
    parser.add_argument("--check", action="store_true", help="只校验输出目录是否与公开源同步，不写文件")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    out = Path(args.out)
    if not out.is_absolute():
        out = (root / out).resolve()
    else:
        out = out.resolve()

    cases, visuals, svg_files, stats = load_public_data(root)
    html_bytes = build_html(cases, visuals, stats).encode("utf-8")
    generated: dict[str, bytes] = {"index.html": html_bytes, **svg_files}
    manifest = expected_manifest(generated, out)
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"

    if args.check:
        errors: list[str] = []
        for rel, data in generated.items():
            target = out / rel
            if not target.is_file() or target.read_bytes() != data:
                errors.append(f"不同步或缺失：{rel}")
        vis_dir = out / "visuals"
        if vis_dir.is_dir():
            extra = sorted({f"visuals/{p.name}" for p in vis_dir.iterdir() if p.is_file()} - set(svg_files))
            if extra:
                errors.append(f"存在多余旧 SVG：{extra}")
        mpath = out / "manifest.json"
        if not mpath.is_file():
            errors.append("缺少 manifest.json")
        else:
            try:
                saved = json.loads(mpath.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                errors.append("manifest.json 不是合法 JSON")
            else:
                if saved != manifest:
                    errors.append("manifest.json 与当前构建产物哈希不一致")
                if "preview.png" in saved.get("files", {}) and not (out / "preview.png").is_file():
                    errors.append("manifest.json 记录的 preview.png 不存在")
        if errors:
            for err in errors[:15]:
                print(err, file=sys.stderr)
            print(
                f"图文展示页未同步（共 {len(errors)} 处差异），请运行 python3 -I release/tools/build_showcase.py --out {args.out}",
                file=sys.stderr,
            )
            return 1
        print(f"图文展示页与公开源一致（{len(generated)} 个生成文件）。")
        return 0

    (out / "visuals").mkdir(parents=True, exist_ok=True)
    for existing in (out / "visuals").iterdir():
        if existing.is_file() and f"visuals/{existing.name}" not in svg_files:
            existing.unlink()
    for rel, data in generated.items():
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or target.read_bytes() != data:
            target.write_bytes(data)
    (out / "manifest.json").write_text(manifest_text, encoding="utf-8")
    print(f"已生成 {out}（index.html + {len(svg_files)} 张 SVG + manifest.json）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
