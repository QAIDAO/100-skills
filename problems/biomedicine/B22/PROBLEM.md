<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B22 · BODIPY 光敏剂的激发能排序能跨取代基保留下来吗？

> 生物医药 · 光敏药物与激发态 · v7 · 热身 · 量子化学 · VQE

## 生物医药 · 方法迁移

[Molecular Excited States using Quantum Subspace Methods: Accuracy, Resource Reduction, and Error-Mitigated Hardware Implementation of q-sc-EOM](https://doi.org/10.1021/acs.jctc.6c00888)

Sundar 等 · Journal of Chemical Theory and Computation · 2026-12-11 在线发表 · [作者版正文 · 第 8–9、11 页](https://arxiv.org/abs/2604.05380v1)

**文献依据**　作者在 IBM Torino 上对最小基组 H₂ 的 q-sc-EOM 做误差缓解，每次用十万次读出、独立重复五次。图 11 中一个激发根改善，其他根略变差，平均误差没有整体降低。

**待检验的问题**　不同激发根受噪声影响不同。母体上的微小能隙误差不能代替取代后亮态身份与排序的检查。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | BODIPY 母体及五个衍生物的垂直激发 |
| 计算规模 | 一个校准体系和五个候选结构，按几何哈希锁定。 |
| 可观测量 | 垂直激发能、低能亮态身份、振子强度与分子间排序 |
| 经典基线 | 同空间 CASCI 及扩大空间敏感性分析 |
| 量子方法的角色 | 变分多态制备后独立核对能量和跃迁偶极。 |
| 研发决策 | 判断需要更高读出精度还是更大的轨道空间，不能由吸收能单独预测光敏疗效。 |

## 基准输入

用随题坐标构建 BODIPY-1。按几何哈希固定其余五个候选，注明编号映射是推定。采用 RHF/cc-pVDZ 与同一套前沿 CAS(4,4) 规则，同时求 S₀ 与最低两个激发单重态。

**对照与留出测试**　仅用母体定算符池与分组，留出五个衍生物。比较态特异 VQE、同空间 CASCI 及 CAS(6,6) 敏感性。用能隙、跃迁偶极和主组态跟踪亮态。

[bodipy1.xyz](inputs/bodipy1.xyz)　BODIPY 母体坐标，单位 Å。
SHA-256 `a0fe9820e46647a114ec98ac7d9327f6de3859ce4fe9db8d775fdaedd9554039`

### 输入来源 · 公开

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 几何 | 六个 BODIPY 衍生物坐标，取自 2019 JCTC 官方 SI（2024 编号 1–6 对应 2019 编号 13、5、4、7、11、25，题设映射，待核实） | [原文](https://ndownloader.figshare.com/files/20156816) |
| 论文 | arXiv:2404.16149v1；结构来源 JCTC 2019 | [原文](https://doi.org/10.1021/acs.jctc.9b00559) |
| 模型 | 不重新优化几何；真空 RHF/cc-pVDZ，前沿 CAS(4e,4o)，另以 CAS6/CAS8 检查 | 题设 |

**数据边界**　作者未提供 2024 与 2019 编号的对应表。

## 选做题

**母体校正能否同时改善衍生物的激发能和排序？**

原补充材料表 S10 依次取 13、5、4、7、11、25 号。以母体求两种空间间的 S₁ 能差修正，固定后用于其余五个候选。比较各自最低两条单重跃迁的振子强度，并按 CAS(6,6) 间隔大于 0.10 eV 的分子对计数。

数据来源　[BODIPY · 2019 年补充材料表 S10](https://doi.org/10.1021/acs.jctc.9b00559.s001)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　五例 S₀→S₁ 的逐例测量 RMSE 均 ≤0.05 eV。参照间隔大于 0.10 eV 的分子对须全部保序，另报振子强度的绝对误差和亮态换根数。
- **物理与收敛检验**　核验单重态、归一和两两正交，误差 ≤10⁻⁶。按能量与按亮度分别排序，近简并时合并报告跃迁强度。区分垂直激发与实验吸收峰。
- **资源账本**　固定每个分子两档总读出 10⁶、10⁷ shots，各重复 32 次。三态共享预算，先导、梯度和误差缓解的附加成本分别披露。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告垂直激发能、低能亮态身份、振子强度与分子间排序，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同空间 CASCI 及扩大空间敏感性分析，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断需要更高读出精度还是更大的轨道空间，不能由吸收能单独预测光敏疗效。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [ΔADAPT-VQE: Toward Accurate Calculation of Excitation Energies on Quantum Computers for BODIPY Molecules With Application in Photodynamic Therapy](https://arxiv.org/html/2404.16149v1)
- [Why do TD-DFT excitation energies of BODIPY/aza-BODIPY families largely deviate from experiment? Answers from electron correlated and multireference methods](https://pubmed.ncbi.nlm.nih.gov/26575559/)
