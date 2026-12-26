<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# C18 · 力敏聚合物的断键次序会因量子力误差而翻转吗？

> 交叉方向与算法 · 力化学 / 断键反应 · v6 · 前沿 · 量子化学 · VQE / SQD

## 材料计算 · 方法迁移

[Simulating Chemical Reaction Dynamics Using Sample-Based Quantum Diagonalization: A Quantum-Centric Supercomputing Approach](https://doi.org/10.1021/jacs.6c12123)

Kumar 等 · Journal of the American Chemical Society · 2026-10-12 在线发表 · [出版摘要与补充材料 · 补充材料 S5–S7、S15–S16 页](https://doi.org/10.1021/jacs.6c12123.s001)

**文献依据**　研究将 SQD 用于核力、振动与短时反应轨迹，涉及质子交换、SN2 和共享质子水二聚体，包含硬件与噪声模型两类证据。

**待检验的问题**　短时轨迹能跟随核力，不保证在外力作用下仍能定位接近消失的鞍点。拉伸方向、电子根切换和力噪声都可能改变反应分支。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | trans-3,4-二甲基环丁烯力敏单元的恒力开环 |
| 计算规模 | 两条开环方向，外力取 0、0.5、1.0、1.5 nN。 |
| 可观测量 | 恒力修正的两条开环势垒、最小曲率与失稳区间 |
| 经典基线 | 同空间 CASCI、独立 CASSCF 路径与中心差分 |
| 量子方法的角色 | 在受力路径上用 SQD 估计多参考能量和梯度，几何搜索在经典端完成。 |
| 研发决策 | 确定力敏单元是否有可分辨的优先开环方向。真实聚合物的加载速率和链构象需另行建模。 |

## 基准输入

以 trans-3,4-二甲基环丁烯的两条开环方向作力敏单元。用两个甲基碳的间距 R 定义恒力势 E−FR，F=0、0.5、1.0、1.5 nN。统一构象、原子编号和轨道跟踪，先在小活性空间核对能量及力。

**对照与留出测试**　零力和 0.5 nN 选 SQD 子空间及收敛阈值，留出高力两点。与同轨道 CASCI、独立 CASSCF 路径和中心差分力比较；若发现失稳，二分细化力区间。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Quantum Chemical Simulations of the Mechanical Activation of Pericyclic Reactions（2011） | [原文](https://queensu.scholaris.ca/items/c16e1d44-c5a3-474d-9c1b-69ae7a30679a) |
| 参考文献 R2 | OpenMechanochem（2021） | [原文](https://pypi.org/project/OpenMechanochem) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 选做题

**加入外力后，局部斜率究竟偏移多少？**

沿两甲基碳连线对称平移甲基，以 0.01 和 0.005 Å 两种步长做中心差分。重算单重态能量和加外力后的一阶导数，比较曲率及外推斜率。

数据来源　[PubChem CID 13395682 · 反式二甲基环丁烯](https://pubchem.ncbi.nlm.nih.gov/compound/13395682)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　有鞍点时两支相对势垒误差各 ≤1 kcal/mol。报告失稳力时定位区间宽 ≤0.1 nN；未包围失稳只给上下界。
- **物理与收敛检验**　核对外力做功符号和单位、驻点虚频、双向连接及反应物最小曲率。优化器失败不等同势垒消失，等价路径应按对称性合并。
- **资源账本**　逐力点报所有优化迭代、梯度和 Hessian 成本，计入换根重算及分支追踪。对照纯经典路径的总用时。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告恒力修正的两条开环势垒、最小曲率与失稳区间，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同空间 CASCI、独立 CASSCF 路径与中心差分，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　确定力敏单元是否有可分辨的优先开环方向。真实聚合物的加载速率和链构象需另行建模。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Quantum Chemical Simulations of the Mechanical Activation of Pericyclic Reactions](https://queensu.scholaris.ca/items/c16e1d44-c5a3-474d-9c1b-69ae7a30679a)
- [OpenMechanochem](https://pypi.org/project/OpenMechanochem)
