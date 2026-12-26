<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B30 · DNA 光修复模型中，两根环丁烷键有可分辨的先后断裂倾向吗？

> 生物医药 · 核酸光化学 / 酶修复 · v5 · 前沿 · 量子化学 · SQD

## 生物医药 · 方法迁移

[Compact and Accurate Quantum-Centric Excited-State Simulations via Perturbative Configuration Selection: Closed- and Open-Shell Molecular Benchmarks](https://doi.org/10.1021/acs.jctc.6c01125)

Ham 等 · Journal of Chemical Theory and Computation · 2026-11-24 在线发表 · [出版摘要与补充材料 · 补充材料第 12 页，表 S2](https://doi.org/10.1021/acs.jctc.6c01125.s001)

**文献依据**　作者用多态二阶微扰筛选压缩激发态 SQD 子空间。在包含 LiO₂ 的五组分子测试中，个别拉伸几何误差仍较大。

**待检验的问题**　开壳层选态若在拉伸处漏掉电子局域化分支，可能人为制造协同或逐步开环的偏好。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 胸腺嘧啶环丁烷二聚体自由基阴离子的静态开环能面 |
| 计算规模 | 双重态阴离子，两根 C–C 键各取 4 个伸长量，共 16 个构型。 |
| 可观测量 | 两种单调路径的最小峰高、局域自旋与电荷 |
| 经典基线 | 同空间自旋适配 CI 与经典路径枚举 |
| 量子方法的角色 | 用量子样本构造开壳层子空间，重用相邻网格点的候选组态。 |
| 研发决策 | 决定下一步非绝热模拟应重点加密哪个断键区域，保留两条路径都无法排除的结论。 |

## 基准输入

用顺式同侧胸腺嘧啶二聚体的自由基阴离子，约定总电荷 −1、双重态。以 C5–C5′、C6–C6′ 两个键的初始键长为原点，各延长 0、0.3、0.6、0.9 Å，生成 16 个约束构型，公开几何。

**对照与留出测试**　仅用对角四点选择量子子空间。对其余点以同空间多参考解为准，比较从原点出发只沿一个坐标增加一步的两类单调路径，分别限定第一步断哪根键，寻找最低的路径最大能量。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | A QM/MM Investigation of Thymine Dimer Repair by DNA Photolyase（2009） | [原文](https://infoscience.epfl.ch/items/c63e1a49-583c-4532-907a-6404db42ce4b) |
| 参考文献 R2 | Electron Tunneling Pathways and Role of Adenine in Repair of Cyclobutane Pyrimidine Dimer by DNA Photolyase（2012） | [原文](https://pmc.ncbi.nlm.nih.gov/articles/PMC3354007) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 选做题

**第一步较省能量的路径，全程峰值一定更低吗？**

固定阴离子双重态，对两条桥键各拉长 0、0.3、0.6、0.9 Å，重算 5e5o 的最低双重态。分别约束首步方向，用枚举和动态规划核对路径最高能量的最小值。

数据来源　[PubChem CID 49867761 · 去糖磷酸后构造模型](https://pubchem.ncbi.nlm.nih.gov/compound/49867761)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　16 点相对能最大误差 ≤0.05 eV。两类路径的最小峰高差超过 0.10 eV 且网格加密不换序才报告偏好，否则为未分辨。
- **物理与收敛检验**　核对两根断键轨道、附加电子去向、局域自旋及总自旋。两路径共享端点。静态网格的先后偏好不能当作光解酶动力学时间顺序。
- **资源账本**　逐点报告有效空间、初态重叠、选态维数与对角化次数，对照逐点独立和沿网格复用样本的总开销。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告两种单调路径的最小峰高、局域自旋与电荷，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较同空间自旋适配 CI 与经典路径枚举，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　决定下一步非绝热模拟应重点加密哪个断键区域，保留两条路径都无法排除的结论。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [A QM/MM Investigation of Thymine Dimer Repair by DNA Photolyase](https://infoscience.epfl.ch/items/c63e1a49-583c-4532-907a-6404db42ce4b)
- [Electron Tunneling Pathways and Role of Adenine in Repair of Cyclobutane Pyrimidine Dimer by DNA Photolyase](https://pmc.ncbi.nlm.nih.gov/articles/PMC3354007)
