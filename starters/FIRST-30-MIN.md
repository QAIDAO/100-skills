# 第一个 30 分钟

先试 C07，再决定是否继续复现。目标是在半小时内交一份能判断的报告。下载安装时间依网络而异。无需先 fork 仓库、写解法或使用量子硬件。

[交报告或报错](https://github.com/QAIDAO/100-skills/issues/new?template=reproduction.yml) · [无账号用离线模板](REPORT.md) · [选其他任务](../milestones/README.md)

## 1. 打开环境

- **浏览器**　[启动 Codespaces](https://codespaces.new/QAIDAO/100-skills?quickstart=1)。需 GitHub 账号，先检查个人额度和费用。等终端显示“环境就绪”再运行，完成后停止云端环境。已有 Docker 和 VS Code 可用 Reopen in Container。
- **本地**　用 Python 3.12 和 uv，Windows 建议用 WSL。下面的命令适用于 macOS、Linux 和 WSL。已有仓库就从其根目录执行后两行。

```bash
git clone https://github.com/QAIDAO/100-skills.git && cd 100-skills
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r starters/requirements.txt
```

**装不上也能交。** 打开 [故障入口](https://github.com/QAIDAO/100-skills/issues/new?template=reproduction.yml)，写系统、刚才做了什么、第一条错误和预期结果即可。下载失败请附来源，哈希不一致时停止，保留错误，不要跳过校验。

## 2. C07 热身

这一步在装好依赖后可离线运行。它练习等速率读出。本期 C07 的不等速率与留出角度须另算，使用[空白自检表](RESEARCH.md#c07)可检查自己提交前的数据。

```bash
python -B starters/C07/run.py
```

看同一行的三列读出误差。用自己的输出说明哪一列最小，比较时固定了什么。[如何读数](C07/README.md#怎么读输出)

- 全部必需项通过即可结束。标记“跳过”的可选项不影响 quick。交 [热身报告](https://github.com/QAIDAO/100-skills/issues/new?template=reproduction.yml)，写 C07-M02 v1，附环境、输出和一句解释。
- 数字超差或缺项请保留日志，选“数值超差或缺项”。不要改容差。

## 3. 在同一环境核对完整解法

非解法作者可直接从这里开始。换成自己的署名。

```bash
python -B release/tools/record_reproduction.py solutions/C07/qaidao-kraus-step-vs-eigenreadout --reviewer "你的署名" --dry-run
```

这次会核对完整采样预算和离散偏差。命令会实际运行，在临时目录生成报告，不改仓库。先保存终端提示的 `reproduction.json` 和 `run.log`，再关闭环境。查看 [C07-M03 的要求](../milestones/C07-M03.md)。

## 4. 交报告，等回执

[打开复现报告](https://github.com/QAIDAO/100-skills/issues/new?template=reproduction.yml)，填写 C07-M03 v1、解法版本、与作者的关系和运行环境，附逐项记录和脱敏日志。可打包为 zip。检查并删除私人路径或令牌，日志经过删改请注明，保留原件供自己核对。失败也请如实报告，不会自动升级审核状态。

没有 GitHub 账号可用 [离线模板](REPORT.md)。熟悉 Git 可选 [PR 路径](../solutions/REPRODUCE.md)。[回执与申诉](../milestones/REVIEW.md) 会说明哪些证据通过，哪里需要补充。想继续研究可选 [B16 预算复核](../milestones/B16-M02.md) 或 [B22 双态挑战](../milestones/B22-M01.md)。
