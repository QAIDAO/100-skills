<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# M30 · 钛基聚合催化剂的能量误差主要来自虚轨道截断还是配对限制？

> 应用材料 · 聚合催化电子结构 · v7 · 前沿 · 量子化学 · VQE

## 材料计算 · 方法迁移

[Quantum flow algorithm: Quantum simulations of chemical systems using reduced quantum resources and constant depth quantum circuits](https://doi.org/10.1063/5.0342621)

Jayee 等 · The Journal of Chemical Physics · 2026-11-23 在线发表 · [作者版正文 · 第 4、7–8 页](https://arxiv.org/abs/2605.01016v1)

**文献依据**　QFlow 把电子结构和 Hubbard 问题拆成小活性空间。实例中只取单、双激发时能量较早趋稳。增加高阶激发需更多循环，作者提出按需增加高阶项。

**待检验的问题**　把电子问题拆得更小可以降低线路宽度，却也会排除破对激发。精确复算配对空间只检验了后一层中的一部分误差。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | α-烯烃聚合钛基催化剂 CGC(1) 的两种无序处理 |
| 计算规模 | A2 和 A3 两种无序处理，各对照 6e6o 与 6e9o。 |
| 可观测量 | 配对空间能量差、虚轨道截断误差和一体密度偏差 |
| 经典基线 | 配对 CI、同空间 CASCI 和全虚轨道 MP2 |
| 量子方法的角色 | 比较固定电子配对的 VQE 与允许破对激发的线路。 |
| 研发决策 | 判断扩虚轨道和扩激发池何者先做，当前单结构误差不足以推断聚合活性。 |

## 基准输入

用官方 CGC(1) CIF 及参照 A2、A3 两种无序处理，固定 HOMO 到 HOMO−2。取前 3、6 个冻结自然虚轨道，形成 6e6o 与 6e9o 两档。保留完整轨道投影和常数。

**对照与留出测试**　在 A2 上冻结轨道和线路规则，A3 留出。按配对 VQE 减精确配对 CI、配对 CI 减同空间 CASCI、截断 MP2 减全虚 MP2 三项报告，另加允许破对的等预算线路。

### 输入来源 · 公开

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 晶体结构 | Arriola 等 CGC(1) 官方 CIF ja070061y_si_002.cif，data_1 为 C₁₇H₃₃NSiTi（Pnma） | [原文](https://doi.org/10.1021/ja070061y.s002) |
| 资源研究 | arXiv:2002.07901v2，固定最高三个占据轨道做 FNO 增量 | [原文](https://arxiv.org/abs/2002.07901v2) |
| 模型 | 按镜面展开并取一个无序方向；中性单重态 cc-pVDZ（478 AO）；HOMO、HOMO−1、HOMO−2 的 FNO 空间 | 题设 |

**数据边界**　作者使用的孤立分子几何与无序处理未公开，参照的展开方式不是唯一选择。

## 选做题

**扩展虚轨道后，两种无序构型的配对误差还能相互抵消吗？**

在同一套 A2 和 A3 积分上分别求配对 CI 和全组态单重态，检验自旋与残差。比较两档空间中配对误差的 A3−A2 差。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　留出两档的同空间 CASCI 能量误差均 ≤1 mHa，全虚 MP2 相关能损失 ≤1 mHa。不同理论层次的三项误差不得直接相加当作总误差界。
- **物理与收敛检验**　检查六电子单重态、归一、FNO 累计占据和无序分支。分别给出有无破对激发时的一体密度差，不根据 A3 结果重排 FNO。
- **资源账本**　固定每种线路的总能量调用预算和最终读出次数，列生成 FNO、分解、路由和 400/7056 维基线成本。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告配对空间能量差、虚轨道截断误差和一体密度偏差，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较配对 CI、同空间 CASCI 和全虚轨道 MP2，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断扩虚轨道和扩激发池何者先做，当前单结构误差不足以推断聚合活性。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Scaling Up Electronic Structure Calculations on Quantum Computers: The Frozen Natural Orbital Based Method of Increments](https://1qbit.com/wp-content/uploads/2021/04/1QBit-Research-Paper.-Scaling-Up-Electronic-Structure-Calculations-on-Quantum-Computers-The-Frozen-Natural-Orbital-Based-Method-of-Increments.pdf)
- [Scaling Up Electronic Structure Calculations on Quantum Computers: The Frozen Natural Orbital Based Method of Increments](https://arxiv.org/abs/2002.07901v2)
