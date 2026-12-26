<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# F11 · 铜氧氯化物的杂质谱误差主要来自态制备还是响应空间？

> 材料模型与动力学 · 周期强关联材料与嵌入 · v6 · 进阶 · 凝聚态与动力学 · VQE / 动力学/模拟 / 量子嵌入/混合

## 材料计算 · 方法迁移

[Benchmarking Hybrid Quantum-Classical Impurity Solvers for Two-Site Dynamical Mean-Field Theory](https://doi.org/10.1142/s0217984926410071)

Kim 等 · Modern Physics Letters B · 2026-12-14 在线发表 · 出版摘要

**文献依据**　作者在两位点 DMFT 中比较 VQD 与子空间搜索求解粒子及空穴态，分别检验读出校正、后选择和双副本蒸馏。

**待检验的问题**　基态制备误差和响应子空间截断都可能损失谱权。固定其中一个因素时，另一个因素对各谱支的影响有多大？

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | Ca₂CuO₂Cl₂ 铜氧氯化物的有效单带；单杂质加离散浴 |
| 计算规模 | 七站链，−10 至 15 eV 间取 501 个频率点。 |
| 可观测量 | 杂质加减粒子谱、低能谱重与源态残差 |
| 经典基线 | 分扇区 ED、Lanczos |
| 量子方法的角色 | 交叉切换量子基态制备和压缩响应求解两个环节。 |
| 研发决策 | 决定先改进源态还是扩充响应算符。完整 DMFT 和光电子谱对照仍需独立的降维模型与自洽数据。 |

## 基准输入

按 随题 Ca₂CuO₂Cl₂ 模型的七站链、U=3.232 eV 和已舍入参数重建。用 η=0.1 eV、−10 至 15 eV 共 501 点，分别求每个自旋的加粒子和去粒子谱。

**对照与留出测试**　交叉组合 ED 或量子候选基态与完整或压缩响应，保留四套谱。用加粒子支选算符池，冻结后预测去粒子支。用每支同一源态能量作锚点。

[F11.json](inputs/F11.json)　原文与补充表 S2 的标称在位能和杂化参数，单位 eV。
SHA-256 `9af178e592fde8179f6aa9e8717d2371c2de489c347faa4c2ccc121b035925cf`

### 输入来源 · 替代

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 模型 | Ca₂CuO₂Cl₂ 有效单带单杂质 + 离散浴参数（正文与官方 SI） | [原文](https://www.nature.com/articles/s41524-025-01772-6) |
| SI | 官方补充材料 | [原文](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41524-025-01772-6/MediaObjects/41524_2025_1772_MOESM1_ESM.pdf) |

**数据边界**　未舍入参数、原 qEOM 系数、DFT/Wannier/cRPA 与自洽 DMFT 数据未公开。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　候选态全空间残差 ≤0.01 eV，每自旋合谱相对 ED 的积分绝对差 ≤0.05，±0.5 eV 窗内谱重偏差 ≤0.01。
- **物理与收敛检验**　核对模序的费米符号、加减权重和前三个矩。不得用有限频窗重新归一。分别报告未收敛态与非因果自能。
- **资源账本**　比较每扩一组响应算符增加的电路、矩阵元、经典条件数和总时间，与全扇区 ED 和 Lanczos 同精度对照。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告杂质加减粒子谱、低能谱重与源态残差，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较分扇区 ED、Lanczos，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　决定先改进源态还是扩充响应算符。完整 DMFT 和光电子谱对照仍需独立的降维模型与自洽数据。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Dynamical mean field theory for real materials on a quantum computer](https://www.nature.com/articles/s41524-025-01772-6)
- [Dynamical Mean Field Theory for Real Materials on a Quantum Computer](https://arxiv.org/html/2404.09527v1)
- [Efficient Quantum Implementation of Dynamical Mean Field Theory for Correlated Materials](https://arxiv.org/html/2508.05738v4)
