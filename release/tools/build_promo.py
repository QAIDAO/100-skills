#!/usr/bin/env python3
"""生成宣发展示页（单文件、自包含）；支持按领域、量子方法族、难度、背景与可复现资产检索。

用法：python3 -I release/tools/build_promo.py --out <dir> [--root <repo>] [--check]
写出 <dir>/index.html（加 --check 时只校验是否与源同步，不写文件）。题目数据取自 problems/*/*/problem.json、
REFERENCE.md、solutions/、milestones/ 与 skills/；不读私有目录、不读时钟、不联网。
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import html  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_problems import benchmark_label, research_card  # noqa: E402

DEFAULT_ROOT = HERE.parents[1]
DOMAINS = {  # 目录 → (中文名, 题板色类名)
    "biomedicine": ("生物医药", "d-bio"),
    "applied-materials": ("应用材料", "d-mat"),
    "model-dynamics": ("材料模型与动力学", "d-dyn"),
    "extensions": ("交叉方向与算法", "d-ext"),
}
PARTS = (
    ("system", "研究体系", "算的是什么"),
    ("observable", "可观测量", "用什么数回答"),
    ("classical_baseline", "经典基线", "经典能做到哪"),
    ("quantum_role", "量子方法的角色", "量子放在哪一步"),
    ("decision", "研发决策", "支撑什么判断"),
)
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
INPUT_LABELS = {
    "public": "公开输入",
    "substitute": "替代输入",
    "self_build": "自建模型",
}
GATE_LABELS = (
    ("accuracy_target", "目标精度"),
    ("physical_checks", "物理与收敛检验"),
    ("resource_ledger", "资源账本"),
)
SPECIMEN = "M01"
WARM_DEMO = "C07"
TOC = (
    ("top", "开篇"),
    ("pilot", "主题挑战"),
    ("why", "为什么值得做"),
    ("anatomy", "一道题长什么样"),
    ("start", "从热身题开始"),
    ("problems", "题库"),
    ("reference", "现有参照"),
    ("join", "怎么参与"),
)
REPO = "https://github.com/QAIDAO/100-skills"
BLOB = f"{REPO}/blob/main"
PAGES_SHOWCASE = "https://qaidao.github.io/100-skills/showcase/"
SKIP = {"_template", "README.md", ".DS_Store"}

STAKES = (
    ("固氮", "B01"),
    ("碳捕集", "M17"),
    ("PFAS 治理", "M21"),
    ("电池电解液", "M15"),
    ("药物结合", "B06"),
    ("高温超导", "F01"),
)
PIPELINE = (
    ("提交", "按模板提交，CI 校验格式"),
    ("审核", "五条验收标准都有回应"),
    ("复现", "他人按记录独立重跑"),
    ("采纳", "记入这道题的现有参照"),
    ("skill", "同类方法积累后提炼，署名全部来源作者"),
)

GRAIN = (
    "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E"
    "%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/%3E"
    "%3CfeColorMatrix values='0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 .55 0'/%3E%3C/filter%3E"
    "%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")"
)

CSS = """
@font-face{font-family:"Subscripts";src:local("PingFangSC-Regular"),local("Helvetica Neue"),local("Arial");unicode-range:U+2070-209F}
:root{
  --canvas:#f6f2f9;--surface:#fffcfe;--ink:#241834;--muted:#534465;--faint:#68597a;
  --rule:#e2d9ec;--rule-strong:#c9bad9;--accent:#7442c4;--accent-ink:#562b9e;--accent-soft:#efe6fb;
  --deep:#1b1229;--deep-2:#241838;--on-deep:#f3edf9;--on-deep-muted:#c8bad9;--on-deep-faint:#a697ba;
  --bio:#6e3cbc;--mat:#94621e;--dyn:#3d588a;--ext:#9e3f6e;
  --bio-n:#c6a6f7;--mat-n:#e6c48f;--dyn-n:#a6badf;--ext-n:#eba9c9;
  --warm:#25855a;--warm-soft:#e3f4ec;--warm-ink:#186341;
  --grain-opacity:.05;
  --serif:"Subscripts","Songti SC","STSong","Noto Serif SC","Source Han Serif SC",ui-serif,Georgia,serif;
  --sans:-apple-system,BlinkMacSystemFont,"SF Pro Text","PingFang SC","Hiragino Sans GB","Noto Sans SC","Microsoft YaHei",sans-serif;
  --mono:ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,monospace;
  --r-chip:4px;--r-control:8px;--r-panel:16px;
  --ease:cubic-bezier(.16,1,.3,1);
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --canvas:#110c18;--surface:#191224;--ink:#f0eaf7;--muted:#c2b4d4;--faint:#9f90b3;
  --rule:rgba(255,255,255,.1);--rule-strong:rgba(255,255,255,.18);--accent:#c6a8f7;--accent-ink:#dbc4fc;--accent-soft:rgba(198,168,247,.14);
  --deep:#0a0710;--deep-2:#140e1e;--on-deep:#f3edf9;--on-deep-muted:#c8bad9;--on-deep-faint:#a697ba;
  --bio:#caaaf9;--mat:#ebc996;--dyn:#aec2e6;--ext:#f0b2d0;--grain-opacity:.07;
  --warm:#6fd3a5;--warm-soft:rgba(111,211,165,.14);--warm-ink:#96e6c0}}
:root[data-theme="dark"]{
  --canvas:#110c18;--surface:#191224;--ink:#f0eaf7;--muted:#c2b4d4;--faint:#9f90b3;
  --rule:rgba(255,255,255,.1);--rule-strong:rgba(255,255,255,.18);--accent:#c6a8f7;--accent-ink:#dbc4fc;--accent-soft:rgba(198,168,247,.14);
  --deep:#0a0710;--deep-2:#140e1e;--on-deep:#f3edf9;--on-deep-muted:#c8bad9;--on-deep-faint:#a697ba;
  --bio:#caaaf9;--mat:#ebc996;--dyn:#aec2e6;--ext:#f0b2d0;--grain-opacity:.07;
  --warm:#6fd3a5;--warm-soft:rgba(111,211,165,.14);--warm-ink:#96e6c0}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:72px}
body{margin:0;background:var(--canvas);color:var(--ink);font:16px/1.75 var(--sans);-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale}
body:before{content:"";position:fixed;inset:0;pointer-events:none;z-index:50;background-image:GRAIN;opacity:var(--grain-opacity);mix-blend-mode:multiply}
a{color:inherit}button,input{font:inherit;color:inherit}button{cursor:pointer;touch-action:manipulation}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:2px}
h1,h2,h3,p,ol,ul,dl,dd{margin:0}ol,ul{padding:0;list-style:none}
main *{min-width:0}
.wrap{max-width:1180px;margin:0 auto;padding:0 40px}
.kicker{font:500 12px/1.4 var(--mono);letter-spacing:.08em;color:var(--accent-ink);text-transform:uppercase}
.num{font-family:var(--mono);font-variant-numeric:tabular-nums}
.skip{position:absolute;left:12px;top:-60px;background:var(--deep);color:var(--on-deep);padding:8px 12px;border-radius:var(--r-control);z-index:60}.skip:focus{top:12px}
.d-bio{--d:var(--bio);--dn:var(--bio-n)}.d-mat{--d:var(--mat);--dn:var(--mat-n)}.d-dyn{--d:var(--dyn);--dn:var(--dyn-n)}.d-ext{--d:var(--ext);--dn:var(--ext-n)}

header{position:sticky;top:0;z-index:20;background:var(--canvas);border-bottom:1px solid var(--rule)}
.nav{height:60px;display:flex;align-items:center;gap:22px}
.brand{font:600 17px/1 var(--mono);text-decoration:none;letter-spacing:-.01em;flex:none}.brand b{color:var(--accent);font-weight:600}
.navlinks{display:flex;gap:20px;font-size:14px;margin-left:auto;align-items:center}.navlinks a{text-decoration:none;color:var(--muted);white-space:nowrap}
.nav-end{display:flex;align-items:center;gap:12px;flex:none}
.nav .contribute{font-size:14px;text-decoration:none;color:var(--accent-ink);font-weight:600;white-space:nowrap}
.theme-btn{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--rule-strong);background:var(--surface);color:var(--muted);padding:5px 10px;border-radius:var(--r-control);font:500 12px/1 var(--mono);white-space:nowrap}
.theme-btn svg{width:14px;height:14px;flex:none}
@media (hover:hover){.navlinks a:hover{color:var(--ink)}.nav .contribute:hover{text-decoration:underline}.theme-btn:hover{color:var(--ink);border-color:var(--accent)}}

.btn{display:inline-flex;align-items:center;gap:10px;padding:12px 22px;border-radius:var(--r-control);background:var(--ink);color:var(--canvas);text-decoration:none;font-size:15px;font-weight:600;border:0;transition:transform 120ms var(--ease)}
.btn:active{transform:scale(.97)}
.btn svg{width:16px;height:16px;transition:transform 160ms var(--ease)}
@media (hover:hover){.btn:hover svg{transform:translateX(3px)}}
.textlink{font-size:15px;color:var(--accent-ink);text-decoration:none;font-weight:600}
@media (hover:hover){.textlink:hover{text-decoration:underline}}

/* 首屏：标题 + 研究漏斗 + 题板（100 题排成 10×10） */
.hero{padding:68px 0 84px;border-bottom:1px solid var(--rule)}
.hero-grid{display:grid;grid-template-columns:minmax(0,1.02fr) minmax(0,.98fr);gap:56px;align-items:center}
.hero h1{font:600 clamp(38px,4.6vw,60px)/1.16 var(--serif);margin:18px 0 22px}
.hero h1 .num{font-weight:600;color:var(--accent)}
.lead{font-size:17px;color:var(--muted);max-width:33em}
.lead strong{color:var(--ink);font-weight:600}
.cta-row{display:flex;align-items:center;gap:20px;margin-top:28px;flex-wrap:wrap}
.figures{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px 22px;margin-top:38px;padding-top:20px;border-top:1px solid var(--rule)}
.figures div{padding-right:12px;border-right:1px solid var(--rule)}
.figures div:nth-child(3n){border-right:0;padding-right:0}
.figures b{display:block;font:600 26px/1.15 var(--mono);font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.figures span{display:block;font-size:12px;color:var(--muted);margin-top:4px}

.board{position:relative;background:var(--deep);border:1px solid rgba(255,255,255,.09);color:var(--on-deep);border-radius:var(--r-panel);padding:26px 26px 22px;overflow:hidden;box-shadow:0 1px 0 rgba(255,255,255,.06) inset,0 24px 60px rgba(27,18,41,.28)}
.board:before{content:"";position:absolute;inset:0;background-image:GRAIN;opacity:.18;mix-blend-mode:screen;pointer-events:none}
.board-head{position:relative;display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:16px;flex-wrap:wrap}
.board-head b{font:600 16px/1.4 var(--serif)}
.board-head span{font:500 12px/1.3 var(--mono);color:var(--on-deep-muted)}
.cells{position:relative;display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:6px}
.cell{position:relative;aspect-ratio:1;display:grid;place-items:center;border:1px solid color-mix(in srgb,var(--dn) 55%,transparent);background:color-mix(in srgb,var(--dn) 8%,transparent);border-radius:5px;padding:0;font:600 10px/1 var(--mono);color:color-mix(in srgb,var(--dn) 90%,white);letter-spacing:-.02em;transition:transform 140ms var(--ease),background-color 140ms var(--ease)}
.cell:active{transform:scale(.92)}
@media (hover:hover){.cell:hover{transform:scale(1.12);background:color-mix(in srgb,var(--dn) 30%,transparent);z-index:1}}
.cell.warm:after{content:"";position:absolute;top:3px;right:3px;width:5px;height:5px;border-radius:50%;background:var(--warm)}
.cell.has-sol{background:color-mix(in srgb,var(--dn) 24%,transparent);border-color:color-mix(in srgb,var(--dn) 88%,white)}
.cell.accepted{box-shadow:inset 0 0 0 2px #90efb8;background:#186341;color:#fff}
.cell.has-sol:before{content:"";position:absolute;left:3px;bottom:3px;width:5px;height:5px;border-radius:1px;background:var(--on-deep)}
.legend{position:relative;display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:16px;font-size:12px;color:var(--on-deep-muted)}
.legend span{display:inline-flex;align-items:center;gap:6px}
.legend i{width:9px;height:9px;border-radius:2px;background:var(--dn)}
.legend .warm-key i{width:7px;height:7px;border-radius:50%;background:var(--warm)}
.legend .sol-key i{width:6px;height:6px;border-radius:1px;background:var(--on-deep)}
.board-foot{position:relative;margin-top:16px;padding-top:14px;border-top:1px solid rgba(255,255,255,.12);font-size:13px;color:var(--on-deep-muted)}
.board-foot b{color:var(--on-deep);font-weight:600}

section{padding:92px 0 100px;scroll-margin-top:60px;border-bottom:1px solid var(--rule)}
.section-head{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:48px;align-items:end;margin-bottom:42px}
.section-head h2{font:600 clamp(28px,3.4vw,42px)/1.2 var(--serif);margin-top:12px}
.section-head p{color:var(--muted);max-width:38em}

/* 为什么值得做 */
.stakes{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-top:1px solid var(--rule-strong)}
.stake{display:flex;flex-direction:column;gap:12px;padding:26px 28px 28px 0;border-bottom:1px solid var(--rule);text-align:left;background:transparent;border-left:0;border-right:0;border-top:0;transition:transform 120ms var(--ease)}
.stake:active{transform:scale(.985)}
.stake:nth-child(3n+2),.stake:nth-child(3n+3){padding-left:28px;border-left:1px solid var(--rule)}
.stake .theme{font:600 30px/1.2 var(--serif);color:var(--d)}
.stake .why{font-size:16px;line-height:1.75}
.stake .src{margin-top:auto;display:flex;gap:10px;align-items:baseline;font-size:13px;color:var(--muted)}
.stake .src .num{color:var(--d);font-weight:600}
.stake .go{font-size:13px;font-weight:600;color:var(--accent-ink)}
@media (hover:hover){.stake:hover .go{text-decoration:underline}}

/* 一道题长什么样 */
.anatomy{display:grid;grid-template-columns:minmax(0,.85fr) minmax(0,1.15fr);gap:64px;align-items:start}
.anatomy ol li{display:grid;grid-template-columns:40px minmax(0,1fr);gap:4px 12px;padding:14px 0;border-top:1px solid var(--rule)}
.anatomy ol li:last-child{border-bottom:1px solid var(--rule)}
.anatomy ol .num{grid-column:1;grid-row:1/3;font-size:13px;color:var(--accent);font-weight:600;padding-top:3px}
.anatomy ol b{grid-column:2;grid-row:1;font-weight:600}.anatomy ol span:not(.num){grid-column:2;grid-row:2;font-size:14px;color:var(--muted)}
.anatomy .after{margin-top:22px;font-size:15px;color:var(--muted)}
.specimen{background:var(--surface);border:1px solid var(--rule);border-radius:var(--r-panel);padding:26px 28px 22px;box-shadow:0 1px 2px rgba(39,27,56,.05),0 18px 40px rgba(39,27,56,.07)}
.specimen-head{display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding-bottom:14px;border-bottom:1px solid var(--rule)}
.specimen-head h3{font:600 19px/1.45 var(--serif)}
.specimen-head h3 .num{color:var(--accent)}
.tag-open{flex:none;font:600 11px/1 var(--mono);letter-spacing:.06em;color:var(--accent-ink);background:var(--accent-soft);padding:6px 8px;border-radius:var(--r-chip)}

.ledger{display:grid}
.part{display:grid;grid-template-columns:132px minmax(0,1fr);gap:16px;padding:12px 0;border-bottom:1px solid var(--rule)}
.part:last-child{border-bottom:0}
.part dt{display:flex;gap:8px;align-items:baseline}
.part dt .idx,.versus .idx,.pline .idx{font:600 12px/1.2 var(--mono);color:var(--accent)}
.part dt .name,.versus .name{font-size:14px;font-weight:600}
.part dd{font-size:15px;line-height:1.7}
.versus-cap{font:500 11px/1 var(--mono);letter-spacing:.08em;color:var(--faint);padding-top:14px;text-transform:uppercase}
.versus{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);border-bottom:1px solid var(--rule)}
.versus .side{padding:12px 0}
.versus .side:first-child{padding-right:20px}
.versus .side+.side{padding-left:20px;border-left:1px solid var(--rule)}
.versus .label{display:flex;flex-wrap:wrap;column-gap:8px;align-items:baseline;margin-bottom:4px}
.versus .label .name{white-space:nowrap}
.versus .label .hint{font-size:12px;color:var(--faint)}
.versus p{font-size:15px;line-height:1.7}

/* 题库检索与多维筛选工具栏 */
.toolbar{display:grid;gap:10px;padding-bottom:16px;border-bottom:1px solid var(--rule-strong)}
.tool-row{display:flex;justify-content:flex-start;align-items:center;gap:12px;flex-wrap:wrap}
.filters{display:flex;gap:4px;flex-wrap:wrap;align-items:center}
.filters button{display:inline-flex;align-items:center;gap:6px;border:0;background:transparent;padding:6px 10px;border-radius:var(--r-control);font-size:13px;color:var(--muted)}
.filters button:active{transform:scale(.97)}
.filters button i{width:8px;height:8px;border-radius:2px;background:var(--d)}
.filters button .num{font-size:11px;color:var(--faint)}
.filters button[aria-pressed="true"]{background:var(--ink);color:var(--canvas);font-weight:600}
.filters button[aria-pressed="true"] .num{color:inherit;opacity:.82}
@media (hover:hover){.filters button[aria-pressed="false"]:hover{color:var(--ink);background:var(--accent-soft)}}
.filters .flabel{align-self:center;font:600 11px/1 var(--mono);letter-spacing:.06em;color:var(--faint);padding:0 6px 0 2px;white-space:nowrap}
.filters .fsep{width:1px;height:16px;background:var(--rule-strong);margin:0 4px}
.qchip{border:1px solid var(--rule-strong)!important;background:var(--surface)!important}
.qchip[aria-pressed="true"]{background:var(--accent-ink)!important;border-color:var(--accent-ink)!important;color:#fff!important}
.lvl{font:600 11px/1 var(--mono);letter-spacing:.04em;padding:5px 7px;border-radius:var(--r-chip);color:var(--muted);background:var(--accent-soft);white-space:nowrap}
.lvl[data-level="热身"]{color:var(--warm-ink);background:var(--warm-soft)}
.lvl[data-level="前沿"]{color:var(--faint);background:transparent;box-shadow:inset 0 0 0 1px var(--rule-strong)}
.search{flex:1 1 360px;min-width:280px;display:flex;align-items:center;gap:8px;border:1px solid var(--rule-strong);border-radius:var(--r-control);padding:7px 12px;background:var(--surface)}
.search input{border:0;background:transparent;outline:none;width:100%;font-size:14px}
.search svg{flex:none;width:16px;height:16px;color:var(--faint)}
.reset-btn{border:1px solid var(--rule-strong);background:transparent;color:var(--accent-ink);border-radius:var(--r-control);padding:7px 12px;font-size:13px;font-weight:600;white-space:nowrap}
.count{font-size:13px;color:var(--muted)}
.pid{font:600 15px/1.6 var(--mono);color:var(--d)}
.ptitle{display:block;font:600 19px/1.5 var(--serif)}
.pmeta{display:flex;align-items:center;gap:7px;font-size:13px;color:var(--faint);margin-top:2px;flex-wrap:wrap}
.pmeta i{width:7px;height:7px;border-radius:2px;background:var(--d)}
.pmeta .bg:before{content:"·";margin-right:7px}
.mtags{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 12px}
.mchip{font:600 11px/1.2 var(--mono);padding:4px 8px;border-radius:var(--r-chip);background:var(--accent-soft);color:var(--accent-ink)}
.mchip.kind-public{background:var(--warm-soft);color:var(--warm-ink)}
.mchip.kind-other{background:transparent;color:var(--muted);box-shadow:inset 0 0 0 1px var(--rule-strong)}
.psection{padding:16px 0 4px;border-top:1px solid var(--rule)}
.pcap{font:600 11px/1 var(--mono);letter-spacing:.08em;color:var(--faint);text-transform:uppercase;margin-bottom:10px}
.gates{display:grid;gap:7px;margin-bottom:14px;padding:12px 14px;border-radius:var(--r-control);background:color-mix(in srgb,var(--accent-soft) 55%,var(--surface));border:1px solid var(--rule)}
.gates-title{font:600 12px/1.3 var(--mono);color:var(--accent-ink)}
.gates li{font-size:13px;line-height:1.6;color:var(--ink)}
.gates li b{font-weight:600;color:var(--accent-ink)}
.criteria{counter-reset:c;display:grid;gap:8px}
.criteria li{counter-increment:c;display:grid;grid-template-columns:22px 92px minmax(0,1fr);gap:10px;font-size:14px;line-height:1.65}
.criteria li:before{content:counter(c);font:600 12px/1.65 var(--mono);color:var(--accent)}
.criteria b{font-weight:600}
.pnote{font-size:13px;color:var(--muted);margin-top:10px}
.inlist,.ecolist{display:grid;gap:6px;font-size:13px;line-height:1.6}
.inlist li,.ecolist li{color:var(--muted)}
.inlist b,.ecolist b{color:var(--ink);font-weight:600}
.inlist a,.ecolist a{color:var(--accent-ink);font-weight:600;text-decoration:none}
@media (hover:hover){.inlist a:hover,.ecolist a:hover{text-decoration:underline}}
.eco-badge{display:inline-block;font:600 10px/1 var(--mono);padding:3px 6px;border-radius:var(--r-chip);background:var(--warm-soft);color:var(--warm-ink);margin-right:6px;text-transform:uppercase}
.eco-badge.sol{background:var(--accent-soft);color:var(--accent-ink)}
.reftitle{font-weight:600;font-size:14px}
.refsum{font-size:14px;color:var(--muted);margin-top:4px;line-height:1.7}
.pactions{display:flex;gap:18px;flex-wrap:wrap;align-items:center;padding-top:14px;font-size:14px;border-top:1px solid var(--rule);margin-top:14px}
.pactions a{color:var(--accent-ink);font-weight:600;text-decoration:none}
@media (hover:hover){.pactions a:hover{text-decoration:underline}}

/* 题库：左列表 + 右详情 */
.md{display:grid;grid-template-columns:minmax(310px,385px) minmax(0,1fr);gap:28px;align-items:start;padding-top:18px}
.md-index{position:sticky;top:76px;display:flex;flex-direction:column;max-height:calc(100vh - 92px);border:1px solid var(--rule);border-radius:var(--r-panel);background:var(--surface);overflow:hidden}
.md-bar{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 14px;border-bottom:1px solid var(--rule)}
.md-bar .count{padding:0;margin:0}
.md-reftoggle{display:inline-flex;align-items:center;gap:6px;font-size:13px;color:var(--muted);cursor:pointer;white-space:nowrap}
.md-reftoggle input{accent-color:var(--accent);margin:0}
.md-scroll{overflow-y:auto;overscroll-behavior:contain;padding:0 0 10px}
.md-grp{display:block}
.md-group{position:sticky;top:0;z-index:1;display:flex;align-items:center;gap:8px;padding:10px 14px 6px;font:600 12px/1 var(--sans);color:var(--ink);background:var(--surface)}
.md-group i{width:8px;height:8px;border-radius:2px;background:var(--d)}
.md-group .num{font:500 11px/1 var(--mono);color:var(--faint)}
.md-row{display:grid;grid-template-columns:40px minmax(0,1fr) auto 8px;gap:10px;align-items:center;width:100%;text-align:left;border:0;background:transparent;padding:8px 14px;cursor:pointer;color:var(--ink);border-left:3px solid transparent;font:inherit}
.md-row .pid{font:600 12px/1.4 var(--mono);color:var(--d);padding:0}
.md-t{display:flex;flex-direction:column;min-width:0}
.md-title{font-size:14px;line-height:1.45;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.md-sub{font-size:12px;line-height:1.4;color:var(--faint);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.md-badges{display:flex;gap:4px;align-items:center}
.md-lv{font:600 10px/1 var(--mono);padding:4px 6px;border-radius:var(--r-chip);color:var(--warm-ink);background:var(--warm-soft)}
.md-lv:empty{display:none}
.md-sol{font:600 10px/1 var(--mono);padding:4px 5px;border-radius:var(--r-chip);color:var(--accent-ink);background:var(--accent-soft)}
.md-sol:empty{display:none}
.md-dot{width:7px;height:7px;border-radius:50%}
.md-row.has-ref .md-dot{background:var(--d);opacity:.72}
.md-row.on{background:var(--accent-soft);border-left-color:var(--d)}
.md-row.on .md-title{font-weight:600}
@media (hover:hover){.md-row:not(.on):hover{background:color-mix(in srgb,var(--accent-soft) 55%,transparent)}}
.md-row:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.md-scroll .empty{padding:20px 14px;font-size:14px;color:var(--muted)}
.md-detail{position:sticky;top:76px;max-height:calc(100vh - 92px);overflow-y:auto;overscroll-behavior:contain;border:1px solid var(--rule);border-radius:var(--r-panel);background:var(--surface)}
.md-sheethead{display:none}
.md-card{padding:22px 26px 22px}
.md-dhead{padding-bottom:14px;border-bottom:1px solid var(--rule-strong)}
.md-dtop{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.md-dtop .pid{font:600 15px/1.4 var(--mono);color:var(--d);padding:0}
.md-dtop .pmeta{margin:0}
.md-dtop .lvl{flex:none}
.md-ref{margin-left:auto;font-size:12px;color:var(--muted);border:1px solid var(--rule-strong);border-radius:999px;padding:2px 10px}
.md-ref.yes{color:var(--d);border-color:color-mix(in srgb,var(--d) 45%,transparent)}
.md-dhead .ptitle{font-size:24px;line-height:1.4;margin:8px 0 6px}
.md-nav{display:flex;gap:8px;margin-top:8px}
.md-nav button{border:1px solid var(--rule-strong);background:transparent;color:var(--ink);border-radius:var(--r-control);padding:6px 12px;font-size:13px;cursor:pointer}
.md-nav button:disabled{opacity:.4;cursor:default}
@media (hover:hover){.md-nav button:not(:disabled):hover{background:var(--accent-soft)}}
.md-card .ledger{margin-top:4px}
.md-card .pactions{margin-top:18px}
@media (max-width:980px){
  .md{grid-template-columns:1fr}
  .md-index{position:static;max-height:none;overflow:visible}
  .md-scroll{overflow:visible}
  .md-group{top:60px}
  .md-detail{position:fixed;inset:0;z-index:40;max-height:none;border:0;border-radius:0;background:var(--canvas);transform:translateY(100%);transition:transform .28s var(--ease);visibility:hidden}
  .md-detail.sheet-open{transform:none;visibility:visible}
  .md-sheethead{display:flex;position:sticky;top:0;z-index:2;padding:10px 12px;background:var(--canvas);border-bottom:1px solid var(--rule)}
  .md-close{border:0;background:transparent;color:var(--accent-ink);font:600 15px/1 var(--sans);padding:8px 4px;cursor:pointer}
  .md-card{padding:18px 16px 40px}
  .md-dhead .ptitle{font-size:20px}
  .md-card .versus{grid-template-columns:1fr}
  .md-card .versus .side+.side{padding-left:0;border-left:0;border-top:1px solid var(--rule)}
  .md-card .part{grid-template-columns:1fr;gap:4px}
  .md-card .criteria li{grid-template-columns:22px minmax(0,1fr)}
  .md-card .criteria li span{grid-column:2}
  html.md-lock,html.md-lock body{overflow:hidden}
  #sidenav{z-index:30}
}
@media (prefers-reduced-motion:reduce){.md-detail{transition:none}}

/* 侧边快速导航 */
#sidenav{position:fixed;z-index:30;font:14px/1.4 var(--sans)}
#sidenav ol{list-style:none;margin:0;padding:0}
#sidenav a{display:flex;align-items:center;gap:10px;padding:7px 10px;border-radius:var(--r-control);color:var(--muted);text-decoration:none;transition:color .2s,background .2s}
#sidenav a:hover{color:var(--ink);background:var(--accent-soft)}
#sidenav a .n{font:500 11px/1 var(--mono);color:var(--faint);width:18px;flex:none}
#sidenav a.on{color:var(--accent-ink);font-weight:600}
#sidenav a.on .n{color:var(--accent)}
#sidenav .sn-title{font:500 11px/1 var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--faint);padding:0 10px 10px}
#sidenav .sn-bar{position:absolute;left:0;top:28px;bottom:0;width:2px;background:var(--rule);border-radius:2px}
#sidenav .sn-bar i{display:block;width:100%;height:0;background:var(--accent);border-radius:2px}
#sidenav .sn-toggle{display:none}
@media (min-width:1500px){
  #sidenav{top:50%;transform:translateY(-50%);left:max(20px,calc((100vw - 1180px)/2 - 190px));width:170px}
  #sidenav nav{position:relative;padding-left:12px}
}
@media (max-width:1499px){
  #sidenav{right:20px;bottom:20px;display:flex;flex-direction:column;align-items:flex-end;gap:10px}
  #sidenav .sn-toggle{display:inline-flex;align-items:center;gap:8px;margin-left:auto;height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--rule-strong);background:var(--surface);color:var(--ink);font:500 14px/1 var(--sans);cursor:pointer;box-shadow:0 8px 24px -12px rgba(39,27,56,.45)}
  #sidenav nav{order:-1;width:220px;padding:14px 8px 10px;border-radius:var(--r-panel);border:1px solid var(--rule);background:var(--canvas);box-shadow:0 18px 40px -18px rgba(39,27,56,.5);opacity:0;transform:translateY(8px);pointer-events:none;transition:opacity .2s,transform .2s var(--ease);position:relative}
  #sidenav.open nav{opacity:1;transform:none;pointer-events:auto}
  #sidenav .sn-bar{display:none}
}
@media (prefers-reduced-motion:reduce){#sidenav *{transition:none!important}}

/* 从热身题开始 */
.start{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr);gap:64px;align-items:start}
.steps li{display:grid;grid-template-columns:40px minmax(0,1fr);gap:4px 12px;padding:16px 0;border-top:1px solid var(--rule)}
.steps li:last-of-type{border-bottom:1px solid var(--rule)}
.steps .num{grid-row:1/3;font-size:13px;color:var(--warm-ink);font-weight:600;padding-top:3px}
.steps b{font-weight:600}.steps span:not(.num){grid-column:2;font-size:15px;color:var(--muted)}
.start pre{margin-top:28px}
.start pre .ok{color:var(--warm)}.start pre .dim{color:var(--on-deep-faint)}
.warmlist{border-top:1px solid var(--rule-strong)}
.warm-item{display:grid;grid-template-columns:52px minmax(0,1fr) auto;gap:4px 16px;align-items:baseline;width:100%;text-align:left;background:transparent;border:0;border-bottom:1px solid var(--rule);padding:16px 0;transition:transform 120ms var(--ease)}
.warm-item:active{transform:scale(.99)}
.warm-item .num{font-weight:600;color:var(--d)}
.warm-item .wt{font:600 16px/1.5 var(--serif)}
.warm-item .wbg{grid-column:2;font-size:13px;color:var(--faint)}
.warm-item .wst{grid-row:1/3;grid-column:3;align-self:center;font:600 11px/1 var(--mono);padding:6px 8px;border-radius:var(--r-chip);color:var(--muted);box-shadow:inset 0 0 0 1px var(--rule-strong);white-space:nowrap}
.warm-item .wst.ready{color:var(--warm-ink);background:var(--warm-soft);box-shadow:none}
@media (hover:hover){.warm-item:hover .wt{color:var(--accent-ink)}}
.warm-foot{margin-top:18px;font-size:14px;color:var(--muted)}
.warm-foot a{color:var(--accent-ink);font-weight:600;text-decoration:none}
@media (hover:hover){.warm-foot a:hover{text-decoration:underline}}

/* 现有参照 */
.split{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:64px;align-items:start}
.story h3{font:600 28px/1.4 var(--serif);margin:12px 0 16px}
.story p{color:var(--muted);max-width:34em}.story p+p{margin-top:12px}
.facts li{position:relative;padding:14px 0 14px 22px;border-top:1px solid var(--rule);font-size:15px}
.facts li:last-child{border-bottom:1px solid var(--rule)}
.facts li:before{content:"";position:absolute;left:2px;top:25px;width:7px;height:7px;border-radius:50%;background:var(--accent)}

/* 你的贡献会去哪里 */
.join{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:40px}
.join li{border-top:1px solid var(--rule-strong);padding-top:18px}
.join .num{display:block;font-size:13px;color:var(--accent);font-weight:600}
.join h3{font:600 21px/1.4 var(--serif);margin:8px 0 8px}
.join p{font-size:15px;color:var(--muted)}
code{font:13px var(--mono);background:var(--accent-soft);padding:1px 6px;border-radius:var(--r-chip);overflow-wrap:anywhere}
pre{margin:40px 0 0;background:var(--deep);color:var(--on-deep);border-radius:var(--r-control);padding:16px 20px;overflow-x:auto;font-size:14px}
pre code{background:none;padding:0;color:inherit}
.pipeline{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));position:relative;margin-top:64px}
.pipeline:before{content:"";position:absolute;left:6px;right:6px;top:6px;height:1px;background:var(--rule-strong)}
.pipeline li{position:relative;padding:28px 16px 0 0}
.pipeline li:before{content:"";position:absolute;left:0;top:0;width:13px;height:13px;border-radius:50%;background:var(--canvas);border:1px solid var(--rule-strong)}
.pipeline li:last-child:before{background:var(--accent);border-color:var(--accent);box-shadow:0 0 0 5px var(--accent-soft)}
.pipeline b{display:block;font:600 18px/1.4 var(--serif)}
.pipeline li:last-child b{color:var(--accent-ink);font-family:var(--mono)}
.pipeline span{display:block;font-size:14px;color:var(--muted);margin-top:4px}
.credit{margin-top:48px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 48px}
.credit li{padding:14px 0;border-top:1px solid var(--rule);font-size:15px;color:var(--muted)}
.credit li b{color:var(--ink);font-weight:600}

/* 收尾 */
.closing{position:relative;background:var(--deep);color:var(--on-deep);padding:96px 0 72px;overflow:hidden}
.closing:before{content:"";position:absolute;inset:0;background-image:GRAIN;opacity:.16;mix-blend-mode:screen;pointer-events:none}
.closing .wrap{position:relative}
.closing h2{font:600 clamp(32px,4.2vw,52px)/1.2 var(--serif);max-width:15em}
.closing .lead{color:var(--on-deep-muted);margin-top:20px}
.closing .btn{background:var(--on-deep);color:var(--deep);margin-top:32px}
.closing .fine{margin-top:64px;padding-top:24px;border-top:1px solid rgba(255,255,255,.12);font-size:13px;color:var(--on-deep-faint);max-width:52em}
.closing .fine p+p{margin-top:8px}.closing .fine a{color:var(--on-deep-muted)}

[hidden]{display:none!important}
@media (max-width:980px){
  .wrap{padding:0 28px}.hero-grid,.anatomy,.start{grid-template-columns:1fr;gap:44px}
  .navlinks{display:none}.nav-end{margin-left:auto}
  .section-head{grid-template-columns:1fr;gap:12px}.split{grid-template-columns:1fr;gap:40px}
  .stakes{grid-template-columns:repeat(2,minmax(0,1fr))}
  .stake:nth-child(n){padding:24px 24px 26px 0;border-left:0}
  .stake:nth-child(2n){padding-left:24px;border-left:1px solid var(--rule)}
  .pipeline{grid-template-columns:1fr}.pipeline:before{right:auto;bottom:6px;width:1px;height:auto}
  .pipeline li{padding:0 0 22px 32px}.credit{grid-template-columns:1fr}
  .filters .fsep{display:none}
}
@media (max-width:640px){
  .wrap{padding:0 16px}
  .hero{padding:44px 0 60px}.lead{font-size:16px}
  .board{padding:20px 16px 18px}.cells{gap:4px}.cell{font-size:9px;border-radius:3px}
  .figures{grid-template-columns:repeat(2,minmax(0,1fr));gap:14px 16px}.figures div{border-right:0;padding-right:0}.figures b{font-size:22px}
  section{padding:64px 0 72px}
  .stakes{grid-template-columns:1fr}.stake:nth-child(n){padding:22px 0;border-left:0}.stake .theme{font-size:26px}
  .specimen{padding:20px 18px 18px}
  .part{grid-template-columns:1fr;gap:4px}
  .versus{grid-template-columns:1fr}.versus .side+.side{padding-left:0;border-left:0;border-top:1px dashed var(--rule)}.versus .side:first-child{padding-right:0}
  .search{min-width:0;width:100%;flex-basis:100%}
  .warm-item{grid-template-columns:44px minmax(0,1fr)}.warm-item .wst{grid-row:auto;grid-column:2;justify-self:start;margin-top:6px}
  .criteria li{grid-template-columns:22px minmax(0,1fr)}.criteria li span{grid-column:2}
  .join{grid-template-columns:1fr;gap:28px}
  .closing{padding:64px 0 56px}
}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*:before,*:after{transition:none!important;animation:none!important}}
""".replace("GRAIN", GRAIN)

RESEARCH_CSS = """
.research-filter{max-width:100%;min-height:32px;font:inherit;font-size:13px;color:var(--ink);background:var(--surface);border:1px solid var(--line-strong,var(--line));border-radius:8px;padding:5px 8px;cursor:pointer}
.research-note{min-width:0;overflow-wrap:anywhere;margin:18px 0 16px;padding:16px 0;border-block:1px solid var(--line)}
.research-note .study-title{font-size:15px;font-weight:650;color:var(--ink);line-height:1.5}
.research-note p.study-text{font-size:14px;line-height:1.72;margin:10px 0;color:var(--muted)}
.research-note .study-text b{color:var(--ink);font-weight:600;margin-right:.65em}
.research-note .study-source{font-size:13px;line-height:1.6;margin:6px 0;color:var(--muted)}
.research-note a{color:var(--accent-ink,var(--purple-ink));text-decoration:underline;text-underline-offset:3px}
.research-note a.study-version{display:inline-block;max-width:100%;margin-top:3px}
.research-note code{display:block;max-width:100%;user-select:all;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.65;font-size:13px;background:var(--surface);padding:8px 12px;border:1px solid var(--line);border-radius:6px}
"""


def research_totals(rows: list[dict]) -> tuple[int, int, int]:
    studies = [row["research"] for row in rows if "research" in row]
    return len(studies), len({r["paper"]["doi"] for r in studies}), sum("pilot" in r for r in studies)


def research_select(rows: list[dict]) -> str:
    groups = [("研究题", "论文专题"), ("材料计算", "材料计算"), ("生物医药", "生物医药"),
              ("直接延伸", "直接延伸"), ("方法迁移", "方法迁移"), ("扩展实验", "扩展实验"),
              ("原文对照", "原文对照"), ("数据核算", "数据核算"), ("同模型对照", "同模型对照"),
              ("公式检验", "公式检验"), ("第二实现", "第二实现"), ("固定模型输入齐备", "固定模型输入齐备"),
              ("部分输入", "部分输入"), ("仅方法对照", "仅方法对照")]
    options = ['<option value="">全部题目</option>']
    for key, title in groups:
        count = sum(1 for row in rows if (r := row.get("research"))
                    and key in ("研究题", r["application"], r["relation"], r.get("pilot", {}).get("coverage"),
                                "扩展实验" if r.get("challenge") else "",
                                r.get("challenge", {}).get("paper_level"),
                                "第二实现" if r.get("pilot", {}).get("second") else "",
                                "原文对照" if r.get("challenge", {}).get("paper_control") else ""))
        if count:
            options.append(f'<option value="{key}">{title} · {count}</option>')
    return '<select id="research-filter" aria-label="按研究专题或论文关系筛选" class="research-filter">' + "".join(options) + '</select>'


RESEARCH_JS = """
const researchFilter = document.getElementById('research-filter');
function hitResearch(r) {
  const key = researchFilter.value;
  return !key || (r && ['研究题', r.application, r.relation, r.pilot?.coverage,
    r.challenge && '扩展实验', r.pilot?.second && '第二实现',
    r.challenge?.paper_level, r.challenge?.paper_control && '原文对照'].includes(key));
}
function researchTerms(r) {
  if (!r) return '';
  const p = r.paper;
  return [r.application, r.relation, r.size, r.setup, r.gap, r.test, r.byline, r.evidence, p.doi, p.title, p.journal,
          p.evidence_url || '', p.published_online, p.supports,
          r.pilot?.origin, r.pilot?.coverage, r.pilot?.scope, r.pilot?.next, r.challenge?.title,
          r.challenge?.paper_level, r.challenge?.paper_control, r.challenge?.data_source?.label, r.challenge?.result,
          r.pilot ? '本地校准 离线' : ''].join(' ');
}
function researchMarkup(r) {
  if (!r) return '';
  const box = document.createElement('div');
  box.className = 'research-note';
  function add(tag, cls, text) {
    const el = document.createElement(tag);
    el.className = cls; el.textContent = text; box.append(el);
    return el;
  }
  function line(label, value) {
    const el = add('p', 'study-text', value);
    const b = document.createElement('b'); b.textContent = label; el.prepend(b);
  }
  const p = r.paper;
  add('div', 'study-title', `${r.application} · ${r.relation}`);
  line('待检验', r.gap);
  line('论文结果', p.supports);
  const source = add('p', 'study-source', `${r.byline} · ${p.journal} · ${p.published_online}`);
  const link = document.createElement('a');
  link.href = p.url; link.rel = 'noopener'; link.target = '_blank'; link.textContent = p.title + ' ↗';
  source.append(document.createElement('br'), link);
  source.append(document.createElement('br'));
  if (p.evidence_url) {
    const version = document.createElement('a');
    version.className = 'study-version';
    version.href = p.evidence_url; version.rel = 'noopener'; version.target = '_blank';
    version.textContent = r.evidence + ' ↗';
    source.append(version);
  } else {
    source.append(r.evidence);
  }
  line('计算规模', r.size);
  line('基准输入', r.setup);
  line('对照与留出测试', r.test);
  if (r.pilot) {
    line(r.pilot.origin + ' · ' + r.pilot.coverage, r.pilot.scope);
    add('code', 'study-command', r.command);
    const values = layer => layer.checks.map(m => m.label + ' ' + m.value + ' ± ' + m.atol).join('，');
    line('校准数值与容差', values(r.pilot));
    if (r.challenge) {
      const x = r.challenge;
      add('div', 'study-title', x.title);
      if (x.paper_control) line('原文对照 · ' + x.paper_level, x.paper_control);
      if (x.data_source) {
        const data = add('p', 'study-source', '计算数据来源　');
        const ref = document.createElement('a');
        ref.href = x.data_source.url; ref.rel = 'noopener'; ref.target = '_blank';
        ref.textContent = x.data_source.label + ' ↗';
        data.append(ref);
      }
      line('扩展实验', x.protocol);
      line('本地 CPU 结果', x.result);
      add('code', 'study-command', r.challenge_command);
      line('扩展数值与容差', values(x));
    }
    if (r.pilot.second) {
      line('第二实现', r.pilot.second);
      add('code', 'study-command', r.command + ' --second');
      if (r.challenge?.second) add('code', 'study-command', r.challenge_command + ' --second');
    }
    line('下一项检验', r.pilot.next);
    line('证据范围', '以上公开计算用于回算。尚待外部独立复核，应用结论另按题面验收。');
  }
  return box.outerHTML;
}
"""

JS = RESEARCH_JS + """
const problems = JSON.parse(document.getElementById('data').textContent);
const DOMAINS = JSON.parse(document.getElementById('domains').textContent);
const REPO = JSON.parse(document.getElementById('repo').textContent);
const SHOWCASE = JSON.parse(document.getElementById('showcase-url').textContent);
const ORDER = ['biomedicine','applied-materials','model-dynamics','extensions'];
const INPUT_LABELS = {public: '公开输入', substitute: '替代输入', self_build: '自建模型'};
const GATE_LABELS = [['accuracy_target', '目标精度'], ['physical_checks', '物理与收敛检验'], ['resource_ledger', '资源账本']];
let domain = 'all', method = 'all', level = 'all', bg = 'all', query = '', onlyRef = false;
const chips = {starter: false, solution: false, public: false, pilot: false};
let current = null, hits = [];
const listEl = document.getElementById('mdlist'), count = document.getElementById('count');
const detail = document.getElementById('mddetail'), body = document.getElementById('mdbody');
const tpl = document.getElementById('detail-tpl');
const resetBtn = document.getElementById('reset-filters');
const mobile = window.matchMedia('(max-width:980px)');
const byId = Object.fromEntries(problems.map(p => [p.id, p]));

for (const p of problems) {
  const inKind = p.reference_input?.kind || '';
  p._haystack = [
    p.id, p.title, p.subdomain, p.system, p.observable, p.classical_baseline, p.quantum_role, p.decision,
    p.track?.level, p.track?.background, ...(p.track?.methods || []), ...(p.tags || []),
    inKind, INPUT_LABELS[inKind] || '', researchTerms(p.research)
  ].join(' ').toLowerCase();
}

function hasActiveFilter() {
  return domain !== 'all' || method !== 'all' || level !== 'all' || bg !== 'all' || query !== '' ||
    onlyRef || researchFilter.value !== '' || Object.values(chips).some(Boolean);
}

function matches(p) {
  if (domain !== 'all' && p.area !== domain) return false;
  if (method !== 'all' && !(p.track?.methods || []).includes(method)) return false;
  if (level !== 'all' && p.track?.level !== level) return false;
  if (bg !== 'all' && p.track?.background !== bg) return false;
  if (onlyRef && !p.has_reference) return false;
  if (!hitResearch(p.research) || (chips.pilot && !p.research?.pilot)) return false;
  if (chips.starter && !p.track?.starter) return false;
  if (chips.solution && !(p.solutions && p.solutions.length)) return false;
  if (chips.public && p.reference_input?.kind !== 'public') return false;
  if (!query) return true;
  return byId[query.toUpperCase()] ? p.id === query.toUpperCase() : p._haystack.includes(query);
}
function fill(root, key, value) { root.querySelectorAll(`[data-f="${key}"]`).forEach(el => { el.textContent = value || '暂无'; }); }

function renderList() {
  hits = problems.filter(matches);
  resetBtn.hidden = !hasActiveFilter();
  const frag = document.createDocumentFragment();
  for (const area of ORDER) {
    const group = hits.filter(p => p.area === area);
    if (!group.length) continue;
    const grp = document.createElement('div');
    grp.className = 'md-grp';
    grp.setAttribute('role', 'group');
    grp.setAttribute('aria-labelledby', 'grp-' + area);
    const h = document.createElement('div');
    h.className = 'md-group ' + DOMAINS[area][1];
    h.id = 'grp-' + area;
    h.setAttribute('role', 'presentation');
    h.innerHTML = '<i></i><span></span><span class="num"></span>';
    h.children[1].textContent = DOMAINS[area][0]; h.children[2].textContent = group.length;
    grp.append(h);
    for (const p of group) {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'md-row ' + DOMAINS[p.area][1];
      b.id = 'row-' + p.id; b.dataset.id = p.id; b.setAttribute('role', 'option');
      b.tabIndex = -1;
      b.innerHTML = '<span class="pid"></span><span class="md-t"><span class="md-title"></span><span class="md-sub"></span></span><span class="md-badges"><span class="md-lv"></span><span class="md-sol"></span></span><span class="md-dot" aria-hidden="true"></span>';
      b.querySelector('.pid').textContent = p.id;
      b.querySelector('.md-title').textContent = p.title;
      b.querySelector('.md-sub').textContent = `${p.subdomain || ''} · ${(p.track?.methods || []).join(' / ')}`;
      if (p.track.level === '热身') b.querySelector('.md-lv').textContent = '热身';
      if (p.solutions && p.solutions.length) b.querySelector('.md-sol').textContent = `解法 ${p.solutions.length}`;
      if (p.has_reference) { b.classList.add('has-ref'); b.title = '有参照记录'; }
      b.addEventListener('click', () => select(p.id, {open: true, focus: false}));
      grp.append(b);
    }
    frag.append(grp);
  }
  listEl.replaceChildren(frag);
  if (!hits.length) {
    const e = document.createElement('p'); e.className = 'empty';
    e.textContent = '没有找到匹配的题目。试试题号、体系或量子方法名，如 Hubbard、VQE、QPE、动力学。';
    listEl.append(e);
  }
  count.textContent = `共 ${hits.length} 题`;
  if (!current || !hits.some(p => p.id === current)) {
    if (hits.length) select(hits[0].id, {open: false, scroll: false, hash: false});
    else { current = null; body.replaceChildren(); }
  } else markActive(false, false);
}

function markActive(scroll, focusRow) {
  let activeEl = null;
  listEl.querySelectorAll('.md-row').forEach(r => {
    const on = r.dataset.id === current;
    r.classList.toggle('on', on);
    r.setAttribute('aria-selected', String(on));
    r.tabIndex = on ? 0 : -1;
    if (on) activeEl = r;
  });
  if (activeEl && scroll) reveal(activeEl);
  if (activeEl && focusRow) activeEl.focus({preventScroll: true});
}
function reveal(row) {
  const box = listEl.getBoundingClientRect(), r = row.getBoundingClientRect();
  const head = listEl.querySelector('.md-group')?.offsetHeight || 0;
  const top = Math.max(box.top, 60) + head, bottom = Math.min(box.bottom, innerHeight - 16);
  if (r.top < top) listEl.scrollTop -= top - r.top;
  else if (r.bottom > bottom) listEl.scrollTop += r.bottom - bottom;
}

function renderDetail(p) {
  const node = tpl.content.firstElementChild.cloneNode(true);
  node.classList.add(DOMAINS[p.area][1]);
  for (const key of ['id', 'title', 'observable', 'system', 'classical_baseline', 'quantum_role', 'decision']) fill(node, key, p[key]);
  fill(node, 'meta', `${DOMAINS[p.area][0]} · ${p.subdomain || ''}`);
  fill(node, 'bg', p.track.background);
  fill(node, 'level', p.track.level);
  node.querySelector('.lvl').dataset.level = p.track.level;
  fill(node, 'ref', p.has_reference ? '有参照记录' : p.review_reference ? '统一输入' : p.research?.pilot ? '有本地校准' : '无历史报告');
  if (p.has_reference) node.querySelector('.md-ref').classList.add('yes');

  const tagWrap = node.querySelector('[data-list="methods"]');
  for (const m of (p.track?.methods || [])) {
    const s = document.createElement('span'); s.className = 'mchip'; s.textContent = m; tagWrap.append(s);
  }
  const inKind = p.reference_input?.kind;
  if (inKind && INPUT_LABELS[inKind]) {
    const s = document.createElement('span');
    s.className = 'mchip ' + (inKind === 'public' ? 'kind-public' : 'kind-other');
    s.textContent = INPUT_LABELS[inKind];
    tagWrap.append(s);
  }

  const inSec = node.querySelector('[data-sec="inputs"]');
  if (p.research) {
    inSec.insertAdjacentHTML('beforebegin', researchMarkup(p.research));
    inSec.querySelector('.pcap').textContent = '原案例输入';
  }
  const inList = node.querySelector('[data-list="inputs"]');
  if (p.reference_input && Array.isArray(p.reference_input.items) && p.reference_input.items.length) {
    for (const it of p.reference_input.items.slice(0, 4)) {
      const li = document.createElement('li');
      const b = document.createElement('b'); b.textContent = `${it.label || '材料'}：`;
      const txt = document.createElement('span'); txt.textContent = `${it.value || ''} `;
      li.append(b, txt);
      if (it.url && /^https:\\/\\//.test(it.url)) {
        const a = document.createElement('a'); a.href = it.url; a.target = '_blank'; a.rel = 'noopener';
        a.textContent = `[${it.origin || '链接'} ↗]`; li.append(a);
      }
      inList.append(li);
    }
  } else {
    inSec.hidden = true;
  }

  const gatesBox = node.querySelector('[data-sec="gates"]');
  const gatesList = node.querySelector('[data-list="gates"]');
  if (p.benchmark) {
    const link = document.createElement('a');
    link.href = `${REPO}/blob/main/problems/${p.area}/${p.id}/PROBLEM.md`;
    link.textContent = p.benchmark.label + ' · ' + p.benchmark.question + ' 查看材料与判据 ↗';
    gatesBox.querySelector('.gates-title').replaceChildren(link);
    const label = document.createElement('p');
    label.className = 'pcap';
    label.textContent = '完整开放题 · 以下五项不计入悬赏测试';
    gatesBox.after(label);
  }
  if (p.acceptance_gates) {
    for (const [k, label] of GATE_LABELS) {
      if (!p.acceptance_gates[k]) continue;
      const li = document.createElement('li');
      const b = document.createElement('b'); b.textContent = `${label}：`;
      const s = document.createElement('span'); s.textContent = p.acceptance_gates[k];
      li.append(b, s); gatesList.append(li);
    }
  } else {
    gatesBox.hidden = true;
  }

  const ol = node.querySelector('[data-list="criteria"]');
  for (const [label, text] of p.criteria) {
    const li = document.createElement('li');
    const b = document.createElement('b'); b.textContent = label;
    const span = document.createElement('span'); span.textContent = text;
    li.append(b, span); ol.append(li);
  }

  const ecoSec = node.querySelector('[data-sec="eco"]');
  const ecoList = node.querySelector('[data-list="eco"]');
  let hasEco = false;
  if (p.track.starter) {
    hasEco = true;
    const li = document.createElement('li');
    li.innerHTML = '<span class="eco-badge">Starter</span>';
    const a = document.createElement('a');
    a.href = `${REPO}/tree/main/${p.track.starter.path}`; a.target = '_blank'; a.rel = 'noopener';
    a.textContent = `${p.track.starter.path}/run.py`;
    const desc = document.createElement('span');
    desc.textContent = ` · ${p.track.starter.runtime || ''}（${p.track.starter.reproduces || ''}）`;
    li.append(a, desc); ecoList.append(li);
  }
  for (const s of (p.solutions || [])) {
    hasEco = true;
    const li = document.createElement('li');
    li.innerHTML = '<span class="eco-badge sol">Solution</span>';
    const a = document.createElement('a');
    a.href = `${REPO}/blob/main/solutions/${p.id}/${s.slug}/SOLUTION.md`; a.target = '_blank'; a.rel = 'noopener';
    a.textContent = s.title || s.slug;
    const desc = document.createElement('span');
    desc.textContent = ` · 方法族 ${s.family} · ${s.status}`;
    li.append(a, desc); ecoList.append(li);
  }
  for (const m of (p.milestones || [])) {
    hasEco = true;
    const li = document.createElement('li');
    li.innerHTML = `<span class="eco-badge">${m.status}</span>`;
    const a = document.createElement('a');
    a.href = `${REPO}/blob/main/milestones/${m.id}.md`; a.target = '_blank'; a.rel = 'noopener';
    a.textContent = `${m.id} · ${m.title}`;
    li.append(a); ecoList.append(li);
  }
  if (!hasEco) ecoSec.hidden = true;

  const ref = p.reference;
  fill(node, 'ref_title', ref ? (p.research ? '历史参照 · ' : '本项目最新一轮研究：') + ref.title :
    p.review_reference ? '统一基准输入与评审参照' : '本题暂无历史参照报告。');
  fill(node, 'ref_summary', ref ? ref.summary : p.review_reference || (p.research?.pilot ?
    '本地校准可核对部分指标，完整开放题需另行评测。' : '题面里的文献来源和五段拆解就是起点。'));

  node.querySelector('[data-link="problem"]').href = `${REPO}/blob/main/problems/${p.area}/${p.id}/PROBLEM.md`;
  node.querySelector('[data-link="showcase"]').href = `${SHOWCASE}#case-${p.id}`;
  node.querySelector('[data-link="issue"]').href = `${REPO}/issues/new?template=problem.yml&title=${encodeURIComponent(`[题目] ${p.id}: `)}`;
  const actions = node.querySelector('.pactions');
  const arena = document.createElement('a');
  arena.href = 'https://qaidao.github.io/100-skills/frontiers/#p/' + p.id;
  arena.textContent = '进入本题 · 讨论与悬赏';
  actions.prepend(arena);
  if (p.solutions && p.solutions.length) {
    const sa = document.createElement('a');
    sa.href = `${REPO}/tree/main/solutions/${p.id}`; sa.target = '_blank'; sa.rel = 'noopener';
    sa.textContent = `查看示例解法（${p.solutions.length}）`;
    actions.prepend(sa);
  }
  if (p.track.starter) {
    const a = document.createElement('a');
    a.href = `${REPO}/tree/main/${p.track.starter.path}`; a.target = '_blank'; a.rel = 'noopener';
    a.textContent = `运行 starter（${p.track.starter.path}）`;
    actions.prepend(a);
  }
  const i = hits.findIndex(x => x.id === p.id);
  node.querySelectorAll('[data-step]').forEach(btn => {
    const j = i + Number(btn.dataset.step);
    btn.disabled = j < 0 || j >= hits.length;
    btn.addEventListener('click', () => step(Number(btn.dataset.step), false));
  });
  body.replaceChildren(node);
  detail.scrollTop = 0;
}

function select(id, opts = {}) {
  const p = byId[id]; if (!p) return;
  current = id;
  renderDetail(p);
  markActive(opts.scroll !== false, Boolean(opts.focusRow));
  if (opts.hash !== false) history.replaceState(null, '', '#p-' + id);
  if (mobile.matches && opts.open) openSheet(true);
}
function step(d, focusRow = false) {
  const i = hits.findIndex(x => x.id === current), j = i + d;
  if (j >= 0 && j < hits.length) select(hits[j].id, {open: false, focusRow});
}
function openSheet(open) {
  detail.classList.toggle('sheet-open', open);
  document.documentElement.classList.toggle('md-lock', open && mobile.matches);
}
document.getElementById('mdclose').addEventListener('click', () => openSheet(false));

function setPressed(attr, value) {
  document.querySelectorAll(`[${attr}]`).forEach(b => b.setAttribute('aria-pressed', String(b.getAttribute(attr) === value)));
}
function setDomain(v) { domain = v; setPressed('data-domain', v); }
function setMethod(v) { method = v; setPressed('data-method-filter', v); }
function setLevel(v) { level = v; setPressed('data-level-filter', v); }
function setBg(v) { bg = v; setPressed('data-bg-filter', v); }
function resetAllFilters() {
  researchFilter.value = '';
  setDomain('all'); setMethod('all'); setLevel('all'); setBg('all');
  query = ''; document.getElementById('q').value = '';
  onlyRef = false; document.getElementById('onlyref').checked = false;
  for (const k of Object.keys(chips)) chips[k] = false;
  document.querySelectorAll('[data-chip]').forEach(b => b.setAttribute('aria-pressed', 'false'));
}
function openProblem(id) {
  if (!byId[id]) return;
  if (!hits.some(p => p.id === id)) { resetAllFilters(); renderList(); }
  document.getElementById('problems').scrollIntoView({block: 'start'});
  select(id, {open: true});
}
researchFilter.onchange = () => { renderList(); listEl.scrollTop = 0; };
document.querySelectorAll('[data-domain]').forEach(btn => btn.addEventListener('click', () => { setDomain(btn.dataset.domain); renderList(); listEl.scrollTop = 0; }));
document.querySelectorAll('[data-method-filter]').forEach(btn => btn.addEventListener('click', () => { setMethod(btn.dataset.methodFilter); renderList(); listEl.scrollTop = 0; }));
document.querySelectorAll('[data-level-filter]').forEach(btn => btn.addEventListener('click', () => { setLevel(btn.dataset.levelFilter); renderList(); listEl.scrollTop = 0; }));
document.querySelectorAll('[data-bg-filter]').forEach(btn => btn.addEventListener('click', () => { setBg(btn.dataset.bgFilter); renderList(); listEl.scrollTop = 0; }));
document.querySelectorAll('[data-chip]').forEach(btn => btn.addEventListener('click', () => {
  const k = btn.dataset.chip;
  chips[k] = !chips[k];
  btn.setAttribute('aria-pressed', String(chips[k]));
  renderList(); listEl.scrollTop = 0;
}));
resetBtn.addEventListener('click', () => { resetAllFilters(); renderList(); listEl.scrollTop = 0; });
document.querySelectorAll('[data-open]').forEach(btn => btn.addEventListener('click', () => openProblem(btn.dataset.open)));
document.getElementById('q').addEventListener('input', e => { query = e.target.value.trim().toLowerCase(); renderList(); listEl.scrollTop = 0; });
document.getElementById('onlyref').addEventListener('change', e => { onlyRef = e.target.checked; renderList(); });

document.addEventListener('keydown', e => {
  if (e.target.closest && e.target.closest('input,textarea')) return;
  if (e.key === 'Escape') { openSheet(false); return; }
  const inList = listEl.contains(document.activeElement);
  const sec = document.getElementById('problems').getBoundingClientRect();
  if (!inList && (sec.bottom < 0 || sec.top > innerHeight)) return;
  if (e.key === 'ArrowDown' || e.key === 'j') { e.preventDefault(); step(1, inList); }
  else if (e.key === 'ArrowUp' || e.key === 'k') { e.preventDefault(); step(-1, inList); }
  else if (inList && e.key === 'Home' && hits.length) { e.preventDefault(); select(hits[0].id, {open: false, focusRow: true}); }
  else if (inList && e.key === 'End' && hits.length) { e.preventDefault(); select(hits[hits.length - 1].id, {open: false, focusRow: true}); }
});
mobile.addEventListener('change', () => { if (!mobile.matches) openSheet(false); });

/* 主题切换 */
const themeBtn = document.getElementById('theme-toggle');
const themeLabel = themeBtn.querySelector('span');
function effectiveTheme() {
  const manual = document.documentElement.dataset.theme;
  if (manual === 'dark' || manual === 'light') return manual;
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}
function syncThemeLabel() {
  const cur = effectiveTheme();
  themeLabel.textContent = cur === 'dark' ? '浅色' : '深色';
  themeBtn.setAttribute('aria-pressed', String(cur === 'dark'));
}
try {
  const saved = localStorage.getItem('100skills-theme');
  if (saved === 'dark' || saved === 'light') document.documentElement.dataset.theme = saved;
} catch (_) {}
syncThemeLabel();
themeBtn.addEventListener('click', () => {
  const next = effectiveTheme() === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem('100skills-theme', next); } catch (_) {}
  syncThemeLabel();
});
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', syncThemeLabel);

renderList();
function fromHash(){ const m0 = location.hash.match(/^#p-([A-Za-z][0-9]+)$/); if (m0 && byId[m0[1].toUpperCase()]) openProblem(m0[1].toUpperCase()); }
window.addEventListener('hashchange', fromHash);
fromHash();
"""

SIDENAV_JS = """
(function(){
  var root=document.getElementById('sidenav'); if(!root) return;
  var links=[].slice.call(root.querySelectorAll('ol a'));
  var secs=links.map(function(a){return document.getElementById(a.getAttribute('href').slice(1))});
  var bar=root.querySelector('.sn-bar i'), btn=root.querySelector('.sn-toggle');
  function update(){
    var cur=0;
    secs.forEach(function(s,i){ if(s && s.getBoundingClientRect().top<=Math.max(180,innerHeight*.3)) cur=i; });
    if(window.innerHeight+window.scrollY>=document.documentElement.scrollHeight-4) cur=secs.length-1;
    links.forEach(function(a,i){ a.classList.toggle('on',i===cur); if(i===cur) a.setAttribute('aria-current','true'); else a.removeAttribute('aria-current'); });
    var max=document.documentElement.scrollHeight-window.innerHeight;
    if(bar) bar.style.height=(max>0?Math.min(100,window.scrollY/max*100):0)+'%';
  }
  var ticking=false;
  window.addEventListener('scroll',function(){ if(!ticking){ticking=true;requestAnimationFrame(function(){update();ticking=false;});} },{passive:true});
  window.addEventListener('resize',update); update();
  function setOpen(o){ root.classList.toggle('open',o); btn.setAttribute('aria-expanded',o?'true':'false'); }
  btn.addEventListener('click',function(e){ e.stopPropagation(); setOpen(!root.classList.contains('open')); });
  links.forEach(function(a){ a.addEventListener('click',function(){ setOpen(false); }); });
  document.addEventListener('click',function(e){ if(!root.contains(e.target)) setOpen(false); });
  document.addEventListener('keydown',function(e){ if(e.key==='Escape') setOpen(false); });
})();
"""

ARROW = '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M3 8h10M9 4l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
SEARCH = '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="7" cy="7" r="4.6" stroke="currentColor" stroke-width="1.4"/><path d="M10.5 10.5L14 14" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>'
THEME_ICON = '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="8" cy="8" r="5.2" stroke="currentColor" stroke-width="1.4"/><path d="M8 2.8v10.4a5.2 5.2 0 0 0 0-10.4z" fill="currentColor"/></svg>'


def esc(text: object) -> str:
    return html.escape(str(text or ""), quote=True)


def plain(text: str) -> str:
    """Markdown 行内标记转纯文本：链接留文字，去掉粗体与代码标记。"""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\*\*|`", "", text).strip()


def criteria_for(case: dict) -> list[list[str]]:
    return [
        ["模型对应", plain(f"说明所用模型或数据如何对应「{case['system']}」，列出简化与近似。")],
        ["可观测量", plain(f"报告「{case['observable']}」，附单位与不确定度。")],
        ["经典对照", case.get("comparison_rule") or plain(f"在同一模型或数据上，与「{case['classical_baseline']}」中至少一种方法比较。")],
        ["可复现", "提供代码、环境、随机种子、输入来源与哈希，以及计算资源和成本；用到 QPU 时注明设备与 shots。"],
        ["研发决策", plain(f"说明结果能否支撑「{case['decision']}」，以及还缺什么证据。")],
    ]


def reference(path: Path) -> dict | None:
    """REFERENCE.md 的报告标题与首个正文段落，原文提取；不足 12 字的短行视为小标题跳过。"""
    if not path.is_file():
        return None
    title, paragraphs, current = "", [], []
    for line in path.read_text(encoding="utf-8").splitlines() + [""]:
        if not title:
            if line.startswith("# "):
                title = plain(line[2:])
            continue
        if not line.strip() or line.startswith(("#", ">", "|", "<!--", "```", "- ", "* ")):
            if current:
                paragraphs.append(plain(" ".join(current)))
                current = []
            continue
        current.append(line.strip())
    body = next((t for t in paragraphs if len(t) >= 12), paragraphs[0] if paragraphs else "")
    return {"title": title, "summary": body}


def scan_solutions(root: Path) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    sol_root = root / "solutions"
    if not sol_root.is_dir():
        return out
    for pdir in sorted(sol_root.iterdir()):
        if pdir.name in SKIP or not pdir.is_dir():
            continue
        items = []
        for entry in sorted(pdir.iterdir()):
            if entry.name in SKIP or not entry.is_dir():
                continue
            meta = entry / "solution.json"
            if not meta.is_file():
                continue
            try:
                data = json.loads(meta.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            status = "unreviewed"
            rev = entry / "review.json"
            if rev.is_file():
                try:
                    status = json.loads(rev.read_text(encoding="utf-8")).get("status") or "unreviewed"
                except json.JSONDecodeError:
                    pass
            items.append(
                {
                    "slug": entry.name,
                    "title": data.get("title") or entry.name,
                    "contribution_type": data.get("contribution_type") or "",
                    "family": (data.get("method") or {}).get("family") or "",
                    "status": status,
                }
            )
        if items:
            out[pdir.name] = items
    return out


def scan_milestones(root: Path) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    ms_root = root / "milestones"
    if not ms_root.is_dir():
        return out
    for path in sorted(ms_root.glob("*.md")):
        if path.name in SKIP or "-" not in path.stem:
            continue
        pid = path.stem.split("-", 1)[0]
        text = path.read_text(encoding="utf-8", errors="replace")
        title = path.stem
        for line in text.splitlines():
            if line.startswith("# "):
                raw = plain(line[2:])
                title = raw.split("·", 1)[1].strip() if "·" in raw else raw
                title = re.sub(r"（v\d+）$", "", title).strip()
                break
        m_status = re.search(r"状态[：:]\s*([A-Za-z_-]+)", text)
        m_kind = re.search(r"类型[：:]\s*([A-Za-z_-]+)", text)
        # Cards own the event label, effort and reviewer shown on both pages.
        pilot = re.search(r"^- 试点：(L[0-3])｜([^｜\n]+)｜([^\n]+)$", text, re.M)
        extra = {}
        if pilot:
            reviewer = re.search(r"审核角色：([^（\n]+)", text)
            if not m_status or not reviewer:
                raise ValueError(f"{path.name} 缺少审核角色或状态")
            extra = {"pilot": list(pilot.groups()), "reviewer": reviewer.group(1)}
        out.setdefault(pid, []).append(
            {
                **extra,
                "id": path.stem,
                "title": title,
                "kind": m_kind.group(1) if m_kind else "",
                "status": m_status.group(1) if m_status else "ready",
            }
        )
    return out


def count_skills(root: Path) -> int:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return 0
    return sum(1 for p in skills_dir.iterdir() if p.name not in SKIP and p.is_dir() and (p / "SKILL.md").is_file())


EVENT_CSS = """
#pilot{--edge:var(--rule,var(--line));--link:var(--accent-ink,var(--purple-ink));padding:54px 0;scroll-margin-top:74px;color:var(--ink)}
#pilot h2{text-wrap:balance;font-size:clamp(26px,3vw,38px);line-height:1.35;letter-spacing:-.025em;margin:8px 0 12px}
#pilot p,#pilot summary,#pilot li{font-size:15px;line-height:1.75}
#pilot .event-note,#pilot small{color:var(--muted)}
#pilot .event-label,#pilot a,#pilot summary{color:var(--link);font-weight:600}
#pilot .event-label{font-size:13px;letter-spacing:.06em}
#pilot a{text-decoration:underline;text-underline-offset:4px;overflow-wrap:anywhere}
#pilot a:focus-visible,#pilot summary:focus-visible{outline:3px solid var(--link);outline-offset:4px}
#pilot .event-actions{display:flex;gap:10px 24px;flex-wrap:wrap;margin:16px 0;font-size:15px}
#pilot .event-cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:22px 0}
#pilot .event-cards a{padding:17px 16px;display:flex;flex-direction:column;gap:10px;background:var(--surface);border:1px solid var(--edge);border-radius:12px;text-decoration:none}
#pilot .event-cards a:hover{border-color:var(--link)}
#pilot .event-cards b{text-wrap:balance;font-size:18px;color:var(--ink);line-height:1.5}
#pilot .event-cards span,#pilot small{font-size:13px;line-height:1.6}
#pilot small{margin-top:auto;font-weight:400}
#pilot details{padding:13px 0;border-top:1px solid var(--edge)}
#pilot summary{cursor:pointer}
#pilot ul{list-style:none;padding:0;margin:12px 0}
#pilot li{padding:6px 0}
#pilot code{display:block;padding:10px 12px;border-radius:6px;background:var(--surface);overflow-wrap:anywhere;font-size:14px}
@media(max-width:980px){#pilot .event-cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:540px){#pilot .event-cards{grid-template-columns:1fr}#pilot{padding:32px 0}#pilot .event-cards a{gap:4px}}
"""


def accepted_problem(problem: dict) -> bool:
    return any(sol["status"] == "accepted" for sol in problem.get("solutions", []))


def pilot_section(problems: list[dict], stats: dict) -> str:
    cards = []
    queue = []
    for problem in problems:
        for m in problem["milestones"]:
            if "pilot" not in m:
                continue
            level, duration, title = m["pilot"]
            availability = "" if m["status"] == "ready" else f' · {esc(m["status"])}'
            cards.append((level, (
                f'<a href="{BLOB}/milestones/{esc(m["id"])}.md" target="_blank" rel="noopener">'
                f'<span>{esc(level)}　{esc(duration)}{availability}</span><b>{esc(title)} ↗</b>'
                f'<small>{esc(m["id"])} · {esc(m["reviewer"])}</small></a>'
            )))
        for sol in problem["solutions"]:
            if sol["status"] in ("unreviewed", "reviewed"):
                href = f'{BLOB}/solutions/{problem["id"]}/{sol["slug"]}/SOLUTION.md'
                queue.append(f'<li>{esc(problem["id"])}　<a href="{esc(href)}" target="_blank" rel="noopener">{esc(sol["title"])} ↗</a></li>')
    if sorted(level for level, _ in cards) != ["L0", "L1", "L2", "L3"]:
        raise ValueError("试点须各有一张 L0 至 L3 任务卡")
    return f"""<section id="pilot" aria-labelledby="pilot-title"><div class="wrap">
<div class="event-label">四周主题挑战 · 筹备中</div>
<h2 id="pilot-title">同样的计算预算，结论还成立吗？</h2>
<p class="event-note">按时间选一项，个人或组队都可以。预计投入含读题和提交，首次下载另计。热身、故障报告和独立复现分别记录。</p>
<div class="event-actions">
<a href="{BLOB}/starters/FIRST-30-MIN.md" target="_blank" rel="noopener">从 C07 开始 ↗</a>
<a href="{REPO}/issues/new?template=reproduction.yml" target="_blank" rel="noopener">交报告或报错 ↗</a>
<a href="{BLOB}/starters/REPORT.md" target="_blank" rel="noopener">离线模板 ↗</a>
<a href="{BLOB}/milestones/REVIEW.md" target="_blank" rel="noopener">评审回执与申诉 ↗</a>
<a href="{BLOB}/milestones/PILOT.md" target="_blank" rel="noopener">四周安排 ↗</a>
</div>
<div class="event-cards">{"".join(content for _, content in sorted(cards))}</div>
<details><summary>先看一行 C07 输出，再自己试跑</summary>
<p>同一预算下，第一行三种读出的误差分别为 0.01099543、0.00320474、0.00030275。本征加权误差最小。示例只供读数练习。</p>
<p><a href="https://codespaces.new/QAIDAO/100-skills?quickstart=1" target="_blank" rel="noopener">打开 Codespaces ↗</a> 需要 GitHub 账号，请先确认额度。环境就绪后运行</p>
<code>python -B starters/C07/run.py</code>
<p>报错时提供系统、步骤和第一条脱敏错误即可。热身通过后可自选 L1，核对完整采样预算。</p></details>
<details class="event-queue"><summary>待独立复现 · {len(queue)} 份解法</summary>
<p>按审核状态列出待核实的解法。先看 <a href="{BLOB}/solutions/REPRODUCE.md" target="_blank" rel="noopener">复现指南 ↗</a>，再选一份。仅运行热身不能晋级。</p>
<ul>{"".join(queue)}</ul></details>
<p class="event-note">{stats["ready_milestones"]} 张就绪卡 · {stats["total_solutions"]} 份解法 · {stats["accepted_solutions"]} 份已采纳，覆盖 {stats["accepted_problems"]} 道题 · {stats["total_skills"]} 个已沉淀 skill</p>
</div></section>"""


def community_stats(root: Path, problems: list[dict]) -> dict:
    solutions = [s for p in problems for s in p["solutions"]]
    return {
        "total_solutions": len(solutions),
        "accepted_solutions": sum(s["status"] == "accepted" for s in solutions),
        "accepted_problems": sum(map(accepted_problem, problems)),
        "ready_milestones": sum(m["status"] == "ready" for p in problems for m in p["milestones"]),
        "total_skills": count_skills(root),
    }



def load_problems(root: Path) -> tuple[list[dict], dict]:
    sols_by_id = scan_solutions(root)
    ms_by_id = scan_milestones(root)
    rows = []
    domains_stat: dict[str, dict] = {}
    levels_stat: dict[str, int] = {}
    bgs_stat: dict[str, int] = {}
    methods_stat: dict[str, int] = {}
    in_stat: dict[str, int] = {}
    with_ref = 0
    with_starter = 0

    for domain in DOMAINS:
        d_count, d_ref = 0, 0
        for path in sorted((root / "problems" / domain).glob("*/problem.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            pid = data["id"]
            row = {
                k: data.get(k)
                for k in (
                    "id",
                    "title",
                    "area",
                    "subdomain",
                    "system",
                    "observable",
                    "classical_baseline",
                    "quantum_role",
                    "decision",
                    "has_reference",
                    "track",
                    "tags",
                    "acceptance_gates",
                    "reference_input",
                )
            }
            if "review_reference" in data:
                row["review_reference"] = data["review_reference"]
            if "research" in data:
                row["research"] = research_card(data)
            if "benchmark" in data and "archived_version" not in data["benchmark"]:
                row["benchmark"] = dict(data["benchmark"], label=benchmark_label(path.parent, data))
            row["criteria"] = criteria_for(data)
            row["reference"] = reference(path.parent / "REFERENCE.md")
            row["solutions"] = sols_by_id.get(pid, [])
            row["milestones"] = ms_by_id.get(pid, [])
            rows.append(row)

            d_count += 1
            if data.get("has_reference"):
                d_ref += 1
                with_ref += 1
            track = data.get("track") or {}
            lv = track.get("level", "")
            bg = track.get("background", "")
            levels_stat[lv] = levels_stat.get(lv, 0) + 1
            bgs_stat[bg] = bgs_stat.get(bg, 0) + 1
            if track.get("starter"):
                with_starter += 1
            for m in track.get("methods") or []:
                methods_stat[m] = methods_stat.get(m, 0) + 1
            in_kind = (data.get("reference_input") or {}).get("kind")
            if in_kind:
                in_stat[in_kind] = in_stat.get(in_kind, 0) + 1
        domains_stat[domain] = {"problems": d_count, "with_reference": d_ref}

    stats = {
        "total_problems": len(rows),
        "with_reference": with_ref,
        "with_starter": with_starter,
        "problems_with_solutions": len(sols_by_id),
        **community_stats(root, rows),
        "domains": domains_stat,
        "levels": levels_stat,
        "backgrounds": bgs_stat,
        "methods": methods_stat,
        "reference_inputs": in_stat,
    }
    return rows, stats


def embed(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")


def part_row(index: int, value: str | None = None, field: str | None = None) -> str:
    _key, name, _hint = PARTS[index]
    content = f'<dd data-f="{field}"></dd>' if field else f"<dd>{esc(value)}</dd>"
    return f'<div class="part"><dt><span class="idx">0{index + 1}</span><span class="name">{esc(name)}</span></dt>{content}</div>'


def versus(classical: str | None = None, quantum: str | None = None, templated: bool = False) -> str:
    def side(index: int, value: str | None) -> str:
        key, name, hint = PARTS[index]
        body = f'<p data-f="{key}"></p>' if templated else f"<p>{esc(value)}</p>"
        return (
            f'<div class="side"><div class="label"><span class="idx">0{index + 1}</span>'
            f'<span class="name">{esc(name)}</span><span class="hint">{esc(hint)}</span></div>{body}</div>'
        )

    return f'<p class="versus-cap">同一问题，两种做法</p><div class="versus">{side(2, classical)}{side(3, quantum)}</div>'


def board(problems: list[dict], stats: dict) -> str:
    total = stats["total_problems"]
    cells = "".join(
        f'<button type="button" class="cell {DOMAINS[p["area"]][1]}'
        f'{" warm" if p["track"]["level"] == "热身" else ""}'
        f'{" has-sol" if p.get("solutions") else ""}{" accepted" if accepted_problem(p) else ""}" '
        f'style="--i:{i}" data-open="{esc(p["id"])}" '
        f'title="{esc(p["id"])} {esc(p["title"])}（{esc(p["track"]["level"])}）" '
        f'aria-label="{esc(p["id"])} {esc(p["title"])}，{esc(p["track"]["level"])}{"，已有采纳解法" if accepted_problem(p) else ""}">{esc(p["id"])}</button>'
        for i, p in enumerate(problems)
    )
    legend = "".join(f'<span class="{cls}"><i></i>{esc(label)}</span>' for label, cls in DOMAINS.values())
    legend += '<span class="warm-key"><i></i>热身题</span>'
    legend += '<span class="sol-key"><i></i>已有示例解法</span>'
    return f"""<div class="board" aria-label="题板：{total} 道开放题">
<div class="board-head"><b>{total} 道题，全部开放</b><span>有采纳解法 {stats["accepted_problems"]} / {total} 题 · 解法 {stats["total_solutions"]} 份</span></div>
<div class="cells">{cells}</div>
<div class="legend">{legend}</div>
<p class="board-foot">点击格子查看题目。<b>绿底表示该题已有采纳解法。</b></p>
</div>"""


def stakes(by_id: dict[str, dict]) -> str:
    items = []
    for theme, pid in STAKES:
        p = by_id[pid]
        items.append(
            f'<button type="button" class="stake {DOMAINS[p["area"]][1]}" data-open="{esc(pid)}">'
            f'<span class="theme">{esc(theme)}</span><span class="why">{esc(p["decision"])}</span>'
            f'<span class="src"><span class="num">{esc(pid)}</span><span>{esc(p["title"])}</span></span>'
            f'<span class="go">看这道题</span></button>'
        )
    return f'<div class="stakes">{"".join(items)}</div>'


def specimen(p: dict) -> str:
    return f"""<article class="specimen" aria-label="例题 {esc(p['id'])}">
<div class="specimen-head"><h3><span class="num">{esc(p['id'])}</span> {esc(p['title'])}</h3><span class="tag-open">开放</span></div>
<dl class="ledger">{part_row(0, p['system'])}{part_row(1, p['observable'])}</dl>
{versus(p['classical_baseline'], p['quantum_role'])}
<dl class="ledger">{part_row(4, p['decision'])}</dl>
</article>"""


def warmup(problems: list[dict], stats: dict) -> str:
    warm = [p for p in problems if p["track"]["level"] == "热身"]
    items = "".join(
        f'<li><button type="button" class="warm-item {DOMAINS[p["area"]][1]}" data-open="{esc(p["id"])}">'
        f'<span class="num">{esc(p["id"])}</span><span class="wt">{esc(p["title"])}</span>'
        f'<span class="wbg">{esc(p["track"]["background"])} · {esc(" / ".join(p["track"].get("methods") or []))}</span>'
        + (
            '<span class="wst ready">starter 可运行</span>'
            if p["track"].get("starter")
            else '<span class="wst">starter 待认领</span>'
        )
        + "</button></li>"
        for p in warm
    )
    demo_prob = next((p for p in warm if p["id"] == WARM_DEMO and p["track"].get("starter")), None)
    demo_path = demo_prob["track"]["starter"]["path"] if demo_prob else "starters/C07"
    levels = stats["levels"]
    return f"""<section id="start"><div class="wrap">
<div class="section-head"><div><p class="kicker">First steps</p><h2>第一次参与，从一道热身题开始</h2></div>
<p>{len(warm)} 道热身题输入公开、笔记本就能跑。带 starter 的题，一条命令就能复现现有参照的数字；复现之后，再往前走一小步。其余题按难度分为进阶 {levels.get("进阶", 0)} 道、前沿 {levels.get("前沿", 0)} 道，在题库里可以组合筛选。</p></div>
<div class="start">
<div>
<ol class="steps">
<li><span class="num">01</span><b>装环境</b><span>Python 3.12，依赖固定版本，只用 CPU。</span></li>
<li><span class="num">02</span><b>复现参照</b><span>脚本下载公开输入、校验哈希，跑完后逐项对照参照数字；必需项缺失或超差都会失败。</span></li>
<li><span class="num">03</span><b>往前一步，提交</b><span>热身和报错用 <a href="{REPO}/issues/new?template=reproduction.yml" target="_blank" rel="noopener">报告表单</a>。研究解法再用脚手架。</span></li>
</ol>
<pre><code>uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r starters/requirements.txt
python -B {esc(demo_path)}/run.py
<span class="dim">…</span>
<span class="ok">✓</span> err_3q_Pauli_hbar32 ≈ 0.00030275
<span class="ok">✓</span> err_povm_Pauli_hbar32 ≈ 0.00320474
全部必需指标落在容差内：你已经复现了现有参照。</code></pre>
</div>
<div>
<ul class="warmlist">{items}</ul>
<p class="warm-foot"><a href="{BLOB}/starters/README.md" target="_blank" rel="noopener">入门轨道说明</a> · <a href="{BLOB}/milestones/README.md" target="_blank" rel="noopener">可认领小任务</a> · <a href="{BLOB}/solutions/C07/qaidao-kraus-step-vs-eigenreadout/SOLUTION.md" target="_blank" rel="noopener">入门示例解法</a></p>
</div>
</div>
</div></section>"""


def problem_template() -> str:
    return f"""<template id="detail-tpl"><article class="md-card">
<div class="md-dhead">
<div class="md-dtop"><span class="pid" data-f="id"></span><span class="pmeta"><i></i><span data-f="meta"></span><span class="bg" data-f="bg"></span></span><span class="lvl" data-f="level"></span><span class="md-ref" data-f="ref"></span></div>
<h3 class="ptitle" data-f="title"></h3>
<div class="mtags" data-list="methods" aria-label="量子方法与输入就绪度"></div>
<div class="md-nav"><button type="button" data-step="-1" aria-label="上一题">↑ 上一题</button><button type="button" data-step="1" aria-label="下一题">下一题 ↓</button></div>
</div>
<dl class="ledger">{part_row(0, field='system')}{part_row(1, field='observable')}</dl>
{versus(templated=True)}
<dl class="ledger">{part_row(4, field='decision')}</dl>
<div class="psection" data-sec="inputs"><p class="pcap">基准输入</p><ul class="inlist" data-list="inputs"></ul></div>
<div class="psection"><p class="pcap">什么算解</p>
<div class="gates" data-sec="gates"><p class="gates-title">定量验收与资源门限</p><ul data-list="gates"></ul></div>
<ol class="criteria" data-list="criteria"></ol>
<p class="pnote">负结果同样接受，只要过程可复现、结论有依据。</p></div>
<div class="psection" data-sec="eco"><p class="pcap">可运行基准、示例解法与小任务</p><ul class="ecolist" data-list="eco"></ul></div>
<div class="psection"><p class="pcap">现有参照</p><p class="reftitle" data-f="ref_title"></p><p class="refsum" data-f="ref_summary"></p></div>
<div class="pactions"><a data-link="problem" href="#" target="_blank" rel="noopener">在 GitHub 查看完整题面</a><a data-link="showcase" href="#" target="_blank" rel="noopener">查看机制图卡</a><a data-link="issue" href="#" target="_blank" rel="noopener">开 issue 讨论这道题</a><a href="{BLOB}/CONTRIBUTING.md" target="_blank" rel="noopener">提交解法</a></div>
</article></template>"""


def sidenav() -> str:
    links = "".join(f'<li><a href="#{anchor}"><span class="n">0{i}</span>{esc(name)}</a></li>' for i, (anchor, name) in enumerate(TOC))
    return f"""<aside id="sidenav" aria-label="快速跳转">
<nav><div class="sn-title">目录</div><span class="sn-bar" aria-hidden="true"><i></i></span><ol>{links}</ol></nav>
<button class="sn-toggle" type="button" aria-expanded="false" aria-controls="sidenav"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 4h12M2 8h12M2 12h8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" fill="none"/></svg>目录</button>
</aside>"""


def release_version(root: Path) -> str:
    """当前版本号取自 CHANGELOG.md；若顶部有未发布节则附 +dev 标识。"""
    text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    first_h2 = re.search(r"^##\s+(.+?)\s*$", text, re.MULTILINE)
    match = re.search(r"^## (v\d+\.\d+\.\d+)", text, re.MULTILINE)
    ver = match.group(1) if match else ""
    if ver and first_h2 and not first_h2.group(1).startswith("v"):
        return f"{ver}+dev"
    return ver


def page(problems: list[dict], stats: dict, version: str) -> str:
    domains = stats["domains"]
    total, with_ref = stats["total_problems"], stats["with_reference"]
    n_studies, n_papers, n_pilots = research_totals(problems)
    n_extended = sum("challenge" in p.get("research", {}) for p in problems)
    coverage = "每题都可在本地校准" if n_pilots == n_studies else f"其中 {n_pilots} 道可在本地校准"
    if n_extended:
        coverage += f"，{n_extended} 道另有扩展实验"
    by_id = {p["id"]: p for p in problems}
    domain_filters = [
        '<span class="flabel">领域</span>',
        f'<button type="button" data-domain="all" aria-pressed="true">全部<span class="num">{total}</span></button>',
    ] + [
        f'<button type="button" class="{cls}" data-domain="{d}" aria-pressed="false"><i></i>{esc(label)}<span class="num">{domains[d]["problems"]}</span></button>'
        for d, (label, cls) in DOMAINS.items()
    ]
    method_filters = [
        '<span class="flabel">方法族</span>',
        '<button type="button" data-method-filter="all" aria-pressed="true">全部</button>',
    ] + [
        f'<button type="button" data-method-filter="{esc(m)}" aria-pressed="false">{esc(m)}<span class="num">{stats["methods"].get(m, 0)}</span></button>'
        for m in METHODS
    ]
    level_filters = [
        '<span class="flabel">难度</span>',
        '<button type="button" data-level-filter="all" aria-pressed="true">全部</button>',
    ] + [
        f'<button type="button" data-level-filter="{lv}" aria-pressed="false">{lv}<span class="num">{stats["levels"].get(lv, 0)}</span></button>'
        for lv in LEVELS
    ]
    bg_filters = [
        '<span class="flabel">背景</span>',
        '<button type="button" data-bg-filter="all" aria-pressed="true">全部</button>',
    ] + [
        f'<button type="button" data-bg-filter="{esc(b)}" aria-pressed="false">{esc(b)}<span class="num">{stats["backgrounds"].get(b, 0)}</span></button>'
        for b in BACKGROUNDS
    ]
    pub_count = stats["reference_inputs"].get("public", 0)
    quick_chips = [
        '<span class="flabel">快捷</span>',
        f'<button type="button" class="qchip" data-chip="pilot" aria-pressed="false">本地校准<span class="num">{n_pilots}</span></button>',
        f'<button type="button" class="qchip" data-chip="starter" aria-pressed="false">有 starter<span class="num">{stats["with_starter"]}</span></button>',
        f'<button type="button" class="qchip" data-chip="solution" aria-pressed="false">有示例解法<span class="num">{stats["problems_with_solutions"]}</span></button>',
        f'<button type="button" class="qchip" data-chip="public" aria-pressed="false">公开输入<span class="num">{pub_count}</span></button>',
    ]

    pipeline = "".join(f"<li><b>{esc(a)}</b><span>{esc(b)}</span></li>" for a, b in PIPELINE)
    anatomy = "".join(
        f'<li><span class="num">0{i + 1}</span><b>{esc(name)}</b><span>{esc(hint)}</span></li>'
        for i, (_k, name, hint) in enumerate(PARTS)
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>100-skills 开放题</title>
<meta name="description" content="{total} 道量子计算应用开放题。按材料计算、生物医药或论文 DOI 查找问题，复核经典基线，提交解法或反例。">
<style>{CSS}{EVENT_CSS}{RESEARCH_CSS}</style>
</head>
<body>
<a class="skip" href="#problems">跳到题库</a>
<header><div class="wrap nav">
<a class="brand" href="#top">100<b>-</b>skills</a>
<nav class="navlinks" aria-label="页面导航"><a href="#why">为什么值得做</a><a href="#start">从热身题开始</a><a href="#problems">题库</a><a href="#reference">现有参照</a><a href="#join">怎么参与</a><a href="{PAGES_SHOWCASE}" target="_blank" rel="noopener">图文展示 ↗</a></nav>
<div class="nav-end">
<button type="button" class="theme-btn" id="theme-toggle" aria-pressed="false" aria-label="切换深浅色主题">{THEME_ICON}<span>深色</span></button>
<a class="contribute" href="{BLOB}/CONTRIBUTING.md" target="_blank" rel="noopener">参与贡献</a>
</div>
</div></header>
<main id="top">
<div class="hero"><div class="wrap hero-grid">
<div>
<p class="kicker">Open problems · {esc(version)}</p>
<h1>量子计算应用<br><span class="num">{total}</span> 道开放题</h1>
<p class="lead">能读出电池正极谱里的弱峰吗？能分清两种药物晶型的稳定性吗？本期从 {n_papers} 篇论文出发，提出 <strong>{n_studies} 道材料计算与生物医药研究题</strong>。{coverage}。用相同预算比较量子算法和经典方法，提交解法或反例。</p>
<div class="cta-row"><a class="btn" href="#problems">挑一道题{ARROW}</a><a class="textlink" href="https://qaidao.github.io/100-skills/frontiers/">Quantum Frontiers · 互动解题 ↗</a><a class="textlink" href="#pilot">第一次参与？选一项挑战</a><a class="textlink" href="{PAGES_SHOWCASE}" target="_blank" rel="noopener">科学能力图文展示 ↗</a></div>
<div class="figures" aria-label="研究与社区沉淀漏斗">
<div><b>{total}</b><span>道开放题（4 领域）</span></div>
<div><b>{with_ref}</b><span>道有历史参照</span></div>
<div><b>{stats["with_starter"]}</b><span>个可运行 Starters</span></div>
<div><b>{stats["total_solutions"]}</b><span>份示例解法</span></div>
<div><b>{stats["ready_milestones"]}</b><span>张就绪小任务卡</span></div>
<div><b>{stats["total_skills"]}</b><span>个已沉淀 Skills</span></div>
</div>
</div>
{board(problems, stats)}
</div></div>

{pilot_section(problems, stats)}

<section id="why"><div class="wrap">
<div class="section-head"><div><p class="kicker">Why it matters</p><h2>每道题背后，是一个等着被做出的判断</h2></div>
<p>下面是其中 6 道题的「研发决策」原文。算对了，就能少走一条错的研发路线；算出来行不通，同样是有价值的答案。</p></div>
{stakes(by_id)}
</div></section>

<section id="anatomy"><div class="wrap anatomy">
<div><p class="kicker">Problem anatomy</p>
<div class="section-head" style="display:block;margin-bottom:28px"><h2>一道题长什么样</h2></div>
<ol>{anatomy}</ol>
<p class="after">每道题都说明如何核对输入、可观测量和经典对照，并给出精度、物理检验与计算成本的要求。负结果同样可以提交。</p>
</div>
{specimen(by_id[SPECIMEN])}
</div></section>

{warmup(problems, stats)}

<section id="problems"><div class="wrap">
<div class="section-head"><div><p class="kicker">Problem set</p><h2>题库</h2></div>
<p>按领域或方法找题，也可用 DOI 反查论文。选「本地校准」可找到带复算命令的研究题。用 ↑ ↓ 键逐题浏览。</p></div>
<div class="toolbar">
<div class="tool-row">
<div class="filters" role="group" aria-label="按领域筛选">{''.join(domain_filters)}</div>
</div>
<div class="tool-row">
<div class="filters" role="group" aria-label="按量子方法族筛选">{''.join(method_filters)}</div>
</div>
<div class="tool-row">
<div class="filters" role="group" aria-label="按难度筛选">{''.join(level_filters)}</div>
<span class="filters"><span class="fsep" aria-hidden="true"></span></span>
<div class="filters" role="group" aria-label="按背景筛选">{''.join(bg_filters)}</div>
</div>
<div class="tool-row">
<div class="filters" role="group" aria-label="快捷筛选">{''.join(quick_chips)}</div>
{research_select(problems)}
<label class="search">{SEARCH}<input id="q" type="search" placeholder="搜索题号、体系、方法或 DOI" aria-label="搜索题目"></label>
<button type="button" class="reset-btn" id="reset-filters" hidden>重置筛选</button>
</div>
</div>
<div class="md">
<div class="md-index" aria-label="题目列表">
<div class="md-bar"><p class="count" id="count" aria-live="polite"></p>
<label class="md-reftoggle"><input type="checkbox" id="onlyref">只看有参照</label></div>
<div class="md-scroll" id="mdlist" role="listbox" aria-label="题目"></div>
</div>
<div class="md-detail" id="mddetail" aria-live="polite">
<div class="md-sheethead"><button type="button" class="md-close" id="mdclose" aria-label="返回列表">← 返回列表</button></div>
<div id="mdbody"></div>
</div>
</div>
</div></section>

<section id="reference"><div class="wrap">
<div class="section-head"><div><p class="kicker">Reference runs</p><h2>你不是从零开始</h2></div>
<p>{total} 道题中有 {with_ref} 道附有我们已完成的计算与模拟记录，成功和失败都摆出来。参照不代表最优解，它告诉你从哪里接着做、哪条路已经试过。</p></div>
<div class="split">
<div class="story"><p class="kicker">C08 · RNA 二级结构与假结</p><h3>能量最低的解，不一定是对的解</h3>
<p>在一个真实的 33 核苷酸适配体上，最低目标分的解确实能找到，但它比真实结构多出两对不存在的配对；真实结构也在可行空间里，得分却低得多。</p>
<p>问题出在能量模型本身，换更强的求解器也解决不了。这样的负结果同样写进参照，能帮后来者少走弯路。</p></div>
<ul class="facts">
<li>所有参照都在经典计算机上执行，不包含真机结果。</li>
<li>按项目当前记录，原应用目标完成数为 0，这些题目都还开放着；我们不声称量子优势。</li>
<li>每题标明输入来源和仍缺的数据。校准所需的外部文件按字节数和 SHA-256 核对。</li>
</ul>
</div>
</div></section>

<section id="join"><div class="wrap">
<div class="section-head"><div><p class="kicker">Contribute</p><h2>你的解法会去哪里</h2></div>
<p>想先聊思路，或觉得某道题的标准需要细化，直接开 issue。负结果和部分结果同样欢迎。</p></div>
<ol class="join">
<li><span class="num">01</span><h3>挑一道题</h3><p>第一次参与先挑热身题或就绪小任务。读它的 PROBLEM.md：五段题面、验收门限和现有参照都在里面。</p></li>
<li><span class="num">02</span><h3>建目录、写解法</h3><p>脚手架建好 <code>solutions/&lt;题号&gt;/&lt;名字&gt;-&lt;短名&gt;/</code>，自动预填方法族与公开输入信息，填写 SOLUTION.md 与 solution.json。</p></li>
<li><span class="num">03</span><h3>校验后开 PR</h3><p>重建展示页并在本地跑一遍校验器，附 DCO 签名（<code>Signed-off-by</code>）提交，CI 会自动复核。</p></li>
</ol>
<pre><code>python3 -I release/tools/new_solution.py B16 alice-shot-budget --author "王小明"
python3 -I release/tools/build_promo.py --out release/promo
python3 -I release/tools/build_showcase.py --out release/showcase
python3 -I release/tools/check_submissions.py --root .</code></pre>
<ol class="pipeline" aria-label="从提交到 skill">{pipeline}</ol>
<ul class="credit">
<li><b>记入参照。</b>被采纳的解法记入这道题的现有参照，后来的人从你停下的地方接着做。</li>
<li><b>署名进 skill。</b>同一类方法积累到足够多的采纳解法后提炼为 skill，署名全部来源解法的作者。</li>
<li><b>负结果同样算数。</b>一条在给定预算下走不通的路线，写清楚了，就是别人不必再走的弯路。</li>
<li><b>公开可复用。</b>题面与文档 CC BY 4.0，代码 Apache-2.0，任何人都能在你的工作上继续。</li>
</ul>
</div></section>
</main>

<footer class="closing"><div class="wrap">
<p class="kicker" style="color:var(--on-deep-muted)">Start here</p>
<h2>选一项任务，交出你的证据</h2>
<p class="lead">{total} 道题都还开放着。可以从一道热身题复现参照开始，认领一张就绪小任务卡，或者直接提交一份解法。</p>
<a class="btn" href="#problems">去题库{ARROW}</a>
<div class="fine">
<p>题面与文档采用 CC BY 4.0，代码采用 Apache-2.0，代码与文档提交需要 DCO 签名。英文参与指南见 <a href="{BLOB}/CONTRIBUTING.en.md" target="_blank" rel="noopener">CONTRIBUTING.en.md</a>，中文规范见 <a href="{BLOB}/CONTRIBUTING.md" target="_blank" rel="noopener">CONTRIBUTING.md</a>，图文机制展示见 <a href="{PAGES_SHOWCASE}" target="_blank" rel="noopener">Showcase</a>。</p>
<p>社区沉淀出的 skill 也会内置到晓梦 Agent，让更多研发团队可以直接调用。</p>
</div>
</div></footer>
{problem_template()}
<script type="application/json" id="data">{embed(problems)}</script>
<script type="application/json" id="domains">{embed(DOMAINS)}</script>
<script type="application/json" id="repo">{embed(REPO)}</script>
<script type="application/json" id="showcase-url">{embed(PAGES_SHOWCASE)}</script>
<script>{JS}</script>
{sidenav()}
<script>{SIDENAV_JS}</script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="仓库根目录（测试用）")
    parser.add_argument("--out", required=True)
    parser.add_argument("--check", action="store_true", help="只校验 <out>/index.html 是否与题库源同步，不写文件")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    out = Path(args.out).resolve()
    problems, stats = load_problems(root)
    rendered = page(problems, stats, release_version(root))
    target = out / "index.html"
    if args.check:
        if not target.is_file() or target.read_text(encoding="utf-8") != rendered:
            print(
                f"{target} 与题库源不同步，请运行 python3 -I release/tools/build_promo.py --out {args.out} 并提交结果",
                file=sys.stderr,
            )
            return 1
        print("展示页与题库源一致。")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
