<!-- 由 release/tools/build_problems.py 自同目录的 problem.json 与 BACKGROUND.md 生成，勿手改；改题请改这两个文件 -->

# F11 · 铜氧氯化物的杂质谱误差主要来自态制备还是响应空间？

> 开放题 · 材料模型与动力学 · 周期强关联材料与嵌入 · 题面版本 v4 ·
> 起步难度：进阶（[分级说明](../../../starters/README.md#难度分级)） · 背景：凝聚态与动力学 · 方法：VQE / 动力学/模拟 / 量子嵌入/混合

## 材料计算 · 方法迁移

[Benchmarking Hybrid Quantum-Classical Impurity Solvers for Two-Site Dynamical Mean-Field Theory](https://doi.org/10.1142/s0217984926410071)

Kim 等 · Modern Physics Letters B · 2026-12-14 在线发表 · 出版摘要

**论文结果**　作者在两位点 DMFT 中比较 VQD 与子空间搜索求解粒子及空穴态，分别检验读出校正、后选择和双副本蒸馏。

**待检验的问题**　两位点求解器的误差缓解未必能修复七轨道模型的谱。已有计算提示响应子空间丢掉了权重，仍需在重新制备的态上验证。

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

按 Ca₂CuO₂Cl₂ 参照的七站链、U=3.232 eV 和已舍入参数重建。用 η=0.1 eV、−10 至 15 eV 共 501 点，分别求每个自旋的加粒子和去粒子谱。

**对照与留出测试**　交叉组合 ED 或量子候选基态与完整或压缩响应，保留四套谱。用加粒子支选算符池，冻结后预测去粒子支。用每支同一源态能量作锚点。

### 原案例输入 · 替代

下表说明既有资料的来源。新增参数与留出划分以上文为准。

| 项目 | 内容 | 出处 |
|---|---|---|
| 模型 | Ca₂CuO₂Cl₂ 有效单带单杂质 + 离散浴参数（正文与官方 SI） | [原文](https://www.nature.com/articles/s41524-025-01772-6) |
| SI | 官方补充材料 | [原文](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41524-025-01772-6/MediaObjects/41524_2025_1772_MOESM1_ESM.pdf) |

**尚未公开或需注意：**未舍入参数、原 qEOM 系数、DFT/Wannier/cRPA 与自洽 DMFT 数据未公开。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源以及能推翻或缩小原结论的证据。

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

## 现有参照

[历史参照](REFERENCE.md) 记录先前的输入、计算或审计。新问题按本页的留出条件单独评测。

### 原案例说明

以下保留早期研究背景和当时的资料状态。新增问题的输入、证据与验收要求以上文为准。

### F11｜Ca₂CuO₂Cl₂ 真实晶体的量子 DMFT：杂质谱与 ARPES 对照

<!-- VISUALS:START -->
#### 可视化导读

![F11 研究对象与机制：真实晶体通过杂质模型进入量子端](mechanism.svg)

**图 1 · 真实晶体通过杂质模型进入量子端。** 量子处理的是小杂质问题。杂质格林函数、自能、单粒子谱 A(k,ω)。图形为依据本案文献重绘的概念关系，不表示实际原子坐标、实测曲线或数值比例。

![F11 量子与经典分工及证据边界](workflow.svg)

**图 2 · 计算与验证路径。** QPU 计算小 Anderson 杂质模型的态与响应；经典 DFT、降维、DMFT 自洽与重建材料谱。

**证据边界**　整个晶体并未上 QPU；单站单带、浴离散与自洽误差限制；2026非新的CCOC全流程复现。

图解依据：[R1 · Dynamical mean field theory for real materials on a quantum computer](https://www.nature.com/articles/s41524-025-01772-6)；[R2 · Dynamical Mean Field Theory for Real Materials on a Quantum Computer](https://arxiv.org/html/2404.09527v1)；[R3 · Efficient Quantum Implementation of Dynamical Mean Field Theory for Correlated Materials](https://arxiv.org/html/2508.05738v4)。解释性连线与图形布局由本库整理，未复制论文原图。

[机制图 SVG](mechanism.svg) · [流程图 SVG](workflow.svg)
<!-- VISUALS:END -->

#### 研发决策与价值

CCOC 提供从真实晶体结构出发、最终连接实验谱学的具体材料案例。对本征未掺杂体系应使用关联绝缘母体语境，不能因其属于铜氧化物超导家族就声称计算了超导临界温度。高价值问题是：局域关联使低能谱发生何种重整化，而量子杂质求解是否可靠地保留这一信息。

#### 体系与计算链条

周期 DFT→低能轨道/Wannier 模型→单站 DMFT→Anderson 杂质 H_AIM→格林函数 G→Σ=G₀⁻¹−G⁻¹→更新浴与晶体谱。2025 工作的单杂质轨道加最多六个浴轨道产生十四自旋轨道/比特的表示。浴轨道是有效环境自由度，不是材料内新增十四个原子；原始周期结构与实际量子空间必须分别记录。[R1][R2]

#### 量子/经典职责与目标量

QPU 可以准备杂质基态并测量 qEOM 矩阵，经典经 Lehmann 表示构建响应；另一条路线测实时关联函数后重建 GF。目标包括谱权重、极点、因果性、自能以及 DMFT 残差。单次小 Hamiltonian 求解成功并不意味着噪声下整个自洽循环稳定；最终 A(k,ω) 仍依赖降维、双重计数、相互作用参数和展宽。

#### 核查到的实际研究

Selisko 等 2025 期刊论文以 CCOC 为真实材料案例，报告最多 14 比特硬件计算，采用 qEOM 和校准误差缓解，与 ED 及 ARPES 重整化谱比较。本文同时读取其公开 arXiv 正文和附录，二者算同一研究。[R1][R2]

Hogan 等 2026 独立方法工作利用低秩 Gaussian 子空间和压缩电路；明确把无噪声条件下的 DMFT 收敛，与 IBM 上单杂质加三个浴轨道（8 数据比特、1 辅助）的 GF 提取分开报告。本例把它列作方法更新，不能写成 2026 已在实机复现整个 CCOC 流程。[R3]

#### 经典基线与误差预算

小杂质 ED 是首要真值；扩大浴或多轨道才需 CT-QMC、DMRG 动力学等。应逐层比较 DFT 参数、轨道降维、浴拟合、自洽停止阈值、qEOM 截断、态制备、测量、谱展宽。ED 与 QPU 同模型一致只是求解器验证；与 ARPES 一致是模型加求解器的联合验证。实验谱也有温度、表面、矩阵元及能量零点条件，不应通过任意平移获得“精确一致”。

#### 建议最小复现与验收

输入晶体 CIF、赝势/基组、DFT 泛函、k 网格、局域轨道、U、双重计数、bath 参数、粒子/自旋扇区及原始实验谱。先固定一个 Hamiltonian，用 ED 和理想 qEOM 比较；再加入有限采样/设备；最后独立检查浴数与自洽。验收：G 的谱权重和因果性通过；量子/经典同模型误差可单列；改变浴数和展宽后关键谱结论稳定；真实材料误差不由硬件优劣掩盖。停止：缺少可重建的 Wannier 或 bath 输入；噪声导致非物理谱；自洽误差大于待判别谱差。

#### 下一步重点

该例的输入与输出贴近实际强关联材料工作流，且小杂质模型具备精确经典基线可供严格对标。立项应首先证明“同一问题可公平替换求解器”，再讨论多轨道或非局域关联；不能跳过环境与浴收敛去追求更多比特。

#### 参考文献与访问深度

- **[R1]** [Dynamical mean field theory for real materials on a quantum computer](https://www.nature.com/articles/s41524-025-01772-6)，2025；期刊论文；访问：`search_excerpt`。支持：期刊CCOC、14比特、qEOM与ARPES；正文细节同时核查作者预印本。
- **[R2]** [Dynamical Mean Field Theory for Real Materials on a Quantum Computer](https://arxiv.org/html/2404.09527v1)，2024；预印本；访问：`full_text`。支持：CCOC杂质模型、浴、qEOM、ZNEC与14比特测量；为R1同一研究不是独立复现。
- **[R3]** [Efficient Quantum Implementation of Dynamical Mean Field Theory for Correlated Materials](https://arxiv.org/html/2508.05738v4)，2026；预印本；访问：`full_text`。支持：2026 npj DOI s41524-026-02289-2；低秩Gaussian子空间、无噪声自洽与实机GF区分。

## 如何提交

按 [CONTRIBUTING.md](../../../CONTRIBUTING.md) 把解法放在 `solutions/F11/<你的名字>-<短名>/`，格式见 [解法模板](../../../solutions/_template/SOLUTION.md)。被采纳的解法会按 [沉淀规则](../../../skills/README.md) 提炼为可复用的 skill。
