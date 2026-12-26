<!-- 从同目录的 problem.json 生成，修改题目请编辑源文件 -->

# F07 · 光敏分子模型穿过锥形交叉后，波包的干涉暗纹还能被读出吗？

> 材料模型与动力学 · 光敏分子与非绝热动力学 · v6 · 进阶 · 凝聚态与动力学 · 动力学/模拟

## 生物医药 · 方法迁移

[Simulating high-accuracy nuclear motion Hamiltonians using discrete variable representation and Walsh–Hadamard QROM on fault-tolerant quantum computers](https://doi.org/10.1088/2058-9565/ae9d1b)

Szczepanik 等 · Quantum Science and Technology · 2026-09-07 在线发表 · [作者版正文 · 第 16、18、20–22 页](https://arxiv.org/abs/2510.19062v2)

**文献依据**　论文用离散变量表示与 Walsh–Hadamard QROM 编码振转哈密顿量，以 J=0 的水分子估算分块编码的 T 门和辅助位开销。该开销不能直接代替一次动力学或谱测量的总成本。

**待检验的问题**　核振动编码可控制静态能级误差，交叉附近的暗纹却依赖两条路径的相对相位。只测电子布居可能完全漏掉失真。

[共同评测约定](../../../problems/RESEARCH.md#评测约定) · [按应用浏览研究题](../../../problems/RESEARCH.md#生物医药)

## 题面

| 环节 | 内容 |
|---|---|
| 研究体系 | 光敏分子的双模 Jahn–Teller 交叉模型 |
| 计算规模 | 两振动模和两个电子态，对照两个电子初态。 |
| 可观测量 | 锥形交叉附近的局域概率、电子布居与几何相位 |
| 经典基线 | Fourier DVR、振子基 Krylov |
| 量子方法的角色 | 比较坐标与 Fock 编码下的双模振电传播和窗口读出。 |
| 研发决策 | 选择光化学波包实验的观测窗口。该两模测试不预测真实光敏药物产率。 |

## 基准输入

用两模 h=n₁+n₂+1+1.5(ZQ₁+XQ₂)，Q=(a+a†)/√2。起态为 Z±、α₁=−1.5/√2、α₂=0。以 T=2π 为一周期，测 Q₁>0、|Q₂|≤0.25 内的概率及电子分态结果。

**对照与留出测试**　Z+ 分支选网格和步长，Z− 留出。在 t/T=0、0.25、0.5、0.75、1、1.5、2 比较 DVR、Fock 空间 Krylov 和量子传播。另用加 0.2Y 打开能隙的模型检验对比度。

### 输入来源 · 替代

按上文约定冻结参数和留出划分。需要自行构建的输入，请一并提交生成步骤。

| 项目 | 内容 | 出处 |
|---|---|---|
| 模型 | 原文两模振电模型：h = n₁ + n₂ + 1 + 1.5(Z Q₁ + X Q₂) | [原文](https://arxiv.org/html/2211.07320v3) |

**数据边界**　丙二烯阳离子、丁三烯阳离子、吡嗪的完整振电参数未整理。

## 什么算解

### 定量验收与资源门限

以下阈值由题库提出。未达标也可提交，请给出误差来源和可复核的证据。

- **目标精度**　两分支各节点窗口概率和电子布居误差均 ≤0.01，参考解再加密后变化 ≤0.002。若开隙前后差小于联合误差则判别失败。
- **物理与收敛检验**　网格两端查反射，Fock 基查尾重。用闭合回路本征态重叠积独立求几何相位，控制动力学相位，保留原全态误差未达标记录。
- **资源账本**　计入坐标准备、势能查询、电子旋转和稀有窗口测量次数。比较直接测窗与重建整幅密度的成本。

### 交付与复核

1. **模型对应**　给出输入来源、参数、单位、版本和哈希，标明自建与替代部分。
2. **可观测量**　报告锥形交叉附近的局域概率、电子布居与几何相位，给出逐例数据和不确定度。
3. **经典对照**　在相同输入上比较Fourier DVR、振子基 Krylov，写明调参和评测预算。
4. **可复现**　提供环境、代码、种子、失败记录和复算命令。区分经典计算、量子模拟、真机和资源外推。
5. **研发决策**　选择光化学波包实验的观测窗口。该两模测试不预测真实光敏药物产率。

按[统一评测说明](../../RESEARCH.md#评测约定)标明证据范围和未决项。

## 如何提交

请独立计算经典基线与候选方法的结果。按题号和版本提交输入、代码、逐例数值、误差及资源记录。如使用了已发表数据，注明来源和用途。

[解法模板](../../../solutions/_template/SOLUTION.md) · [提交规范](../../../CONTRIBUTING.md)

## 延伸阅读

- [Direct observation of geometric-phase interference in dynamics around a conical intersection](https://www.nature.com/articles/s41557-023-01300-3)
- [Quantum simulation of conical intersections using trapped ions](https://www.nature.com/articles/s41557-023-01303-0)
- [Experimental Quantum Simulation of Chemical Dynamics](https://arxiv.org/html/2409.04044v2)
