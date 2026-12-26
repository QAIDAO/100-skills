<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B28 · 维生素 B12 的 Co–C 键拉长时，小子空间会漏掉哪支自由基态？

> 生物医药 · 金属辅因子 / 自由基酶 · v5 · 前沿 · 量子化学 · SQD

## 生物医药 · 方法迁移

[Compact and Accurate Quantum-Centric Excited-State Simulations via Perturbative Configuration Selection: Closed- and Open-Shell Molecular Benchmarks](https://doi.org/10.1021/acs.jctc.6c01125)

Ham 等 · Journal of Chemical Theory and Computation · 2026-11-24 在线发表 · [出版摘要与补充材料 · 补充材料第 12 页，表 S2](https://doi.org/10.1021/acs.jctc.6c01125.s001)

**文献依据**　作者用多态二阶微扰筛选压缩激发态 SQD 子空间。在包含 LiO₂ 的五组分子测试中，个别拉伸几何误差仍较大。

**待检验的问题**　面向多个激发根的压缩在拉伸几何仍会失准。对钴胺素，最低能量看似平滑也可能掩盖自由基态身份的突然变化。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 甲基钴胺素 Co–C 均裂的截短模型 |
| 计算规模 | 一个截短簇，在平衡距离及其外侧取 6 个 Co–C 键长。 |
| 可观测量 | 单三重能差、断键轨道自然占据和交叉位置 |
| 经典基线 | 同维经典选态 CI 与同空间 CASCI |
| 量子方法的角色 | 对多个根共享的 SQD 子空间做微扰扩展并跟踪态身份。 |
| 研发决策 | 判断哪段距离必须把多个电子态一起选入，不把 Co–C 模型直接搬到自由基 SAM 的 S–C 反应。 |

## 基准输入

固定一个甲基钴胺素截短模型，公开下轴配体、封端、总电荷和几何。以平衡距离 R₀ 为原点，沿 Co–C 轴移动甲基 0、0.2、0.4、0.6、0.8、1.0 Å。共同空间至少覆盖 σ、σ* 与相关 Co 3d 轨道。

**对照与留出测试**　用前两点选子空间阈值，其余四点比较量子采样加微扰扩展、等维经典选态 CI 和同空间 CASCI。至少跟踪两根单重态与最低三重态。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Theoretical prediction of the Co–C bond strength in cobalamins（2003） | [原文](https://lup.lub.lu.se/record/128729) |
| 参考文献 R2 | Computational study on the difference between the Co–C bond dissociation energy in methylcobalamin and adenosylcobalamin（2005） | [原文](https://iciq.org/research/publication/computational-study-on-the-difference-between-the-co-c-bond-dissociation-energy-in-methylcobalamin-and-adenosylcobalamin) |
| 参考文献 Q1 | Reliably assessing the electronic structure of cytochrome P450 on today's classical computers and tomorrow's quantum computers（2022） | [原文](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9499570/) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 选做题

**只取两个目标自旋的低根，会漏掉什么？**

从晶体给出的 Co–C 距离起，每隔 0.2 Å 刚性移动甲基。对 8e7o 中最低 48 根分别检查 S²、两个低单重态与最低三重态的自然占据，并检验相邻轨道空间。

数据来源　[PDB 1BMT · A 链甲基钴胺素，派生截簇](https://www.rcsb.org/structure/1BMT)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　留出单三重能隙最大误差 ≤0.05 eV，断键轨道自然占据数误差 ≤0.05。若发生交叉，预测应落在参照同一个 0.2 Å 区间。
- **物理与收敛检验**　检查轨道连续性、总自旋和两片段局域自旋。无法稳定分开近简并根时比较子空间投影。有限扫描不当作渐近解离能。
- **资源账本**　每个距离固定同一构型上限，计入多根候选生成、样本恢复与矩阵乘法。记录各态实际共享的构型比例。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告单三重能差、断键轨道自然占据和交叉位置，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同维经典选态 CI 与同空间 CASCI，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断哪段距离必须把多个电子态一起选入，不把 Co–C 模型直接搬到自由基 SAM 的 S–C 反应。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Theoretical prediction of the Co–C bond strength in cobalamins](https://lup.lub.lu.se/record/128729)
- [Computational study on the difference between the Co–C bond dissociation energy in methylcobalamin and adenosylcobalamin](https://iciq.org/research/publication/computational-study-on-the-difference-between-the-co-c-bond-dissociation-energy-in-methylcobalamin-and-adenosylcobalamin)
- [Reliably assessing the electronic structure of cytochrome P450 on today's classical computers and tomorrow's quantum computers](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9499570/)
