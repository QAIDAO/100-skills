<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# M07 · 硅酸亚铁锂脱锂电压要分辨 50 mV，三项总能各需多准？

> 应用材料 · 电池电子结构 · v6 · 前沿 · 量子化学 · QPE

## 材料计算 · 方法迁移

[Enabling chemically accurate quantum phase estimation in the early fault-tolerant regime via unitary weight concentration](https://doi.org/10.1103/863w-jxzp)

Kanasugi 等 · PRX Quantum · 2026-10-28 在线发表 · [作者版正文 · 第 1–3、32–33 页](https://arxiv.org/abs/2603.22778v3)

**文献依据**　作者以单辅助位 QPE 和随机化演化估算铁硫簇、P450 和 CO₂ 催化模型的容错开销。分析假设已知初态与基态重叠模方的正下界。获得这种初态是独立问题。

**待检验的问题**　一个晶胞的 QPE 成本不能直接换成电压精度。金属锂参照、磁态和多晶型选择都会传入同一能量差。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 循环后的 Li₂FeSiO₄、LiFeSiO₄ 晶胞与金属锂 |
| 计算规模 | 两种锂含量的晶胞与金属锂参照，三个总能共同决定电压。 |
| 可观测量 | 脱锂电压、三端点误差传递与磁序漂移 |
| 经典基线 | 统一周期设置的高精度参照与加密 k 网格 |
| 量子方法的角色 | 分别估计正极、脱锂态与金属参照的周期 QPE 成本。 |
| 研发决策 | 判断电压分辨率瓶颈来自金属锂参照、正极电子精度还是晶体模型。 |

## 基准输入

用 Eames SI 表 S7、S8 的循环后结构建成对晶胞，按化学式单位归一。固定金属 Li 参照和共同周期计算设置。定义 V=[E(LiFeSiO₄)+E(Li)−E(Li₂FeSiO₄)]/e。

**对照与留出测试**　以三个端点的低截断计算估计成本斜率。冻结等精度与最小总成本两套分配，留出加密 k 网格及第二种磁序，用同一批高精度周期参照复算电压。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 资源参数 | TFermion first_quantization 分支 parameters/Li2FeSiO4_6-31G_100（commit 798d5df）：N_grid=1.159e6、η=156、Ω=1145.166 | [原文](https://github.com/PabloAMC/TFermion/tree/first_quantization) |
| 晶体参考 | Eames 等 2012 官方 SI | [原文](https://api.figshare.com/v2/articles/2514904) |

**数据边界**　原文没有坐标、轨道或积分；完整配置中各核的位置相位无法从晶胞参数唯一确定。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　每转移一个电子的三项最坏误差和 ≤0.05 eV。网格或磁序引起的变化若超过 50 mV，算法达标也须单列模型限制。
- **物理与收敛检验**　核对每胞化学式数、Li 守恒、金属基态及能量零点。S7 的反 βII 结构不可冒充 TFermion 参数对应的原始 βII。
- **资源账本**　逐端点报平面波数、电子数、制态概率、截断和相位预算、逻辑位及总 Toffoli。比较三项成本和与最慢项并行时间。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告脱锂电压、三端点误差传递与磁序漂移，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较统一周期设置的高精度参照与加密 k 网格，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　判断电压分辨率瓶颈来自金属锂参照、正极电子精度还是晶体模型。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Simulating key properties of lithium-ion batteries with a fault-tolerant quantum computer](https://arxiv.org/abs/2204.11890)
- [Evaluating the evidence for exponential quantum advantage in ground-state quantum chemistry](https://www.nature.com/articles/s41467-023-37587-6)
- [Quantum simulation of battery materials using ionic pseudopotentials](https://quantum-journal.org/papers/q-2023-07-10-1049/)
