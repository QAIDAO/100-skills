<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B27 · 顺铂首次水合的电子势垒对相对论处理有多敏感？

> 生物医药 · 金属药物 / 活化反应 · v6 · 前沿 · 量子化学 · QPE / VQE

## 生物医药 · 方法迁移

[Fault‐Tolerant Quantum Simulation of the Pauli‐Breit Hamiltonian for Ab Initio Hybrid Quantum‐Classical Molecular Design With Applications to Photodynamic Therapy](https://doi.org/10.1002/qua.70269)

Zak · International Journal of Quantum Chemistry · 2026-08-28 在线发表 · [作者版正文 · 第 2、5、23–24 页](https://arxiv.org/abs/2601.18898v1)

**文献依据**　Pauli–Breit 方案处理一体和二体自旋轨道耦合，并以光敏剂为应用示例，讨论有效算符与显式相互作用。具体分子的跃迁或速率尚需矩阵元和态密度。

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

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Blue moon ensemble simulation of aquation free energy profiles applied to mono and bifunctional platinum anticancer drugs（2020） | [原文](https://arxiv.org/abs/2003.01418) |
| 参考文献 R2 | Hydrolysis of cisplatin—a first-principles metadynamics study（2010） | [原文](https://dare.uva.nl/id/91cc4009-a213-4c93-9237-591c6ecebb50) |
| 参考文献 Q1 | Computational analysis of chemical reactions using a variational quantum eigensolver algorithm without specifying spin multiplicity（2023） | [原文](https://arxiv.org/abs/2303.05065) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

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

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Blue moon ensemble simulation of aquation free energy profiles applied to mono and bifunctional platinum anticancer drugs](https://arxiv.org/abs/2003.01418)
- [Hydrolysis of cisplatin—a first-principles metadynamics study](https://dare.uva.nl/id/91cc4009-a213-4c93-9237-591c6ecebb50)
- [Computational analysis of chemical reactions using a variational quantum eigensolver algorithm without specifying spin multiplicity](https://arxiv.org/abs/2303.05065)
