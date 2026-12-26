# 入门轨道

已有环境时，运行 `python -B starters/benchmarks` 可列出[研究题本地校准程序](benchmarks/README.md)。全部 97 道研究题均可离线校准，例如 `python -B starters/benchmarks M04 --check --challenge`。另可[导出复算表、核对差异](benchmarks/REVIEW.md)。这些程序和下面的 5 道热身题共用同一份依赖。热身脚本核对原有参照，研究题的留出条件和阈值请按最新版题面执行。

先看 [第一个 30 分钟](FIRST-30-MIN.md)。同一道 C07 可以只交热身、继续完整复现或 [报告故障](https://github.com/QAIDAO/100-skills/issues/new?template=reproduction.yml)。无需 fork。无账号可用 [离线模板](REPORT.md)。下文也提供 B16 化学例子。

## 1. 装环境（一次）

需要 Python 3.12（CI 用 3.12；依赖轮子如 `pyscf==2.12.1` 与 `numpy==1.26.4` 按 3.12 锁定核验）。推荐用 [uv](https://docs.astral.sh/uv/) 显式指定 Python 版本：

```bash
uv venv --python 3.12 .venv
```

```bash
source .venv/bin/activate
```

```bash
uv pip install -r starters/requirements.txt
```

不用 uv 时，`python3.12 -m venv .venv` 加 `pip install -r starters/requirements.txt` 也可以。依赖只有 numpy、scipy、pyscf，版本已固定；不同平台的浮点运算仍可能有差异，请以各指标的验收容差为准。Windows 用户若装 pyscf 失败，可以用 WSL。

## 2. 复现一道题

```bash
python starters/B16/run.py
```

脚本会下载该题的公开输入（固定版本，校验 SHA-256，缓存到 `starters/.cache/`），跑完经典基线和量子方法，最后逐项对照现有参照：

```text
对照现有参照（quick 模式）：
  ✓ E_CAS2[H2O] = -76.04512813（参照 -76.04512813，容差 1e-06 Ha）
  ...
  ·  E_CAS2[6]：跳过（加 --all 运行）
全部必需指标落在容差内：你已经复现了现有参照。
```

默认的 `quick` 模式必须算出该题的核心指标；任何一项缺失、不是有限数或超出容差都会失败，退出码为 1。标 `·` 的是加 `--all`（`full` 模式）才算的扩展项；`B14`、`B22`、`C07`、`F16` 还支持 `--out <path>` 自定义结果 JSON 输出路径。全部必需项打 `✓`，说明你的环境和参照一致，可以开始做自己的东西了。有 `✗` 时先核对依赖版本；还对不上，请开 issue 并贴出输出。

## 3. 往前走一小步

每个 starter 的 README 末尾都有「下一步」，列出几个半天到几天能做完的方向，例如加入测量噪声、换一种线路、扩大活性空间、加密时间步或引入吸收边界；也可以在 [小任务板](../milestones/README.md) 挑一张标为 `ready` 的任务卡。挑一个做，结果不论好坏都可以提交：负结果同样被接受。

## 4. 提交

```bash
python3 -I release/tools/new_solution.py B16 alice-shot-budget --author "王小明"
```

目录名（这里是 `alice-shot-budget`）只用 ASCII 字母、数字、点、下划线和连字符，格式是 `<名字>-<短名>`；中文署名放在 `--author`。脚手架会建好 `solutions/B16/alice-shot-budget/`，填好题号、署名和所依据的题面版本，并把公开输入的 SHA-256 写进 `solution.json`。照着 `SOLUTION.md` 里的提示填写五节，然后运行校验、开 PR，流程见 [CONTRIBUTING.md](../CONTRIBUTING.md)。写法可以参考 [B16 入门示例解法](../solutions/B16/qaidao-vqe-shot-budget/SOLUTION.md)。

## 热身题与 starter

5 道热身题已全部配备可运行 starter，覆盖量子化学变分、开放量子通道、噪声轨迹线路合成与实空间反应散射：

| 题号 | 背景 | starter | 运行时间（`quick`） |
|---|---|---|---|
| [B16 β-拉帕醌前药断键](../problems/biomedicine/B16/PROBLEM.md) | 量子化学 | [starters/B16](B16/README.md)：CAS(2e,2o) 两比特 VQE | 约 40 秒 |
| [B14 光合能量传递](../problems/biomedicine/B14/PROBLEM.md) | 凝聚态与动力学 | [starters/B14](B14/README.md)：四位点激子噪声轨迹、Strang 门层与两比特 KAK 合成 | 约 18 秒 |
| [B22 BODIPY 光敏剂](../problems/biomedicine/B22/PROBLEM.md) | 量子化学 | [starters/B22](B22/README.md)：CAS(4e,4o) 双态 SS-ADAPT-VQE 与 361 项 Pauli 采样 | 约 2 分钟 |
| [C07 自由基对自旋化学](../problems/extensions/C07/PROBLEM.md) | 凝聚态与动力学 | [starters/C07](C07/README.md)：100 维连续反应通道与 3/5 比特读出方差对比 | 约 2 秒 |
| [F16 H＋H₂ 反应散射](../problems/model-dynamics/F16/PROBLEM.md) | 凝聚态与动力学 | [starters/F16](F16/README.md)：LSTH 势能面波包关联与 15 比特受控 QFT–Strang 重叠 | 约 30 秒 |

## 写一个新的 starter

除 5 道热身题外，许多拥有公开输入（`reference_input.kind = "public"`）的进阶或前沿题（例如公开 `FCIDUMP` 或公开 Pauli 哈密顿量的体系）同样欢迎贡献可运行 starter。先用「认领任务」issue 模板认领（规则见 [CONTRIBUTING.md](../CONTRIBUTING.md#认领任务)），避免撞车。一个 starter 包含：

- `inputs.json`：公开输入的名字、说明、固定版本的下载地址和 SHA-256（大压缩包单文件提取可选配 `bytes_range: [start, end]`）；
- `run.py`：用 `_common.fetch_inputs` 下载并校验这些输入，跑通题面列出的一种经典基线和一个最小的量子方法，结果写进 `results.json`，最后调用 `_common.check` 对照参照；
- `expected.json`：从该题 `REFERENCE.md` 摘出的参照数字和容差，每个数字都要能在 `REFERENCE.md` 里找到；用 `profiles` 标明它在哪种运行模式下必须出现（默认模式 `quick`，慢开关 `full`），`_common.check` 会把当前模式的必需项缺失当作失败；
- `README.md`：这道题在问什么、脚本做了什么、怎么读输出，以及三到五个「下一步」。

要求：只用 `requirements.txt` 里的依赖（确需新依赖请在 PR 里说明）；默认运行在笔记本上几分钟内结束，慢的部分放在参数开关后面；不把第三方大体积原始数据直接堆入仓库。合并后在该题 `problem.json` 的 `track.starter` 里登记 starter（path、runtime、reproduces），并升 `version`、重新生成题库。

## 难度分级

每道题的 `PROBLEM.md` 开头都标了难度和背景。难度描述从原案例起步的条件。热身只需要复算指定数字，完整研究题还要独立完成留出实验、误差与资源评估。

| 难度 | 含义 | 题数 |
|---|---|---|
| 热身 | 输入公开，笔记本能跑，参照里有可以直接对照的数字。 | 5 |
| 进阶 | 已有参照运行，但需要较多领域知识、工作站级算力，或要用替代输入、自建输入。 | 60 |
| 前沿 | 还没有参照运行，或者目标规模属于容错量子计算，需要先做资源估算。 | 35 |

背景分三类：量子化学、凝聚态与动力学、优化与算法。每题的标签在它的 `problem.json` 的 `track` 字段里，各领域索引里也有对应列。
