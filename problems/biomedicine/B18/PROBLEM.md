<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B18 · 丙二醛短时传播的编码误差会不会掩盖左右势阱差异？

> 生物医药 · 质子转移 / 核电子动力学 · v6 · 进阶 · 凝聚态与动力学 · 动力学/模拟

## 生物医药 · 方法迁移

[Simulating high-accuracy nuclear motion Hamiltonians using discrete variable representation and Walsh–Hadamard QROM on fault-tolerant quantum computers](https://doi.org/10.1088/2058-9565/ae9d1b)

Szczepanik 等 · Quantum Science and Technology · 2026-09-07 在线发表 · [作者版正文 · 第 16、18、20–22 页](https://arxiv.org/abs/2510.19062v2)

**文献依据**　论文用离散变量表示与 Walsh–Hadamard QROM 编码振转哈密顿量，以 J=0 的水分子估算分块编码的 T 门和辅助位开销。该开销不能直接代替一次动力学或谱测量的总成本。

**待检验的问题**　给定核运动模型后可以精确讨论寄存器如何代表坐标。现有 18 比特文件缺少粒子数和质子位置的完整映射，须先分清编码精度与物理解释。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 丙二醛质子转移三个几何的 18 比特 Pauli 算符 |
| 计算规模 | 左、中、右三个位置各一份 Pauli 哈密顿量。 |
| 可观测量 | 三个几何的基串返回概率和乘积公式误差 |
| 经典基线 | 同 Pauli 算符稀疏 Krylov 传播 |
| 量子方法的角色 | 在现有 18 比特算符上验证跨几何的演化步数选择。 |
| 研发决策 | 决定步数是否可跨几何复用，并列明从编码测试走向质子转移还需要的映射。 |

## 基准输入

分别读取 Left、Middle、Right 三个 Pauli 哈密顿量，在每个文件中选全零串和最低位为 1 的基串作数值探针。移除常数相位，用 t=0.05、0.1、0.2 ℏ/Ha 比较初态返回概率。

**对照与留出测试**　只在 Middle 选择 1、2、4、8 步二阶乘积公式中的最低合格档，固定项序后移到 Left 与 Right。以同文件稀疏 Krylov 传播为参照，单列两端最坏误差。

[B18-Left.json](inputs/B18-Left.json)　Left 构型。每行依次为 X 掩码、Z 掩码和吸收 Y 相位的实系数，单位 Ha。
SHA-256 `6d0245ff16689bdc49fd415994fcdf98d809379aa51ec7ac174dab34d46650e8`

[B18-Middle.json](inputs/B18-Middle.json)　Middle 构型。每行依次为 X 掩码、Z 掩码和吸收 Y 相位的实系数，单位 Ha。
SHA-256 `5ff6d4c6a3c75b898c8bb2242bafdfc61cc87e496d5c37f4261c2cf882f02222`

[B18-Right.json](inputs/B18-Right.json)　Right 构型。每行依次为 X 掩码、Z 掩码和吸收 Y 相位的实系数，单位 Ha。
SHA-256 `51eba7e6c8210c817fa971a5b6a8d22b9008d273b96f4454f709ff767b2aeb05`

### 输入来源 · 替代

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 哈密顿量 | 作者公开 Left、Right（各 5,229 项）与 Middle（3,607 项）三个 18 比特哈密顿量（固定 commit） | [原文](https://github.com/stfc/quantum-neo-dynamics/tree/11bbce067a250eb7dc7b91994dc9fd5f4d483566) |
| 论文 | PCCP，arXiv:2507.08996 | [原文](https://doi.org/10.1039/D5CP04097C) |

**数据边界**　22 比特 Jordan–Wigner 到 18 比特的模式顺序、Clifford 变换与电子/质子数算符未公开，比特 0 不对应质子占据。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　两端 12 个返回概率的最大绝对误差 ≤10⁻³，参考容差收紧十倍后的变化 ≤10⁻⁷。若 Middle 无合格档，如实报告。
- **物理与收敛检验**　核对端序、幺正性和时间反演。只有补齐 22→18 比特变换、物理初态和质子投影后才比较左右转移，不能把 bit 0 叫质子。
- **资源账本**　每个探针报有效 Pauli 指数数、线路深度、Krylov 维数和峰值内存。有限 shots 与无噪结果分表。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告三个几何的基串返回概率和乘积公式误差，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同 Pauli 算符稀疏 Krylov 传播，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　决定步数是否可跨几何复用，并列明从编码测试走向质子转移还需要的映射。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Nonadiabatic nuclear-electron dynamics: a quantum computing approach](https://arxiv.org/abs/2306.01671)
- [Approximate quantum circuit compilation for proton-transfer kinetics on quantum processors](https://doi.org/10.1039/D5CP04097C)
- [Approximate quantum circuit compilation for proton-transfer kinetics on quantum processors](https://arxiv.org/abs/2507.08996)
