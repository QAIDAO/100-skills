# Changelog

## 未发布

- [四周主题挑战](milestones/PILOT.md) 加入四项分级任务、双人评议、申诉和离线故障报告。C07 新增两张任务卡，当前 10 张就绪。B16 热身记录与解法复现分开。
- C07 与两份 B16 试点解法生成逐项证据并检查版本、输入、预算和完整性。复核失败时命令返回非零，失败报告仍可保留。两站共用活动入口与按审核状态生成的复现清单。
- 新人上手修复：下载 ZIP 也能用 `--dry-run` 复现，缺失或查不到的提交号标为未核验并记录文件 SHA-256，写入 `review.json` 则须有可查到的提交号；mise 任务可在 Ubuntu/Debian 默认 shell 运行；解法命令在未设置 `TMPDIR` 时写入 `/tmp`；复现报告表单改为中英双语，英文贡献指南补齐报告、审核、认领与 DCO 规则。
- 更正 B32 基准真值（题面 v4、任务卡 v2）：6 比特双铜自旋关联由论文表 II 的 −0.307 改为附录哈密顿量精确对角化所得的 −0.11815。示例解法的 $U$ 扫描改按总自旋区分单重态与三重态，修正 21 行中 10 行的基态标签，并补上交叉点数值。
- 提交新解法不再因展示页过期而意外失败：`check_submissions.py` 会检查两个展示页并给出重建命令，贡献指南、PR 模板与脚手架提示同步补上这一步。B02、B04、B13 的悬赏测试加入悬赏页链接，并说明未开放时如何提交。

全面打通「开放题 → 5/5 热身 Starters → 就绪小任务 → 6 份可复现标杆解法 → Skill 校验器 → 双展示页与 CI 门禁」闭环；题库不再收量子机器学习题。

- **降低新人入门门槛**：README 顶部新增「第一个 30 分钟」入口（[`starters/FIRST-30-MIN.md`](starters/FIRST-30-MIN.md)）；新增 [`.devcontainer/`](.devcontainer/devcontainer.json)，可在 GitHub Codespaces 一键打开与 CI 同版本的 Python 3.12 环境；把「独立复现示例解法」立为新人首选贡献：[`solutions/REPRODUCE.md`](solutions/REPRODUCE.md) 指南、`release/tools/record_reproduction.py`（运行解法 `--check`，自动记录环境、耗时与内存，向 `review.json`/`REVIEW.md` 追加非作者复现记录，拒绝作者自复现，不改审核状态）与「复现报告」issue 模板。
- **替换 QML 题目并对齐四领域**：移出 4 道量子机器学习题（B09、B12、C11、C12，题号不再复用），新增 4 道全文核对的材料与生物量子题（B32 血蓝蛋白 Cu₂O₂ 双铜氧桥、B33 隐花色素色氨酸链电子转移、M29 钚氢化物与氧化物腐蚀反应能、F23 KCuF₃ 中子散射谱）。题库保持 100 题（`biomedicine` 31、`applied-materials` 30、`model-dynamics` 23、`extensions` 16），含执行记录参照为 76 题。
- **8 类量子方法族、定量验收门限与题库科学清洗**：
  - 100 题全覆盖三级难度（热身 5 / 进阶 60 / 前沿 35）、三类背景（量子化学 52 / 凝聚态与动力学 35 / 优化与算法 13）、8 类标准量子方法族（动力学/模拟 39、VQE 36、QPE 24、量子嵌入/混合 16、振幅估计/采样 14、SQD 12、量子退火/QAOA 10、线性求解/QLSA 2）与基准输入分类（`public` 31 / `substitute` 29 / `self_build` 40），逐题修正方法误标漏标并写入领域索引。
  - 为 10 道标杆题（`B01`、`B14`、`B16`、`B22`、`B32`、`M01`、`M15`、`M17`、`C07`、`F16`）引入结构化 `acceptance_gates`（目标精度、物理与收敛检验、资源账本），升级组合优化与强关联题目的经典基线硬约束，补齐 `B14`、`C07`、`F16`、`M01`（R153）等自包含模型参数与双因子化 QPE 资源记录，彻底清理内部日志术语与私有路径残留。
- **入门轨道 5/5 热身题 Starter 全覆盖**：除 `B16` 外，补齐 `B14`（光合四位点激子网络）、`B22`（BODIPY 双态 SS-ADAPT-VQE 与有限采样）、`C07`（自由基对开放量子通道三种读出方差对比）、`F16`（H + H₂ 共线反应散射波包关联与 QFT-Strang 重叠），全部在笔记本 CPU 上一键下载校验公开输入并逐项复现参照数字；`starters/_common.py` 支持系统 CA 证书链回退、HTTP Range 切片校验与原子缓存写入。
- **首批 8 张小任务卡与 6 份标杆解法**：`milestones/` 在 `B16-M01/M02` 基础上新增 `B14-M01`、`B22-M01`、`C07-M01`、`B32-M01`、`M01-M01`、`M17-M01` 共 8 张 `ready` 任务卡；`solutions/` 新增 `M01/qaidao-df-qpe-resource`、`B32/qaidao-cu2o2-ed-vqe-spin`、`B16/qaidao-adaptive-shot-allocation`、`C07/qaidao-kraus-step-vs-eigenreadout`，并升级 `B16/qaidao-vqe-shot-budget` 与 `M17/qaidao-two-level-audit`，全部 6 份解法支持 `--check` 自动验收。
- **提交与 Skill 校验工具链升级**：`check_submissions.py` 强制 8 类受控 `method.family` 词表、`baseline_comparison` 必填 `unit`、`review.json` 版本与 `REVIEW.md` 完整性、`SOLUTION.md` 相对链接存在性，并新增 `check_skills()` 自动核验 `skills/<name>/SKILL.md` 的 frontmatter、六节结构与 ≥2 份同族 `accepted` 来源解法；`new_solution.py` 兼容 `jj`/`git`、支持 `--root` 与 `--family` 自动映射并生成完整目录脚手架；`selftest.py` 扩展全仓规范 Markdown 断链检查。
- **双展示页重构与 CI / 任务自动化**：
  - `release/promo/` 新增 8 类量子方法族、3 类背景与可复现资产快捷筛选，修复全文检索漏检、详情卡 `01→05` 逻辑顺序、WCAG AA 对比度与 ARIA `listbox` 键盘导航，增加手动亮/暗主题切换与研究漏斗统计。
  - 新增纯公开源驱动的 `release/tools/build_showcase.py` 与 `verify_showcase.mjs`，脱离私有目录确定性生成 `release/showcase/`（对齐 4 领域、8 方法族、深色模式与公开题面互链），并由 `pages.yml` 同步发布至 `_site/showcase/`，`check.yml` 接入 PR 级双展示页 Playwright 检查，`starters.yml` 接入 `uv` 缓存并自动跑通全部 5 个 starter 与 6 份解法 `--check`。
  - 新增 [`mise.toml`](mise.toml) 标准任务入口与 [`CITATION.cff`](CITATION.cff) 引用文件。

## v0.2.1

新增 16 题的文献全文核对。题目数量与结构不变，只更新证据。

- 题库仍为 100 题：`biomedicine` 31 题、`applied-materials` 29 题、`model-dynamics` 22 题、`extensions` 18 题。
- 36 条来源逐条读全文核对题面引用的论断：29 条取得全文，其余因付费、人机验证或无法连接只读到摘要或检索摘录，每条都标明读取范围。
- 更正 8 处：B27 Blue Moon 研究的精度表述前后不一致，改为如实列出计算值与实验值；B29 三模式相位匹配改为引述来源；M24 俄歇速率与实验吻合的结论原挂在未引用的来源上，补入原始文献；M25 区分 MoSe₂/WSe₂ 与 WSe₂/MoS₂，限域能量改为约 100 meV；M28 去掉无来源支撑的 SiC；F20 去掉不属于所引论文的同位素指数；F22 去掉无来源支撑的具体分子；C16 注明 VQE 标签来自经典模拟器，非真机。
- 替换或移除 4 条来源：B28 以 Jensen 与 Ryde 2003 的全文替换无关的公司预印本；M24 以 Wang、Zunger 等 2003 的 PRL 替换与本题错位的量子控制论文。
- 补充限定：多项量子演示只有 2 个量子比特、只算少数几何点，或只在模拟器上完成，都写入了题面。

## v0.2.0

题库从 84 题补足到 100 题，并让展示页可以独立打开。

- 新增 16 道开放题，均来自原始问题单中尚未有专门题目的方向，且与已有题目不重复：`biomedicine` 新增 B27–B31（共 31 题）、`applied-materials` 新增 M24–M28（共 29 题）、`model-dynamics` 新增 F20–F22（共 22 题）、`extensions` 新增 C16–C18（共 18 题）。
- 新增题目为仅文献整理，本项目没有执行计算；每题写明最接近的已有题目及区别，文献逐条核实了标题。其中 M26（TADF）、F22（分子磁体）引用了已有的量子硬件演示，C16 引用了用 VQE 标签修正势函数的研究，其余为方向性提案。
- 100 题中 80 题附有现有参照；原应用目标完成数仍为 0。
- 展示页：每道题展开后直接显示五条验收标准与现有参照摘要；所有链接改为 GitHub 地址，不再依赖本地文件；题板改为 10×10。

## v0.1.0

首次发布：面向量子开源社区开放 84 道研究问题。

- 题库按领域分为 4 个目录：`biomedicine`（26 题）、`applied-materials`（24 题）、`model-dynamics`（19 题）、`extensions`（15 题）。
- 每题包含题面五段拆解、五条验收标准和现有参照。80 题附有本项目的执行记录与最新研究报告，4 题只有文献整理；按项目当前记录，原应用目标完成数为 0。
- 贡献机制：解法提交格式、校验器 `release/tools/check_submissions.py`、PR 与 issue 模板、CI；贡献需 DCO 签名。
- 沉淀规则：`skills/README.md` 规定采纳解法提炼为 skill 的条件。本版还没有 skill。
- 许可：题面与文档 CC BY 4.0，代码 Apache-2.0。
- 本版没有新增计算，内容冻结自项目现有结果；题面目前只有中文。
