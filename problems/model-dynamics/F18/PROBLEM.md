<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# F18 · 生物色素二聚体的二维谱交叉峰，能区分环境记忆和布居转移吗？

> 材料模型与动力学 · 生物色素与二维光谱 · v6 · 进阶 · 凝聚态与动力学 · 动力学/模拟

## 生物医药 · 方法迁移

[Benchmarking non-Markovianity measures in digital quantum simulation of open quantum systems](https://doi.org/10.1088/1402-4896/aebfd9)

Iqbal Tomal · Physica Scripta · 2026-11-17 在线发表 · [出版摘要与作者数据 · v0.2.0 · results/estimator_characterization.json · data.grids](https://github.com/tom32bit/Benchmarking-Non-Markovianity-Measures-in-Digital-Quantum-Simulation-of-Open-Quantum-Systems/blob/612a72da25cb221f99968d7515452913e70acf13/results/estimator_characterization.json)

**文献依据**　论文在经典密度矩阵模拟器上比较各类记忆度量。赝模截断、有限采样和慢噪声都会影响迹距离回流。数据声明给出代码及运行记录 v0.2.0。

**待检验的问题**　短时回流会被有限采样伪造。二维谱既受热库记忆也受电子耦合影响，需要测试交叉峰能否区分两种来源。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 生物色素二聚体的激子模型与 Markov 或有限记忆环境 |
| 计算规模 | 两个二能级色素，交叉比较两种耦合和两种环境。 |
| 可观测量 | 三阶二维响应的交叉峰复积分、直接布居和记忆误报率 |
| 经典基线 | 稀疏 Liouville 传播与 HEOM |
| 量子方法的角色 | 以辅助环境线路计算多时响应，分别测相位路径。 |
| 研发决策 | 为生物色素传能实验挑选等待时间。若两机制在该窗口不可分，给出对应的成对反例。 |

## 基准输入

两个二能级色素取 H=Σεᵢnᵢ+J(σ₁⁺σ₂⁻+h.c.)，nᵢ=σᵢ⁺σᵢ⁻。ε₁=1.55、ε₂=1.46、Γ=0.05908、Ω=0.1、J=0 或 −0.01，单位 eV。Markov 支路每站跳跃 √(Γ/4)Zᵢ。记忆支路每站一个零频真空赝模，加 √(ΓΩ/2)nᵢ(aᵢ+aᵢ†)，跳跃 √(2Ω)aᵢ。主方程中生成元整体除以 ℏ=0.6582119569 eV·fs。两跃迁偶极平行、等长，电子基态起步。

**对照与留出测试**　等待时间 t₂=0、10、20 fs 定峰窗，40、80 fs 留出。取 −i(GSB+SE−ESA) 重相位响应，t₁、t₃ 各从 0 到 110 fs，间隔 10 fs。以 1.505 eV 旋转，两轴各补零到 36 点，第一轴负号、第三轴正号做未归一变换后除 144。默认在各 εᵢ 最近格点周围取 3×3 窗，按能量网格面积求复积分。另由单独激发色素 1 的初态读色素 2 布居。

### 输入来源 · 替代

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参数 | ε₁=1.55、ε₂=1.46、J=−0.01、Γ=0.05908、Ω=0.1 eV，ω₀=0，g=√(ΓΩ/2) | [原文](https://arxiv.org/html/2409.05548v1) |

**数据边界**　原文二维非线性谱的逐点收敛数据未公开。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　以同次参考谱最强对角峰积分模长归一，留出交叉峰复误差 ≤0.03。以重复采样估计记忆检验的假阳性率，95% 上界须 ≤0.05。
- **物理与收敛检验**　保留重相位路径、旋转参考频率及 FFT 方向。检查赝模截断和脉冲时序，正性只用于物理密度，不施加给中间的光学算符。
- **资源账本**　逐等待时间列脉冲路径数、辅助模维数、相位循环、读出与误报校准所需样本，比较 HEOM 或稀疏传播。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告三阶二维响应的交叉峰复积分、直接布居和记忆误报率，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较稀疏 Liouville 传播与 HEOM，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　为生物色素传能实验挑选等待时间。若两机制在该窗口不可分，给出对应的成对反例。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Simulating Non-Markovian Dynamics in Multidimensional Electronic Spectroscopy via Quantum Algorithm](https://arxiv.org/html/2409.05548v1)
- [A unified framework for efficient quantum simulation of nonlinear spectroscopy](https://arxiv.org/html/2604.16164v1)
- [Nonlinear Molecular Electronic Spectroscopy via MCTDH Quantum Dynamics: From Exact to Approximate Expressions](https://mukamel.ps.uci.edu/publications/pdfs/1040.pdf)
- [Nonlinear Spectroscopy via Generalized Quantum Phase Estimation](https://quantum-journal.org/papers/q-2025-08-07-1822/)
