# 复现一份解法

**这是最适合新人的第一份贡献。** 一份解法要被采纳，必须先有作者以外的人在另一台机器上重跑、核对数字。这件事不需要懂背后的物理：跑一条命令，如实记录。下面 6 份示例解法目前都在等第一份独立复现。

结果对不上、装不上环境，同样请提交：失败的复现会暴露平台差异或文档漏洞，和成功的复现一样有价值。

热身和故障报告单独致谢。只有对指定解法运行完整判据，由非作者提交并经审核，才可作为独立复现证据。详见 [评审规则](../CONTRIBUTING.md#主题挑战与评审) 和 [回执](../milestones/REVIEW.md)。

## 挑一份

都只用 CPU，依赖与 [入门轨道](../starters/README.md) 相同（numpy、scipy、pyscf，固定版本），首次运行会自动下载公开输入并校验 SHA-256。耗时为维护者在 Apple Silicon 笔记本上的实测，下载时间另计。

| 解法 | 在做什么 | 耗时 | 状态 |
|---|---|---:|---|
| [B32 双铜氧桥自旋关联](B32/qaidao-cu2o2-ed-vqe-spin/SOLUTION.md) | 精确对角化当真值，看 VQE 总能对了、自旋关联却可能错得离谱 | 约 10 秒 | 等待复现 |
| [M01 双因子化 QPE 资源账本](M01/qaidao-df-qpe-resource/SOLUTION.md) | 催化剂反应能垒的经典基准与量子相位估计所需比特数、门数 | 约 25 秒 | 等待复现 |
| [B16 测量预算](B16/qaidao-vqe-shot-budget/SOLUTION.md) | 两比特 VQE 要测多少次才能达到化学精度 | 约 30 秒 | 等待复现 |
| [B16 自适应分配](B16/qaidao-adaptive-shot-allocation/SOLUTION.md) | 同样的总测量次数，怎么分给各组测量误差最小 | 约 30 秒 | 等待复现 |
| [C07 开放通道读出对照](C07/qaidao-kraus-step-vs-eigenreadout/SOLUTION.md) | 三种量子读出方式在相同测量次数下的误差 | 约 30 秒 | 等待复现 |
| [M17 两级活性空间审计](M17/qaidao-two-level-audit/SOLUTION.md) | 金属有机框架吸附 CO₂ 的活性空间截断是否可靠（负结果审计） | 约 40 秒，内存约 2.5 GB | 等待复现 |

同一份解法欢迎多人复现：不同操作系统、CPU 架构的记录越多越好。动手前可以用「认领任务」issue 模板留个言，但不是必须。

## 三步完成

**1. 准备环境**（已经跑通过 starter 可以跳过）：最省事的是 [Codespaces 一键环境](../starters/FIRST-30-MIN.md#第-1-步打开一个能跑的环境约-5-分钟)；本地安装见 [入门轨道](../starters/README.md#1-装环境一次)。先 fork 本仓库，再克隆你自己的 fork。

**2. 运行并生成记录**（仓库根目录，署名写你自己的名字或 GitHub 用户名）：

```bash
python -B release/tools/record_reproduction.py solutions/B32/qaidao-cu2o2-ed-vqe-spin --reviewer "你的署名"
```

脚本会：

- 用当前环境运行这份解法的 `--check` 模式。验收判据和容差是作者事先写死在脚本里的，你不需要自己判断数字对不对；
- 记下你的平台、Python 与依赖版本、耗时和内存；
- 在该解法的 `review.json` 末尾追加一条 `kind: reproduction` 记录，并在 `REVIEW.md`「复现记录」一节写一段说明。

它不会修改审核状态：维护者核对你的记录后，再把状态升为「已复现」（`independently_reproduced`）。只想先看看、不写文件，加 `--dry-run`。

**3. 校验并开 PR**：

```bash
python3 -I release/tools/check_submissions.py --root .
git checkout -b repro-b32
git add solutions/B32/qaidao-cu2o2-ed-vqe-spin
git commit -s -m "repro(B32): independent reproduction on <你的平台>"
git push -u origin repro-b32
```

`-s` 会加上 DCO 签名（见 [CONTRIBUTING.md](../CONTRIBUTING.md)）。PR 描述里贴上脚本打印的完整日志路径中的 `run.log` 内容，或至少贴最后几十行。

## 不想开 PR，或者跑不起来

用「复现报告」issue 模板提交，贴上环境和输出即可，维护者会代为录入，并署你的名字。

## 常见问题

- **我是解法作者本人，能复现吗？** 不能，脚本会拒绝：独立复现必须由作者以外的人完成。
- **`--check` 没通过怎么办？** 脚本照样会写入记录（`within_tolerance: false`）。照常开 PR，在描述里贴出完整日志；这往往说明跨平台浮点差异超出了作者预设的容差，或文档漏写了某个步骤，都是值得修的问题。
- **下载失败？** 公开输入来自 arXiv、Zenodo 或作者 GitHub 仓库的固定版本，偶尔会限流，稍后重试即可；网络受限时可在 issue 里说明。
- **之后还能做什么？** 回到 [第一个 30 分钟](../starters/FIRST-30-MIN.md#第-4-步之后往哪走) 的第 4 步，按背景挑热身题或 [小任务](../milestones/README.md)。
