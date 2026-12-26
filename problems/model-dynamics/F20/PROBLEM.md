<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# F20 · 高压氢化物的氢氘频移，何时不能再用简谐质量缩放？

> 材料模型与动力学 · 超导材料 / 电子—声子 · v6 · 前沿 · 凝聚态与动力学 · QPE / 动力学/模拟

## 材料计算 · 方法迁移

[Simulating high-accuracy nuclear motion Hamiltonians using discrete variable representation and Walsh–Hadamard QROM on fault-tolerant quantum computers](https://doi.org/10.1088/2058-9565/ae9d1b)

Szczepanik 等 · Quantum Science and Technology · 2026-09-07 在线发表 · [作者版正文 · 第 16、18、20–22 页](https://arxiv.org/abs/2510.19062v2)

**文献依据**　论文用离散变量表示与 Walsh–Hadamard QROM 编码振转哈密顿量，以 J=0 的水分子估算分块编码的 T 门和辅助位开销。该开销不能直接代替一次动力学或谱测量的总成本。

**待检验的问题**　势能编码能降低振动问题的空间成本，但较小的非谐频移可能埋在网格、势能压缩与相位读出的共同偏差里。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 富氢超导体氢主导软模的单坐标模型，扩展对象为 H₃S |
| 计算规模 | 一维软模，2 个质量、3 个四次项系数，从 64 点网格起步。 |
| 可观测量 | 两同位素的基频比与非谐偏移 |
| 经典基线 | Fourier DVR 和独立振子基对角化 |
| 量子方法的角色 | 在 DVR 网格上编码势能，估计不同质量的最低奇偶能级。 |
| 研发决策 | 决定哪些软模需要显式非谐计算。单模频移没有给出电子声子耦合常数或超导同位素指数。 |

## 基准输入

先做氢主导软模的无量纲校准。H=p²/(2m)+x²/2+bx⁴，ℏ=1，m=1 或 2，b=0、0.05、0.2。在 [−8,8] 左闭右开周期网格以 64 点起步。材料扩展需固定 H₃S 结构、压力及同一电子势能扫描。

**对照与留出测试**　用 m=1 选择 Walsh 截断和时间步，在 m=2 留出。比较未压缩 Fourier DVR 与独立振子基对角化，求 r=(E₁−E₀)D/(E₁−E₀)H。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Origin of High-Temperature Superconductivity in Compressed LaH10（2018） | [原文](https://arxiv.org/abs/1811.08548) |
| 参考文献 Q1 | Electron-Phonon Systems on a Universal Quantum Computer（2018） | [原文](https://arxiv.org/abs/1802.07347) |
| 参考文献 Q2 | Recompilation-enhanced simulation of electron-phonon dynamics on IBM Quantum computers（2022） | [原文](https://arxiv.org/abs/2202.08270) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 选做题

**只保留最大的 Walsh 系数，能保住同位素的频率比吗？**

固定 64 点周期网格，将势能乘 4,096 取最近整数，按 Walsh 系数绝对值降序保留 4、16、32、64 项。直接对角化重建势能下的氢、氘哈密顿量。与未量化势能的同网格结果比较。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　两同位素的基频相对误差均 ≤0.5%，r 绝对误差 ≤0.003。只有 r 与 1/√2 的差超出合并误差时才认定存在可分辨偏移。
- **物理与收敛检验**　核对奇偶、动量次序、边缘概率、网格与区间加倍。替换质量时固定势能与物理坐标，检查 b=0 极限。
- **资源账本**　分别计两种质量下的态制备、受控动能、势能查询和相位精度，比较同误差所需的经典基底维数与时间。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告两同位素的基频比与非谐偏移，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较Fourier DVR 和独立振子基对角化，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　决定哪些软模需要显式非谐计算。单模频移没有给出电子声子耦合常数或超导同位素指数。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Origin of High-Temperature Superconductivity in Compressed LaH10](https://arxiv.org/abs/1811.08548)
- [Electron-Phonon Systems on a Universal Quantum Computer](https://arxiv.org/abs/1802.07347)
- [Recompilation-enhanced simulation of electron-phonon dynamics on IBM Quantum computers](https://arxiv.org/abs/2202.08270)
