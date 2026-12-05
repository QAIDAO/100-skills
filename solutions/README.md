# 解法

> 第一次参与？最容易上手的贡献是 [独立复现一份解法](REPRODUCE.md)：一条命令运行 `--check` 并生成复现记录，不需要领域背景。下面 6 份示例解法都在等第一份独立复现。

每份解法一个目录：

```text
solutions/<题号>/<你的名字>-<短名>/
  SOLUTION.md      # 方法、结果、经典对照、复现、局限
  solution.json    # 机器可读的摘要，供校验与检索（schema_version 2）
  REVIEW.md        # 审核者写：审核、复现与采纳记录（与 review.json 一起，另开 PR）
  review.json      # 审核者写：机器可读的审核状态；没有这个文件即 unreviewed
  ...              # 可选：代码、小型输入、图（单文件不超过 5MB）
```

从 [_template/](_template/SOLUTION.md) 复制开始，提交前运行 `python3 -I release/tools/check_submissions.py --root .`。流程和审核标准见 [CONTRIBUTING.md](../CONTRIBUTING.md)。

## 现有维护者示例解法（6 份）

以下 6 份解法覆盖 `vqe`、`qpe`、`dynamics` 三大方法族与热身/前沿两个梯度，代码均支持 `--check` 自动拉取公开输入（校验 64 位 SHA-256）并在笔记本 CPU 上快速复核；目前 `review.json` 均为诚实的 `unreviewed`，欢迎非作者贡献者认领独立复现审核：

| 题号 | 解法目录 | 方法族 (`method.family`) | 类型 | 核心结论摘要 |
|---|---|---|---|---|
| [B16](../problems/biomedicine/B16/PROBLEM.md) | [qaidao-vqe-shot-budget](B16/qaidao-vqe-shot-budget/SOLUTION.md) | `vqe` | `method-comparison` | `CAS(2e,2o)` 固定最优参数下，多参考倾向更强的产物 `5` 达到化学精度需约 `32,272` shots，比闭壳层 `H₂O`（`516` shots）高约 62.5 倍，并厘清分组协方差与逐项独立测量的口径差异 |
| [B16](../problems/biomedicine/B16/PROBLEM.md) | [qaidao-adaptive-shot-allocation](B16/qaidao-adaptive-shot-allocation/SOLUTION.md) | `vqe` | `method-comparison` | 完成里程碑 [B16-M02](../milestones/B16-M02.md)：同总测量预算下证明 `H₂O` 双组等方差时按 `\|c_P\|` 加权使 RMSE 恶化 `4.2×`，两阶段先导方差自适应在 `B ≥ 4,096` 显著胜出但在 `B = 1,024 < B_crit ≈ 1,556` 出现先导挤占失效点 |
| [B32](../problems/biomedicine/B32/PROBLEM.md) | [qaidao-cu2o2-ed-vqe-spin](B32/qaidao-cu2o2-ed-vqe-spin/SOLUTION.md) | `vqe` | `method-comparison` | 填补无执行记录新题空白：从 `arXiv:2410.12733v2` 附录提取 6/8/14 比特 $\text{Cu}_2\text{O}_2$ 杂质哈密顿量，给出 ED/Lanczos 基态能与单三重态交叉真值，证明总能相对误差 `< 1%` 时双铜自旋关联误差仍可超 `50%`，并附二阶 Trotter 紧换位子误差界 |
| [M01](../problems/applied-materials/M01/PROBLEM.md) | [qaidao-df-qpe-resource](M01/qaidao-df-qpe-resource/SOLUTION.md) | `qpe` | `baseline` | 按 HTTP `Range` 免整包拉取 Zenodo `4769113` 催化驻点 `II`（34e,26o）与 `TS`（38e,29o）积分，验证仅 DF 阈值 `1e-4` 能压进 `1.6 mHa` 门限，粒子数对称移位降低 `31%` Toffoli 门数（逻辑比特 `2,287 / 2,537`，Toffoli `1.31×10⁹ / 1.88×10⁹`），并对照同空间 CCSD(T) 与 DMRG 仅差 `0.47 mHa` 的事实指明 62o/65o 大档才是真量子目标 |
| [M17](../problems/applied-materials/M17/PROBLEM.md) | [qaidao-two-level-audit](M17/qaidao-two-level-audit/SOLUTION.md) | `qpe` | `failure-analysis` | 定量证明 Fe-MOF-74 缩小子块（1a）遗漏冻结芯平均场导致 `+396.4 / −370.9 kJ/mol` 病态抵消，补齐标准冻结芯（1b）后结合能符号反转至 `+32.45 kJ/mol`（不结合），母空间三份 `FCIDUMP` 虚轨道不平衡不可直接相减 |
| [C07](../problems/extensions/C07/PROBLEM.md) | [qaidao-kraus-step-vs-eigenreadout](C07/qaidao-kraus-step-vs-eigenreadout/SOLUTION.md) | `dynamics` | `method-comparison` | 对照 100 维精确 Liouvillian，揭示一步离散 Kraus 酉扩张存在加 shots 不可消除的 `0.2429` 系统偏差下限，并证明直接连续效应算符下 3 比特本征基加权测量较 5 比特 POVM / 17 分支扩张降低误差 `3.3×–52.8×` |

## 从 schema_version 1 迁移

2026-11 起 `solution.json` 改为 `schema_version: 2`：

- 新增 `problem_revision`（所依据题面的本仓库提交哈希）、`contribution_type`、`scope`；
- `method.family` 统一取自 8 个受控枚举值之一：`vqe`、`qpe`、`sqd`、`dynamics`、`annealing`、`amplitude-estimation`、`qlsa`、`embedding`；
- `baseline_comparison` 与 `results` 中每项数值比较均须提供非空 `unit`；
- `reproducibility.code` 改为列表（仓库内路径必须存在，外部代码写 `{repository, commit}`），新增 `command`；没有随机种子时加 `seeds_note`，结果都没有 `uncertainty` 时加 `uncertainty_note`；
- 每个输入给 `name`、`url` 与 64 位小写 `sha256`；`compute.wall_time` 必填；
- `self_assessment` 拆为 `claims.conclusion` 与 `claims.milestone_status`；审核与原题状态移到 `review.json`（含 `"schema_version": 1`）。
