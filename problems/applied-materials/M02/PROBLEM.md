<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# M02 · Diels–Alder 环加成的势垒偏差，能靠补动态关联消除吗？

> 应用材料 · 反应路径与聚合材料 · v7 · 进阶 · 量子化学 · VQE

## 材料计算 · 方法迁移

[Perturbative Variational Quantum Eigensolver via Reduced Density Matrices](https://doi.org/10.1021/acs.jpca.6c02624)

Zheng 等 · The Journal of Physical Chemistry A · 2026-10-07 在线发表 · [作者版正文 · 第 8–11 页](https://arxiv.org/abs/2504.02340v3)

**文献依据**　论文以约化密度矩阵给活性空间 VQE 做微扰修正。在 F₂ 的解离曲线上，内外空间耦合使对角近似的可靠性下降，需与保留耦合的修正比较。

**待检验的问题**　同一活性空间中的求解误差和空间外的关联修正分别会改变多少势垒？如何在同一误差预算内独立评估二者？

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 乙烯和环戊二烯的 Diels–Alder 环加成 |
| 计算规模 | 乙烯、环戊二烯、过渡态 TS1A 分别采用 2e2o、4e4o 和 6e6o。 |
| 可观测量 | 环加成势垒及其对空间外关联的灵敏度 |
| 经典基线 | 同空间 CASCI 和经典动态关联修正 |
| 量子方法的角色 | 量子求解活性空间，测量密度矩阵并对各端点独立作微扰修正。 |
| 研发决策 | 判断下一轮应把预算投给态制备、密度测量还是更完整的外空间处理。 |

## 基准输入

按原 SI 的乙烯、环戊二烯和 TS1A 几何，依次冻结 2e2o、4e4o、6e6o 空间与 aug-cc-pVTZ 密度拟合积分。势垒定义为 TS1A 减去两个孤立反应物。

**对照与留出测试**　只用反应物选 RDM 测量分组和微扰截断。留出 TS1A，比较裸 VQE、VQE 加微扰、CASCI 和用精确 RDM 做同一微扰的四条曲线端点，另以 NEVPT2 检查修正方向。

### 输入来源 · 公开

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 几何 | 乙烯、环戊二烯与 TS1A，取自 Levandowski/Houk 2015 官方 SI（原量子方法明确引用） | [原文](https://acs.figshare.com/articles/journal_contribution/Theoretical_Analysis_of_Reactivity_Patterns_in_Diels_Alder_Reactions_of_Cyclopentadiene_Cyclohexadiene_and_Cycloheptadiene_with_Symmetrical_and_Unsymmetrical_Dienophiles/2180551) |
| 基组 | aug-cc-pVTZ（原方法设置） | [原文](https://arxiv.org/html/2403.08107v1) |
| 活性空间 | MP2 自然轨道取 HONO/LUNO 附近：乙烯 CAS(2e,2o)、环戊二烯 CAS(4e,4o)、TS CAS(6e,6o)；密度拟合积分 | 题设 |

**数据边界**　原作者未拟合积分未公开；呋喃+乙烯极化环境对照的输入未整理。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　裸势垒与同空间 CASCI、修正势垒与精确 RDM 修正值的偏差分别 ≤1 kcal/mol。若与 NEVPT2 的差异反而扩大，不得称化学模型改善。
- **物理与收敛检验**　按物种报告一、二体密度迹、最小分母及收缩一致性。核对原子计量、MP2 自然轨道和各自的常数项，排除反应物间基组口径变化。
- **资源账本**　固定三物种总制备数，列重建各阶 RDM、外空间收缩及精确对照的时间和内存，保留不收敛分母。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告环加成势垒及其对空间外关联的灵敏度，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同空间 CASCI 和经典动态关联修正，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断下一轮应把预算投给态制备、密度测量还是更完整的外空间处理。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Simulation of a Diels-Alder Reaction on a Quantum Computer](https://arxiv.org/html/2403.08107v1)
- [The variational quantum eigensolver self-consistent field method within a polarizable embedded framework](https://pubmed.ncbi.nlm.nih.gov/38533884/)
