<!-- 由 release/tools/build_problems.py 自同目录的 problem.json 与 BACKGROUND.md 生成，勿手改；改题请改这两个文件 -->

# B27 · 铂、钌类金属药物：水合活化与配体交换的势垒排序

> 开放题 · 生物医药 · 金属药物 / 活化反应 · 题面版本 v3
> 难度：前沿（[分级说明](../../../starters/README.md#难度分级)） · 背景：量子化学 · 方法：QPE / VQE / SQD

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 顺铂 cis-[Pt(NH₃)₂Cl₂] 的逐步水合（氯离子被水取代）及与 DNA 鸟嘌呤 N7 的配体交换；可扩展到 Ru(III) 前药的还原活化 |
| 可观测量 | 各水合步骤的活化自由能与反应自由能、水合产物 pKa、配体交换势垒排序 |
| 经典基线 | 隐式溶剂DFT静态势垒与AIMD元动力学/Blue Moon热力学积分自由能曲线；在同一Pt/Ru截断活性空间哈密顿量上，必须对照CCSD(T)、收敛DMRG、选态CI（SCI）或AFQMC以及NEVPT2/CASPT2强关联基线 |
| 量子方法的角色 | 在过渡态附近截取 Pt 中心活性空间，用 VQE/SQD 或未来的 QPE 求同一几何下的电子能修正；溶剂、构象采样与自由能留在经典端（提案） |
| 研发决策 | 判断电子相关校正是否改变水合与配体交换的势垒排序，从而影响对新铂、钌类候选药活化速率的预判。 |

## 基准输入

原文输入没有公开，也没有可直接运行的替代输入，解法需要自建模型并写明来源与哈希。下表只列出已知的公开材料。「原文」指作者或原论文公开的材料，「参照」指本项目参照运行自行冻结的选择。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Blue moon ensemble simulation of aquation free energy profiles applied to mono and bifunctional platinum anticancer drugs（2020） | [原文](https://arxiv.org/abs/2003.01418) |
| 参考文献 R2 | Hydrolysis of cisplatin—a first-principles metadynamics study（2010） | [原文](https://dare.uva.nl/id/91cc4009-a213-4c93-9237-591c6ecebb50) |
| 参考文献 Q1 | Computational analysis of chemical reactions using a variational quantum eigensolver algorithm without specifying spin multiplicity（2023） | [原文](https://arxiv.org/abs/2303.05065) |

**尚未公开或需注意：**本题尚无本项目数值执行记录，原文也未随文公开可直接运行的机读输入包；解法需依据上述文献自建模型或参数，并在提交中写明来源与 SHA-256 哈希。

## 什么算解

一份解法满足以下五点即可提交审核。负结果同样接受，只要过程可复现、结论有依据。

1. **模型对应**：说明所用模型或数据如何对应「顺铂 cis-[Pt(NH₃)₂Cl₂] 的逐步水合（氯离子被水取代）及与 DNA 鸟嘌呤 N7 的配体交换；可扩展到 Ru(III) 前药的还原活化」，列出简化与近似。
2. **可观测量**：报告「各水合步骤的活化自由能与反应自由能、水合产物 pKa、配体交换势垒排序」，附单位与不确定度。
3. **经典对照**：在同一模型或数据上，与「隐式溶剂DFT静态势垒与AIMD元动力学/Blue Moon热力学积分自由能曲线；在同一Pt/Ru截断活性空间哈密顿量上，必须对照CCSD(T)、收敛DMRG、选态CI（SCI）或AFQMC以及NEVPT2/CASPT2强关联基线」中至少一种方法比较。
4. **可复现**：提供代码、环境、随机种子、输入来源与哈希，以及计算资源和成本；用到 QPU 时注明设备与 shots。
5. **研发决策**：说明结果能否支撑「判断电子相关校正是否改变水合与配体交换的势垒排序，从而影响对新铂、钌类候选药活化速率的预判。」，以及还缺什么证据。

本题的细化标准欢迎在 issue 中讨论；被采纳的讨论结论会写入后续版本。

## 现有参照

本题暂无本项目的数值执行记录，下面只有文献整理。

### 原案例说明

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
