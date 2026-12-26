<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# F10 · 核酸碱基光谱计算中，量子采样值得用在哪些振动组态上？

> 材料模型与动力学 · 分子振动谱与核酸光谱 · v7 · 进阶 · 凝聚态与动力学 · 振幅估计/采样

## 生物医药 · 方法迁移

[Coherent state sampling for molecular vibronic spectra](https://doi.org/10.1038/s41598-026-81252-z)

Konyshev 等 · Scientific Reports · 2026-11-21 在线发表 · [出版正文 · 第 3、7 页](https://www.nature.com/articles/s41598-026-81252-z.pdf#page=7)

**文献依据**　作者在位移主导的线性耦合模型下，将 Huang–Rhys 因子映射为平均光子数。图 5 按完整构型统计收敛。N 个振动模式生成 P 个构型需要 NP 个单模样本。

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

采用随题的四组双模参数。读作者 v2 补充表 I 的初末波数和表 II 的无量纲 α、ζ、ζ′、θ，θ 按弧度，用式 S7 的旋转方向。坐标变换 q′=Lq+√2 α，L=diag(exp ζ′) R(θ) diag(exp(−ζ))，R 的首行为 (cosθ,−sinθ)。初态和末态量子数记 n、m。谱桶编号为 floor[(m·ν′−n·ν)/100]，ν、ν′ 用 cm⁻¹，保留负数。以真空初态且 L 为单位阵的极限独立推导计数分布。

**对照与留出测试**　在 H₂O 和 O₃ 上选择组态预算。留出 NO₂ 和 SO₂ 的全部初态。用完整谐振重叠积分判分。依次只去掉旋转、再去掉压缩，保持位移、初态和谱桶坐标不变。比较完整玻色采样、按能量截断和微扰筛选。扩展题用固定构象的胸腺嘧啶，公开两态频率、位移、模式旋转和非谐项。

[F10-modes.json](inputs/F10-modes.json)　补充表 I、II 的波数、位移、压缩与转角，以及题设初态。
SHA-256 `b94e364ff58a97d74443cb186b9aa205e3b805ca136f8154d728573a2be5cac6`

### 输入来源 · 公开

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 模型参数 | H₂O、O₃、NO₂、SO₂ 的双模参数（PRX 表 II/III，对应 arXiv v2 SI 表 I/II） | [原文](https://arxiv.org/pdf/1908.03598v2) |
| 论文 | Phys. Rev. X 10, 021060 | [原文](https://journals.aps.org/prx/abstract/10.1103/PhysRevX.10.021060) |
| 随题参数 | 初态按 H₂O (0,0)，O₃ (0,0)、(1,0)、(1,2)，NO₂ (0,0)、(1,0)，SO₂ (0,0)、(0,1)。原作者版 PDF 第 11–12 页。 | 表 I、II 逐项核对 |

**数据边界**　不同公式中角度单位和旋转方向的记号存在歧义。本题统一采用弧度与式 S7 的坐标方向。

## 选做题

**总变差很小，弱谱线仍会漏掉多少？**

用生成函数与独立积分交叉核对概率，再关掉模式旋转。在同一弱线定义下，用二项分布计算不同读出预算的期望召回率。

数据来源　[振动模型 · 补充表 I、II](https://arxiv.org/abs/1908.03598v2)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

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

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Boson sampling for molecular vibronic spectra](https://www.nature.com/articles/nphoton.2015.153)
- [Efficient Multiphoton Sampling of Molecular Vibronic Spectra on a Superconducting Bosonic Processor](https://journals.aps.org/prx/abstract/10.1103/PhysRevX.10.021060)
- [Quantum-inspired classical algorithms for molecular vibronic spectra](https://www.nature.com/articles/s41567-023-02308-9)
- [Bridging chemistry and Gaussian boson sampling: a photonic hierarchy of approximations for molecular vibronic spectra](https://www.nature.com/articles/s41534-026-01250-x)
- [Large-scale photonic network with squeezed vacuum states for molecular vibronic spectroscopy](https://www.nature.com/articles/s41467-024-50060-2)
