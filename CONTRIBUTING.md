# 参与贡献

欢迎提交任何一道开放题的解法，也欢迎讨论题面、定量验收门限和经典基线。负结果同样有价值：一条在给定预算下走不通的路线，写清边界与归因，能帮后来者少走弯路。

## 提交流程

1. 在 [problems/INDEX.md](problems/INDEX.md)（或在线展示页 [qaidao.github.io/100-skills](https://qaidao.github.io/100-skills/)）按领域、8 类量子方法族或学科背景找到题目，阅读该题 `PROBLEM.md` 的「基准输入」「什么算解」和「现有参照」。第一次参与建议先看 [第一个 30 分钟](starters/FIRST-30-MIN.md)，最容易上手的贡献是 [独立复现一份示例解法](solutions/REPRODUCE.md)（一条命令生成复现记录，不需要领域背景）；之后再走 [入门轨道](starters/README.md)：全部 5 道热身题（`B14`、`B16`、`B22`、`C07`、`F16`）都已提供笔记本 CPU 可直接运行的 starter。
2. 想先讨论思路或细化标准，开一个 issue 选「解法提案」或「题目讨论」模板；想做一个已经拆好范围、冻结验收判据的小任务，查看 [milestones/](milestones/README.md) 并用「认领任务」模板。
3. 使用脚手架创建解法目录：

   ```bash
   python3 -I release/tools/new_solution.py <题号> <名字>-<短名> --author "你的署名"
   ```

   例如 `python3 -I release/tools/new_solution.py B16 alice-shot-budget --author "王小明"`。目录名只用 ASCII 字母、数字、点、下划线和连字符；中文署名放在 `--author`。脚手架会从 [solutions/_template/](solutions/_template/SOLUTION.md) 生成 `code/`、`SOLUTION.md`、`solution.json`、`review.json` 与 `REVIEW.md`，自动填入当前提交哈希 `problem_revision`、按题目 `track.methods` 映射默认方法族，并预填已知公开输入 URL 与哈希。
4. 填写 `SOLUTION.md`（五节正文均不能为空，相对链接须指向仓库内真实存在的文件）与 `solution.json`（`schema_version: 2`）：
   - **`method.family` 受控词表**：必须取自 8 类标准枚举之一：`vqe`、`qpe`、`sqd`、`dynamics`、`annealing`、`amplitude-estimation`、`qlsa`、`embedding`（细分变体可在 `quantum_component` 说明）。
   - **单位要求**：`results` 与 `baseline_comparison` 中每一项都必须提供非空字符串 `unit`（如 `Ha`、`kJ/mol`、`eV`、`shots`，无量纲量写 `无量纲`）。
   - **范围诚实声明**：不必一次解决整道原题，只覆盖一小部分的解法同样欢迎，在 `scope` 和「局限」里写清楚边界即可，写法参考 [solutions/README.md](solutions/README.md) 中的 6 份标杆解法。
5. 本地运行校验（或直接执行 `mise run check`）：

   ```bash
   python3 -I release/tools/check_submissions.py --root .
   ```

   校验通过只说明：元数据字段齐全、受控词表与数值类型合规、相对链接与本地代码路径存在、每个输入带有 64 位小写 SHA-256（或整目录输入的 git 提交）、给出了运行命令与耗时、无随机种子或无误差条时说明了理由。它**不**说明结论科学上成立，也不说明结果已被独立复现。模板里的 `<...>` 占位符未替换完时校验会拒绝。
6. 附 DCO 签名提交（见下文「许可与 DCO」），然后开 PR。

代码可直接放在解法目录 `code/` 下（单文件不超过 5MB，推荐提供 `--check` 快速复核开关），也可放在外部公开仓库并在 `reproducibility.code` 中写为 `{"repository": "<URL>", "commit": "<哈希>"}`。大型数据请给公开下载地址和 SHA-256，切勿直接入库。

`contribution_type` 取值：`reproduction`（复现）、`baseline`（基线实现）、`method-comparison`（方法比较）、`failure-analysis`（失败分析）、`hardware-validation`（硬件验证）、`input-curation`（输入整理）、`literature`（文献与文档）。后两类允许空数值列表；某项结果无法算出时，`value` 填 `null` 并注明 `status`（`not_evaluable` 或 `skipped`）与 `reason`。

## CI 检查与执行边界

外部 PR 会自动触发两类工作流：

- **`check` 工作流（所有 PR 必跑，不执行提交者代码）**：只读校验题库生成物与双展示页同步、全仓 Markdown 相对链接、解法与 skill 元数据合规、DCO 签名及双展示页 Playwright 渲染检查。
- **`starters` 工作流（触及 `starters/` 或 `solutions/` 时运行）**：在无特权、只读权限的隔离容器中安装锁定的科学计算依赖，运行全部热身题 `starters/*/run.py` 以及带 `--check` 的解法脚本；对来自首次贡献者 fork 的 PR，按 GitHub Actions 默认安全策略需维护者审阅代码后点选 Approve and run 执行。

## 修订题目与更新展示页

题目的唯一公开权威源位于 `problems/<领域>/<题号>/`：`problem.json`（五段题面、基准输入、难度与 8 类方法标签、可选 `acceptance_gates`）、`BACKGROUND.md`（原案例说明）、`REFERENCE.md`（现有参照）与 `*.svg`。`PROBLEM.md`、各级 `INDEX.md`、`release/stats.json` 以及两个展示页均为派生生成物，切勿手改。

1. 修改题库源文件，并将对应 `problem.json` 的 `version` 加 1。
2. 重新生成全部派生产物并本地校验（安装 `mise` 时可直接运行 `mise run build && mise run check`）：

   ```bash
   python3 -I release/tools/build_problems.py
   python3 -I release/tools/build_promo.py --out release/promo
   python3 -I release/tools/build_showcase.py --out release/showcase
   python3 -I release/tools/selftest.py
   ```

已提交解法通过 `problem_revision` 锁定所依据的题面提交哈希；较大的题面或验收标准调整请先开「题目讨论」issue。

## 审核与采纳

四件事分开记录，互不代替：

| 记录 | 写在哪里 | 谁写 | 取值 |
|---|---|---|---|
| 研究结论 `claims.conclusion` | `solution.json` | 作者 | supported、refuted、inconclusive、not_applicable |
| 里程碑完成 `claims.milestone_status` | `solution.json` | 作者 | completed、partial、not_completed（相对 `scope` 声明的范围） |
| 审核状态 `status` | `review.json` + `REVIEW.md` | 审核者 | unreviewed、needs_changes、reviewed、independently_reproduced、accepted |
| 原题状态 `application_status` | `review.json` | 维护者 | open、completed |

审核状态的含义：

| 状态 | 条件 |
|---|---|
| reviewed（已审核） | 格式校验通过；五条验收标准都有回应；经典对照与被测方法使用同一模型或数据 |
| independently_reproduced（已复现） | 解法作者以外的人按 `reproducibility` 在独立环境重跑，`review.json`（`schema_version: 1`）中有一条非作者 `kind: reproduction` 记录且全部指标在容差内，`REVIEW.md` 三节完整且无占位符 |
| accepted（已采纳） | 已独立复现，结论和局限表述准确；`accepted_claims` 写明采纳的具体命题；合并后记入该题的「现有参照」 |

PR 合并不等于采纳：解法经格式审核后以 `unreviewed` 合并，方便他人独立复现；复现与采纳由非作者审核者另开 PR 更新 `review.json` 和 `REVIEW.md`（反自审规则忽略大小写与 `@` 前缀，作者自审升级会被校验器拒绝）。

## 认领任务与沉淀为 skill

- **认领小任务**：见 [milestones/](milestones/README.md)，用「认领任务」issue 模板留言预计首次更新日期（建议两周内）；认领不排他，欢迎交流避免重复劳动。
- **沉淀为 skill**：同一受控 `method.family` 下积累至少 2 份 `accepted` 解法（覆盖至少 2 道题或同题至少 2 组独立输入，含明确失败边界）后，按 [skills/README.md](skills/README.md) 与模板 [skills/_template/SKILL.md](skills/_template/SKILL.md) 提炼；`check_submissions.py` 会自动核验 frontmatter、六大必需章节及来源解法的 `accepted` 资格，署名全部来源作者。

## 许可与 DCO

- 题面、图示和文档：CC BY 4.0，见 [LICENSE-CONTENT](LICENSE-CONTENT)。
- 代码（含提交的解法代码）：Apache-2.0，见 [LICENSE](LICENSE)；`solution.json` 的 `license` 也可选 `MIT` 或 `BSD-3-Clause`。
- 每个提交都需要 [Developer Certificate of Origin](https://developercertificate.org/) 签名（提交信息末尾包含 `Signed-off-by: Your Name <you@example.com>`，可用 `git commit -s` 自动添加，支持 GitHub noreply 邮箱）。若 PR 未通过 `dco` 检查，在分支上运行 `git rebase --signoff origin/main` 后使用 `--force-with-lease` 更新分支。
