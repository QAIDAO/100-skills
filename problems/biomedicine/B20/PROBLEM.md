<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B20 · 同一个蛋白口袋，量子采样能更常找到低成本的水位点组合吗？

> 生物医药 · 溶剂构型与先导优化 · v7 · 进阶 · 优化与算法 · 量子退火/QAOA

## 生物医药 · 直接延伸

[Practical protein-pocket hydration-site prediction for drug discovery on a quantum computer](https://doi.org/10.1103/gyqr-mv1h)

Loco 等 · Physical Review Research · 2026-09-21 在线发表 · [作者版正文 · 第 8–10 页](https://arxiv.org/abs/2512.08390v2)

**文献依据**　作者从 3D-RISM 水密度构造 QUBO，用门式处理器预测口袋水位点，与晶体水位置比较。分辨率和降维也会影响定位精度，所以优化误差与位置误差应分开。

**待检验的问题**　公开的 71 变量矩阵能检验组合优化，但缺少变量到三维氧坐标的映射。平均能量下降也无法说明有限次采样能否命中好解。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 3b7eL 口袋水候选的 71 变量二次代价矩阵 |
| 计算规模 | 一份 71 变量的口袋水二次模型，按原矩阵计分。 |
| 可观测量 | Q71 成本、命中近最优解的概率及位点映射的可用性 |
| 经典基线 | 精确分支定界或 MILP、模拟退火与贪心局部搜索 |
| 量子方法的角色 | 比较量子优化器和经典提议在相同预算下的完整位串。 |
| 研发决策 | 判断是否值得增加采样深度。只有在位点映射和外部结构验证齐备后才推进到保水或置换假设。 |

## 基准输入

使用随题 3b7eL 的 71 × 71 原始矩阵。按 C(x)=xᵀQx 计分，保留全部耦合。独立推导均匀位串的期望，以两种实现交叉核对。自行建立 MILP 并报告最优性证书或上下界。使用 JSON 数值表，无需执行外部文件。

**对照与留出测试**　以 32 批独立种子校准，再用 64 批新种子比较量子候选、模拟退火和局部搜索。在 64、256、1024 次完整位串提议处记录最佳成本和距最优值 1 以内的命中率。

[B20-nonzero.json](inputs/B20-nonzero.json)　原 Q 矩阵的非零项。每项为从 0 起按行展开的索引和系数，形状 71 × 71，其余项置零。
SHA-256 `5db23cf044840896dd4a6297af1c058ba8e68a349915f6195d6c2564892575a9`

### 输入来源 · 公开

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| QUBO 实例 | 71 变量 Q 矩阵 Q_matrix_nparray_3b7eL_71_variables.pkl（qctrl/notebooks-public 固定 commit） | [原文](https://github.com/qctrl/notebooks-public/tree/073f0a4dfd7e8fdc5ce2d9878aaa83553e1b9a08/fire-opal/apply/resources) |

**数据边界**　随题矩阵不含位点坐标及相匹配的 3D-RISM 格点。将优化指标与位点解释分开报告。

## 选做题

**相同平均目标值是否意味着相同命中率？**

固定公开 Q71，构造严格单翻转局部极小点。另将经独立证明的全局解和空集混合到相同均值。用 64 个配对种子比较两种局部搜索的命中率与区间。

数据来源　[Q-CTRL · 3b7eL 的 71 变量矩阵](https://github.com/qctrl/notebooks-public/tree/073f0a4dfd7e8fdc5ce2d9878aaa83553e1b9a08/fire-opal/apply/resources)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　均匀期望误差 ≤10⁻⁸。主要终点为 256 次时的命中率，相对最强经典法的配对差 95% 区间下界大于零 才判改善。只有解析期望时仅作能量审计。
- **物理与收敛检验**　逐位串回代原矩阵，同时核对 Ising 偏置和端序。有坐标后另按 1 Å 内一对一最大匹配报精确率及召回率，禁止由 QUBO 值直接判定保水。
- **资源账本**　各路限制相同提议数，再给等墙钟比较。包含重启、参数搜索、丢弃串及修复。复用旧样本和新采样分别统计。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告Q71 成本、命中近最优解的概率及位点映射的可用性，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较精确分支定界或 MILP、模拟退火与贪心局部搜索，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断是否值得增加采样深度。只有在位点映射和外部结构验证齐备后才推进到保水或置换假设。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Practical protein-pocket hydration-site prediction for drug discovery on a quantum computer](https://arxiv.org/html/2512.08390v1)
- [Leveraging analog quantum computing with neutral atoms for solvent configuration prediction in drug discovery](https://journals.aps.org/prresearch/abstract/10.1103/PhysRevResearch.6.043020)
- [Water Networks in Complexes between Proteins and FDA-Approved Drugs](https://pmc.ncbi.nlm.nih.gov/articles/PMC9832485/)
