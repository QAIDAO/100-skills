# Changelog

## 未发布

新增入门轨道，让第一次参与的人有一条从复现到提交的路；题库不再收量子机器学习题。

- 移出 4 道量子机器学习题：B09（KRAS 量子生成模型）、B12（药物性质 QML）、C11（METABRIC 多组学量子核）、C12（BreastMNIST 量子卷积）。题号不再复用。
- 新增 4 道材料与生物量子题，均为文献整理、来源已读全文，并与已有题目逐题查重：B32 血蓝蛋白 Cu₂O₂ 双铜氧桥的杂质模型（附录公开 6、8、14 比特哈密顿量）、B33 隐花色素 ErCRY4 色氨酸链电子转移速率、M29 钚氢化物与氧化物的腐蚀反应能（19 比特硬件 QPE）、F23 KCuF₃ 中子散射谱的量子模拟与实验对照。
- 题库仍为 100 题：`biomedicine` 31 题、`applied-materials` 30 题、`model-dynamics` 23 题、`extensions` 16 题；有执行记录的由 80 题变为 76 题。
- 难度与背景标签：100 题分为热身 5 题、进阶 60 题、前沿 35 题，背景分量子化学、凝聚态与动力学、优化与算法三类。标签维护在每题的 `problems/<领域>/<题号>/problem.json` 的 `track` 字段中，写进每题 `PROBLEM.md` 开头和各领域索引。C16（量子标签校准势函数）的背景改为量子化学：它的量子部分是 VQE 求能量。
- 公开权威源与构建校验：`problems/` 成为公开单一权威源，由 `release/tools/build_problems.py` 确定性生成 `PROBLEM.md`、各级 `INDEX.md` 与 `release/stats.json`，改源须升 `version`；`release/tools/build_promo.py` 支持 `--check` 并接入 CI，确保 `release/promo/index.html` 与题库源同步；全部含 `reference_input` 的题目均显式声明 `kind`。
- 小任务板与社区治理：新增 `milestones/`（首批 `B16-M01`、`B16-M02` 任务卡）、`solution.json` schema v2、`review.json` 独立复现与反自审校验、DCO 签名检查，以及 `pages` 自动部署工作流。
- `starters/`：B16（CAS(2e,2o) 两比特 VQE）有一个笔记本可跑的 starter，一条命令下载公开输入、校验哈希，并逐项复现现有参照的数字；其余 4 道热身题的 starter 开放认领。starter 依赖去掉 scikit-learn 与 pandas。
- `release/tools/new_solution.py`：一条命令建好解法目录，填好题号、作者与公开输入哈希。
- 入门示例解法 `solutions/B16/qaidao-vqe-shot-budget/`：两比特 VQE 达到化学精度所需的测量次数。
- CI 新增 `starters` 工作流，starter 改动时重跑并核对参照数字。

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
