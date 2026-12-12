# 小任务

`problems/` 里的 100 道题是长期研究问题，一道题往往要很多份工作才能回答。这里把其中一部分拆成有边界、有输入、有验收标准的小任务，可以单独认领、单独完成、单独被复现和采纳。

- 完成一个小任务不会把原题标为已解决；原题没解决也不影响小任务被采纳。
- 负结果同样算完成：比如事先声明的方法没有带来改进，只要比较公平、证据完整，就能采纳。
- 认领、更新与释放规则见 [CONTRIBUTING.md](../CONTRIBUTING.md#认领任务)，用「认领任务」issue 模板。

## 同样的计算预算，结论还成立吗？

试点筹备中。投入是包含读题和交报告的目标，首次下载另记。按可用时间选，允许直接进入任意一级。阅读 [四周安排与容量](PILOT.md) 和 [评审回执](REVIEW.md)。

| 路径 | 起点 | 交付 |
|---|---|---|
| L0 · 10 分钟 | [C07-M02](C07-M02.md) | 热身读数或故障报告 |
| L1 · 30 分钟 | [C07-M03](C07-M03.md) | 非作者完整复现 |
| L2 · 半天至一天 | [B16-M02](B16-M02.md) | 复核已有五档结果，或提交四档独立比较 |
| L3 · 一至两周 | [B22-M01](B22-M01.md) | 提交双态迁移研究与失败边界 |

## 状态

| 状态 | 含义 |
|---|---|
| draft | 方向已定，但输入、基线或验收者还没准备好，暂不接受认领 |
| ready | 输入可公开取得，验收判据已冻结，有确认的审核角色 |
| claimed / submitted / reproducing / accepted | 已认领 / 已提交 PR / 正在独立复现 / 已采纳 |
| blocked | 缺输入或外部条件，说明见任务卡 |

## 任务板

| 任务 | 题 | 类型 | 状态 | 可接手的工作或发布前置 |
|---|---|---|---|---|
| [B16-M01](B16-M01.md) 热身核对 quick 基准 | [B16](../problems/biomedicine/B16/PROBLEM.md) | warmup | ready | 热身单独登记 |
| [B16-M02](B16-M02.md) 同总 shots 下的测量分配比较 | [B16](../problems/biomedicine/B16/PROBLEM.md) | method-comparison | ready | 已有示例，待独立复核 |
| [B14-M01](B14-M01.md) 四位点激子网络时间步细化收敛与 Trotter 离散误差验证 | [B14](../problems/biomedicine/B14/PROBLEM.md) | baseline | ready | 补时间步收敛曲线 |
| [B22-M01](B22-M01.md) 母体 BODIPY 双态 SS-ADAPT-VQE 复现与同测量预算分配优化 | [B22](../problems/biomedicine/B22/PROBLEM.md) | method-comparison | ready | 迁移测量方案 |
| [C07-M01](C07-M01.md) 自由基对连续反应通道复现与原生双比特门成本对照 | [C07](../problems/extensions/C07/PROBLEM.md) | method-comparison | ready | 任选门成本 A 或不等速率 B |
| [B32-M01](B32-M01.md) 双铜氧桥 6/8/14 比特公开 Pauli 哈密顿量 ED vs VQE 自旋关联与 Trotter 误差界 | [B32](../problems/biomedicine/B32/PROBLEM.md) | baseline | ready | 复核已有自旋关联示例 |
| [M01-M01](M01-M01.md) Ru–Triphos 公开 FCIDUMP 双因子化 QPE 资源账本与对称移位复核 | [M01](../problems/applied-materials/M01/PROBLEM.md) | reproduction | ready | 核算示例与对称移位 |
| [M17-M01](M17-M01.md) Fe-MOF-74 公开积分两级截断、冻结芯与自旋污染独立复核 | [M17](../problems/applied-materials/M17/PROBLEM.md) | reproduction | ready | 复核已有负结果及边界 |
| [C07-M02](C07-M02.md) 读出误差热身 | C07 | warmup | ready | 入门读数 |
| [C07-M03](C07-M03.md) 连续通道完整复现 | C07 | reproduction | ready | 已有示例，待独立复核 |
| MK01 排程验证器 | [C13](../problems/extensions/C13/PROBLEM.md) | baseline | draft | 冻结有效样例、机器冲突和工序颠倒反例再开放 |
| 时间窗误差诊断 | [F16](../starters/F16/README.md) | baseline | draft | 冻结网格与双时间窗容差，暂不评散射概率 |
| F16 入射通量归一化与无量纲散射概率提取 | [F16](../problems/model-dynamics/F16/PROBLEM.md) | baseline | draft | 基于已冻结的 128×128 LSTH starter 补充入射能量分布通量归一化约定 |
| M17 平衡活性空间（表 2）FCIDUMP 导出与关联能阶梯 | [M17](../problems/applied-materials/M17/PROBLEM.md) | input-curation | draft | 依据公开 VASP MP2 自然轨道输入导出 124/302/428 比特平衡空间积分并双人核验哈希 |
| F11 双支响应基准 | [F11](../problems/model-dynamics/F11/PROBLEM.md) | baseline | draft | 公开参考态或重建路径 |
| F15 响应子空间公平比较 | [F15](../problems/model-dynamics/F15/PROBLEM.md) | method-comparison | draft | 固定参数、输入子空间与 seed |

draft 任务转为 ready 时会补一张和 [B16-M01](B16-M01.md) 同样结构的任务卡。

## 任务卡写什么

任务 ID 与版本、所属题、目标与覆盖范围（以及明确不覆盖的部分）、输入（地址、版本、SHA-256、许可）、经典基线、执行环境、预计资源、交付物、验收方法与阈值、停止与失败条件、审核角色、认领状态。验收阈值在任务发布时冻结；要改阈值就发新版本并说明原因，不在看到结果后改。
