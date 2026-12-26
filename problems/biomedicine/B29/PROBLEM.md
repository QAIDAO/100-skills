<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B29 · 视黄醛模型中，一个很小的激发能误差会改变顺反分支吗？

> 生物医药 · 光生物学 / 非绝热动力学 · v5 · 前沿 · 凝聚态与动力学 · 动力学/模拟

## 生物医药 · 方法迁移

[Molecular Excited States using Quantum Subspace Methods: Accuracy, Resource Reduction, and Error-Mitigated Hardware Implementation of q-sc-EOM](https://doi.org/10.1021/acs.jctc.6c00888)

Sundar 等 · Journal of Chemical Theory and Computation · 2026-12-11 在线发表 · [作者版正文 · 第 8–9、11 页](https://arxiv.org/abs/2604.05380v1)

**文献依据**　作者在 IBM Torino 上对最小基组 H₂ 的 q-sc-EOM 做误差缓解，每次用十万次读出、独立重复五次。图 11 中一个激发根改善，其他根略变差，平均误差没有整体降低。

**待检验的问题**　激发能曲线精确不等同于锥形交叉附近的波包分流精确。势能面误差与传播误差需要用同一初态拆开。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 受 PSB3 启发的两电子态、双核运动坐标模型 |
| 计算规模 | 两电子态、两个核坐标，跟踪扭转与耦合运动。 |
| 可观测量 | 波包到达 q 正半轴的概率及其对势能扰动的灵敏度 |
| 经典基线 | 二维网格指数传播或收敛的分裂算符传播 |
| 量子方法的角色 | 将电子双态和二维核坐标共同编码，测试动能与势能交替传播。 |
| 研发决策 | 判断更精细的交叉区电子结构和更长的波包演化哪项先影响分支判断。 |

## 基准输入

采用 PSB3 启发的两态两坐标模型。用无量纲扭转坐标 q 和耦合坐标 x，H=(p_q²+p_x²+q²+x²)I/2+qσz+0.3xσx。初态为中心 (−2,0)、动量 (1,0) 的振子基态波包乘 σz=−1，ℏ=1。

**对照与留出测试**　用耦合 0.3 校准，在 0.2、0.4 留出。比较分裂算符量子传播与二维网格指数传播，另将 qσz 系数增加 1% 隔离势能误差。读 t=2、4、6 时 q>0 的总概率。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Steady State Photoisomerization Quantum Yield of Model Rhodopsin: Insights from Wavepacket Dynamics?（2022） | [原文](https://arxiv.org/abs/2202.00533) |
| 参考文献 Q1 | Quantum simulation of conical intersections using trapped ions（2023） | [原文](https://arxiv.org/abs/2211.07319) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　两档留出六个概率的最大误差 ≤0.02，步长减半和加密网格各引起 ≤0.005 的变化。若势能扰动效应小于数值误差则未分辨。
- **物理与收敛检验**　在 [−8,8)² 从 64×64 周期网格起步，核对范数、边界概率和两电子态总权重。q 正半轴是模型分支代理，不能当作实验异构化量子产率。
- **资源账本**　报告每维网格比特、电子态位、动能傅里叶变换、势能装载及每个时间点的制备次数，与同网格 FFT 成本对照。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告波包到达 q 正半轴的概率及其对势能扰动的灵敏度，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较二维网格指数传播或收敛的分裂算符传播，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断更精细的交叉区电子结构和更长的波包演化哪项先影响分支判断。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Steady State Photoisomerization Quantum Yield of Model Rhodopsin: Insights from Wavepacket Dynamics?](https://arxiv.org/abs/2202.00533)
- [Quantum simulation of conical intersections using trapped ions](https://arxiv.org/abs/2211.07319)
