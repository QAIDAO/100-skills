<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# M28 · 缺陷自旋的 Ramsey 衰减能预测 Hahn 回波吗？

> 应用材料 · 量子材料 / 缺陷自旋 · v6 · 前沿 · 凝聚态与动力学 · 动力学/模拟

## 材料计算 · 方法迁移

[Ancilla-train quantum algorithm for simulating non-Markovian open quantum systems](https://doi.org/10.1103/dc52-844x)

Christensen 等 · Physical Review A · 2026-10-13 在线发表 · [作者版正文 · 第 2–3、5 页](https://arxiv.org/abs/2509.12717v2)

**文献依据**　论文从高斯环境的浴关联函数构造依次与系统相互作用的辅助比特，讨论有限长度截断的可控误差。辅助比特数量与演化时间步长是不同的收敛参数。

**待检验的问题**　不同环境谱可拟合相似的自由感应曲线，但脉冲反转会放大它们在低频记忆上的差别。只拟合一条衰减曲线不足以锁定环境。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 固态缺陷的双能级纯退相干模型与高斯环境 |
| 计算规模 | 两种相关时间，从 0 到 20 μs 每 0.25 μs 采一次。 |
| 可观测量 | Ramsey 与 Hahn 的相干包络、可分辨的 T₂ |
| 经典基线 | 高斯滤波积分、无记忆指数拟合 |
| 量子方法的角色 | 用辅助位表示相关高斯环境，测试相同环境在回波脉冲下的预测。 |
| 研发决策 | 判断是否必须显式保留环境记忆，不能把拟合参数直接当作 NV⁻ 的实测谱密度。 |

## 基准输入

将缺陷的两个能级作为纯退相干模型，H(t)=β(t)Z/2。令零均值高斯场满足 C(t)=σ²exp(−|t|/τ)，σ=0.3 μs⁻¹，τ=0.5、5 μs。时间 0–20 μs，间隔 0.25 μs。

**对照与留出测试**　以 Ramsey 曲线选辅助环境截断与步长，留出中点施加理想 π 脉冲的 Hahn 回波。对照高斯滤波精确式 W=exp[−∫∫y(t)y(s)C(t−s)dt ds/2] 与无记忆指数拟合。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Decoherence of solid-state spin qubits: a computational perspective（2024） | [原文](https://arxiv.org/abs/2405.18535) |
| 参考文献 R2 | Spin-phonon decoherence in solid-state paramagnetic defects from first principles（2022） | [原文](https://arxiv.org/abs/2212.11705) |
| 参考文献 R3 | Toward high-fidelity quantum information processing and quantum simulation with spin qubits and phonons（2024） | [原文](https://arxiv.org/abs/2402.16960) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 选做题

**按 Ramsey 曲线选择的噪声模型能预测回波吗？**

先按积分协方差构造独立的正负脉冲，对比 1 至 32 份独立叠加。仅用 Ramsey 包络的全窗误差不超过 0.02 选择最少份数，再用 Hahn 回波检验。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　两种环境中留出回波最大绝对误差 ≤0.02。只有在观测窗内降到 1/e 才报 T₂，并要求相对误差 ≤5%，否则给下界。
- **物理与收敛检验**　检查 W(0)=1、|W|≤1、准静态回波极限及网格减半稳定性。这里的经典高斯场不包含真实声子浴的能量弛豫。
- **资源账本**　分别报辅助位数、环境重置、脉冲门、每个时刻的重复次数和经典相关矩阵积分成本。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告Ramsey 与 Hahn 的相干包络、可分辨的 T₂，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较高斯滤波积分、无记忆指数拟合，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断是否必须显式保留环境记忆，不能把拟合参数直接当作 NV⁻ 的实测谱密度。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Decoherence of solid-state spin qubits: a computational perspective](https://arxiv.org/abs/2405.18535)
- [Spin-phonon decoherence in solid-state paramagnetic defects from first principles](https://arxiv.org/abs/2212.11705)
- [Toward high-fidelity quantum information processing and quantum simulation with spin qubits and phonons](https://arxiv.org/abs/2402.16960)
