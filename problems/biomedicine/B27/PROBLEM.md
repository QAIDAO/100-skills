<!-- 由 release/tools/build_problems.py 自同目录的 problem.json 与 BACKGROUND.md 生成，勿手改；改题请改这两个文件 -->

# B27 · 顺铂首次水合的电子势垒对相对论处理有多敏感？

> 开放题 · 生物医药 · 金属药物 / 活化反应 · 题面版本 v5 ·
> 起步难度：前沿（[分级说明](../../../starters/README.md#难度分级)） · 背景：量子化学 · 方法：QPE / VQE

## 生物医药 · 方法迁移

[Fault‐Tolerant Quantum Simulation of the Pauli‐Breit Hamiltonian for Ab Initio Hybrid Quantum‐Classical Molecular Design With Applications to Photodynamic Therapy](https://doi.org/10.1002/qua.70269)

Zak · International Journal of Quantum Chemistry · 2026-08-28 在线发表 · [作者版正文 · 第 2、5、23–24 页](https://arxiv.org/abs/2601.18898v1)

**论文结果**　Pauli–Breit 方案处理一体和二体自旋轨道耦合，并以光敏剂为应用示例，讨论有效算符与显式相互作用。具体分子的跃迁或速率尚需矩阵元和态密度。

**待检验的问题**　自旋相关哈密顿量已有算法成本分析，具体到铂配合物，仍需确认自旋轨道修正相对溶剂和轨道选择是否可分辨。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 顺铂 cis-[Pt(NH₃)₂Cl₂] 与一个水分子的首次配位交换 |
| 计算规模 | 一个中性顺铂与水的簇，沿两键长之差取 9 个构型。 |
| 可观测量 | Pt 配位交换的相对能曲线、离散势垒及自旋轨道修正 |
| 经典基线 | 同源积分小空间精确解及相对论多参考计算 |
| 量子方法的角色 | 在同一组几何上比较标量和含自旋轨道项的能量估计。 |
| 研发决策 | 决定后续更大溶剂簇能否先用标量相对论筛选，不以此预测临床疗效。 |

## 基准输入

建立中性 cis-[Pt(NH₃)₂Cl₂] 与一分子水的守恒簇，以 r(Pt–Cl离去)−r(Pt–O进入) 为坐标，在 −1.2 到 1.2 Å 每 0.3 Å 约束优化。两种计算共享相同几何、标量相对论基线和电子数。

**对照与留出测试**　端点确定 Pt 5d、离去与进入配体轨道的投影，内点留出。对比无自旋轨道项与加入该项的两套同源积分，分别用小空间精确解和量子估计算离散势垒。

### 可复核实验 · 部分输入

**派生输入**　顺铂和水的九点守恒刚性簇，Pt 用 LANL2DZ 及其 ECP。未含显式自旋轨道项与约束优化。

```bash
python -B starters/benchmarks B27 --check
```

| 核对量 | 公开值 | 绝对容差 |
|---|---:|---:|
| 中点相对能/kcal·mol⁻¹ | 18.1552605375605 | 2e-07 |
| 网格最高点坐标/Å | 1.2 | 2e-07 |

### 第二实现

通过 PySCF 在全九点分别按总自旋识别最低单重态，重算最高点。仅以空白观测表和随附数值输入执行，用于本地算法交叉核对，外部复现需另行验证。

```bash
python -B starters/benchmarks B27 --check --second
```

**下一项检验**　把同一离散峰附近的步长减半，再单独加入自旋轨道项。若网格误差已超过修正量，则无法区分两种相对论方案。

[环境与输入清单](../../../starters/benchmarks/README.md) · [提交独立复算或差异](../../../starters/benchmarks/REVIEW.md)

以上容差只检验指定计算能否复现。公开值可用于回算，应用判断另按下文验收标准执行。

### 原案例输入 · 自建

下表说明既有资料的来源。新增参数与留出划分以上文为准。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Blue moon ensemble simulation of aquation free energy profiles applied to mono and bifunctional platinum anticancer drugs（2020） | [原文](https://arxiv.org/abs/2003.01418) |
| 参考文献 R2 | Hydrolysis of cisplatin—a first-principles metadynamics study（2010） | [原文](https://dare.uva.nl/id/91cc4009-a213-4c93-9237-591c6ecebb50) |
| 参考文献 Q1 | Computational analysis of chemical reactions using a variational quantum eigensolver algorithm without specifying spin multiplicity（2023） | [原文](https://arxiv.org/abs/2303.05065) |

**原案例的限制**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源以及能推翻或缩小原结论的证据。

- **目标精度**　九点相对能误差均 ≤0.5 kcal/mol。只有两方案势垒差超过电子求解与加密网格的联合误差才认为该修正可分辨。
- **物理与收敛检验**　记录基组、有效芯势及自旋轨道项来源，排除双计数。含自旋轨道时按双群或态重叠跟踪，不强制 S² 守恒。单水簇不给溶液寿命。
- **资源账本**　按相同目标精度列两种哈密顿量的项数、分解秩、逻辑位、制态概率和受控演化总次数。单列经典约束优化。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告Pt 配位交换的相对能曲线、离散势垒及自旋轨道修正，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同源积分小空间精确解及相对论多参考计算，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　决定后续更大溶剂簇能否先用标量相对论筛选，不以此预测临床疗效。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 现有参照

原案例没有独立的数值参照报告。请把校准模型与完整应用的结果分开。

### 原案例说明

以下保留早期研究背景和当时的资料状态。新增问题的输入、证据与验收要求以上文为准。

### B27 · 铂、钌类金属药物：水合活化与配体交换的势垒排序

> 第三轮补题（2026-10-14）：仅文献整理的开放题，本项目没有对本题执行任何计算。来自原问题单 B14。

#### 研发决策与价值

判断电子相关校正是否改变水合与配体交换的势垒排序，从而影响对新铂、钌类候选药活化速率的预判。

#### 模型与可观测量

- 研究体系：顺铂 cis-[Pt(NH₃)₂Cl₂] 的逐步水合（氯离子被水取代）及与 DNA 鸟嘌呤 N7 的配体交换；可扩展到 Ru(III) 前药的还原活化
- 可观测量：各水合步骤的活化自由能与反应自由能、水合产物 pKa、配体交换势垒排序
- 规模：单金属中心加 2–4 个配体的簇模型，外加显式第一溶剂层；活性空间规模待经典预筛确定

#### 量子—经典工作流（建议，未运行）

在过渡态附近截取 Pt 中心活性空间，用 VQE/SQD 或未来的 QPE 求同一几何下的电子能修正；溶剂、构象采样与自由能留在经典端（提案）

#### 强经典基线

隐式溶剂 DFT 静态势垒；第一性原理分子动力学加元动力学或 Blue Moon 热力学积分的自由能曲线；小模型上的 CC 层级与多参考方法校验

#### 已有文献与证据边界

经典侧：Blue Moon 热力学积分（PBE、63 个显式水分子、310 K）给出顺铂第一步水合 ΔG‡ = 25.3 ± 0.4 kcal/mol，实验共识约 23–24 kcal/mol；该文结论称势垒精度约 1 kcal/mol，正文又说精度不足以讨论 1 kcal/mol 以下的差异，两处表述不一致。元动力学研究给出两步水合的自由能景观。量子侧只检得用 VQE 处理 Pt–CO 键离解的方法研究：CAS(2e,2o)、2 个量子比特，真机只算两个键长，与同活性空间 CASCI 相差在 ±2 kcal/mol 内，未达化学精度，也不含自旋轨道耦合。2026-10-14 检索未见针对该具体体系的量子计算研究（检索不穷尽）。

局限：氯离子离解离不开溶剂化，量子活性空间只能提供电子能修正；Pt 的相对论效应要一致处理；细胞摄取、分布与毒性不是电子结构的直接输出。

#### 与已有题目的区别

最接近的现有题目：B16、B08、M19。对象是金属药物的水合与配体交换；B16 是有机前药断键，B08 是共价抑制剂，M19 是钼钳形配合物固氮。

#### 可执行试点（建议，未运行）

先在同一簇模型上建立 DFT、CC 与多参考方法的势垒对照，确认相关校正是否超过 1 kcal/mol 量级，再决定是否值得引入量子求解器。

#### 文献与读取范围

- R1 [Blue moon ensemble simulation of aquation free energy profiles applied to mono and bifunctional platinum anticancer drugs](https://arxiv.org/abs/2003.01418)（2020），预印本；读取范围：full_text。PBE/DZP、63 个水分子、310 K：顺铂 ΔG‡=25.3±0.4 kcal/mol（实验约 23–24），单功能衍生物低约 1 kcal/mol；Pt 作氢键受体的「逆水合」是到达过渡态的前提；精度表述前后不一致（结论称约 1 kcal/mol，正文称不足以讨论 1 kcal/mol 以下差异）。
- R2 [Hydrolysis of cisplatin—a first-principles metadynamics study](https://dare.uva.nl/id/91cc4009-a213-4c93-9237-591c6ecebb50)（2010），期刊论文；PCCP 12, 10348；读取范围：search_excerpt。Car–Parrinello 分子动力学加元动力学的顺铂两步水合自由能景观（仓库无开放全文）。
- Q1 [Computational analysis of chemical reactions using a variational quantum eigensolver algorithm without specifying spin multiplicity](https://arxiv.org/abs/2303.05065)（2023），预印本；期刊版 ACS Omega 8(22) 19917；读取范围：full_text。PtCO 的 VQE：CAS(2e,2o)、2 个量子比特、4 参数拟设；ibm_canberra 只算 1.846 Å 与 3.0 Å 两点，与 CASCI 相差在 ±0.003 Ha（约 ±2 kcal/mol）内；〈S²〉 可清楚区分单重态与三重态；不含自旋轨道耦合。方法先例，不是顺铂。

读取范围：full_text 表示已取得全文并逐条核对本题引用的论断；abstract 表示只读到摘要或仓库页；search_excerpt 表示只读到检索摘录（付费、人机验证或无法连接）。2026-10-14 完成全文核对，修正记录见题目说明。

## 如何提交

按 [CONTRIBUTING.md](../../../CONTRIBUTING.md) 把解法放在 `solutions/B27/<你的名字>-<短名>/`，格式见 [解法模板](../../../solutions/_template/SOLUTION.md)。被采纳的解法会按 [沉淀规则](../../../skills/README.md) 提炼为可复用的 skill。
