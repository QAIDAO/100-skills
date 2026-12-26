<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# M20 · 富勒烯笼改变的是臭氧的构型能差，还是两种构型共同的能量零点？

> 应用材料 · 限域分子与亚稳材料 · v7 · 进阶 · 量子化学 · QPE / VQE

## 材料计算 · 方法迁移

[Perturbative Variational Quantum Eigensolver via Reduced Density Matrices](https://doi.org/10.1021/acs.jpca.6c02624)

Zheng 等 · The Journal of Physical Chemistry A · 2026-10-07 在线发表 · [作者版正文 · 第 8–11 页](https://arxiv.org/abs/2504.02340v3)

**文献依据**　论文以约化密度矩阵给活性空间 VQE 做微扰修正。在 F₂ 的解离曲线上，内外空间耦合使对角近似的可靠性下降，需与保留耦合的修正比较。

**待检验的问题**　单一限域构型即使解得很准，也缺少区分差异稳定化与共同偏移的对照。必须使笼内外两条能量差可相减。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | C₆₀ 笼内外共用几何的臭氧角度扫描 |
| 计算规模 | 4 个 O–O–O 夹角，每个构型分别计算笼内和自由分子。 |
| 可观测量 | 四个角度的笼内外构型能量双差 |
| 经典基线 | 同空间 CASCI、含外部关联的多参考计算 |
| 量子方法的角色 | 在同源活性空间比较量子能量和外部关联修正。 |
| 研发决策 | 判断哪种构型值得继续做全几何优化、频率和开环路径验证。 |

## 基准输入

从公开 cyclic O₃@C₆₀ 坐标出发，固定碳笼、氧质心和两条 O–O 距离。以同一平面和角平分线将夹角设为原角、80°、100°、116°。移除笼生成完全相同的四个自由片段几何。

**对照与留出测试**　在原角和 80° 选活性空间，留出 100°、116°。对各角相对原角作笼内减笼外双差。对照量子解与同空间 CASCI、含外部相关的经典方法。

### 输入来源 · 公开

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 几何 | cyclic O₃@C₆₀ 完整 60C+3O 坐标 data/geometries/c60-o3-opt.xyz（pyLIQTR v1.1.1 固定 commit） | [原文](https://github.com/isi-usc-edu/pyLIQTR/tree/fdf2a62ac11527bb19687aa2c20405277ec6ef42) |
| 基组与电子态 | C 用 STO-3G、O 用 cc-pVDZ，中性单重态 | [原文](https://arxiv.org/html/2408.13244v2) |
| 活性空间 | 18e12o | 题设 |

**数据边界**　同一笼内 bent 构型与过渡态坐标未公开，无法直接组装相对能。

## 选做题

**笼内外各算一次，配对空间的误差会抵消吗？**

固定碳笼及氧质心，取原角、80°、100° 和 116°。比较 RHF、全配对和 18e12o 单重态 CASCI。双差定义为笼内相对原角的能量变化减去自由三氧的变化。另在移除的碳位保留空基。

数据来源　[pyLIQTR · 63 原子坐标](https://github.com/isi-usc-edu/pyLIQTR/blob/fdf2a62ac11527bb19687aa2c20405277ec6ef42/data/geometries/c60-o3-opt.xyz)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　留出双差相对 CASCI 误差 ≤1 kcal/mol，加入外部相关后若变号则不判稳定化方向。两条单差也须逐点提交。
- **物理与收敛检验**　检查电荷、自旋、最近 C–O 距离与活性空间重叠。单列幽灵基组或一致基组校正，刚性角扫描不能证明动力学稳定。
- **资源账本**　八套电子问题共享总测量预算，列笼环境处理、活性轨道数、测量组、制态重试和高层对照开销。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告四个角度的笼内外构型能量双差，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同空间 CASCI、含外部关联的多参考计算，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断哪种构型值得继续做全几何优化、频率和开环路径验证。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Fullerene-encapsulated Cyclic Ozone for the Next Generation of Nano-sized Propellants via Quantum Computation](https://arxiv.org/html/2408.13244v1)
- [Excited States of Methylene, Polyenes, and Ozone from Heat-Bath Configuration Interaction](https://arxiv.org/abs/1803.05941)
- [Theoretical Prediction on the Thermal Stability of Cyclic Ozone and Strong Oxygen Tunneling](https://lab409chem.ccu.edu.tw/var/file/80/1080/img/1544/ja203428x_si_001.pdf)
