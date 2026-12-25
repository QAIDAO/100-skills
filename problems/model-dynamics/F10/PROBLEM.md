<!-- 由 release/tools/build_problems.py 自同目录的 problem.json 与 BACKGROUND.md 生成，勿手改；改题请改这两个文件 -->

# F10 · 核酸碱基光谱计算中，量子采样值得用在哪些振动组态上？

> 开放题 · 材料模型与动力学 · 分子振动谱与核酸光谱 · 题面版本 v5 ·
> 起步难度：进阶（[分级说明](../../../starters/README.md#难度分级)） · 背景：凝聚态与动力学 · 方法：振幅估计/采样

## 生物医药 · 方法迁移

[Coherent state sampling for molecular vibronic spectra](https://doi.org/10.1038/s41598-026-81252-z)

Konyshev 等 · Scientific Reports · 2026-11-21 在线发表 · [出版正文 · 第 3、7 页](https://www.nature.com/articles/s41598-026-81252-z.pdf#page=7)

**论文结果**　作者在位移主导的线性耦合模型下，将 Huang–Rhys 因子映射为平均光子数。图 5 按完整构型统计收敛。N 个振动模式生成 P 个构型需要 NP 个单模样本。

**待检验的问题**　相干态采样能重建位移主导的谱。加入模式旋转、频率变化或初态振动激发后，最先丢失的可能是强度较低但能区分结构的谱带。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 四个分子的双模光谱，扩展对象为胸腺嘧啶 |
| 计算规模 | 4 种分子、8 组双模初态，对照保留和去掉模旋转的结果。 |
| 可观测量 | 分桶谱、弱峰召回率与截断遗漏概率 |
| 经典基线 | 完整谐振重叠积分及经典微扰选态 |
| 量子方法的角色 | 用量子样本确定候选振动组态，经典端求解振动 CI。 |
| 研发决策 | 确定哪些振动子空间值得采样。双模通过后仍须用独立多模计算才能解释真实碱基谱带。 |

## 基准输入

采用随题的四组双模参数。读作者 v2 补充表 I 的初末波数和表 II 的无量纲 α、ζ、ζ′、θ，θ 按弧度，用式 S7 的旋转方向。坐标变换 q′=Lq+√2 α，L=diag(exp ζ′) R(θ) diag(exp(−ζ))，R 的首行为 (cosθ,−sinθ)。初态和末态量子数记 n、m。谱桶编号为 floor[(m·ν′−n·ν)/100]，ν、ν′ 用 cm⁻¹，保留负数。初态取真空且 L 为单位阵时，两个计数是均值为 |αᵢ|² 的独立 Poisson 变量。

**对照与留出测试**　在 H₂O 和 O₃ 上选择组态预算。留出 NO₂ 和 SO₂ 的全部初态。用完整谐振重叠积分判分。依次只去掉旋转、再去掉压缩，保持位移、初态和谱桶坐标不变。比较完整玻色采样、按能量截断和微扰筛选。扩展题用固定构象的胸腺嘧啶，公开两态频率、位移、模式旋转和非谐项。

**[本地校准](../../../starters/benchmarks/README.md)**　积分计算四种分子跃迁的八组双模谐振谱。用相同频率分桶，比较省掉旋转与仅保留位移时的总变差和弱峰召回。不包含胸腺嘧啶或非谐结果。

```bash
python -B starters/benchmarks F10
```

### 原案例输入 · 公开

下表说明既有资料的来源。新增参数与留出划分以上文为准。

| 项目 | 内容 | 出处 |
|---|---|---|
| 模型参数 | H₂O、O₃、NO₂、SO₂ 的双模参数（PRX 表 II/III，对应 arXiv v2 SI 表 I/II） | [原文](https://arxiv.org/pdf/1908.03598v2) |
| 论文 | Phys. Rev. X 10, 021060 | [原文](https://journals.aps.org/prx/abstract/10.1103/PhysRevX.10.021060) |
| 随题参数 | 初态按 H₂O (0,0)，O₃ (0,0)、(1,0)、(1,2)，NO₂ (0,0)、(1,0)，SO₂ (0,0)、(0,1)。原作者版 PDF 第 11–12 页，文件与参数哈希分别见随题参数和校准输入清单。 | [表 I、II 逐项核对](../../../starters/benchmarks/F10-modes.json) |

**尚未公开或需注意：**参数表把 θ 标为度，但只有弧度解释与硬件表一致；A7/S7 与 A8/S8 的旋转生成元方向相反。参照按弧度与 A7 处理。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源以及能推翻或缩小原结论的证据。

- **目标精度**　每条留出谱的总变差 ≤0.02。真值权重在 [0.001, 0.01] 的弱谱桶至少找回 90%，找回指估计值为真值的 0.5 至 2 倍，含端点。无合格弱峰时不计召回。另报估计落在该区间而真值不在其中的桶数。
- **物理与收敛检验**　遗漏概率单列为最后一桶，不能只在命中组态中归一。检查模式排序、频率单位和简并子空间旋转。
- **资源账本**　计入光源或状态制备、无效光子事件、选态、矩阵元及 VCI 对角化，比较达到相同召回率所需总成本。独立逐模采样时，N 模 P 个构型按 NP 次单模读出计。另列并行光路数和墙钟时间。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告分桶谱、弱峰召回率与截断遗漏概率，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较完整谐振重叠积分及经典微扰选态，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　确定哪些振动子空间值得采样。双模通过后仍须用独立多模计算才能解释真实碱基谱带。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 现有参照

[历史参照](REFERENCE.md) 记录先前的输入、计算或审计。新问题按本页的留出条件单独评测。

### 原案例说明

以下保留早期研究背景和当时的资料状态。新增问题的输入、证据与验收要求以上文为准。

### F10｜分子振电子光谱：玻色采样示范与经典可解边界

<!-- VISUALS:START -->
#### 可视化导读

![F10 研究对象与机制：振动模式映射为光学玻色模式](mechanism.svg)

**图 1 · 振动模式映射为光学玻色模式。** 采样复杂性与谱任务须区分。Franck–Condon 权重、分辨率指定的谱形、振动态分配。图形为依据本案文献重绘的概念关系，不表示实际原子坐标、实测曲线或数值比例。

![F10 量子与经典分工及证据边界](workflow.svg)

**图 2 · 计算与验证路径。** 振动模式映射玻色模式；位移、压缩和线性混合实现谐振态变换。

**证据边界**　谐振零温分桶谱不能直接借 GBS 采样复杂性宣称优势；非谐更复杂任务需另证。

图解依据：[R1 · Boson sampling for molecular vibronic spectra](https://www.nature.com/articles/nphoton.2015.153)；[R2 · Efficient Multiphoton Sampling of Molecular Vibronic Spectra on a Superconducting Bosonic Processor](https://journals.aps.org/prx/abstract/10.1103/PhysRevX.10.021060)；[R3 · Quantum-inspired classical algorithms for molecular vibronic spectra](https://www.nature.com/articles/s41567-023-02308-9)；[R4 · Bridging chemistry and Gaussian boson sampling: a photonic hierarchy of approximations for molecular vibronic spectra](https://www.nature.com/articles/s41534-026-01250-x)；[R5 · Large-scale photonic network with squeezed vacuum states for molecular vibronic spectroscopy](https://www.nature.com/articles/s41467-024-50060-2)。解释性连线与图形布局由本库整理，未复制论文原图。

[机制图 SVG](mechanism.svg) · [流程图 SVG](workflow.svg)
<!-- VISUALS:END -->

#### 决策与价值

振电子谱可解释光吸收或光电子谱的峰形、模式贡献和几何变化，对发光分子、光敏化学物及分子鉴别有价值。真正应比较的是达到指定实验分辨率和误差的谱形成本。本例特别适合开展“先排除不必要量子资源”的技术审查，因为原始提案与最新经典进展之间已有实质变化。

#### 任务与精确范围

Franck–Condon 近似中，跃迁强度与 |〈v′|v〉|² 相关，两电子态的正规模式通过 Duschinsky 旋转及位移关联。对谐振模型，位移、压缩和模式混合对应光学或微波玻色操作。逐个振动态的联合采样、全部跃迁概率列表，以及有限分辨率的一维谱线，是三个不同输出任务；量子复杂性陈述必须说明具体是哪一个。[R1][R3]

#### 混合工作流

经典电子结构计算平衡构型、Hessian、正规模、电子跃迁能和必要的跃迁偶极；编译玻色变换；硬件采样光子数；将样本按振动能量加权成谱；加入与实验一致的展宽。输入 Hamiltonian 和近似准确性通常先于采样误差成为瓶颈。谐振及 Condon 假设若不足，应先升级物理模型，再估计量子资源。

#### 文献脉络与反证

2015 Huh 等提出振电子谱与玻色采样映射，并给分子例子。[R1] 2020 Wang 等在两个超导玻色模式上实施谱采样，展示 H₂O、O₃、NO₂、SO₂ 的可编程小模型及每模至 15 光子读出。[R2] 2024 光子网络也测试甲酸和胸腺嘧啶谱。[R5]

必须同时纳入 Oh 等 2024 年高效经典谐振谱算法：其结论否定相应零温谱任务作为量子优势候选的泛化说法。[R3] 2026 Eickmann 等进一步展示甲酸可用更简单的线性耦合/相干态方案，并获得优于先前 GBS 演示的相似度。因此不能以“GBS 已有复杂性优势”替代化学任务验证。[R4]

#### 强经典比较及资源

对照至少包括时间相关函数/生成函数、模式预筛选和 R3 所定义算法；不能只用枚举所有组合的低效经典代码。资源需报告模式数、压缩量、损耗、探测效率、截断占据和有效样本率。“15 光子每模”是读出能力，不是 15 个独立分子振动。需要非谐性、非 Condon 或非高斯初态时，重新审核算法适用范围，不能把它们一概视作已证明的优势出口。

#### 建议试点与验收

输入从甲酸开始，包括两电子态构型/频率、Duschinsky 矩阵、位移、展宽和强度归一化。比较线性耦合、parallel approximation、完整谐振模型及量子/经典同任务实现。验收：在固定谱分辨率下报告峰位误差、归一化强度距离、重要峰召回和端到端时间；若简单近似已满足化学误差，结论应是无需 GBS。只有新增物理带来的差异显著超过输入/实验误差才升级任务。停止条件：只比较全振动态枚举成本、忽略损耗后选择、把能量分桶和联合分布混为同一输出。

#### 下一步判断

此路线仍有谱学与硬件控制研究价值，但简单谐振模型的直接商业加速预期应保持审慎。下一步应寻找明确的化学精度需求与经典瓶颈，而不是增加光子数后重用原有“指数加速”口号。

#### 参考文献与访问深度

- **[R1]** [Boson sampling for molecular vibronic spectra](https://www.nature.com/articles/nphoton.2015.153)，2015；期刊论文；访问：`abstract`。支持：理论映射及甲酸/胸腺嘧啶示例；不是当年实机应用。
- **[R2]** [Efficient Multiphoton Sampling of Molecular Vibronic Spectra on a Superconducting Bosonic Processor](https://journals.aps.org/prx/abstract/10.1103/PhysRevX.10.021060)，2020；期刊论文；访问：`abstract`。支持：双模硬件、至15光子读出、H₂O/O₃/NO₂/SO₂谱。
- **[R3]** [Quantum-inspired classical algorithms for molecular vibronic spectra](https://www.nature.com/articles/s41567-023-02308-9)，2024；期刊论文；访问：`abstract`。支持：谐振零温谱任务的高效经典方法及优势主张边界。
- **[R4]** [Bridging chemistry and Gaussian boson sampling: a photonic hierarchy of approximations for molecular vibronic spectra](https://www.nature.com/articles/s41534-026-01250-x)，2026；期刊论文；访问：`full_text`。支持：化学近似与光子资源层级、甲酸相干态实验、原始输入计算方法。
- **[R5]** [Large-scale photonic network with squeezed vacuum states for molecular vibronic spectroscopy](https://www.nature.com/articles/s41467-024-50060-2)，2024；期刊论文；访问：`abstract`。支持：光子网络中的甲酸及胸腺嘧啶谱示范。

## 如何提交

按 [CONTRIBUTING.md](../../../CONTRIBUTING.md) 把解法放在 `solutions/F10/<你的名字>-<短名>/`，格式见 [解法模板](../../../solutions/_template/SOLUTION.md)。被采纳的解法会按 [沉淀规则](../../../skills/README.md) 提炼为可复用的 skill。
