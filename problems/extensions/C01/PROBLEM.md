<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# C01 · 电池中 Li₂O₄ 重排的能差，对过渡态坐标和轨道选择有多敏感？

> 交叉方向与算法 · 电池与电化学 · v7 · 进阶 · 量子化学 · VQE / SQD

## 材料计算 · 方法迁移

[Compact and Accurate Quantum-Centric Excited-State Simulations via Perturbative Configuration Selection: Closed- and Open-Shell Molecular Benchmarks](https://doi.org/10.1021/acs.jctc.6c01125)

Ham 等 · Journal of Chemical Theory and Computation · 2026-11-24 在线发表 · [出版摘要与补充材料 · 补充材料第 12 页，表 S2](https://doi.org/10.1021/acs.jctc.6c01125.s001)

**文献依据**　作者用多态二阶微扰筛选压缩激发态 SQD 子空间。在包含 LiO₂ 的五组分子测试中，个别拉伸几何误差仍较大。

**待检验的问题**　LiO₂ 小分子的多态采样结果不能解答二聚体势垒。原 SI 的两个过渡态氧坐标重合，需要把坐标假设、活性空间和量子求解误差分开。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 气相 (LiO₂)₂ / Li₂O₄，六原子局部模型 |
| 计算规模 | 反应物、产物和一个推定的过渡态坐标，均为六原子中性单重态。 |
| 可观测量 | 候选几何能差、反应能与轨道跟踪敏感性 |
| 经典基线 | 三套轨道选择的 CASCI |
| 量子方法的角色 | 用多态量子样本和经典子空间求解比较同一组几何。 |
| 研发决策 | 决定是否值得沿该几何继续做电池局部反应路径。未经鞍点验证的数值只称候选几何能差。 |

## 基准输入

R、P 使用 SI 原件。另建候选 TS*，仅把第 3 页 O3.z 从 +0.7057588373 改为 −0.7057588373 Å，保持其余 17 个分量。独立计算并核对 O2–O3 距离。沿用中性单重态和 6-311++G(d,p)。TS* 是推定修正。先用规范 RHF 轨道按能量从零编号，HOMO 为 18，再检查态连续性。

**对照与留出测试**　在 R、P 选采样与轨道跟踪规则，再算 TS* 和沿 O3.z ±0.02 Å 的两个扰动点。与含 HOMO/LUMO 或 HOMO−6/LUMO 的两套 CAS(2,2) 及三轨道 CAS(4,3) 的 CASCI 比较。

### 输入来源 · 公开

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 几何 | Li₂O₄ 反应物 R 与产物 P 原坐标（官方 SI） | [原文](https://api.figshare.com/v2/articles/14128697) |
| 模型设置 | 气相中性单重态，6-311++G(d,p)，作者指定 CAS(2,2) 与 CAS(4,3) | [原文](https://doi.org/10.1021/acs.jpca.0c09530) |
| SI 原件 | PDF SHA-256 6932e45a1f9eea8ed0cf43129da3d3b3c4cedff6b5f0525f7dfdeb23b597b6d4。保留原件，仅在派生副本中试验改号。 | [原文](https://doi.org/10.1021/acs.jpca.0c09530.s001) |

**数据边界**　原 SI 的 TS 坐标重合。推定的 TS* 只作固定几何对照，没有证实作者实际输入，亦未独立验证虚频或 IRC。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　各空间 E(TS*)−E(R) 与 E(P)−E(R) 的求解误差均 ≤1 mHa。另报跨空间、跨几何的差，任一项能改变排序时停止作稳健判断。
- **物理与收敛检验**　查核间距、S²、自然占据和轨道重叠。复现 SI 单点只能支持该假设，确认为势垒还需同一势能面上优化、一条相关虚频及双向 IRC 连接。
- **资源账本**　记录每个几何的样本、去重行列式、子空间维数和筛选工时。对照同一空间的直接 CASCI 及独立逐点采样。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告候选几何能差、反应能与轨道跟踪敏感性，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较三套轨道选择的 CASCI，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　决定是否值得沿该几何继续做电池局部反应路径。未经鞍点验证的数值只称候选几何能差。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Computational Investigations of the Lithium Superoxide Dimer Rearrangement on Noisy Quantum Devices](https://arxiv.org/abs/1906.10675)
- [Supporting Information for Computational Investigations of the Lithium Superoxide Dimer Rearrangement on Noisy Quantum Devices](https://doi.org/10.1021/acs.jpca.0c09530.s001)
