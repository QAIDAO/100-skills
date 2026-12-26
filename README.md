# Quantum Frontiers · 量子计算应用开放研究平台

以真实科学问题为牵引、以可复核计算实验为核心。100 道开放题都要求给出可复查的数值、经典对照、误差和成本。可以提交解法，也欢迎用反例指出某种算法在哪些条件下失效。经非作者独立复现并采纳的解法会逐步沉淀为可复用的 skills。

**[从新论文选题](problems/RESEARCH.md)** · [材料计算](problems/RESEARCH.md#材料计算) · [生物医药](problems/RESEARCH.md#生物医药) · [论文与题号](problems/RESEARCH.md#论文与题号) · [本地校准](starters/benchmarks/README.md) · [全部 100 题](problems/INDEX.md)

本期选取 2026-08-25 至 2026-12-25 正式在线发表的 48 篇论文，形成 97 道研究题。其中 10 道在同类模型或数据上继续追问，87 道把方法迁移到新问题。题面区分论文已报告的结果、题库提出的检验和仍缺的证据。按应用分为材料计算 59 题、生物医药 38 题，保留原有四个目录和题号。

| 想检验什么 | 可以先做的计算 | 下一步用什么判断 |
|---|---|---|
| [M04 · 能否识别正极氧 K 边的弱预峰](problems/applied-materials/M04/PROBLEM.md) | 在同一读出预算下比较均匀和指数时间采样 | 先看无峰时的误报率，再看弱峰检出率 |
| [B32 · 双铜模型的能量达标是否足够](problems/biomedicine/B32/PROBLEM.md) | 控制三重态混入量，分开计算能量和铜位点关联偏差 | 找到能量通过、关联失败的条件 |
| [C17 · 低频振动会不会改变药物晶型的排序](problems/extensions/C17/PROBLEM.md) | 用双模合成谱逐级检查配分函数的截断 | 材料结论还需真实晶胞的电子能、声子与尺寸误差 |

> **第一次来，从 C07 开始。** [浏览器试跑或本地安装](starters/FIRST-30-MIN.md) · [交报告或报错](https://github.com/QAIDAO/100-skills/issues/new?template=reproduction.yml) · [无账号模板](starters/REPORT.md)
>
> 四周主题挑战筹备中，常设开放题可随时参与。无需先 fork。Codespaces 需要 GitHub 账号，请先确认个人额度。

## 同样的计算预算，结论还成立吗？

按时间选一项，预计投入包含读题和交付，首次下载另计。个人和团队均可参加。

| 任务 | 交什么 | 谁来核对 |
|---|---|---|
| [L0 · C07 热身](milestones/C07-M02.md) · 约 10 分钟 | 一行读数和解释，跑不通可报错 | 入门助教 |
| [L1 · C07 独立复现](milestones/C07-M03.md) · 约 30 分钟 | 指定解法完整记录和脱敏日志 | 开放量子系统审核者 |
| [L2 · B16 测量分配](milestones/B16-M02.md) · 半天至一天 | 复核先导代价或做新比较 | 量子算法审核者 |
| [L3 · B22 双态能隙](milestones/B22-M01.md) · 一至两周 | 同预算迁移、误差和边界 | 量子化学与测量算法审核者 |

[待复现清单](solutions/REPRODUCE.md) · [四周安排与开放条件](milestones/PILOT.md) · [评分与署名](CONTRIBUTING.md#主题挑战与评审) · [评审回执与申诉](milestones/REVIEW.md)

## [Quantum Frontiers 互动题库](https://qaidao.github.io/100-skills/frontiers/)

浏览题面和计算参照、检查解法、参加讨论与悬赏。互动平台独立运行，账户及提交记录保存在平台。正式科研采纳仍以本仓库的独立复现与审核记录为准。

## 双展示页（在线预览与检索）

[![100 道开放题展示页首屏：左侧标题与研究漏斗统计，右侧 10×10 题板](release/promo/preview.png)](release/promo/index.html)

1. **双栏开放题库主页（[`release/promo/index.html`](release/promo/index.html) · 在线：[qaidao.github.io/100-skills](https://qaidao.github.io/100-skills/)）**：
   - 100 道题按领域排成 10×10 题板（绿点标出 5 道热身题，白方点标出已有示例解法的题目，绿底标出有采纳解法的题目），首屏展示「开放题 → 参照记录 → 可运行 Starters → 示例解法 → 就绪小任务 → 已沉淀 Skills」完整研究漏斗。
   - 按应用方向或论文关系选题，再按量子方法、学科背景与难度筛选。可用论文 DOI 或关键词搜索，选「本地校准」查看复算命令。原有 4 个领域、8 类量子方法族、热身程序、示例解法、公开输入与历史参照仍可组合检索。支持亮暗主题切换与 `#p-<题号>` 深链直达。
   - 自包含单文件 HTML，下载到本地也可直接用浏览器打开；配套文字版见 [release/promo/发布稿.md](release/promo/发布稿.md)。
2. **科学能力与机制图谱展示页（[`release/showcase/index.html`](release/showcase/index.html) · 在线：[qaidao.github.io/100-skills/showcase/](https://qaidao.github.io/100-skills/showcase/)）**：
   - 提供 100 道题的教学/概念机制图卡片（171 张外置 SVG 位于 `release/showcase/visuals/`）、三条核心科学能力路线、四大领域入口、M01 实证边界图表及深浅色切换，支持 `#case-<题号>` 深链打开案例弹窗；说明见 [release/showcase/README.md](release/showcase/README.md)。

`main` 分支上的展示页更新时，[pages 工作流](.github/workflows/pages.yml) 会对两个展示页先执行多视口 Playwright 浏览器检查，全部通过后同步部署至 GitHub Pages。

## 仓库目录导览

| 目录 / 文件 | 内容与职责 |
|---|---|
| [`problems/`](problems/INDEX.md) | 公开单一权威题库源（`problem.json`、`BACKGROUND.md`、`REFERENCE.md`、`*.svg`）及自动生成的 `PROBLEM.md` 与各级 `INDEX.md` |
| [`starters/`](starters/README.md) | 入门轨道：5 道热身题（`B14`、`B16`、`B22`、`C07`、`F16`）全部配有笔记本 CPU 可一键复现参照数字的 `run.py` |
| [`milestones/`](milestones/README.md) | 可单独认领、独立验收的研究小任务卡（现有 10 张 `ready` 任务卡：`B16-M01/M02`、`B14-M01`、`B22-M01`、`C07-M01/M02/M03`、`B32-M01`、`M01-M01`、`M17-M01`） |
| [`solutions/`](solutions/README.md) | 社区与维护者提交的可复现解法（含正面基准与严谨负结果审计，共 6 份标杆示例解法）、标准模板 `_template/` 与新人首选贡献 [独立复现指南](solutions/REPRODUCE.md) |
| [`skills/`](skills/README.md) | 从至少 2 份同方法族已采纳（`accepted`）解法中提炼的可复用科学计算 Skill 与标准模板 [`_template/SKILL.md`](skills/_template/SKILL.md) |
| [`release/`](release/showcase/README.md) | 确定性构建与校验工具链（`release/tools/`）、统计汇总 `release/stats.json`、宣发页 `release/promo/` 与图文页 `release/showcase/` |
| [`mise.toml`](mise.toml) | 标准任务入口（`mise run check`、`mise run build`、`mise run selftest`、`mise run starters`、`mise run verify-web`） |
| [`CITATION.cff`](CITATION.cff) | 学术引用元数据 |

## 每道题都拆解清楚

| 环节 | 回答什么 |
|---|---|
| 研究体系 | 要算的到底是哪个分子、材料、模型或数据集 |
| 可观测量 | 用什么数值回答问题：能垒、谱峰、S 矩阵、转移速率…… |
| 经典基线 | 同一问题上 DFT、CCSD(T)、DMRG、AFQMC、精确 Liouvillian、MILP 等经典方法能做到哪里 |
| 量子方法的角色 | QPE、VQE、SQD、动力学/模拟、退火、振幅估计、QLSA、量子嵌入放在哪一步 |
| 研发决策 | 结果最终支撑哪一个判断 |

100 道题都给出五条验收标准、结构化的 `acceptance_gates` 和原案例输入状态。75 题附有历史参照报告，包含失败的检验。97 道研究题均提供[离线 CPU 实验](starters/benchmarks/README.md)，其中 68 道备齐固定模型输入，29 道提供部分输入。[扩展实验](problems/RESEARCH.md#扩展实验)覆盖 62 题，46 题另含原文对照，按 DOI 去重涉及 44 篇。41 题提供第二套实现，欢迎[提交独立复算或差异](starters/benchmarks/REVIEW.md)。本地核对通过只说明指定的计算相符，完整应用仍需独立评测。

代表案例：

- [M01 Ru–Triphos 催化 CO₂ 制甲醇](problems/applied-materials/M01/PROBLEM.md)：关键中间体与过渡态的相对电子能和能垒，经典端为 DFT、CCSD(T) 与 DMRG，量子端为双因子化哈密顿量结合 qubitization/QPE 逻辑资源估算。
- [B32 血蓝蛋白 Cu₂O₂](problems/biomedicine/B32/PROBLEM.md)：双铜氧桥的 Anderson 杂质模型，论文附录公开了 6、8、14 比特哈密顿量；以精确对角化为真值检验 VQE 总能与杂质自旋关联对噪声和排布的差异敏感度。
- [F16 态到态反应散射](problems/model-dynamics/F16/PROBLEM.md)：H + H₂ 在 LSTH 势能面上的波包关联、复数 S 矩阵与通道分支，区分时间步离散误差与有限时间窗截断。

## 题库分布

| 领域 | 目录 | 题数 | 有历史参照报告 |
|---|---|---:|---:|
| 生物医药 | [problems/biomedicine](problems/biomedicine/INDEX.md) | 31 | 24 |
| 应用材料 | [problems/applied-materials](problems/applied-materials/INDEX.md) | 30 | 22 |
| 材料模型与动力学 | [problems/model-dynamics](problems/model-dynamics/INDEX.md) | 23 | 17 |
| 交叉方向与算法 | [problems/extensions](problems/extensions/INDEX.md) | 16 | 12 |

## 怎么参与

第一次参与可先读 [第一个 30 分钟](starters/FIRST-30-MIN.md)：云端环境跑通一道热身题，然后用一条命令 [独立复现一份示例解法](solutions/REPRODUCE.md)。热身、故障和独立复现都可交 Issue。想深入的话，从 [入门轨道](starters/README.md) 的 5 道热身题（`B14`、`B16`、`B22`、`C07`、`F16`）开始，每道都已配齐一键复现脚本。例如在 Python 3.12 环境中：

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r starters/requirements.txt
python -B starters/B16/run.py
```

几十秒内即可自动下载公开输入、核验 SHA-256 哈希，并逐项复现参照数字（也可运行 `mise run starters` 跑完全部 5 道热身题，首次使用 mise 须先在仓库根目录执行 `mise trust`）。之后：

1. 从 starter 的「下一步」或 [milestones/](milestones/README.md) 的 `ready` 小任务卡中挑一个方向，或任选一道开放题阅读 `PROBLEM.md`；
2. 用 `python3 -I release/tools/new_solution.py <题号> <你的名字>-<短名> --author "署名"` 建好解法目录（自动映射受控量子方法族并预填公开输入信息），按 [CONTRIBUTING.md](CONTRIBUTING.md) 填写；
3. 运行 `python3 -I release/tools/check_submissions.py --root .`，按提示重建展示页（安装 `mise` 时直接运行 `mise run build && mise run check`），连同 `release/` 的改动附 DCO 签名开 PR。

参考标杆解法见 [solutions/README.md](solutions/README.md)（共 6 份：[B16 测量预算](solutions/B16/qaidao-vqe-shot-budget/SOLUTION.md)、[B16 自适应分配](solutions/B16/qaidao-adaptive-shot-allocation/SOLUTION.md)、[M01 双因子化 QPE 资源账本](solutions/M01/qaidao-df-qpe-resource/SOLUTION.md)、[M17 两级活性空间负结果审计](solutions/M17/qaidao-two-level-audit/SOLUTION.md)、[B32 双铜氧桥自旋关联基准](solutions/B32/qaidao-cu2o2-ed-vqe-spin/SOLUTION.md) 与 [C07 开放通道读出对照](solutions/C07/qaidao-kraus-step-vs-eigenreadout/SOLUTION.md)）。

解法经过格式校验、非作者独立复现、采纳三步。同一方法族积累至少 2 份已采纳解法，覆盖多题或独立输入，记录失败边界并通过留出验证后，按 [skills/README.md](skills/README.md) 提炼为可复用的 skill，并由 `check_submissions.py` 自动核验沉淀资格，署名全部来源作者。

## 证据口径与许可

- 现有参照全部来自经典计算机上的计算与模拟，不包含真机结果，也不声称量子优势；按项目当前记录，原应用目标完成数为 0。
- 大型第三方原始文件由使用者按需取得。校准程序核对长度与 SHA-256。M06 随附从 [CC0 原包](https://doi.org/10.26165/JUELICH-DATA/VEHDXR)提取的两组整数系数，来源及单位列在[数据说明](starters/benchmarks/README.md#输入与来源)。生成题面和网页无需网络。
- 题面、图示和文档采用 CC BY 4.0（[LICENSE-CONTENT](LICENSE-CONTENT)）；代码采用 Apache-2.0（[LICENSE](LICENSE)）。引用方式见 [CITATION.cff](CITATION.cff)，贡献须附 DCO 签名。

## 维护者常用命令

仓库提供 [`mise.toml`](mise.toml) 统一封装构建与检查入口（无 `mise` 时也可直接运行其中的 Python / Node 命令）：

```bash
mise run build       # 从公开源重新生成 PROBLEM.md、INDEX.md、stats.json、promo 与 showcase
mise run check       # 只读校验全部生成物同步、解法/skill 合规与工具链自测
mise run verify-web  # Playwright 多视口与亮/暗主题渲染检查
mise run starters    # 运行全部 5 道热身题 starter
mise run calibrations  # 校验研究题的控制算例，默认离线
```

首屏预览图 `release/promo/preview.png` 与 `release/showcase/preview.png` 在视觉版式变化后重新截取，再运行 `build_showcase.py --out release/showcase` 更新 `manifest.json` 哈希。

## English

Browse the [research index](problems/RESEARCH.md) by application or DOI. The 97 research tasks distinguish published results from proposed tests. The [CPU controls](starters/benchmarks/README.md) cover all 97 research tasks at the stated scale, with 62 additional stress tests. A second implementation covers 41 problems. [Compare measurements](starters/benchmarks/REVIEW.md) using a versioned JSON form. Their outputs do not establish hardware performance or application-level accuracy.

**100-skills** publishes 100 open research problems in quantum and scientific computing across biomedicine (31), applied materials (30), strongly correlated models & dynamics (23), and cross-cutting algorithms (16), tagged across 8 controlled quantum method families (`qpe`, `vqe`, `sqd`, `dynamics`, `annealing`, `amplitude-estimation`, `qlsa`, `embedding`). All 5 warmup problems (`B14`, `B16`, `B22`, `C07`, `F16`) ship with laptop-runnable CPU starters under [`starters/`](starters/README.md), alongside scoped [`milestones/`](milestones/README.md) and 6 reproducible reference [`solutions/`](solutions/README.md) (including rigorous negative results). **New here?** Follow [the first 30 minutes](starters/FIRST-30-MIN.md) (Chinese): open a ready-made [GitHub Codespace](https://codespaces.new/QAIDAO/100-skills?quickstart=1), run a starter in seconds, then submit an Issue or optionally a signed PR for an independent check ([solutions/REPRODUCE.md](solutions/REPRODUCE.md)). Browse online at [qaidao.github.io/100-skills](https://qaidao.github.io/100-skills/) and [qaidao.github.io/100-skills/showcase/](https://qaidao.github.io/100-skills/showcase/). Contributions are welcome—see [CONTRIBUTING.en.md](CONTRIBUTING.en.md) and [CITATION.cff](CITATION.cff). Content is CC BY 4.0; code is Apache-2.0.
