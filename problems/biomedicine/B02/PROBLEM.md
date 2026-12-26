<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B02 · P450 的 oxo 与 water 模型中，QPE 还能分清最近的两个自旋态吗？

> 生物医药 · 药物代谢 / 金属酶 · v8 · 进阶 · 量子化学 · QPE

## 生物医药 · 直接延伸

[Enabling chemically accurate quantum phase estimation in the early fault-tolerant regime via unitary weight concentration](https://doi.org/10.1103/863w-jxzp)

Kanasugi 等 · PRX Quantum · 2026-10-28 在线发表 · [作者版正文 · 第 1–3、32–33 页](https://arxiv.org/abs/2603.22778v3)

**文献依据**　作者以单辅助位 QPE 和随机化演化估算铁硫簇、P450 和 CO₂ 催化模型的容错开销。分析假设已知初态与基态重叠模方的正下界。获得这种初态是独立问题。

**待检验的问题**　活性空间裁剪与有限相位分辨率都可能改变自旋态排序。怎样在两种配位上分别测出这两类误差？

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | P450 活性中心 oxo 和 water 的两套轨道模型 |
| 计算规模 | 两种配位环境各有 A、B 两套积分，每套求二、四、六重态。 |
| 可观测量 | 最低三种自旋态的次序、最近能隙及其跨空间变化 |
| 经典基线 | 逐模型按总自旋投影的 FCI |
| 量子方法的角色 | 将同一套 QPE 相位读出策略从 water 迁移到 oxo，显式计入目标态重叠。 |
| 研发决策 | 决定应增加相位分辨率还是保留更多轨道，不将活性中心态序外推为药物代谢速率。 |

## 基准输入

按随题输入清单核对 oxo、water 的 A 和 B 积分。分别求二、四、六重态最低根，用各文件内部差值。对 B 模型先用锁定能窗的理想 QPE 分布，再加入已声明的试态重叠。

**对照与留出测试**　只用 water 校准寄存器位数与重试数，留出 oxo。对两种配位分别报告 B 的最近自旋对、A 上同标签能隙和 B 上相位读出的误差。用自己独立求得的同空间精确根判定读出误差。

[B02.json](inputs/B02.json)　四套原文积分。h1 为一电子项，eri_s8 按八重对称压缩，ecore_Ha 为能量常数。
SHA-256 `60c5682bf1feebe073702deda2470210c6548b752f1ff96439492d722785cfcb`

[输入清单](input.json)　SHA-256 `27f8eaf24d687a53b0a7033f9074bbc1bae41d1664a2f72024417bcc9754148e`

### 输入来源 · 公开

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 哈密顿量 | 作者公开的自旋无关共同 ROHF 轨道积分（h1、ERI、ecore），覆盖原文 A/B 两个模型 | [原文](https://zenodo.org/records/5941130) |
| 论文 | Goings 等 2022，PNAS 119, e2203533119 | [原文](https://doi.org/10.1073/pnas.2203533119) |

**数据边界**　不应从结构重建替代模型后与原积分结果混比。

## 选做题

**两个配体能共用同一相位精度吗？**

从四套积分独立求三种总自旋的最低根，再比较活性空间引入的相对偏差。在 1 Ha 窗内分别用 12、16、20 位比较两个网格原点。重试数假设目标态权重为 0.25 且有理想态标签。

数据来源　[P450 作者积分 · Zenodo 5941130](https://zenodo.org/records/5941130)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　两种配位各自的最近能隙须保号且绝对误差 ≤ 对应 B 模型精确间距的 10%。置信区间跨零记为未分辨，分别判读出和缩轨。
- **物理与收敛检验**　以原 H 复算自旋投影态残差 ≤ 10⁻⁷ Ha，核对 ecore、能窗折叠及总自旋。切勿把 Mₛ 当 S，也不要跨文件相减总能。
- **资源账本**　固定每种配位的受控演化总时间，比较统一位数与按能隙分配。逐态列相位位数、制备成功率、重试数及 FCI 代价。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告最低三种自旋态的次序、最近能隙及其跨空间变化，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较逐模型按总自旋投影的 FCI，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　决定应增加相位分辨率还是保留更多轨道，不将活性中心态序外推为药物代谢速率。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Reliably assessing the electronic structure of cytochrome P450 on today’s classical computers and tomorrow’s quantum computers](https://doi.org/10.1073/pnas.2203533119)
- [Reducing the runtime of fault-tolerant quantum simulations in chemistry through symmetry-compressed double factorization](https://arxiv.org/abs/2403.03502)
- [Benchmarking the Impact of Active Space Selection on the VQE Pipeline for Quantum Drug Discovery](https://arxiv.org/abs/2512.18203)
