<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B07 · 口袋外多保留一层环境，会改变蛋白与配体的相互作用能吗？

> 生物医药 · 蛋白质与配体 / 片段嵌入 · v6 · 进阶 · 量子化学 · SQD / 量子嵌入/混合

## 生物医药 · 方法迁移

[Quantum simulation of ligand-like molecules through sample-based quantum diagonalization in density matrix embedding framework](https://doi.org/10.1063/5.0338676)

Patra 等 · The Journal of Chemical Physics · 2026-10-19 在线发表 · [作者版正文 · 第 9–10、14 页](https://arxiv.org/abs/2511.22158v4)

**文献依据**　作者对低对称性配体样分子采用 DMET-SQD。等额读出用作各片段的对照，但浴轨道截断对不同片段的比特数和线路深度影响不同。

**待检验的问题**　扩大整个体系的原子数不会自动减小局部嵌入误差。片段划分与子空间求解可能恰好在一个口袋里抵消。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 3PTB 和 4W57 蛋白口袋中的配体、残基壳层与外部电场 |
| 计算规模 | 2 个复合物，各取 4、6、8 Å 三层完整残基。 |
| 可观测量 | 复合物减两单体的相互作用能与环境半径漂移 |
| 经典基线 | 固定浴的精确片段求解与无环境计算 |
| 量子方法的角色 | 在相同嵌入浴上以 SQD 替换小片段的精确求解。 |
| 研发决策 | 决定扩大局部环境和增加片段求解预算哪一项更可能降低当前误差。 |

## 基准输入

在 3PTB 与 4W57 分别固定配体、质子化和邻近原子。按距配体重原子的最近距离取 4、6、8 Å 内完整残基，固定外部点电荷方案。每个半径对复合物及两单体使用相同几何、基组与切分规则。

**对照与留出测试**　用 3PTB 选浴轨道阈值和 SQD 预算。留出 4W57，分别比较 SQD 与同浴精确小片段求解的三项差值、6→8 Å 的环境漂移和无环境基线。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 蛋白结构 | 初始晶体 PDB 3PTB（胰蛋白酶）与 4W57（T4 溶菌酶） | [原文](https://files.rcsb.org/download/3PTB.pdb) |
| 凝血酶子例 | 五配体坐标与 ESP 点电荷（同 B15） | [原文](https://ndownloader.figshare.com/files/66481841) |
| 论文 | arXiv:2605.01138v2 | [原文](https://arxiv.org/html/2605.01138v2) |

**数据边界**　作者含水体系（11608/12635 原子）、EWF 片段与 bath、积分均未公开。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　留出体系的求解器相互作用能误差 ≤0.5 kcal/mol，且 6→8 Å 漂移 ≤1 kcal/mol 才支持在此体系截到 6 Å。两项单独判定。
- **物理与收敛检验**　列出封端、电荷、基组重叠修正及片段能量装配方式。无法精确解全部片段时限定结论到共同可解的子集。
- **资源账本**　每个半径列片段数、浴轨道数、最大量子线路宽度、总采样数、最大对角化维数和并行墙钟。计入三体系成本。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告复合物减两单体的相互作用能与环境半径漂移，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较固定浴的精确片段求解与无环境计算，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　决定扩大局部环境和增加片段求解预算哪一项更可能降低当前误差。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Crossing the 12,000-atom barrier with heterogeneous quantum-classical supercomputing: quantum chemistry of protein-ligand complexes](https://arxiv.org/html/2605.01138v2)
- [Quantum Computing Calculations of Protein–Ligand Binding Energies Using Decomposition Methods on Simulated and Real Quantum Hardware](https://pubs.acs.org/doi/10.1021/acs.jcim.6c00544)
- [Chemistry Beyond the Scale of Exact Diagonalization on a Quantum-Centric Supercomputer](https://arxiv.org/abs/2405.05068)
