<!-- 由 release/tools/build_problems.py 自同目录的 problem.json 与 BACKGROUND.md 生成，勿手改；改题请改这两个文件 -->

# B28 · 维生素 B12 的 Co–C 键拉长时，小子空间会漏掉哪支自由基态？

> 开放题 · 生物医药 · 金属辅因子 / 自由基酶 · 题面版本 v4 ·
> 起步难度：前沿（[分级说明](../../../starters/README.md#难度分级)） · 背景：量子化学 · 方法：SQD

## 生物医药 · 方法迁移

[Compact and Accurate Quantum-Centric Excited-State Simulations via Perturbative Configuration Selection: Closed- and Open-Shell Molecular Benchmarks](https://doi.org/10.1021/acs.jctc.6c01125)

Ham 等 · Journal of Chemical Theory and Computation · 2026-11-24 在线发表 · [出版摘要与补充材料 · 补充材料第 12 页，表 S2](https://doi.org/10.1021/acs.jctc.6c01125.s001)

**论文结果**　作者用多态二阶微扰筛选压缩激发态 SQD 子空间。在包含 LiO₂ 的五组分子测试中，个别拉伸几何误差仍较大。

**待检验的问题**　面向多个激发根的压缩在拉伸几何仍会失准。对钴胺素，最低能量看似平滑也可能掩盖自由基态身份的突然变化。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 甲基钴胺素 Co–C 均裂的截短模型 |
| 计算规模 | 一个截短簇，在平衡距离及其外侧取 6 个 Co–C 键长。 |
| 可观测量 | 单三重能差、断键轨道自然占据和交叉位置 |
| 经典基线 | 同维经典选态 CI 与同空间 CASCI |
| 量子方法的角色 | 对多个根共享的 SQD 子空间做微扰扩展并跟踪态身份。 |
| 研发决策 | 判断哪段距离必须把多个电子态一起选入，不把 Co–C 模型直接搬到自由基 SAM 的 S–C 反应。 |

## 基准输入

固定一个甲基钴胺素截短模型，公开下轴配体、封端、总电荷和几何。以平衡距离 R₀ 为原点，沿 Co–C 轴移动甲基 0、0.2、0.4、0.6、0.8、1.0 Å。共同空间至少覆盖 σ、σ* 与相关 Co 3d 轨道。

**对照与留出测试**　用前两点选子空间阈值，其余四点比较量子采样加微扰扩展、等维经典选态 CI 和同空间 CASCI。至少跟踪两根单重态与最低三重态。

### 可复核实验 · 部分输入

**合成对照**　先用双中心模型检查占据和交叉。另给出 1BMT 派生的六点甲基钴配合物坐标及 8e7o 积分。晶体起点未经孤立簇平衡优化，仍需扩大空间和对照真实几何。

```bash
python -B starters/benchmarks B28 --check
```

| 核对量 | 公开值 | 绝对容差 |
|---|---:|---:|
| 起点能隙/eV | 0.556353601952805 | 2e-07 |
| 末点第一自然占据 | 1.08471010491784 | 2e-07 |

### 扩展实验 · 只取两个目标自旋的低根，会漏掉什么？

**计算数据来源**　[PDB 1BMT · A 链甲基钴胺素，派生截簇](https://www.rcsb.org/structure/1BMT)

**新增检验**　从晶体给出的 Co–C 距离起，每隔 0.2 Å 刚性移动甲基。对 8e7o 中最低 48 根分别检查 S²、两个低单重态与最低三重态的自然占据，并检验相邻轨道空间。

**本地 CPU 结果**　六个点中最低态的 S² 都是 6。末点只取 28 根会漏掉第二个单重态。拉长至 0.4 Å 时，与上一点的最小重叠奇异值约为 0.379。该固定投影不能证明真实断键时的自旋序。

```bash
python -B starters/benchmarks B28 --check --challenge
```

| 核对量 | 公开值 | 绝对容差 |
|---|---:|---:|
| 起点最低态自旋平方 | 6.00000000000003 | 2e-07 |
| 第二步最小奇异值 | 0.3791137156354 | 2e-07 |
| 末点三重态减单重态/eV | -1.49924132342769 | 2e-07 |
| 末点单重态相对最低态/eV | 4.71698556364346 | 2e-07 |

**下一项检验**　按能量与按自然占据分别截断，在交叉前后记录首次丢失近半占轨道的位置。把能隙保号与轨道保留分开判断。

[环境与输入清单](../../../starters/benchmarks/README.md) · [提交独立复算或差异](../../../starters/benchmarks/REVIEW.md)

以上容差只检验指定计算能否复现。公开值可用于回算，应用判断另按下文验收标准执行。

### 原案例输入 · 自建

下表说明既有资料的来源。新增参数与留出划分以上文为准。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Theoretical prediction of the Co–C bond strength in cobalamins（2003） | [原文](https://lup.lub.lu.se/record/128729) |
| 参考文献 R2 | Computational study on the difference between the Co–C bond dissociation energy in methylcobalamin and adenosylcobalamin（2005） | [原文](https://iciq.org/research/publication/computational-study-on-the-difference-between-the-co-c-bond-dissociation-energy-in-methylcobalamin-and-adenosylcobalamin) |
| 参考文献 Q1 | Reliably assessing the electronic structure of cytochrome P450 on today's classical computers and tomorrow's quantum computers（2022） | [原文](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9499570/) |

**原案例的限制**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源以及能推翻或缩小原结论的证据。

- **目标精度**　留出单三重能隙最大误差 ≤0.05 eV，断键轨道自然占据数误差 ≤0.05。若发生交叉，预测应落在参照同一个 0.2 Å 区间。
- **物理与收敛检验**　检查轨道连续性、总自旋和两片段局域自旋。无法稳定分开近简并根时比较子空间投影。有限扫描不当作渐近解离能。
- **资源账本**　每个距离固定同一构型上限，计入多根候选生成、样本恢复与矩阵乘法。记录各态实际共享的构型比例。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告单三重能差、断键轨道自然占据和交叉位置，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同维经典选态 CI 与同空间 CASCI，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断哪段距离必须把多个电子态一起选入，不把 Co–C 模型直接搬到自由基 SAM 的 S–C 反应。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 现有参照

原案例没有独立的数值参照报告。请把校准模型与完整应用的结果分开。

### 原案例说明

以下保留早期研究背景和当时的资料状态。新增问题的输入、证据与验收要求以上文为准。

### B28 · 维生素 B12 与自由基 SAM 酶：Co–C 断键与自由基态序

> 第三轮补题（2026-10-14）：仅文献整理的开放题，本项目没有对本题执行任何计算。来自原问题单 B06。

#### 研发决策与价值

判断甲基钴胺素与腺苷钴胺素断键差异、以及自由基 SAM 断键选择性，是否来自强相关电子结构，从而决定是否值得投入高精度计算。

#### 模型与可观测量

- 研究体系：甲基钴胺素与腺苷钴胺素的 Co–C 键均裂，以及自由基 SAM 酶中 [4Fe–4S] 簇驱动的 S–C 断键
- 可观测量：Co–C 与 S–C 断键能垒、键离解能差、自由基产物的自旋态序
- 规模：Co 卟啉类咕啉环加轴向配体的截断模型；Fe–S 簇为多金属中心，活性空间预计远超精确对角化范围

#### 量子—经典工作流（建议，未运行）

对 Co 中心或 Fe–S 簇的断键活性空间做嵌入，再用 QPE/qubitization（远期）或小规模 VQE/SQD（近期）求势垒电子能；构象门控与反应网络留在经典端（提案）

#### 强经典基线

DFT（BP86 与 B3LYP 对 Co–C 键强的系统偏差）、IMOMM/QM/MM 加溶剂模型；CASSCF/CASPT2、NEVPT2、DMRG、选定 CI

#### 已有文献与证据边界

经典侧：甲基钴胺素 Co–C 键离解能实验值 155 ± 13 kJ/mol，B3LYP 只给 91–117 kJ/mol；基组、相对论、溶剂、零点能与热校正都解释不了这一差距，BP86 与 MP2 给出 135–139 kJ/mol，两类泛函相差约 55 kJ/mol，且这一偏差在四吡咯类金属–碳键中普遍存在；腺苷钴胺素键能更低的实验趋势计算未能重现。IMOMM 研究指出溶液中的趋势需要溶剂效应。量子侧仅有同类金属酶活性空间的资源估计先例（P450）。2026-10-14 检索未见针对该具体体系的量子计算研究（检索不穷尽）。

局限：不同泛函给出的 Co–C 键能相差可达约 55 kJ/mol，经典参照本身需要先收敛；完整反应网络和构象门控仍须经典计算。

#### 与已有题目的区别

最接近的现有题目：B04、B01、B25。核心是 Co–C 与 S–C 断键及自由基态序；B04 是铁硫簇电子传递，B01 是固氮酶，B25 是单铁氢化酶。

#### 可执行试点（建议，未运行）

先在同一截断模型上比较 DFT、NEVPT2 与 DMRG 的 Co–C 离解能，确认多参考特征的强弱，再划定量子求解的活性空间。

#### 文献与读取范围

- R1 [Theoretical prediction of the Co–C bond strength in cobalamins](https://lup.lub.lu.se/record/128729)（2003），期刊论文；J Phys Chem A 107, 7539；Lund 大学仓库 post-print；读取范围：full_text。MeCbl Co–C 键能实验 155±13 kJ/mol，B3LYP 91–117，各项校正都解释不了；BP86/MP2 给 135–139；B3LYP 比 BP86 低约 55 kJ/mol，归因于 HF 交换与 LYP，对 Co/Fe/Ni 四吡咯普遍成立。
- R2 [Computational study on the difference between the Co–C bond dissociation energy in methylcobalamin and adenosylcobalamin](https://iciq.org/research/publication/computational-study-on-the-difference-between-the-co-c-bond-dissociation-energy-in-methylcobalamin-and-adenosylcobalamin)（2005），期刊论文；J Biol Inorg Chem 10, 509；读取范围：search_excerpt。IMOMM 计算两种钴胺素的 Co–C 键离解能，指出需要溶剂效应才能重现溶液中的趋势（无开放全文）。
- Q1 [Reliably assessing the electronic structure of cytochrome P450 on today's classical computers and tomorrow's quantum computers](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9499570/)（2022），期刊论文；PNAS 119(38) e2203533119；读取 arXiv 2202.01244 全文；读取范围：full_text。CYP3A4 衍生模型：41 轨道 DMRG 给出 Cpd I 二重态比四重态仅低 0.02 kcal/mol，CCSD(T) 在多参考特征强的二重态上偏离 DMRG；最大 58 轨道活性空间的相位估计在 0.1% 物理错误率下约需 460 万物理比特、73 小时。方法先例，不是本题体系。

读取范围：full_text 表示已取得全文并逐条核对本题引用的论断；abstract 表示只读到摘要或仓库页；search_excerpt 表示只读到检索摘录（付费、人机验证或无法连接）。2026-10-14 完成全文核对，修正记录见题目说明。

## 如何提交

按 [CONTRIBUTING.md](../../../CONTRIBUTING.md) 把解法放在 `solutions/B28/<你的名字>-<短名>/`，格式见 [解法模板](../../../solutions/_template/SOLUTION.md)。被采纳的解法会按 [沉淀规则](../../../skills/README.md) 提炼为可复用的 skill。
