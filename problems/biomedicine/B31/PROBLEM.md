<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B31 · 细胞色素 c 氧化酶中，O–O 拉伸时哪条自旋支先变得有利？

> 生物医药 · 生物能量 / 多金属酶 · v5 · 前沿 · 量子化学 · VQE / SQD

## 生物医药 · 方法迁移

[State-averaged quantum algorithms for multiconfigurational surface chemistry: A benchmark on Rh@TiO2(110)](https://doi.org/10.1063/5.0339816)

Larsson 等 · The Journal of Chemical Physics · 2026-08-25 在线发表 · [作者版正文 · 第 12–13、16 页](https://arxiv.org/abs/2604.17925v1)

**文献依据**　Rh 掺杂 TiO₂ 吸附 NO 的嵌入模型存在多个态交叉。作者在固定轨道下测试态平均算法，发现交叉附近误差和初始化相关，扩大拟设仍可能遇到优化困难。

**待检验的问题**　在存在电子转移的金属位点上，按能量从低到高编号很容易把不同电子构型连成同一条曲线。双核中心还有铁、铜局域自旋的多种耦合方式。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 细胞色素 c 氧化酶血红素 a₃ 与 Cu_B 双核中心的氧配位模型 |
| 计算规模 | 一个 Fe–Cu 截短簇，6 个 O–O 距离各算两个总自旋。 |
| 可观测量 | 自旋支能差、局域自旋、自然占据与交叉区间 |
| 经典基线 | 同空间自旋适配 CI |
| 量子方法的角色 | 比较独立制态与共享轨道的多态量子求解。 |
| 研发决策 | 选择需要纳入显式质子转移与自旋轨道耦合的几何区间，不能凭此证明质子泵机制。 |

## 基准输入

冻结一套含血红素 a₃、Cu_B、近端配体与氧的截短簇。提交封端、质子数、总电荷及两个允许的总自旋。固定其余重原子，沿原 O–O 方向扫描 1.3–2.3 Å，步长 0.2 Å。

**对照与留出测试**　在两个端点冻结轨道投影及态平均权重，比较独立变分求解与共享轨道多态求解。以同空间自旋适配 CI 为对照，在四个内点计算带符号的自旋能差。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | O-O bond splitting mechanism in cytochrome oxidase（2000） | [原文](https://pubmed.ncbi.nlm.nih.gov/11001098/) |
| 参考文献 Q1 | Reliably assessing the electronic structure of cytochrome P450 on today's classical computers and tomorrow's quantum computers（2022） | [原文](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9499570/) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 选做题

**只比较两条自旋支，会漏掉更低的态吗？**

用 PDB 2ZXW 派生的中性铁铜截簇，沿桥氧方向对称改变 O–O 距离。每点在 7e7o 的 Mₛ=1/2 块取最低 48 根，按 S² 识别多重态。另做一阶约化密度矩阵和 ROHF 能量回算。

数据来源　[PDB 2ZXW · A 链铁铜位点，派生截簇](https://www.rcsb.org/structure/2ZXW)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　内点最大能差误差 ≤0.05 eV。当参照变号时须给出同一交叉区间，靠近零的端点加密至 0.05 Å 后仍无法分辨则标为不确定。
- **物理与收敛检验**　逐点核验 Fe、Cu 和 O₂ 的局域自旋与自然占据，固定布居分区。标记根切换。自旋无关曲线的交叉不能推算系间窜越速率。
- **资源账本**　固定每点两支合计的能量与重叠测量预算，记录轨道优化、态平均、门深和自旋投影损失。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告自旋支能差、局域自旋、自然占据与交叉区间，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同空间自旋适配 CI，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　选择需要纳入显式质子转移与自旋轨道耦合的几何区间，不能凭此证明质子泵机制。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [O-O bond splitting mechanism in cytochrome oxidase](https://pubmed.ncbi.nlm.nih.gov/11001098/)
- [Reliably assessing the electronic structure of cytochrome P450 on today's classical computers and tomorrow's quantum computers](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9499570/)
