<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# B01 · 氮化酶 FeMoco 的低自旋能隙值得用多高精度的 QPE？

> 生物医药 · 生物催化 / 容错资源 · v7 · 前沿 · 量子化学 · QPE / 量子嵌入/混合

## 生物医药 · 直接延伸

[Enabling chemically accurate quantum phase estimation in the early fault-tolerant regime via unitary weight concentration](https://doi.org/10.1103/863w-jxzp)

Kanasugi 等 · PRX Quantum · 2026-10-28 在线发表 · [作者版正文 · 第 1–3、32–33 页](https://arxiv.org/abs/2603.22778v3)

**文献依据**　作者以单辅助位 QPE 和随机化演化估算铁硫簇、P450 和 CO₂ 催化模型的容错开销。分析假设已知初态与基态重叠模方的正下界。获得这种初态是独立问题。

**待检验的问题**　压缩哈密顿量可以少用门，但两个自旋扇区的截断偏差未必抵消。若态制备重叠很低，省下的门还可能被重试耗尽。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 氮化酶 FeMo 辅因子的 Reiher 结构 1 与两个嵌套轨道窗口 |
| 计算规模 | 从 54e54o 积分取 8e8o 和 10e10o 两个嵌套窗口。 |
| 可观测量 | E(S=1)−E(S=0)、扇区残差与制备成功率 |
| 经典基线 | 自旋分辨 FCI，较大空间用收敛的 DMRG |
| 量子方法的角色 | 对同一组积分压缩前后分别做单辅助位 QPE，再把两态的失败率和成本合并。 |
| 研发决策 | 决定压缩方案能否用于下一档自旋能隙计算，不凭轨道窗口判定天然固氮路径。 |

## 基准输入

只用 Reiher 结构 1 的 54e54o 积分。按文件顺序从 1 编号。校准时冻结前 23 个双占轨道、保留第 24–31 轨道做 8e8o；检验时冻结前 22 个双占轨道，保留第 23–32 轨道做 10e10o。其余轨道置空，重算冻结核贡献。

**对照与留出测试**　比较未压缩与压缩的单辅助位 QPE。用 8 轨道选截断和步长，在 10 轨道一次性预测 E(S=1)−E(S=0)，以同空间自旋分辨 FCI 核对。另列 54 轨道外推。

### 输入来源 · 公开

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 哈密顿量 | Reiher 2017 结构 1 的 54e54o 积分 eri_reiher.h5（OpenFermion 固定 commit），S=0、电荷 +3 | [原文](https://github.com/quantumlib/OpenFermion/blob/60a6e1ab3362b6e580a3a96ebf24e42680c78799/src/openfermion/resource_estimates/integrals/eri_reiher.h5) |
| 论文 | Reiher 等 2017，arXiv:1605.03590 | [原文](https://arxiv.org/abs/1605.03590) |

**数据边界**　Li 等 2019 指出该空间缺少代表性开壳层；不要与 113e76o 输入混用。

## 选做题

**扩大活性空间后，两个自旋扇区能否各自收敛？**

从同一 54e54o 原积分出发，沿原文件次序将最低 (54−n)/2 条轨道双占冻结，保留随后 n 条轨道。令 n=8、10，在题设两个自旋投影中分别求最低根并检查总自旋和残差。另按表 VII 核算母空间的维数。

数据来源　[OpenFermion · Reiher 54e54o](https://github.com/quantumlib/OpenFermion/blob/60a6e1ab3362b6e580a3a96ebf24e42680c78799/src/openfermion/resource_estimates/integrals/eri_reiher.h5)

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　两档的能隙绝对误差均 ≤ 1.0 mHa，且误差区间不跨零才判态序。大空间无独立能隙参照时只报资源。
- **物理与收敛检验**　对两态分别列出轨道投影、压缩和有限相位分辨率的影响。校验电子数、S²、能量方差和初态重叠。任意连续轨道窗口只作数值压力测试。
- **资源账本**　两方案固定总失败概率 0.05，逐态列制备、选择、受控演化、合成旋转和重试成本。用多组重叠假设给出总成本交叉点。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告E(S=1)−E(S=0)、扇区残差与制备成功率，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较自旋分辨 FCI，较大空间用收敛的 DMRG，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　决定压缩方案能否用于下一档自旋能隙计算，不凭轨道窗口判定天然固氮路径。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Elucidating Reaction Mechanisms on Quantum Computers](https://arxiv.org/abs/1605.03590)
- [Reducing the runtime of fault-tolerant quantum simulations in chemistry through symmetry-compressed double factorization](https://arxiv.org/abs/2403.03502)
