# 洽道量子 · 100-skills 科学能力与案例图谱

[![100 道开放题的机制图卡片](preview.png)](index.html)

- **在线访问**：[qaidao.github.io/100-skills/showcase/](https://qaidao.github.io/100-skills/showcase/)（与 [双栏开放题库主页](https://qaidao.github.io/100-skills/) 双向互链，支持 `#case-<题号>` 深链直达任意案例弹窗）。
- **[展示页源码](index.html)**：包含 100 道开放题机制图卡片、4 大领域（生物医药 31 / 应用材料 30 / 材料模型与动力学 23 / 交叉方向与算法 16）与 8 类量子方法族筛选、全文搜索、深浅色主题切换及研究实证详情。机制图外置于同目录 `visuals/`（每个入库文件远小于 1 MB），离线查看时请连同 `visuals/` 目录一并保存。
- **[研究题索引](../../problems/RESEARCH.md)**：每道研究题均提供本地 CPU 校准。按应用方向、原文对照、输入完整度或第二实现筛选，也可用 DOI 搜索。选择「扩展实验」查看已有数值结果、适用条件和下一项检验。
- **[文件校验值](manifest.json)**：记录 `index.html`、`preview.png` 与全部 171 张外置 SVG 机制图的 SHA-256 哈希。

## 证据口径与构建方式

本页沿用「紫晶银雾」视觉配色与 QAIDAO 标识，**100% 由本仓库公开权威源确定性生成**（`problems/*/*/problem.json`、`problems/*/*/REFERENCE.md`、`problems/*/*/mechanism.svg`、`solutions/` 与 `milestones/`），不依赖任何未公开研究目录或私有快照。

- 所有机制插图均为教学／概念示意，不代表实测分子结构或实验数据曲线。
- 100 道题中 75 道附有经典计算机上的计算与模拟参照记录（例如 M01 基于公开积分的 R152 成对 UCJ 优化验证与 R153 双因子化 QPE 资源核验），原应用目标完成数为 0/100，不声称量子优势。

改动题库、解法或展示模板后，运行以下命令重新生成并校验同步性：

```bash
python3 -I release/tools/build_showcase.py --out release/showcase
python3 -I release/tools/build_showcase.py --out release/showcase --check
PLAYWRIGHT_MODULE="<playwright/index.mjs>" node release/tools/verify_showcase.mjs release/showcase/index.html <check-out-dir>
```

CI 的 `check` 工作流会在每次 PR 与 `main` 推送时校验 `release/showcase/` 与公开题库源同步，`pages` 工作流在通过浏览器渲染检查后自动同步部署至 `_site/showcase/`。
