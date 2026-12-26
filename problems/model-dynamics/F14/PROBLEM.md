<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# F14 · 杂质能量已经收敛，金属低能峰的谱重还差多少？

> 材料模型与动力学 · 量子杂质求解与谱学 · v6 · 前沿 · 凝聚态与动力学 · VQE / 动力学/模拟

## 材料计算 · 方法迁移

[A Symmetry-Enabled Direct Quantum Protocol for Many-Body Green's Functions](https://doi.org/10.22331/q-2026-10-22-2245)

Yi 等 · Quantum · 2026-10-22 在线发表 · [作者版正文 · 第 2–6 页](https://arxiv.org/abs/2509.03288v4)

**文献依据**　论文利用对称性与特定淬火恢复两点关联的实部和虚部。费米子例子用到粒子数宇称，需检验初态扇区和算符变换，才可将辅助位开销从对照中扣除。

**待检验的问题**　短时关联容易测，金属窄峰却需要长时间分辨。已知的高阶矩能否在没有真谱的情况下阻止错误外推，仍需独立检验。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 粒子空穴对称的 Anderson 杂质与 1、3、5 个离散浴轨道 |
| 计算规模 | 一个杂质分别耦合 1、3、5 个浴轨道。 |
| 可观测量 | 基态能、谱矩、杂质低能谱重及峰位 |
| 经典基线 | Lehmann 分解与 Lanczos |
| 量子方法的角色 | 从量子制备的半填充态测量短时响应及独立矩约束。 |
| 研发决策 | 选择关联金属杂质求解中值得追加的测量。若长时数据仍不可替代，给出最短可信时间窗。 |

## 基准输入

用粒子空穴对称 SIAM，杂质项 U(n↑−1/2)(n↓−1/2)，U=4。浴能取 {0}、{−1,0,1}、{−2,−1,0,1,2}，每个 V=1/√Nb，Nb 为浴轨道数。取半填充基态，η=0.1，积分每自旋 |ω|≤0.25 的谱重。

**对照与留出测试**　单浴确定淬火序列与步长，三浴调矩约束，五浴只评一次。比较无约束傅里叶、加矩重建与同模型 Lehmann 谱。用相同时间点和样本。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Quantum solver for single-impurity Anderson models with particle-hole symmetry（2026） | [原文](https://arxiv.org/html/2601.10594v2) |
| 参考文献 R2 | Self-Consistent Determination of Single-Impurity Anderson Model Using Hybrid Quantum-Classical Approach on a Spin Quantum Simulator（2024） | [原文](https://arxiv.org/html/2410.07808v1) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 选做题

**观测时间已经够长，低能谱重还会被浴离散化改变吗？**

取步长 0.05，分别将实部和虚部与 Lehmann 表达逐点核对。在 T=4、16、64 截断带 η=0.1 衰减的积分，与每个浴上解析积分的谱重比较。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　基态能误差 ≤0.005，低能谱重绝对误差 ≤0.015，中心两侧最大可分辨峰的位置偏差 ≤0.05。基态与谱分别判分。
- **物理与收敛检验**　用未展宽极点检查 m₀=1、m₁=0、m₂=U²/4+ΣV²，避免对 Lorentz 尾部求发散矩。检查实虚部一致性和非负性。
- **资源账本**　给出获得各阶矩和实时间样本的独立预算，列最大演化时间、反演条件数与 Lanczos 对照。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告基态能、谱矩、杂质低能谱重及峰位，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较Lehmann 分解与 Lanczos，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　选择关联金属杂质求解中值得追加的测量。若长时数据仍不可替代，给出最短可信时间窗。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Quantum solver for single-impurity Anderson models with particle-hole symmetry](https://arxiv.org/html/2601.10594v2)
- [Self-Consistent Determination of Single-Impurity Anderson Model Using Hybrid Quantum-Classical Approach on a Spin Quantum Simulator](https://arxiv.org/html/2410.07808v1)
