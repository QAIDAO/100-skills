<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B03 · P450nor 两个中间体的静电差能否只用一个测量基读准？

> 生物医药 · 生物无机 / 相互作用能 · v6 · 进阶 · 量子化学 · VQE / 振幅估计/采样

## 生物医药 · 方法迁移

[Quantum simulation of ligand-like molecules through sample-based quantum diagonalization in density matrix embedding framework](https://doi.org/10.1063/5.0338676)

Patra 等 · The Journal of Chemical Physics · 2026-10-19 在线发表 · [作者版正文 · 第 9–10、14 页](https://arxiv.org/abs/2511.22158v4)

**文献依据**　作者对低对称性配体样分子采用 DMET-SQD。等额读出用作各片段的对照，但浴轨道截断对不同片段的比特数和线路深度影响不同。

**待检验的问题**　片段基态能量接近精确解时，一体密度沿环境电势方向仍可能有偏。一个偶然正确的差值也可能来自两个错误的绝对值。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | P450nor 两个反应中间体的局部电子态与环境静电场 |
| 计算规模 | 1CL6 和 1XQD 启发的两个中间体，各构建一个 4e4o 模型。 |
| 可观测量 | 环境静电能 Tr(γJ)+c 及两个中间体的静电能差 |
| 经典基线 | 精确密度收缩、CASCI、定粒子数随机态 |
| 量子方法的角色 | 对同一个变分态比较一次轨道旋转读出和完整一体密度测量。 |
| 研发决策 | 判断直接读出能否替代全密度测量，明确仍需哪些环境信息才能解释中间体稳定性。 |

## 基准输入

从 1CL6 与 1XQD 的结构线索出发，为两个中间体各冻结一套 4e4o 派生模型，提交坐标、电荷、自旋、积分、环境静电矩阵 J 和常数 c。缺任一项时先交输入审计。

**对照与留出测试**　在相同 VQE 态上比较对角化 J 后的占据数读出与完整一体密度矩阵收缩。用第一态选测量分配，留出第二态。另用同 H 的 CASCI 密度和同粒子数随机态作双对照。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 蛋白结构 | 原 SI 指定 PDB 1CL6 与 1XQD | [原文](https://www.rcsb.org/structure/1CL6) |
| 论文与 SI | ACS Central Science 2024 官方 SI | [原文](https://acs.figshare.com/articles/journal_contribution/25483061) |

**数据边界**　原 4e4o 哈密顿量、广义静电 J、单体分割与初态未公开。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　每态相对同态精确收缩的 RMSE ≤ 0.2 kcal/mol，且两态之差相对 CASCI 的偏差 ≤ 0.5 kcal/mol。随机态若也达标，须报告判别力不足。
- **物理与收敛检验**　逐态检验 Tr γ=4、J 的厄米性、旋转前后 Tr(γJ)+c 不变及自旋。单列测量误差与制态误差，不能把静电项称为总结合能。
- **资源账本**　每态每法用 2¹⁴ 与 2¹⁶ 次制备。计旋转门、全部测量组、后选择损失及组内协方差，并报构造环境的经典成本。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告环境静电能 Tr(γJ)+c 及两个中间体的静电能差，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较精确密度收缩、CASCI、定粒子数随机态，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断直接读出能否替代全密度测量，明确仍需哪些环境信息才能解释中间体稳定性。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Estimation of electrostatic interaction energies on a trapped-ion quantum computer](https://arxiv.org/abs/2312.14739)
- [Accurate non-covalent interaction energies on noisy intermediate-scale quantum computers via second-order symmetry-adapted perturbation theory](https://pubs.rsc.org/en/content/articlepdf/2023/sc/d2sc05896k)
