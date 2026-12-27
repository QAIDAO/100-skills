# 入门轨道

**先选目的。** 查看本机能否重现早期教学案例，用下方热身程序。参加[本期研究题](../problems/RESEARCH.md)，请独立计算经典基线、候选结果与不确定度。可直接使用[新版空表与本地自检](RESEARCH.md)，无需跑旧例。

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

## 2. 离线复现历史热身

在完整仓库内装好依赖后，无需下载论文附件。单题会打印逐项对照，默认写入该目录的 `results.json`。五题都支持 `--out` 指定其他输出路径。

```bash
python -B starters/B16/run.py
```

一次检查全部热身，使用临时目录，不读取或覆盖个人结果。命令与 `mise run starters` 相同。

```bash
python -I -B starters/verify.py
```

默认 `quick` 共 35 项。必需项缺失、值无效、超差或计算异常都会报告失败。标为跳过的扩展项只有在 `--all` 模式才必需。全套 `--all` 共 49 项，B16 的大体系可能需要数小时。两种模式都只复核历史教学案例。

### 单独核对上游

下列命令任选其一。原始来源地址与 SHA-256 在各题的 `inputs.json` 中。联网模式使用临时目录，不复用缓存，等价于 `mise run starters-sources`。离线核源需要已保存的原始文件。

```bash
python -I -B starters/verify.py --sources
python -I -B starters/verify.py --source-dir starters/.cache
```

核源会检查文件哈希、两个 PDF 的文件头、C07 论文包中的 TeX 文件、B16 的五份坐标与 F16 的模型参数。不会执行下载的脚本。PDF 核验不判断转录的物理公式是否正确。来源超时与哈希变化都会单独报告，请保留错误并检查原件。

若主源无法访问，B14 会尝试[作者团队的附件](https://nori-physics.org/wp-content/uploads/npjQI_4_52_22_OCt_2018_SM.pdf)，F16 会从 [PotLib 2023 v1](https://data.mendeley.com/datasets/chxxhnnt4p/1) 读取指定文件的压缩片段并校验后解压。主源和备份须匹配同一个原件摘要。收到的文件若校验失败，程序直接报错，不切换来源。

## 3. 往前走一小步

每份热身说明末尾的「下一步」列出过渡到本期研究题的关键条件。提交研究工作前，先阅读当前题面，独立确定基线和留出方案。也可以在[小任务板](../milestones/README.md)挑一张标为 `ready` 的任务卡。负结果和复现故障都值得报告。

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

## 增加自检

为本期研究题新增工具时，先界定机器能验证的条件。在 [自检程序](research.py) 中绑定题号与版本，生成只有实验条件的空表，说明单位、留出集、计分口径和人工复核项。用合成数据验证阈值两侧和缺失输入，运行 `python -I -B starters/test_starters.py`。不向题包添加预计算结果或答案表。

五个历史热身的 `expected.json` 仅供旧案例回归。修改输入或实现时保留对照来源，验证离线运行与失败路径，并单独记录任何参照变化。

## 难度分级

每道题的 `PROBLEM.md` 开头都标了难度和背景。难度描述从原案例起步的条件。热身只需要复算指定数字，完整研究题还要独立完成留出实验、误差与资源评估。

| 难度 | 含义 | 题数 |
|---|---|---|
| 热身 | 输入公开，笔记本能跑，参照里有可以直接对照的数字。 | 5 |
| 进阶 | 已有参照运行，但需要较多领域知识、工作站级算力，或要用替代输入、自建输入。 | 60 |
| 前沿 | 还没有参照运行，或者目标规模属于容错量子计算，需要先做资源估算。 | 35 |

背景分三类：量子化学、凝聚态与动力学、优化与算法。每题的标签在它的 `problem.json` 的 `track` 字段里，各领域索引里也有对应列。
