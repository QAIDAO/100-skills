# 研究题的本地校准

这些 CPU 程序覆盖 97 道[研究题](../../problems/RESEARCH.md)里的特定计算。先对齐单位、算符和计数方法，再把自己的量子算法与同一输入上的经典结果比较。程序会公开一部分留出条件的答案，读过答案后的运行应标为回算。模拟读出没有使用 QPU。

## 在本地运行

在仓库根目录使用 [Python 3.12 和锁定的依赖](../README.md#1-装环境一次)。若已能运行热身脚本，可沿用该环境。

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r starters/requirements.txt
python -B starters/benchmarks
python -B starters/benchmarks B32
python -B starters/benchmarks M06
python -B starters/benchmarks F10
```

不加题号可列出全部命令的适用范围。本版 97 题安装依赖后均可离线运行。68 道备齐固定模型输入，29 道提供部分输入。单题输出 JSON，包含题面版本、题面和整套执行代码 SHA-256、外部与内置输入哈希、依赖版本、计算范围及 `results`。模型直接写在题面和代码中时，`inputs_sha256` 为空。保存结果时也请记录环境、线程数和墙钟时间。

**第一次运行可先看 B32 的 14 比特混合态。** 在 14 比特模型的单重态中混入 10% 的等权三重态，能量误差为 0.25926 mHa，铜位点纵向关联偏差为 0.01950。按[本题](../../problems/biomedicine/B32/PROBLEM.md)的两个标准，能量通过，关联失败。把三重态改为只取磁量子数 0 时，关联偏差变为 −0.00092。两种密度矩阵同能量，给出了一个可复现的反例。它没有测量实际硬件的态制备误差。

## 复算与扩展实验

```bash
python -B starters/benchmarks M04 --check
python -B starters/benchmarks M04 --challenge --check
python -B starters/benchmarks --all --check > controls.json
python -B starters/benchmarks --all --challenge --check > extensions.json
```

校准与扩展分别比较 193、260 个数值。批量命令将逐题状态写到标准错误，全部记录写到标准输出。单题另给出完整数组。输出的 `comparison` 含逐项差值与绝对容差，超差返回非零。若只运行单题下载包，批量命令仅覆盖包内题目。

[扩展实验索引](../../problems/RESEARCH.md#扩展实验)列出 62 个额外检验。46 个实验附有数据核算、同模型对照或公式检验，共覆盖 44 篇不同论文。41 题支持第二实现，其中 13 题还可核对扩展实验。题面中的 `research.pilot.next` 指出可进一步检验的假设。读者可用 [空白表与只读比较器](REVIEW.md) 核对另一种实现。命令不会认定第三方复现。

## 输入与来源

根据 [实验入口](solvers.json) 与 [扩展入口](challenges.json) 选择求解器。公开数据指可取的数值记录，派生输入包括从原几何重算的小空间积分和投影。题设模型的参数完全由题面及代码定义。合成对照用于验证流程或构造反例，不能用于断言真实体系的性质。输入来源和覆盖范围分开标注，例如匿名图可以完整覆盖一个数学问题。

[输入清单](inputs.json)列出每个文件的地址或仓库路径、字节数和 SHA-256。B04、B10、B11、B20、C01、C13、F17、M06 另可显式选择校验原档。默认只读取按哈希绑定的数值摘录，不下载原档。`--download` 只下载该题文件至内存。已有副本时用 `--input` 指向按清单命名的目录，单文件题也可直接传文件路径。哈希或长度不符会中止，遇到上游改版请保留旧版身份和复算差异。

```bash
python -B starters/benchmarks B11 --download
python -B starters/benchmarks B11 --input /path/to/inputs
python -B starters/benchmarks F17 --input /path/to/source.zip
```

| 题号 | 所用公开材料 | 校准边界 |
|---|---|---|
| [B04](../../problems/biomedicine/B04/PROBLEM.md) | 两个冻结版本的 MO 积分文件及仓库 v5 输入中的模拟直方图 | 只求指定子空间中的受罚最低根，另算原 H 期望和残差 |
| [B10](../../problems/biomedicine/B10/PROBLEM.md) | Qiskit 社区教程中的已打印 Pauli 算符 | 读取 JSON 输出，不执行 notebook |
| [B11](../../problems/biomedicine/B11/PROBLEM.md) | Strawberry Fields 的 TACE-AS 图与阈值样本 | 区分匹配数平方分布与阈值点击，未测真实分子对接 |
| [B20](../../problems/biomedicine/B20/PROBLEM.md) | Q-CTRL 的 3b7eL 口袋 Q71 | 校验整文件后仅读已知偏移的浮点数块，不反序列化 pickle |
| [C01](../../problems/extensions/C01/PROBLEM.md) | [论文 SI](https://doi.org/10.1021/acs.jpca.0c09530.s001) | 校验原 PDF 时需 Poppler 的 `pdftotext`，只检验固定几何的 CASCI |
| [C13](../../problems/extensions/C13/PROBLEM.md) | SchedulingLab 的 Brandimarte MK01 | 最早完工规则和可行性检查，未证明最短工期 |
| [F17](../../problems/model-dynamics/F17/PROBLEM.md) | [作者发布包](https://zenodo.org/records/20140843)的单、双电子积分 | 只读数值，五个内区根和投影谱重不能替代散射截面 |

B02 与 B04 使用各自旧版公开输入清单。B32 的算符取自[示例解法](../../solutions/B32/qaidao-cu2o2-ed-vqe-spin/data/cu2o2_hamiltonians.json)。新协议和旧解法分别评测。

[F10 的随题参数](F10-modes.json)取自[原论文](https://doi.org/10.1103/PhysRevX.10.021060)的[作者版补充表 I、II](https://arxiv.org/pdf/1908.03598v2#page=11)。波数来自表 I。无量纲位移、旋转和压缩采用表 II 的舍入值，按 S7 的生成元和弧度解释。每模保留 40 级，用 48、64 点 Gauss–Hermite 积分核对完整谱。谱桶按整数化的 0.01 cm⁻¹ 单位向下取整。只有真空初态、纯位移这组控制可直接用独立 Poisson 计数复算。

[M06 的随题系数](M06-coefficients.json)来自 Tobias Binninger 在 [Jülich DATA 发布的 CC0 数据](https://doi.org/10.26165/JUELICH-DATA/VEHDXR)，2025-09-10 版。由原包 `data/LFP_{cell}/DWave_data/input/` 读取常数、两个场、两份同类矩阵的严格上三角和完整 Li–e 交叉矩阵。各项乘 10⁵ 后按整数保存，原单位为 eV/16 FU。同类配对只计一次。无需访问数据站即可计算。可选用 `python -B starters/benchmarks M06 --input /path/to/data.zip` 直接复核原包。本次访问自动下载接口得到 HTTP 403，已用与发布记录 SHA-256 一致的本地原包逐项比对。

## 校准值与容易误判的地方

数值来自锁定依赖下的单线程计算。下表给出便于定位差异的检查点。完整参数和判据见对应题面，浮点比较的容差见[测试](test_benchmarks.py)。

| 计算 | 可核对的结果 | 不能据此下的结论 |
|---|---|---|
| [B02](../../problems/biomedicine/B02/PROBLEM.md) | 在 1 Ha 能窗内，按理想众数最坏网格误差控制到最近能隙的 10%，water 需 12 位，oxo 需 20 位 | 这些位数没有保证一次成功的概率 |
| B04 | D=48、λ=0.1 Ha 时，按原频数选取的空间给出 ⟨S²⟩=0.006639，HF 筛选为 0.153316 | HF 不满足自旋门槛，不能宣称同可行性下的能量获益 |
| B10 | 512 个位串中 212 个合法，2 个命中最低能，8 个命中该接触图 | 按位串和按接触图的命中率不可互换 |
| B11 | 后 40,000 条中，阈值、同点击数均匀、度加权三路经同一修复后命中最大团的比例为 60.195%、61.3025%、60.0225% | 在这一个图上没有得到相对两种对照均改善的证据 |
| [B14](../../problems/biomedicine/B14/PROBLEM.md) | 局域退相干率为 0.1 ms⁻¹ 时，第 4 位点的布居有 38 个局部峰，初态对的迹距离正增量之和为 0 | 布居回升本身不足以判定信息回流 |
| B20 | 原矩阵上均匀期望 3846.702756，最小值 −226.501131 | 未知坐标时无法核对水位点定位 |
| C01 | 候选 TS* 的三种能量与 SI 各差不到 1 μHa。CAS(4,3) 的 TS*−R 为 0.0213110 Ha | O3.z 改号仍是假设，未证实作者输入、虚频或 IRC |
| [C05](../../problems/extensions/C05/PROBLEM.md) | K=32 时初态保留概率 0.999948，保留后落在边界的条件概率为 4.18×10⁻⁵ | 初态小尾重不能代替演化期间的边界检验 |
| [C16](../../problems/extensions/C16/PROBLEM.md) | 训练用 12 个中心。留出 120° 时，能量插值和含力插值的径向力 RMSE 分别为 0.01644 与 0.01589 eV/Å | 两组都用精确标签，不能由此判断测量梯度是否划算 |
| [C17](../../problems/extensions/C17/PROBLEM.md) | 每模 64 级，298.15 K 合成模型的 ΔF 为 +0.158923 kJ/mol | 不给真实阿司匹林晶型排序 |
| [F02](../../problems/model-dynamics/F02/PROBLEM.md) | T=0.25、μ=3 时密度为 1，η=0.15 的窗内权重为 0.009300 | 此点位于扫描边界，不能记作内部共现 |
| [F08](../../problems/model-dynamics/F08/PROBLEM.md) | 单模保留 24 级，71、141 个节点给出 k/ω₁ 为 0.01317829 和 0.01317190 | 这是单模积分对照，双模速率排序仍需测定 |
| [F10](../../problems/model-dynamics/F10/PROBLEM.md) | SO₂ 的 (0,0) 初态只去掉模式旋转时，谱总变差 0.01419，6 个弱谱桶中只找回 3 个 | 总变差达到 0.02 的要求，弱峰召回未达到 90% |
| [F18](../../problems/model-dynamics/F18/PROBLEM.md) | J=−0.01 eV，等待 80 fs，赝模 2、3、4 级的色素 2 布居分别为 0.127581、0.116676、0.116693 | 布居趋稳仍需单独核对二维谱及更高截断 |
| [F19](../../problems/model-dynamics/F19/PROBLEM.md) | χN/EW=0.8，翻转第 0 个自旋使最低可见峰从 0.06305 变到 0.13179，基态能隙仍是 0.01882，单位 EW | 谱权重阈值定义的最低可见峰不能直接当作基态能隙 |
| [M04](../../problems/applied-materials/M04/PROBLEM.md) | η=0.40 eV、弱峰权重 0.03 时，均匀和指数采样各 100 批，分别检出 88 和 100 批。无峰时误报 11 和 4 批 | 这是合成谱中的经验频数，不能用于判断真实正极的氧化态 |
| [M24](../../problems/applied-materials/M24/PROBLEM.md) | η=40 meV 时全通道宽度 A、B 为 0.5039、0.5686 meV。只保留最近两通道后变为 0.4635、0.4071 meV | 截断已经反转排序 |
| [M27](../../problems/applied-materials/M27/PROBLEM.md) | V/t=0.5、g/t=1.5，声子上限为 6 时，真空与位移初态达到 95% 理想命中概率需 8 次与 4 次制备 | 上限从 4 变到 6 时，0 号布居从 0.52943 变为 0.58078。截断尚未收敛 |

C16 计算了 52 个水单体构型的 RHF 和全空间 FCI 能量、解析力。两档中心差分每个中心各要两个偏移点，连同中心共算 260 对单点。均匀选点对照只使用题面预定的 12 个训练中心，高精度留出数据只用于判分。将 RHF 到 FCI 的能量修正按 cosθ 做二次外推，在键长上分别做三次插值与含解析导数的分段三次 Hermite 插值。相对能和径向力分开判分。

B11 对最后 40,000 条样本按原顺序分成 40 个千条块，按点击数配对，采用两次比较的 Bonferroni 同时区间。度加权按无放回指数竞赛抽样，随机种子 4421。删点与扩团的并列规则见 [optimization.py](optimization.py)。M04 用种子 416 模拟实部与虚部的二元读出，按抽样概率倒数加权。一批内用读出方差估计单侧 95% 正态下界。100 批的经验比例有抽样误差，不能当作精确的检出概率。

## 复核程序

```bash
mise run calibrations
BENCHMARK_INPUT_DIR=/path/to/inputs mise run calibrations
```

也可在 Python 环境中运行 `python -B -m unittest discover -v -s starters/benchmarks`。默认只跑离线组。设置 `BENCHMARK_INPUT_DIR` 后还需完整的 10 个上游文件，含 M06 原包，另需 `pdftotext`。测试包括错误输入拒绝、独立求解器对照、守恒规则、非平凡极限和未收敛反例。不自动请求网络。
