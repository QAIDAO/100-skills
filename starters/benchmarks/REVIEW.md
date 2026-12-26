# 复算一项公开实验

读者可以交回相符的数值，也可以交回最小反例。按同一模型核对求解器、在新环境重跑相同实现、独立团队用另一套实现复现结论，这三件事分别记录。程序只判断第一件事中的数字是否相符。所有公开题面包含答案的实验均属于公开回算。

## 先试一次第二实现

有第二实现的题会在[索引](../../problems/RESEARCH.md#怎么选题)列出。安装数值依赖后，可用双铜模型的不同磁化扇区解核对升算符算法，也可用声子的整数编码核对张量收缩。

```bash
python -B starters/benchmarks B32 --second --check
python -B starters/benchmarks M27 --challenge --second --export > second.json
python -B starters/benchmarks M27 --challenge --compare second.json
```

`--second` 将随包的 [replica.py](replica.py)、空白表和必要的数值文件放到新建的临时目录中，用 Python 隔离模式启动计算。该程序不导入主求解器或读取答案表。计算结束后外层比较器才核对版本、哈希和结果。临时目录用于隔离计算依赖，不能作为运行未知代码的安全沙箱。只读比较模式不会执行提交者的程序。

也可以把空表和数值文件交给另一台机器，用自有实现复算。以 B01 为例，生成表后，计算端只需要第二个命令中的三个文件和依赖。

```bash
python -B starters/benchmarks B01 --template > blank.json
python -I -B starters/benchmarks/replica.py starters/benchmarks/data/B01.json < blank.json > calculation.json
python -B starters/benchmarks B01 --compare calculation.json
```

在原仓库或解压后的下载包中，`replica.py` 会按相对位置查找输入。单独拷贝程序时，请把模板 `inputs_sha256` 中的文件全部作为参数传入。B02 需要 `starters/benchmarks/data/B02.json` 和 `problems/biomedicine/B02/input.json`，后者用于核对原任务的输入版本。

两套本地实现可能使用同一组输入、常数或底层数值库。第二程序的哈希不同只表示代码不同。未取得外部团队提供的复算材料前，记录始终保留 `external_review: unverified`。

## 独立复算或提交差异

从仓库或下载包的根目录运行。模板和比较只依赖 Python 标准库。示例取 M04 的扩展实验，普通校准去掉每条命令中的 `--challenge`。

```bash
python -B starters/benchmarks M04 --challenge --template > my-measurements.json
```

在运行独立实现前保存输入哈希、单位、计算约定、预算、收敛标准和计划比较的观测量。模板中的观测量值为空。题目已给出公开结果，不可宣称盲测。要验证迁移能力，请另外冻结未使用的条件和评测人。

1. 保留 `problem`、`version`、`problem_sha256`、`stage`、`inputs_sha256` 和观测量标签。模型直接写入题面时，文件映射可为空。替换公开原档时，生成模板和对比必须使用同一 `--input` 参数。
2. 用自己的实现计算，填写 `method`、`environment`、`implementation_sha256` 和各项 `value`。哈希取所审阅源码或源码归档的 SHA-256 小写十六进制。说明随机种子、使用的库和版本。标签中的单位和比值方向不能自行改变。
3. 在自己的机器上比较。命令仅读取不大于 64 KiB 的 UTF-8 JSON，不导入提交代码。成功退出码为 0，数值超差为 1，输入不匹配或格式错误为 2。空值、重复键、非有限数、漏项和错版均不能通过。

```bash
python -B starters/benchmarks M04 --challenge --compare my-measurements.json
```

若只想确认环境，安装 [计算依赖](README.md) 后运行下面两条命令。它们会生成同一实现的公开回算表，并用题面中的绝对容差比较。

```bash
python -B starters/benchmarks M04 --challenge --export > local.json
python -B starters/benchmarks M04 --challenge --compare local.json
```

每项须满足 `abs(observed - value) <= atol`。容差用于相同约定和固定种子的程序回归，不能替代物理误差、测量不确定度或解题门槛。独立随机样本可另附分布、重复数、区间和事先规定的统计检验，勿以改种子碰数值的方式追求一致。若实现使用不同的近似，请作为方法比较报告。

## 提交可追溯的差异

按 [贡献指南](../../CONTRIBUTING.md) 提交时，附上版本、数值表、受审实现的可访问来源、从空环境开始的命令、用时和资源。不要放入密钥、私人路径或无权再分发的文件。若有不相容结果，保留失败输出，写出首次偏离的点、两种结果、预计影响和最小复查步骤。无解、未收敛、输入缺失与数值零分开报告。

`same_source_hash` 仅表示哈希相等。即使哈希不同也可能是同一份代码的改写。`external_review` 始终为 `unverified`。外部人员须核对实现来源、利益冲突、复跑记录、输入与证据后再按项目的评审程序记录。数值表不会自动更改悬赏、验收、排名或外部复现状态。
