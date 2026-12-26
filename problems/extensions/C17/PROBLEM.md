<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# C17 · 阿司匹林两种晶型的稳定性排序能承受多大的低频振动误差？

> 交叉方向与算法 · 药物晶型与自由能 · v6 · 前沿 · 量子化学 · SQD / 振幅估计/采样

## 生物医药 · 方法迁移

[ViBra: Configuration Interaction for Anharmonic Vibrational Spectroscopy and Quantum-Sampled Configuration Spaces](https://doi.org/10.1021/acs.jctc.6c01564)

Ligorio 等 · Journal of Chemical Theory and Computation · 2026-09-28 在线发表 · [作者版正文 · 第 6、33–34 页](https://arxiv.org/abs/2607.22850v1)

**文献依据**　ViBra 提供两条后处理路径。可以在量子采样的振动组态中直接对角化，也可先做 EN-PT2 引导的经典扩展。两条路径的精度差不能全归因于量子采样。

**待检验的问题**　振动组态筛选通常关注低激发能，晶型排序却取决于许多小自由能差的抵消。遗漏一个低频模可能比电子能求解误差更重要。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 双模合成自由能模型及阿司匹林晶型 I、II 的真实结构扩展 |
| 计算规模 | 两个双模校准模型，实际晶胞对照为 ACSALA01 和 ACSALA13。 |
| 可观测量 | 两晶型每摩尔自由能之差、热尾与低频模式敏感性 |
| 经典基线 | 收敛双模配分函数，晶体层用周期色散修正 DFT 和声子 |
| 量子方法的角色 | 以量子样本筛选振动组态，在经典端复算配分函数。 |
| 研发决策 | 选择优先精算的振动模或晶体相互作用。控制模型参数由题库指定，不是阿司匹林实测谱。 |

## 基准输入

先做合成双模控制，I 型 40、85 cm⁻¹，II 型 32、95 cm⁻¹，静态 EⅡ−EⅠ=0.30 kJ/mol。两者都加 5(Q₁⁴+Q₂⁴)+2Q₁²Q₂² cm⁻¹，Q=(a+a†)/√2。真实扩展按 ACSALA01、ACSALA13 各自取得并锁定晶胞。谐振子项为 Σᵢωᵢ(nᵢ+1/2)，ωᵢ 以波数给出。

**对照与留出测试**　以 0 K 和 150 K 定组态预算，留出 298.15 K。用全张量截断收敛的配分函数检验量子样本播种和经典能量筛选。真实晶体另以周期色散修正 DFT 和声子为基线。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Reliable and Practical Computational Prediction of Molecular Crystal Polymorphs（2018） | [原文](https://arxiv.org/abs/1803.07503) |
| 参考文献 R2 | The seventh blind test of crystal structure prediction: structure ranking methods（2024） | [原文](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11789160/) |
| 晶体扩展 | Hattori 等研究所列的 CCDC 晶型编号中，选 ACSALA01 和 ACSALA13；须自行取得对应的原始晶胞并报告版本。 | [结构文献](https://doi.org/10.1021/acsomega.4c04782) |

**数据边界**　真实晶体扩展需给出晶胞、每胞分子数和同一理论水平下的力常数。题中双模数值仅用于校准。

## 选做题

**只保留最低几条振动能级，室温自由能是否可信？**

对两组四次振子用同一参考谱，分别只取前 2、8、20、64 根重建配分函数，同时变化单模基底。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　控制模型每温度的 ΔF=FⅡ−FⅠ 绝对误差 ≤0.05 kJ/mol。真实晶型的电子、振动和尺寸总误差区间必须排除零才排序，不能借用合成谱。
- **物理与收敛检验**　核对零点能只计一次、每摩尔分子换算、热尾和模耦合。晶体须处理声学零模、体积和压力，并区分固定体积 F 与定压 G。
- **资源账本**　列每种晶型的力场构造、组态筛选、对角化、热占据采样及结构松弛成本。给出低频模误差到排序翻转的临界值。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告两晶型每摩尔自由能之差、热尾与低频模式敏感性，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较收敛双模配分函数，晶体层用周期色散修正 DFT 和声子，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　选择优先精算的振动模或晶体相互作用。控制模型参数由题库指定，不是阿司匹林实测谱。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Reliable and Practical Computational Prediction of Molecular Crystal Polymorphs](https://arxiv.org/abs/1803.07503)
- [The seventh blind test of crystal structure prediction: structure ranking methods](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11789160/)
