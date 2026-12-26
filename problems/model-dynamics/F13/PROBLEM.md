<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# F13 · 两位点 DMFT 的读出噪声会把 Mott 转变推到哪里？

> 材料模型与动力学 · 强关联嵌入与自洽 · v6 · 前沿 · 凝聚态与动力学 · VQE / 动力学/模拟 / 量子嵌入/混合

## 材料计算 · 直接延伸

[Benchmarking Hybrid Quantum-Classical Impurity Solvers for Two-Site Dynamical Mean-Field Theory](https://doi.org/10.1142/s0217984926410071)

Kim 等 · Modern Physics Letters B · 2026-12-14 在线发表 · 出版摘要

**文献依据**　作者在两位点 DMFT 中比较 VQD 与子空间搜索求解粒子及空穴态，分别检验读出校正、后选择和双副本蒸馏。

**待检验的问题**　单轮求解误差可以被自洽反馈放大，接近绝缘解时，极弱的跃迁也可能形成假的金属固定点。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#材料计算)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 半填充、无限配位 Bethe 晶格 Hubbard 模型的一杂质一浴近似 |
| 计算规模 | 一个杂质和一个浴轨道，7 个相互作用强度，含 U=6 附近的加密点。 |
| 可观测量 | 准粒子权重 Z、杂化 V 的固定点与临界 U |
| 经典基线 | 两位点 ED、自能斜率解析解 |
| 量子方法的角色 | 在 DMFT 循环中求粒子及空穴能量和跃迁权重。 |
| 研发决策 | 确定临界区何时应增加每轮测量，何时应更换求解器。临界值只属于两位点近似。 |

## 基准输入

半填充 Bethe 晶格取跃迁二阶矩 1。杂质相互作用 U(n↑−1/2)(n↓−1/2)，浴能为零，杂化 V。由自能零频斜率得 Z，用 V新²=Z 更新。U=2、4、5.5、5.9、6、6.1、7。

**对照与留出测试**　用 2 和 4 校准极点、读出与混合系数。固定后从 V=0.2、1 双向启动，对照每轮 ED 与解析 Z=36V²/(36V²+U²)。在临界区另以 0.05 间隔扫描。

### 输入来源 · 自建

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 参考文献 R1 | Self-Consistent Determination of Single-Impurity Anderson Model Using Hybrid Quantum-Classical Approach on a Spin Quantum Simulator（2024） | [原文](https://arxiv.org/html/2410.07808v1) |
| 参考文献 R2 | Hybrid Quantum-Classical Approach to Correlated Materials（2016） | [原文](https://doi.org/10.1103/PhysRevX.6.031045) |

**数据边界**　这道题的完整应用仍需自建输入。请公开采用的模型参数、生成步骤、单位和 SHA-256。

## 选做题

**临界点附近，读出偏差会制造金属性吗？**

两位点 DMFT 从两种杂化强度启动，给自洽更新加入 0 或 0.001 的固定偏差。逐步比较极点公式与解析固定点，步差低于 10⁻⁸ 才计为收敛，最多 500 轮。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　两启动点收敛后 |ΔZ|≤0.02，按正支外推至 Z=0 的 Uc 与两位点解相差 ≤0.1。超出迭代预算的点标未收敛。
- **物理与收敛检验**　检查粒子空穴镜像、总谱重与因果性。跟踪 V新−V 的符号和固定点稳定性，不能把 V=0 的平凡解当作唯一解。
- **资源账本**　分别核算无缓解、读出校正、后选择及双副本方案的总制备数、有效样本和自洽轮数。与两轨道 ED 的总时间并排报告。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告准粒子权重 Z、杂化 V 的固定点与临界 U，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较两位点 ED、自能斜率解析解，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　确定临界区何时应增加每轮测量，何时应更换求解器。临界值只属于两位点近似。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。选做题单独报告，不影响主问题验收。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Self-Consistent Determination of Single-Impurity Anderson Model Using Hybrid Quantum-Classical Approach on a Spin Quantum Simulator](https://arxiv.org/html/2410.07808v1)
- [Hybrid Quantum-Classical Approach to Correlated Materials](https://doi.org/10.1103/PhysRevX.6.031045)
