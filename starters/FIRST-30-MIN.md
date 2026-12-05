# 第一个 30 分钟

不需要量子化学背景，不需要集群，也不用先读完 100 道题。照下面四步走，半小时内你会跑出第一组数字，并交出第一份真正有用的贡献。

## 第 1 步：打开一个能跑的环境（约 5 分钟）

**A. 什么都不装（推荐第一次用）**：点下面的按钮，在浏览器里打开一个已配好 Python 3.12 和固定依赖的云端环境（需要 GitHub 账号，个人账号每月有免费额度）。

[![在 GitHub Codespaces 中打开](https://github.com/codespaces/badge.svg)](https://codespaces.new/QAIDAO/100-skills?quickstart=1)

首次创建约需 3–5 分钟安装依赖，终端里出现「环境就绪」即可。本地装了 VS Code 和 Docker 的话，也可以克隆仓库后选「Reopen in Container」，用的是同一份配置 [`.devcontainer/devcontainer.json`](../.devcontainer/devcontainer.json)。

**B. 装在自己电脑上**：需要 Python 3.12，推荐用 [uv](https://docs.astral.sh/uv/)：

```bash
git clone https://github.com/QAIDAO/100-skills.git && cd 100-skills
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r starters/requirements.txt
```

依赖只有 numpy、scipy、pyscf 三个，版本已固定。Windows 上 pyscf 装不上时，用 WSL 或方式 A。

## 第 2 步：跑出第一组数字（约 2 分钟）

先跑最快的一道（约 2 秒）：

```bash
python -B starters/C07/run.py
```

最后一行出现「你已经复现了现有参照」，说明你的环境算出的数字和项目参照一致。这道题是鸟类磁感应里的自由基对反应，比较三种量子读出方式在相同测量次数下谁误差更小；输出怎么读见 [starters/C07/README.md](C07/README.md#怎么读输出)。

想看量子化学的例子，再跑 B16（约 40 秒，两比特 VQE 算一个分子的能量）：

```bash
python -B starters/B16/run.py
```

有 `✗` 或报错也没关系：把完整输出贴进 [issue](https://github.com/QAIDAO/100-skills/issues/new/choose)，这本身就帮我们修了文档。

## 第 3 步：交出第一份贡献：独立复现一份解法（约 20 分钟）

`solutions/` 里的 6 份示例解法都还处在 `unreviewed`：要被采纳，必须先有作者以外的人在另一台机器上重跑并核对数字。这一步**不需要懂背后的物理**，只需要跑一条命令、如实记录结果，而且是项目眼下最缺的贡献。

照 [复现一份解法](../solutions/REPRODUCE.md) 做：挑一份、运行一行命令自动生成复现记录、开 PR。结果对不上同样是有效结果。

## 第 4 步：之后往哪走

- **按背景挑热身题**：化学背景从 [B16](B16/README.md)、[B22](B22/README.md) 开始；物理与动力学背景从 [C07](C07/README.md)、[B14](B14/README.md)、[F16](F16/README.md) 开始；工程背景可以先多做几份复现，或改进工具链与文档。
- **往前走一小步**：每个 starter 的 README 末尾都有「下一步」，[小任务板](../milestones/README.md) 有拆好范围、冻结验收判据的任务卡。
- **完整说明**：[入门轨道](README.md)、[贡献指南](../CONTRIBUTING.md)。
