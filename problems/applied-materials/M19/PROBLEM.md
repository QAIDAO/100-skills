<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# M19 · 钼配合物生成氰酸根时，哪个驻点的自旋选择会改变反应能？

> 应用材料 · 工业均相催化 · v6 · 进阶 · 量子化学 · QPE

## 材料计算 · 方法迁移

[Enabling chemically accurate quantum phase estimation in the early fault-tolerant regime via unitary weight concentration](https://doi.org/10.1103/863w-jxzp)

Kanasugi 等 · PRX Quantum · 2026-10-28 在线发表 · [作者版正文 · 第 1–3、32–33 页](https://arxiv.org/abs/2603.22778v3)

**文献依据**　作者以单辅助位 QPE 和随机化演化估算铁硫簇、P450 和 CO₂ 催化模型的容错开销。分析假设已知初态与基态重叠模方的正下界。获得这种初态是独立问题。

**待检验的问题**　资源估计通常固定一个电子扇区。若反应物、过渡构型和产物的最低自旋不同，只追求单重态高精度可能无助于路径判断。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | PNP 钳形钼配合物生成氰酸根的 RC、TS 和 PC |
| 计算规模 | 87 原子的 3 个驻点，以 44e31o 为母空间做投影。 |
| 可观测量 | 分自旋的活化电子能与反应能、最低能包络 |
| 经典基线 | 同空间 FCI 和较大空间 DMRG |
| 量子方法的角色 | 比较跨几何复用相位分辨率与按自旋支独立制态。 |
| 研发决策 | 确定需要补算自旋轨道耦合或更大轨道空间的驻点。 |

## 基准输入

使用 87 原子 RC、TS、PC，固定原子顺序、总电荷和 ECP。以既有 44e31o 投影为起点，在每点建立可精确求解、含 Mo d 和反应键的缩小空间，并保存与母空间的重叠。

**对照与留出测试**　在 RC 选制态和相位精度，TS 与 PC 留出。对单、三重态分别求能，比较固定单重态与逐点最低能包络的 TS−RC 和 PC−RC。用同空间 FCI 及较大空间 DMRG 抽查。

### 输入来源 · 替代

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 几何 | RC、TS、PC 三点的公开 87 原子坐标（原文 SI 与 qb-gsee-benchmark 问题实例） | [原文](https://github.com/isi-usc-edu/qb-gsee-benchmark/tree/a196aebd624420311872d22da62734c7960a9e54) |
| 论文 | arXiv:2406.06335 | [原文](https://arxiv.org/abs/2406.06335v1) |
| 模型 | 真空、电荷 0、单重态；Mo/I/Cl 用 def2-SVP（Mo、I 带 ECP），其余 6-31G(d)，683 AO、344 电子；AVAS 选 44e31o | 题设 |

**数据边界**　原基准 UUID 对应的积分未取得，参照模型与原模型的一致性未闭合；溶剂与活性空间收敛未处理。

## 选做题

**自旋排序与反应能对选轨规则的敏感性是否一致？**

从各点 44e31o 派生前沿 4、6、8 轨道空间，再选 8 条对 Mo 4d 和反应中心 2p 投影最大的轨道。用同一求解器按 S² 区分两种自旋。比较各自最低包络及反应物行列式权重。

数据来源　[QB GSEE · RC、TS、PC 坐标](https://github.com/isi-usc-edu/qb-gsee-benchmark/tree/a196aebd624420311872d22da62734c7960a9e54)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　逐态相对能偏差 ≤1.6 mHa，三点自旋能隙大于 3.2 mHa 时须保号。若包络与单重态路径差超 1 kcal/mol，标注敏感驻点。
- **物理与收敛检验**　检验 S²、轨道连续性和核排斥常数。包络跨自旋不等于动力学允许跨越，未验证频率的 TS 仅作标记几何。
- **资源账本**　列出六次目标态制备、单次相位成本和按重叠调整的重试数。仅有 RC 结果时不得填写完整势垒。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告分自旋的活化电子能与反应能、最低能包络，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同空间 FCI 和较大空间 DMRG，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　确定需要补算自旋轨道耦合或更大轨道空间的驻点。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Feasibility of accelerating homogeneous catalyst discovery with fault-tolerant quantum computers](https://arxiv.org/html/2406.06335v1)
- [Direct synthesis of cyanate anion from dinitrogen catalysed by molybdenum complexes bearing pincer-type ligand](https://pmc.ncbi.nlm.nih.gov/articles/PMC9592615/)
