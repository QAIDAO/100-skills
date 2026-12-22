# 复现一份解法

**这是最适合新人的第一份贡献。** 一份解法要被采纳，必须先有作者以外的人在另一台机器上重跑、核对数字。这件事不需要懂背后的物理：跑一条命令，如实记录。下表列出六份示例，审核状态见各解法目录的 `review.json`。

结果对不上、装不上环境，同样请提交：失败的复现会暴露平台差异或文档漏洞，和成功的复现一样有价值。

热身和故障报告单独致谢。只有对指定解法运行完整判据，由非作者提交并经审核，才可作为独立复现证据。详见 [评审规则](../CONTRIBUTING.md#主题挑战与评审) 和 [回执](../milestones/REVIEW.md)。

## 挑一份

都只用 CPU，依赖与 [入门轨道](../starters/README.md) 相同（numpy、scipy、pyscf，固定版本），首次运行会自动下载公开输入并校验 SHA-256。耗时为维护者在 Apple Silicon 笔记本上的实测，下载时间另计。

| 解法 | 在做什么 | 耗时 |
|---|---|---:|
| [B32 双铜氧桥自旋关联](B32/qaidao-cu2o2-ed-vqe-spin/SOLUTION.md) | 精确对角化当真值，看 VQE 总能对了、自旋关联却可能错得离谱 | 约 10 秒 |
| [M01 双因子化 QPE 资源账本](M01/qaidao-df-qpe-resource/SOLUTION.md) | 催化剂反应能垒的经典基准与量子相位估计所需比特数、门数 | 约 25 秒 |
| [B16 测量预算](B16/qaidao-vqe-shot-budget/SOLUTION.md) | 两比特 VQE 要测多少次才能达到化学精度 | 约 30 秒 |
| [B16 自适应分配](B16/qaidao-adaptive-shot-allocation/SOLUTION.md) | 同样的总测量次数，怎么分给各组测量误差最小 | 约 30 秒 |
| [C07 开放通道读出对照](C07/qaidao-kraus-step-vs-eigenreadout/SOLUTION.md) | 三种量子读出方式在相同测量次数下的误差 | 约 30 秒 |
| [M17 两级活性空间审计](M17/qaidao-two-level-audit/SOLUTION.md) | 金属有机框架吸附 CO₂ 的活性空间截断是否可靠（负结果审计） | 约 40 秒，内存约 2.5 GB |

同一份解法欢迎多人复现：不同操作系统、CPU 架构的记录越多越好。动手前可以用「认领任务」issue 模板留个言，但不是必须。

## 首选 Issue 提交

按 [环境说明](../starters/FIRST-30-MIN.md) 安装一次。已跑过 C07 可直接继续。无需 fork 或提交代码。

```bash
python -B release/tools/record_reproduction.py solutions/C07/qaidao-kraus-step-vs-eigenreadout --reviewer "你的署名" --dry-run
```

`--dry-run` 仍会实际复核，在临时目录保留 `reproduction.json` 和 `run.log`，不改审核文件。下载 ZIP 也能运行：没有提交号时记录文件 SHA-256，请在报告里写明下载日期或链接。只运行你信任的代码，第三方解法先审阅再放进无凭证的隔离环境。C07 和两份 B16 解法需要逐项记录、版本与输入校验。旧的汇总记录保留，缺项须补核。其他解法的脚本总判据仍需结合日志人工审核。

[提交热身、复现或故障](https://github.com/QAIDAO/100-skills/issues/new?template=reproduction.yml)。完整复现请附记录、与作者的关系和脱敏日志，可打包为 zip。超差保留原数值，安装失败只报系统、步骤与首条错误。无账号用 [离线报告](../starters/REPORT.md)。经授权代录时维护者保留原署名和报告出处。未经核实不得晋级。

## 可选 PR 路径

先 fork 并克隆自己的 fork。在干净工作区、独立环境中操作。去掉 `--dry-run` 会将记录追加到解法的 `review.json` 和 `REVIEW.md`，审核状态由维护者另行判定。

```bash
git checkout -b repro-c07
python -B release/tools/record_reproduction.py solutions/C07/qaidao-kraus-step-vs-eigenreadout --reviewer "你的署名"
python3 -I release/tools/check_submissions.py --root .   # 若提示展示页过期，按提示重建并一并提交
git add solutions/C07/qaidao-kraus-step-vs-eigenreadout/{review.json,REVIEW.md}
git commit -s -m "repro(C07): record an independent check"
git push -u origin repro-c07
```

复核未通过时先检查失败记录，再决定提交。仔细检查日志和文件中是否有敏感信息。PR 附脱敏日志、说明机器与作者的关系并按 [DCO](../CONTRIBUTING.md) 签名。维护者依 [评审回执](../milestones/REVIEW.md) 核验。若自己是作者，请改为提交解法说明或修订。
