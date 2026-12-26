# Quantum Frontiers · 从科学问题到可复核实验

以真实科学问题为牵引、以可复核计算实验为核心的量子计算应用开放研究平台。

本期收录 97 道研究题，对应 48 篇正式论文。材料计算 59 题，生物医药 38 题。其他题请查[全库索引](INDEX.md)。

[扩展实验](#扩展实验) · [材料计算](#材料计算) · [生物医药](#生物医药) · [论文与题号](#论文与题号) · [评测约定](#评测约定)

## 怎么选题

- **直接延伸**　10 题。在同一体系、模型或数据上增加留出条件、成本对照或新的可观测量。
- **方法迁移**　87 题。把论文的方法、误差诊断或对照设计引入另一项计算，应用效果有待检验。
- **先选一个可能改变判断的量。** 例如比较铜原子之间的自旋关联、两种晶型的自由能差，或固定预算下找到候选结构的概率。题面把论文证据和新增实验分开，精度门槛由题库提出。

**输入覆盖**　68 题备齐固定模型输入，29 题给出部分输入，0 题仅有方法对照。输入齐备只说明可以开始指定实验。完整的材料或生物医药应用需要另外验证。

**复核**　安装依赖后可离线运行 97 道 CPU 校准，连同扩展实验共 453 个数值核对项。[运行说明](../starters/benchmarks/README.md) · [独立复算与差异报告](../starters/benchmarks/REVIEW.md)

**第二实现**　41 题可用另一套程序复核公开校准，其中 13 题还支持扩展实验。第二实现仅接收空白表和数值输入。外部独立复现仍待验证。

[B01](biomedicine/B01/PROBLEM.md#第二实现)、[B02](biomedicine/B02/PROBLEM.md#第二实现)、[B03](biomedicine/B03/PROBLEM.md#第二实现)、[B05](biomedicine/B05/PROBLEM.md#第二实现)、[B08](biomedicine/B08/PROBLEM.md#第二实现)、[B10](biomedicine/B10/PROBLEM.md#第二实现)、[B14](biomedicine/B14/PROBLEM.md#第二实现)、[B15](biomedicine/B15/PROBLEM.md#第二实现)、[B16](biomedicine/B16/PROBLEM.md#第二实现)、[B17](biomedicine/B17/PROBLEM.md#第二实现)、[B19](biomedicine/B19/PROBLEM.md#第二实现)、[B20](biomedicine/B20/PROBLEM.md#第二实现)、[B21](biomedicine/B21/PROBLEM.md#第二实现)、[B22](biomedicine/B22/PROBLEM.md#第二实现)、[B27](biomedicine/B27/PROBLEM.md#第二实现)、[B31](biomedicine/B31/PROBLEM.md#第二实现)、[B32](biomedicine/B32/PROBLEM.md#第二实现)、[C01](extensions/C01/PROBLEM.md#第二实现)、[C04](extensions/C04/PROBLEM.md#第二实现)、[C15](extensions/C15/PROBLEM.md#第二实现)、[F01](model-dynamics/F01/PROBLEM.md#第二实现)、[F06](model-dynamics/F06/PROBLEM.md#第二实现)、[F12](model-dynamics/F12/PROBLEM.md#第二实现)、[F13](model-dynamics/F13/PROBLEM.md#第二实现)、[F14](model-dynamics/F14/PROBLEM.md#第二实现)、[F22](model-dynamics/F22/PROBLEM.md#第二实现)、[M01](applied-materials/M01/PROBLEM.md#第二实现)、[M02](applied-materials/M02/PROBLEM.md#第二实现)、[M03](applied-materials/M03/PROBLEM.md#第二实现)、[M04](applied-materials/M04/PROBLEM.md#第二实现)、[M08](applied-materials/M08/PROBLEM.md#第二实现)、[M10](applied-materials/M10/PROBLEM.md#第二实现)、[M12](applied-materials/M12/PROBLEM.md#第二实现)、[M15](applied-materials/M15/PROBLEM.md#第二实现)、[M19](applied-materials/M19/PROBLEM.md#第二实现)、[M20](applied-materials/M20/PROBLEM.md#第二实现)、[M21](applied-materials/M21/PROBLEM.md#第二实现)、[M23](applied-materials/M23/PROBLEM.md#第二实现)、[M24](applied-materials/M24/PROBLEM.md#第二实现)、[M27](applied-materials/M27/PROBLEM.md#第二实现)、[M30](applied-materials/M30/PROBLEM.md#第二实现)

## 扩展实验

以下 62 个实验提供可复查的计算结果。其中 46 个另含原文对照，按 DOI 去重覆盖 44 篇论文。新增结果均来自题库的经典计算，未宣称外部独立复现或量子优势。

- **数据核算**　14 题。核对已发表的表格、数据或规模，未重新执行原实验。
- **同模型对照**　14 题。按原文模型计算指定观测量，参数和规模的差别逐题说明。
- **公式检验**　18 题。取出一项算子、公式或数值步骤，检查成立条件与误差。

| 题号 | 可检验的问题 | 本地结果与限制 |
|---|---|---|
| [B01](biomedicine/B01/PROBLEM.md#基准输入) · 数据核算 | 扩大活性空间后，两个自旋扇区能否各自收敛？ | 三重态减单重态从 37.99535 变到 37.98468 mHa。这两个截取之间的变化约为 0.011 mHa，尚不能约束 54 轨道误差或真实制态概率。 |
| [B02](biomedicine/B02/PROBLEM.md#基准输入) · 同模型对照 | 两个配体能共用同一相位精度吗？ | 氧配体的 B 模型能隙仅 11.4515 μHa，原网格 12 位把两根读到同一格。A 相对 B 的能隙偏差在氧配体为 79.36%，水配体为 9.75%。增加相位位数无法消除轨道裁剪误差。 |
| [B05](biomedicine/B05/PROBLEM.md#基准输入) · 公式检验 | 在十个构型上复用中心态，哪一帧的力偏差最大？ | 步长减半后，十帧力偏差的均方根从 0.2754 降至 0.0469 mHa/Å，最大偏差在第 4 帧。仅限五核桥，未检验完整含锌活性中心。 |
| [B10](biomedicine/B10/PROBLEM.md#基准输入) | 同一分布下，命中最低能位串和命中等价类相差多少？ | 均匀抽样下，命中最优位串的概率为 0.00390625，命中其等价类的概率为 0.015625。权重参数为 1 时两者相差约 0.02687。这里只比较固定编码的评分。 |
| [B11](biomedicine/B11/PROBLEM.md#基准输入) · 公式检验 | 观测总变差与抽样波动相近，就能接受理想分布吗？ | 4,276 个样本的总变差为 0.471，接近理想独立抽样的期望 0.474。但有一条记录在理想模型下概率为零。即使整体距离与抽样波动相容，阈值数据也不能直接代入理想无碰撞模型。 |
| [B14](biomedicine/B14/PROBLEM.md#基准输入) · 数据核算 | 在没有记忆的对照里，有限读出能制造多大的回流？ | 无噪声读出的 Markov 对照没有回流。加入有限采样后，正变差均值为 0.479，用校准分位数仍有 5.2% 假阳性。有色噪声的位点布居随步长最多变 0.0151，未达到 0.002。两种测量协议的阈值不可通用。 |
| [B15](biomedicine/B15/PROBLEM.md#基准输入) · 数据核算 | 深度不等时，平均分配读出有多贵？ | 等额的读出数乘深度之和为 1131 万，示例分配降至约 769 万。2zfp 的理论均方根误差仅从 1.042 降至 1.041 kcal/mol。该试验假定非对角贡献已知，不能外推整条线路的精度。 |
| [B16](biomedicine/B16/PROBLEM.md#基准输入) · 公式检验 | 势垒变动很小，反应能也能相信吗？ | 裸 2e2o 在两条能量差上的偏差分别为 0.284 和 18.166 kcal/mol。反应能用对角修正后仍偏 −2.070 kcal/mol，保留外部耦合后偏 −0.455 kcal/mol。扩空间的影响与读出噪声分开计算。 |
| [B17](biomedicine/B17/PROBLEM.md#基准输入) · 同模型对照 | 能隙误差抵消能否保住布居曲线？ | 苯环两个单重态的误差系数约 7.98 和 8.05 eV³，能隙系数仅 0.0694 eV³。首分子步长缩至四分之一后，最大逐点布居误差从 3.26×10⁻⁴ 降至 2.03×10⁻⁵。两项使用不同的哈密顿量分解。 |
| [B19](biomedicine/B19/PROBLEM.md#基准输入) · 数据核算 | 在两种留出分子上，预先约定的选轨规则都有效吗？ | 阿司匹林的损失从 4.979 降至 0.373 mHa，洛伐他汀从 0.304 降至 0.012 mHa。相对降幅分别为 92.5%、96.2%，都超过 10% 门槛。只支持所选中性构型和母空间，不能推及药效。 |
| [B20](biomedicine/B20/PROBLEM.md#基准输入) · 数据核算 | 相同平均目标值是否意味着相同命中率？ | 局部极小点从未命中全局解，等均值混合却可有 89.28% 全局解。后者用到了已知最优解，只是反例。两种搜索在 1024 次提议时分别命中 3 次和 0 次，区间仍包含零。 |
| [B21](biomedicine/B21/PROBLEM.md#基准输入) · 数据核算 | 低温提议在高温仍有很高的有效样本比例，就能直接用吗？ | τ=2 时，按权重二阶矩估算的有效样本比例仍为 89.5%，直接迁移却把 B 通道高估 0.171，超过 0.05 门槛。精确重加权恢复 B 概率 0.356。结果局限于三条路径。 |
| [B22](biomedicine/B22/PROBLEM.md#基准输入) | 五个衍生物都保序，母体校准还能改善能量吗？ | 十对均保序，两空间中最亮根都为 S₁。两种轨道空间直接比较的最大激发能偏差为 0.162 eV，加上母体的统一校正后扩大至 0.315 eV。排序不能验证激发能的准确性，真空垂直跃迁也不能当作溶液吸收峰。 |
| [B23](biomedicine/B23/PROBLEM.md#基准输入) · 数据核算 | 不同编号一定代表不同的分数吗？ | 4,960 组三元组中有 240 组包含重复分数。即使按编号从不重复，分数层面仍有 4.84% 的重复率。两种抽法的总变差为 0.251，不能由此推断分子性质或生物多样性。 |
| [B28](biomedicine/B28/PROBLEM.md#基准输入) | 只取两个目标自旋的低根，会漏掉什么？ | 六个点中最低态的 S² 都是 6。末点只取 28 根会漏掉第二个单重态。拉长至 0.4 Å 时，与上一点的最小重叠奇异值约为 0.379。该固定投影不能证明真实断键时的自旋序。 |
| [B30](biomedicine/B30/PROBLEM.md#基准输入) | 第一步较省能量的路径，全程峰值一定更低吗？ | 首步增量分别为 0.155 和 1.045 eV，两族路径的最低峰高却同为 2.664 eV，均由共同终点决定。基组缺弥散函数，离散网格不支持反应势垒和动力学判断。 |
| [B31](biomedicine/B31/PROBLEM.md#基准输入) | 只比较两条自旋支，会漏掉更低的态吗？ | 四重态在六点都低于双重态，但六重态又低 0.49–1.61 meV。第一段相邻轨道重叠的最小奇异值仅 0.0288。最低支对模型与投影敏感，不能确定真实酶中的自旋交叉。 |
| [B32](biomedicine/B32/PROBLEM.md#基准输入) · 同模型对照 | 把能量误差压到 1 mHa，关联还能偏多少？ | 14 比特单重态扇区的最大关联偏差约为 0.02323，超过 0.01。可行值与上界相差不到 10⁻⁸。即使总自旋正确，也需直接检查关联。 |
| [B33](biomedicine/B33/PROBLEM.md#基准输入) | 更换重组能和更换驱动力，哪项更影响电子转移速率？ | 只换驱动力时误差为 0.557 个十进数量级，只换重组能时为 0.948。两者都换时几何均值之比为 3.65。第 2071 帧用 300 K 回算与表 S7 两个值的相对差均小于 3×10⁻⁶。两套参数都来自无噪声模拟，未与独立 CASCI 比较。 |
| [C05](extensions/C05/PROBLEM.md#基准输入) · 公式检验 | 边界布居变小后，质子损失的动能就收敛了吗？ | b=1400 时，K 从 2 增至 4，末态边界概率从 6.37% 降至 0.145%，动能损失仍从 0.11661 变为 0.13873 Ha。K=4 时该块只占截断初态的 0.163%，不能代表所有动量块。 |
| [C07](extensions/C07/PROBLEM.md#基准输入) · 公式检验 | 把演化拉长到尾项可忽略，需要付出多少后选择代价？ | kS t 从 5 增到 10，最坏遗漏从 0.0167 降到 0.000646。后者低于逐角 0.005 门槛，但最难保留的条件平均需约 1,279 万次尝试。两个极值分别取，未估计硬件总成本。 |
| [C08](extensions/C08/PROBLEM.md#基准输入) · 公式检验 | 单点边缘比完整命中率大，足以说明排序可靠吗？ | 均匀时最优集合概率为 1.25%，其成员的最小边缘为 8.75%，仍低于集合外的 13.75%。β=0.01 时两者反转。边缘大于联合概率不能单独保证排序，也不能判断生物结构是否正确。 |
| [C10](extensions/C10/PROBLEM.md#基准输入) · 公式检验 | 加一层并迁移参数，就能同时提高最优命中率和可行率吗？ | 延拓双层在 7 例中有 4 例的最优命中率高于原单层，但其留出可行率最高只有 24.06%，未达 80% 门槛。只比较初始参数，不排除进一步训练可以改善。 |
| [C15](extensions/C15/PROBLEM.md#基准输入) · 公式检验 | 只测一个区域重叠，能否判断温度越过 0.40？ | 32×32 网格重叠为 0.52609，恢复尺度后均温为 0.41876。即使扣除 0.01 仍高于 0.40。已知精确范数时，48,100 次独立有效读出足以提供该网格的 95% 界。未计入制态和尺度估计成本。 |
| [C16](extensions/C16/PROBLEM.md#基准输入) · 数据核算 | 几何设计矩阵更稳定，留出角的力就更准吗？ | 将内部点从 1.00、1.20 Å 改到 0.95、1.25 Å，条件数从 8.01 降到 6.70，但联合拟合的径向力 RMSE 从 0.01589 升到 0.01601 eV/Å。两组均过线。没有计入梯度成本，不能据此决定硬件预算。 |
| [C17](extensions/C17/PROBLEM.md#基准输入) · 数据核算 | 只保留最低几条振动能级，室温自由能是否可信？ | 在每模 64 层、298.15 K 下，取 2 根和 20 根的自由能差偏差分别为 0.1062 和 0.0448 kJ/mol。低能隙达标仍需检查热尾。这里没有晶体力场。 |
| [C18](extensions/C18/PROBLEM.md#基准输入) | 加入外力后，局部斜率究竟偏移多少？ | 中心距离 3.7532 Å，零外力下的外推能量斜率为 −0.882 nN，细步长局部曲率约为 16.34 eV/Å²。刚性坐标的斜率无法确定鞍点消失时的临界力。 |
| [F01](model-dynamics/F01/PROBLEM.md#基准输入) · 同模型对照 | 辅助自旋能代替物理自旋计算磁关联吗？ | 六站、U/t=8 时，物理交错结构因子为 0.71666，误用辅助算符得到 0.00491。即使能量和约束都通过，算符选择仍可能改变磁性判断。 |
| [F04](model-dynamics/F04/PROBLEM.md#基准输入) · 同模型对照 | 固定一个测量方向，会把三种低能态当成同一个吗？ | 三组 Jz 的九个 Z 键读数都不能分辨三态。相对参考态，退相干改变 7 个环路，局域翻转改变 2 个。全键集也可分辨，不能据此声称只有环路有效或确定宏观物相。 |
| [F05](model-dynamics/F05/PROBLEM.md#基准输入) · 公式检验 | 校准链长上的门步数能迁移到更长的畴壁吗？ | 在 8 站和 12 站上，4 步的总变差都约 0.032。64 步降至 0.000119 和 0.000121。这个时间点的线路误差不足以判定长时输运指数。 |
| [F06](model-dynamics/F06/PROBLEM.md#基准输入) · 同模型对照 | 静态有效相互作用为零，电荷和自旋响应是否相等？ | g²=20 时，静态模型的两种结构因子相等，动态模型的电荷减自旋约为 −0.047。两种基底给出相同符号。小体系结果不能确定热力学相界。 |
| [F10](model-dynamics/F10/PROBLEM.md#基准输入) · 公式检验 | 总变差很小，弱谱线仍会漏掉多少？ | SO₂ 真空初态下，总变差约 0.0142。65536 次读出时，完整模型的弱线期望召回率接近 1，平行模近似仅为 0.499。增加读出无法消除模型误差。 |
| [F12](model-dynamics/F12/PROBLEM.md#基准输入) · 同模型对照 | 试态权重能保证能量和投影稳定吗？ | 十氢链的参考态权重约 0.537。四氢末点保留四项时重叠平方达 0.812，能量仍偏 92.04 mHa。选择用到了精确解，不能据此推断随机投影方差。 |
| [F13](model-dynamics/F13/PROBLEM.md#基准输入) | 临界点附近，读出偏差会制造金属性吗？ | 96 条轨迹中 6 条超出预算。U=6 时无偏极限为零，偏差 0.001 把杂化平方的极限推到 0.03213。无偏轨迹在 500 轮后也可能残留约 0.00190，需区分慢收敛和系统偏差。 |
| [F14](model-dynamics/F14/PROBLEM.md#基准输入) · 同模型对照 | 观测时间已经够长，低能谱重还会被浴离散化改变吗？ | 五浴时，T=64 的窗内谱重误差约 1.19×10⁻⁵。但三浴和五浴的精确谱重分别为 0.07055 和 0.13539，差值超过 0.015。有限时间收敛不能排除浴截断误差。 |
| [F15](model-dynamics/F15/PROBLEM.md#基准输入) · 数据核算 | 加粒子谱的总权重几乎不变，谱形还可能错多少？ | 保留一半基底时，按初始权重选取只损失约 0.00001 的谱权，谱的积分绝对偏差却有 0.239。按响应选择后偏差为 0.092，保留 25% 时反而更差。这里用精确向量诊断，未执行量子采样。 |
| [F16](model-dynamics/F16/PROBLEM.md#基准输入) · 公式检验 | 先加长观测时间，还是先提高传播精度？ | 准备时间 400 a.u. 时，减半观测窗带来的相对二范数差为 10.13，同窗更换传播方法只有 1.69×10⁻⁵。分母是所选频带的振幅范数。窗口差异需要优先检查，不能将这个比值当作反应概率。 |
| [F19](model-dynamics/F19/PROBLEM.md#基准输入) · 公式检验 | Ramsey 信号、集体磁化和最亮峰给出的判断一致吗？ | 全体沿正 x 初态下，最亮峰比最低可见线高 0.1551 EW，超过 0.05 EW。翻转一个自旋后两者重合。前一初态的 Ramsey 模与磁化模最大相差 0.134。不同探针不能直接互换。 |
| [F20](model-dynamics/F20/PROBLEM.md#基准输入) · 公式检验 | 只保留最大的 Walsh 系数，能保住同位素的频率比吗？ | b=0.2 时保留 32 项，两种质量中较大的基频相对误差为 45.4%，比值误差 0.130。保留全部 64 项后，比值误差约 2.45×10⁻⁶。不能从保留项数直接推断材料计算的电路成本。 |
| [F21](model-dynamics/F21/PROBLEM.md#基准输入) · 同模型对照 | 网格加密能否消除奇异的扭角链接？ | 三组质量参数在三档网格上均有奇异链接，九次都不赋多体陈数。填满下带的对照分别给出 −1、−1、0。缺失的拓扑数不得填零。 |
| [F22](model-dynamics/F22/PROBLEM.md#基准输入) · 同模型对照 | 最强峰可以拟合到零误差，交换常数还会偏多少？ | D=0.2 meV 时，单峰给出 J=0.94568 meV，低估 z 峰 0.2 meV。双偏振恢复 J=1、D=0.2 meV。这里只验证无噪声的参数可辨识性。 |
| [F23](model-dynamics/F23/PROBLEM.md#基准输入) · 公式检验 | 用截断保真度修正谱权，会把过线的结果改成不过线吗？ | 在 12、16 站的 12 个留出组合中，原始估计全部满足 3% 误差限制，乘保真度后只剩 10 个。16 站、π、保留 4 项时，偏差从 −1.40% 放大到 −4.90%。未验证动态分位数。 |
| [M01](applied-materials/M01/PROBLEM.md#基准输入) · 数据核算 | 压缩两个驻点时，势垒达标是否依赖误差相消？ | 保留 16 项时势垒偏差 2.196 mHa，20 项时为 0.112 mHa，后者两端绝对误差之和仅 0.131 mHa。只测试第一层截断，未编译双因子化相位估计。 |
| [M03](applied-materials/M03/PROBLEM.md#基准输入) · 数据核算 | 两态平均能精确，为什么还能把能隙读成零？ | 四个内部点的真实固定模型能隙最小为 1.603 eV，位于伸长 0.8 Å 处。旋转后平均能不变，但只看对角元会得到零隙，单根最大错 0.992 eV。子空间重对角化恢复原值。没有优化轨道。 |
| [M04](applied-materials/M04/PROBLEM.md#基准输入) · 同模型对照 | 主峰能量漂移会伪造多大的预峰？ | 半宽 0.4 eV、漂移 0.1 eV 时，零预峰的伪面积为 0.01269，接近正确对齐的 3% 预峰面积 0.01291。模长对照假设峰距和线宽已知。同一漂移在该多线谱上造成 0.00534 的面积偏差。 |
| [M05](applied-materials/M05/PROBLEM.md#基准输入) | 积分强度达标时，动量分辨谱的形状还会错多少？ | 第三方向取 87 步时，面积偏差仅 1.45%，归一谱的半 L¹ 距离却达 0.359，且有负谱重。1,392 步时距离降到 0.000134。省略三轴交叉项使同方向面积偏高 6.09%。派生簇使用限制性参考，不代表真实材料的磁序。 |
| [M06](applied-materials/M06/PROBLEM.md#基准输入) · 数据核算 | 在一种超胞上有效的预算，换超胞还够吗？ | 合金表格的 15 组对比中，迁移后仅 2 组提高。电池在每类占据数为 4 时，512 次提议的命中数从 7/16 降至 0/16。后者是经典搜索对照，无法据此判定量子算法的表现。 |
| [M08](applied-materials/M08/PROBLEM.md#基准输入) · 同模型对照 | 四轨道模型保留的是根序还是低能子空间？ | 末档扰动下，较小的重叠奇异值平方约为 0.9733，第一条能隙仍偏约 0.0201 eV。投影接近不能单独证明光谱准确。 |
| [M09](applied-materials/M09/PROBLEM.md#基准输入) · 公式检验 | 双计数选择会改变两个三重态的顺序吗？ | SiV⁰ 从 +15 变为 −2 meV，按表格精度可分辨换序。GeV⁰ 从 +1 变为 −13 meV，前一个区间触及零，换序无法确定。能量不能代替偶极强度，两个方案的差异也不能替代连续缩放。 |
| [M10](applied-materials/M10/PROBLEM.md#基准输入) · 数据核算 | 水分子电荷已归零，镁簇吸附能就有可靠的零点吗？ | 10 Å 时水的净电荷接近零，远端漂移只有 0.00026 eV，但相对孤立片段仍差 0.20225 eV。2.5 Å 的数值因零点选择从 +0.19862 变成 −0.00363 eV。需统一活性空间、检查基组重叠和有限簇误差，不能断言吸附稳定。 |
| [M11](applied-materials/M11/PROBLEM.md#基准输入) | 片段求解器相差不到 1 kcal/mol，能说明总结合能可靠吗？ | 前组 9 对全部在 1 kcal/mol 内，平均绝对差 0.668 kcal/mol。后组 8 个可比点没有一项达标，差值为 78.74 至 114.81 kcal/mol。分片、浴及能量拼接均可能影响结果，不能把偏差归给单一来源。 |
| [M13](applied-materials/M13/PROBLEM.md#基准输入) | 每组只精算一个低能构象，能保住整组的能量差吗？ | 各取 DFT 最低构象时，两组最低能差的偏差为 −0.0163 kcal/mol。用加权指标则偏 −0.317 kcal/mol，超过 0.3 门槛。1,080 种组合中 515 种达到加权门槛。热校正缺失，两个反应组不代表对映路径，不能报告选择性。 |
| [M19](applied-materials/M19/PROBLEM.md#基准输入) | 自旋排序相同，反应能就可靠吗？ | 四套缩小空间均为单重态更低。两种 8e8o 选轨下，TS−RC 相差 1.336 kcal/mol，PC−RC 相差 7.004 kcal/mol。相邻几何最小重叠奇异值低至 0.00116，尚不能确认反应路径上的轨道连续或母空间收敛。 |
| [M20](applied-materials/M20/PROBLEM.md#基准输入) | 笼内外各算一次，配对空间的误差会抵消吗？ | 100° 与 116° 处配对近似的双差偏差为 −17.25 和 −53.32 kcal/mol，而保留空基使 CASCI 双差最多移动 0.35 kcal/mol。116° 时入选虚轨道的最小氧投影仅 0.437，不能据此确定稳定化方向。 |
| [M21](applied-materials/M21/PROBLEM.md#基准输入) | 拉长同一倍数的 C–F 键，两个模型还能跟踪同一组轨道吗？ | 末点三氟乙酸和甲基氟的参考权重分别降至 0.538 和 0.453。酸的最后一步最小重叠奇异值仅 0.0425，不能把权重下降全部归因于强关联。 |
| [M23](applied-materials/M23/PROBLEM.md#基准输入) | 拉伸 Li–S 键时，按能量选根会把偶极带偏多少？ | LiSH 末点三重态比最低单重态低 0.04938 eV，轴向偶极分别为 −1.412 与 −0.802 原子单位。减半场强后七个点的最大导数误差从 0.00261 降至 0.00065。该核对限定在固定轨道内。 |
| [M24](applied-materials/M24/PROBLEM.md#基准输入) · 公式检验 | 只留两个最近通道，会错过损耗排序的反转吗？ | 四通道在 29.872 meV 处换序，去掉最远的一个后推迟到 35.688 meV。只剩两通道时区间内没有交点，40 meV 处预测的排序也相反。该结论针对题设离散通道。 |
| [M26](applied-materials/M26/PROBLEM.md#基准输入) | 最小单三重态能隙出现在可行构象上吗？ | 最小 S₁−T₁ 出现在 15°，约为 1.726 eV，但该构象最短非键接距离仅 1.51 Å。90° 时能隙约为 2.228 eV。缺少弛豫和自旋轨道矩阵，无法判断实际发光效率。 |
| [M27](applied-materials/M27/PROBLEM.md#基准输入) · 同模型对照 | 声子截断会不会夸大制态收益？ | V/t=0.5、g/t=1.5 时，缺陷布居从 0.52943 变为 0.59147。最高占据 14 时，达到 95% 成功率所需的理想投影次数分别为 8、4、3。加权方案每次成本若超过均匀位移的 4/3 就失去该优势。 |
| [M28](applied-materials/M28/PROBLEM.md#基准输入) · 公式检验 | 按 Ramsey 曲线选择的噪声模型能预测回波吗？ | 相关时间 0.5 μs 时 1 份即可，5 μs 时需要 4 份。对应的回波最大误差分别为 0.00068 和 0.00278。这里只验证给定高斯环境下的离散构造。 |
| [M29](applied-materials/M29/PROBLEM.md#基准输入) · 公式检验 | 最可能的相位读数过线后，单次测量有多可靠？ | 首个排序翻转点为 λ≈0.53962。7 位时最可能读数的最坏偏差 5.42 meV，8 位降到 3.03 meV，但 8 位单次成对达标概率最低只有 75.5%。假定精确本征态输入，不含制态失败。 |
| [M30](applied-materials/M30/PROBLEM.md#基准输入) · 同模型对照 | 扩展虚轨道后，两种无序构型的配对误差还能相互抵消吗？ | 6e6o 中两构型配对误差相差 0.406 mHa，到 6e9o 增至 0.766 mHa。双差为 0.360 mHa。这里没有测量硬件制态误差，也没有把有限空间结果当作全虚轨道极限。 |

## 评测约定

1. **先冻结，再比较。** 在接触留出结果前固定输入哈希、模型、符号、训练与评测划分、主指标、预算、随机种子及停止条件。公开答案可用于回算，已知答案的测试不称盲测。对同一数据改名、重采样或重排只考查稳定性。
2. **把三层误差分开。** 先在小规模同一哈密顿量或目标函数上核对求解器，再改变模型截断或表示，最后与独立的材料或生物数据比较。缺输入、无真值或未收敛时标出结论的上限，不用一个小模型替整条链验收。
3. **先配对，再算区间。** 对同一构型、实例、轨迹或批次算方法差。默认给出 95% 区间和独立单元数，有自相关的时间点按轨迹或时间块处理。单独报告最差例、无效率和样本不足。多个主终点需说明同时覆盖或校正办法。
4. **给经典方法同等机会。** 区分用于判分的昂贵真值与同预算竞争者。一张表固定任务精度比较总成本，另一张表固定预算比较误差或命中率。计入输入处理、调参、制态、失败、缓解、重试、解码和经典后处理。
5. **限定结论。** 分开报告模拟、设备运行与容错估算。明确决策阈值和能推翻结论的控制实验。若无法分辨，请给出误差上界、反例或必要的下一项测量。一次有效负结果也可以提交。

建议逐例保留题号与版本、输入哈希、划分、方法、独立重复编号、参照值、估计值、单位、区间、成本、是否有效和原因。按[贡献指南](../CONTRIBUTING.md)提交，原有解法仍以各自锁定的题面版本为准。

## 材料计算

| 题号 | 要回答的问题 | 论文依据 | 关系 | 本地校准 |
|---|---|---|---|---|
| [C01](extensions/C01/PROBLEM.md) | 电池中 Li₂O₄ 重排的能差，对过渡态坐标和轨道选择有多敏感？ | [P15](#p15) | 方法迁移 | [部分输入](extensions/C01/PROBLEM.md#基准输入) |
| [C03](extensions/C03/PROBLEM.md) | 联噻吩堆叠模型的激子捕获排序会被有记忆的振动环境翻转吗？ | [P31](#p31) | 方法迁移 | [固定模型输入齐备](extensions/C03/PROBLEM.md#基准输入) |
| [C04](extensions/C04/PROBLEM.md) | 含羰基材料的光谱反演，三条激发线能把键长限定到多窄？ | [P07](#p07) | 方法迁移 | [固定模型输入齐备](extensions/C04/PROBLEM.md#基准输入) |
| [C05](extensions/C05/PROBLEM.md) | 带电粒子的能量损失能否与有限动量基底的边界效应分开？ | [P10](#p10) | 方法迁移 | [固定模型输入齐备](extensions/C05/PROBLEM.md#基准输入) |
| [C06](extensions/C06/PROBLEM.md) | 共享质子的振动峰偏差来自量子传播还是输入势能？ | [P32](#p32) | 方法迁移 | [固定模型输入齐备](extensions/C06/PROBLEM.md#基准输入) |
| [C09](extensions/C09/PROBLEM.md) | 晶体占位搜索中，最低离散能量能预测弛豫后的结构吗？ | [P18](#p18) | 方法迁移 | [固定模型输入齐备](extensions/C09/PROBLEM.md#基准输入) |
| [C13](extensions/C13/PROBLEM.md) | 薄膜材料批次有等待上限时，混合排程能避免多少样品超时？ | [P04](#p04) | 方法迁移 | [固定模型输入齐备](extensions/C13/PROBLEM.md#基准输入) |
| [C14](extensions/C14/PROBLEM.md) | 分层屏蔽材料中，振幅估计能降低粒子首次穿透概率的总误差吗？ | [P25](#p25) | 方法迁移 | [固定模型输入齐备](extensions/C14/PROBLEM.md#基准输入) |
| [C15](extensions/C15/PROBLEM.md) | 芯片基板热传导只关心局部平均温度时，量子线性求解还需要读出全场吗？ | [P40](#p40) | 方法迁移 | [固定模型输入齐备](extensions/C15/PROBLEM.md#基准输入) |
| [C16](extensions/C16/PROBLEM.md) | 训练水界面势函数时，同样预算该多算构型还是多测力？ | [P19](#p19) | 方法迁移 | [部分输入](extensions/C16/PROBLEM.md#基准输入) |
| [C18](extensions/C18/PROBLEM.md) | 力敏聚合物的断键次序会因量子力误差而翻转吗？ | [P32](#p32) | 方法迁移 | [部分输入](extensions/C18/PROBLEM.md#基准输入) |
| [F01](model-dynamics/F01/PROBLEM.md) | 辅助自旋能复现铜氧化物模型的反铁磁关联吗？ | [P14](#p14) | 直接延伸 | [固定模型输入齐备](model-dynamics/F01/PROBLEM.md#基准输入) |
| [F02](model-dynamics/F02/PROBLEM.md) | 掺杂 Hubbard 的可压缩率低谷和低能谱抑制会同时出现吗？ | [P28](#p28) | 方法迁移 | [固定模型输入齐备](model-dynamics/F02/PROBLEM.md#基准输入) |
| [F03](model-dynamics/F03/PROBLEM.md) | 三维冷原子模拟给出的反铁磁临界密度有多稳？ | [P14](#p14) | 方法迁移 | [固定模型输入齐备](model-dynamics/F03/PROBLEM.md#基准输入) |
| [F04](model-dynamics/F04/PROBLEM.md) | 短程磁关联相似时，哪条非局域测量能识别受挫磁体的低能态？ | [P08](#p08) | 方法迁移 | [固定模型输入齐备](model-dynamics/F04/PROBLEM.md#基准输入) |
| [F05](model-dynamics/F05/PROBLEM.md) | 自旋链里的超扩散信号能否经受初态和时间窗变化？ | [P09](#p09) | 方法迁移 | [固定模型输入齐备](model-dynamics/F05/PROBLEM.md#基准输入) |
| [F06](model-dynamics/F06/PROBLEM.md) | 极化子变换能让少量声子态保住电荷序和磁序的竞争吗？ | [P12](#p12) | 直接延伸 | [固定模型输入齐备](model-dynamics/F06/PROBLEM.md#基准输入) |
| [F08](model-dynamics/F08/PROBLEM.md) | 有机光伏模型中的第二个振动模会改变电荷转移率排序吗？ | [P31](#p31) | 方法迁移 | [固定模型输入齐备](model-dynamics/F08/PROBLEM.md#基准输入) |
| [F11](model-dynamics/F11/PROBLEM.md) | 铜氧氯化物的杂质谱误差主要来自态制备还是响应空间？ | [P06](#p06) | 方法迁移 | [固定模型输入齐备](model-dynamics/F11/PROBLEM.md#基准输入) |
| [F12](model-dynamics/F12/PROBLEM.md) | 强关联材料的 AFQMC 试探态应该按什么指标挑选？ | [P11](#p11) | 方法迁移 | [固定模型输入齐备](model-dynamics/F12/PROBLEM.md#基准输入) |
| [F13](model-dynamics/F13/PROBLEM.md) | 两位点 DMFT 的读出噪声会把 Mott 转变推到哪里？ | [P06](#p06) | 直接延伸 | [固定模型输入齐备](model-dynamics/F13/PROBLEM.md#基准输入) |
| [F14](model-dynamics/F14/PROBLEM.md) | 杂质能量已经收敛，金属低能峰的谱重还差多少？ | [P28](#p28) | 方法迁移 | [固定模型输入齐备](model-dynamics/F14/PROBLEM.md#基准输入) |
| [F15](model-dynamics/F15/PROBLEM.md) | 用多态筛选压缩采样子空间，会丢掉杂质谱里的弱卫星峰吗？ | [P15](#p15) | 方法迁移 | [部分输入](model-dynamics/F15/PROBLEM.md#基准输入) |
| [F16](model-dynamics/F16/PROBLEM.md) | 氢交换散射的反应概率能从有限时间的量子波包中恢复吗？ | [P45](#p45) | 方法迁移 | [部分输入](model-dynamics/F16/PROBLEM.md#基准输入) |
| [F17](model-dynamics/F17/PROBLEM.md) | 等离子体材料模拟所需的电子碰撞数据，内区五个根能算准到哪一步？ | [P07](#p07) | 方法迁移 | [部分输入](model-dynamics/F17/PROBLEM.md#基准输入) |
| [F19](model-dynamics/F19/PROBLEM.md) | 超导配对模型中，集体序参量振荡能代替谱隙测量吗？ | [P42](#p42) | 方法迁移 | [固定模型输入齐备](model-dynamics/F19/PROBLEM.md#基准输入) |
| [F20](model-dynamics/F20/PROBLEM.md) | 高压氢化物的氢氘频移，何时不能再用简谐质量缩放？ | [P46](#p46) | 方法迁移 | [固定模型输入齐备](model-dynamics/F20/PROBLEM.md#基准输入) |
| [F21](model-dynamics/F21/PROBLEM.md) | 莫尔材料的多体陈数会被稀疏扭角网格误判吗？ | [P27](#p27) | 方法迁移 | [固定模型输入齐备](model-dynamics/F21/PROBLEM.md#基准输入) |
| [F22](model-dynamics/F22/PROBLEM.md) | 分子磁体的交换耦合和零场分裂能从同一组谱线拆开吗？ | [P03](#p03) | 方法迁移 | [固定模型输入齐备](model-dynamics/F22/PROBLEM.md#基准输入) |
| [F23](model-dynamics/F23/PROBLEM.md) | KCuF₃ 链模型的自旋子谱带能从短时间量子数据中辨认吗？ | [P44](#p44) | 方法迁移 | [固定模型输入齐备](model-dynamics/F23/PROBLEM.md#基准输入) |
| [M01](applied-materials/M01/PROBLEM.md) | Ru–Triphos 催化 CO₂ 加氢时，省下的相位估计成本能换来可信的势垒吗？ | [P26](#p26) | 直接延伸 | [部分输入](applied-materials/M01/PROBLEM.md#基准输入) |
| [M02](applied-materials/M02/PROBLEM.md) | Diels–Alder 环加成的势垒偏差，能靠补动态关联消除吗？ | [P33](#p33) | 方法迁移 | [固定模型输入齐备](applied-materials/M02/PROBLEM.md#基准输入) |
| [M03](applied-materials/M03/PROBLEM.md) | 铂团簇上拉长 O₂ 时，态平均会改变对扫描峰位的判断吗？ | [P48](#p48) | 方法迁移 | [部分输入](applied-materials/M03/PROBLEM.md#基准输入) |
| [M04](applied-materials/M04/PROBLEM.md) | 富锂正极氧 K 边的弱预峰会被量子时间采样抹掉吗？ | [P24](#p24) | 直接延伸 | [固定模型输入齐备](applied-materials/M04/PROBLEM.md#基准输入) |
| [M05](applied-materials/M05/PROBLEM.md) | Li₂MnO₃ 的电子能量损失谱能分清不同动量方向吗？ | [P24](#p24) | 方法迁移 | [固定模型输入齐备](applied-materials/M05/PROBLEM.md#基准输入) |
| [M06](applied-materials/M06/PROBLEM.md) | 磷酸铁锂电极的低能锂离子与电子排布能跨超胞找到吗？ | [P18](#p18) | 方法迁移 | [固定模型输入齐备](applied-materials/M06/PROBLEM.md#基准输入) |
| [M07](applied-materials/M07/PROBLEM.md) | 硅酸亚铁锂脱锂电压要分辨 50 mV，三项总能各需多准？ | [P26](#p26) | 方法迁移 | [部分输入](applied-materials/M07/PROBLEM.md#基准输入) |
| [M08](applied-materials/M08/PROBLEM.md) | 金刚石 NV⁻ 的光学态序在缩到四个轨道后还能保留吗？ | [P07](#p07) | 方法迁移 | [固定模型输入齐备](applied-materials/M08/PROBLEM.md#基准输入) |
| [M09](applied-materials/M09/PROBLEM.md) | 金刚石 IV 族空位的候选亮态会随嵌入双计数修正而换序吗？ | [P39](#p39) | 方法迁移 | [部分输入](applied-materials/M09/PROBLEM.md#基准输入) |
| [M10](applied-materials/M10/PROBLEM.md) | 镁表面与水分开时，残余电荷会污染吸附能参照吗？ | [P22](#p22) | 方法迁移 | [部分输入](applied-materials/M10/PROBLEM.md#基准输入) |
| [M11](applied-materials/M11/PROBLEM.md) | FLiBe 团簇的结合能偏差来自片段求解还是环境截断？ | [P30](#p30) | 方法迁移 | [部分输入](applied-materials/M11/PROBLEM.md#基准输入) |
| [M12](applied-materials/M12/PROBLEM.md) | 半 Möbius 碳环的电子附着能量变化能从更少的量子样本中恢复吗？ | [P15](#p15) | 方法迁移 | [固定模型输入齐备](applied-materials/M12/PROBLEM.md#基准输入) |
| [M13](applied-materials/M13/PROBLEM.md) | 手性铁催化的两条竞争路径，哪些构型最值得精算？ | [P26](#p26) | 方法迁移 | [部分输入](applied-materials/M13/PROBLEM.md#基准输入) |
| [M14](applied-materials/M14/PROBLEM.md) | 蒽与富勒烯界面的 246 个振动模，删掉哪些会改变电荷转移？ | [P12](#p12) | 方法迁移 | [固定模型输入齐备](applied-materials/M14/PROBLEM.md#基准输入) |
| [M15](applied-materials/M15/PROBLEM.md) | 电解液盐 LiPF₆ 解离时，三个端点的相位误差真能抵消吗？ | [P05](#p05) | 方法迁移 | [固定模型输入齐备](applied-materials/M15/PROBLEM.md#基准输入) |
| [M16](applied-materials/M16/PROBLEM.md) | hBN 负硼空位的哪条跃迁最亮，偶极矩定义会改变判断吗？ | [P07](#p07) | 方法迁移 | [部分输入](applied-materials/M16/PROBLEM.md#基准输入) |
| [M18](applied-materials/M18/PROBLEM.md) | 共聚物序列分布失真，是时间步太大还是短链截断太早？ | [P41](#p41) | 方法迁移 | [固定模型输入齐备](applied-materials/M18/PROBLEM.md#基准输入) |
| [M19](applied-materials/M19/PROBLEM.md) | 钼配合物生成氰酸根时，哪个驻点的自旋选择会改变反应能？ | [P26](#p26) | 方法迁移 | [固定模型输入齐备](applied-materials/M19/PROBLEM.md#基准输入) |
| [M20](applied-materials/M20/PROBLEM.md) | 富勒烯笼改变的是臭氧的构型能差，还是两种构型共同的能量零点？ | [P33](#p33) | 方法迁移 | [固定模型输入齐备](applied-materials/M20/PROBLEM.md#基准输入) |
| [M21](applied-materials/M21/PROBLEM.md) | 甲基氟的 C–F 拉伸曲线能替含氟羧酸选择量子试探态吗？ | [P13](#p13) | 方法迁移 | [固定模型输入齐备](applied-materials/M21/PROBLEM.md#基准输入) |
| [M22](applied-materials/M22/PROBLEM.md) | 分子接入光腔后，最低避免交叉会不会只是光子截断造成的？ | [P12](#p12) | 方法迁移 | [固定模型输入齐备](applied-materials/M22/PROBLEM.md#基准输入) |
| [M23](applied-materials/M23/PROBLEM.md) | LiH 上能量收敛的线路能保住含硫分子的偶极曲线吗？ | [P13](#p13) | 方法迁移 | [固定模型输入齐备](applied-materials/M23/PROBLEM.md#基准输入) |
| [M24](applied-materials/M24/PROBLEM.md) | 胶体量子点的双激子能量算准后，俄歇损耗的排序还会错吗？ | [P02](#p02) | 方法迁移 | [固定模型输入齐备](applied-materials/M24/PROBLEM.md#基准输入) |
| [M25](applied-materials/M25/PROBLEM.md) | 莫尔势增强后，层间激子的谱线移动能否证明波函数更局域？ | [P02](#p02) | 方法迁移 | [固定模型输入齐备](applied-materials/M25/PROBLEM.md#基准输入) |
| [M26](applied-materials/M26/PROBLEM.md) | OLED 发光体的单三重能隙最小，是否也最利于自旋混合？ | [P47](#p47) | 方法迁移 | [部分输入](applied-materials/M26/PROBLEM.md#基准输入) |
| [M27](applied-materials/M27/PROBLEM.md) | Holstein 模型有缺陷时，声子位移能降低 QPE 成本吗？ | [P34](#p34) | 直接延伸 | [固定模型输入齐备](applied-materials/M27/PROBLEM.md#基准输入) |
| [M28](applied-materials/M28/PROBLEM.md) | 缺陷自旋的 Ramsey 衰减能预测 Hahn 回波吗？ | [P31](#p31) | 方法迁移 | [固定模型输入齐备](applied-materials/M28/PROBLEM.md#基准输入) |
| [M29](applied-materials/M29/PROBLEM.md) | 重元素氧化能的误差预算中，自旋轨道项会超过相位读出误差吗？ | [P47](#p47) | 方法迁移 | [固定模型输入齐备](applied-materials/M29/PROBLEM.md#基准输入) |
| [M30](applied-materials/M30/PROBLEM.md) | 钛基聚合催化剂的能量误差主要来自虚轨道截断还是配对限制？ | [P16](#p16) | 方法迁移 | [固定模型输入齐备](applied-materials/M30/PROBLEM.md#基准输入) |

## 生物医药

| 题号 | 要回答的问题 | 论文依据 | 关系 | 本地校准 |
|---|---|---|---|---|
| [B01](biomedicine/B01/PROBLEM.md) | 氮化酶 FeMoco 的低自旋能隙值得用多高精度的 QPE？ | [P26](#p26) | 直接延伸 | [固定模型输入齐备](biomedicine/B01/PROBLEM.md#基准输入) |
| [B02](biomedicine/B02/PROBLEM.md) | P450 的 oxo 与 water 模型中，QPE 还能分清最近的两个自旋态吗？ | [P26](#p26) | 直接延伸 | [固定模型输入齐备](biomedicine/B02/PROBLEM.md#基准输入) |
| [B03](biomedicine/B03/PROBLEM.md) | P450nor 两个中间体的静电差能否只用一个测量基读准？ | [P30](#p30) | 方法迁移 | [部分输入](biomedicine/B03/PROBLEM.md#基准输入) |
| [B04](biomedicine/B04/PROBLEM.md) | 铁硫簇选态时，更多样本和更干净的自旋能否兼得？ | [P13](#p13) | 方法迁移 | [固定模型输入齐备](biomedicine/B04/PROBLEM.md#基准输入) |
| [B05](biomedicine/B05/PROBLEM.md) | 碳酸酐酶质子转移的十帧曲线，量子求解会把峰顶移到哪一帧？ | [P32](#p32) | 方法迁移 | [部分输入](biomedicine/B05/PROBLEM.md#基准输入) |
| [B06](biomedicine/B06/PROBLEM.md) | Thermolysin 配体换一个杂原子后，少数构象会不会主导自由能修正？ | [P19](#p19) | 方法迁移 | [部分输入](biomedicine/B06/PROBLEM.md#基准输入) |
| [B07](biomedicine/B07/PROBLEM.md) | 口袋外多保留一层环境，会改变蛋白与配体的相互作用能吗？ | [P30](#p30) | 方法迁移 | [部分输入](biomedicine/B07/PROBLEM.md#基准输入) |
| [B08](biomedicine/B08/PROBLEM.md) | BTK 共价加成模型中，沿成键方向跟错电子态会怎样改变势垒？ | [P48](#p48) | 方法迁移 | [部分输入](biomedicine/B08/PROBLEM.md#基准输入) |
| [B10](biomedicine/B10/PROBLEM.md) | 短肽格点模型里，最低能命中率提高后，接触图也更准确吗？ | [P01](#p01) | 直接延伸 | [固定模型输入齐备](biomedicine/B10/PROBLEM.md#基准输入) |
| [B11](biomedicine/B11/PROBLEM.md) | TACE 对接图上，光子采样比匹配点击数的经典采样多找到多少团？ | [P23](#p23) | 方法迁移 | [固定模型输入齐备](biomedicine/B11/PROBLEM.md#基准输入) |
| [B14](biomedicine/B14/PROBLEM.md) | 四色素捕光模型里的布居回升，能证明环境有记忆吗？ | [P20](#p20) | 方法迁移 | [固定模型输入齐备](biomedicine/B14/PROBLEM.md#基准输入) |
| [B15](biomedicine/B15/PROBLEM.md) | 凝血酶五个配体的环境响应排序，能经受片段边界移动吗？ | [P30](#p30) | 方法迁移 | [部分输入](biomedicine/B15/PROBLEM.md#基准输入) |
| [B16](biomedicine/B16/PROBLEM.md) | β-拉帕醌前药断键时，测量误差和选轨误差谁先改变能垒？ | [P33](#p33) | 方法迁移 | [固定模型输入齐备](biomedicine/B16/PROBLEM.md#基准输入) |
| [B17](biomedicine/B17/PROBLEM.md) | 磺酰氟的电子动力学特征压缩到多少项还保留分子间差异？ | [P05](#p05) | 方法迁移 | [固定模型输入齐备](biomedicine/B17/PROBLEM.md#基准输入) |
| [B18](biomedicine/B18/PROBLEM.md) | 丙二醛短时传播的编码误差会不会掩盖左右势阱差异？ | [P46](#p46) | 方法迁移 | [固定模型输入齐备](biomedicine/B18/PROBLEM.md#基准输入) |
| [B19](biomedicine/B19/PROBLEM.md) | 在小分子上挑出的活性轨道规则，能迁移到药物样分子吗？ | [P21](#p21) | 方法迁移 | [固定模型输入齐备](biomedicine/B19/PROBLEM.md#基准输入) |
| [B20](biomedicine/B20/PROBLEM.md) | 同一个蛋白口袋，量子采样能更常找到低成本的水位点组合吗？ | [P38](#p38) | 直接延伸 | [固定模型输入齐备](biomedicine/B20/PROBLEM.md#基准输入) |
| [B21](biomedicine/B21/PROBLEM.md) | BPTI 的罕见重排中，低作用量路径能代表主要通道吗？ | [P25](#p25) | 方法迁移 | [固定模型输入齐备](biomedicine/B21/PROBLEM.md#基准输入) |
| [B22](biomedicine/B22/PROBLEM.md) | BODIPY 光敏剂的激发能排序能跨取代基保留下来吗？ | [P07](#p07) | 方法迁移 | [固定模型输入齐备](biomedicine/B22/PROBLEM.md#基准输入) |
| [B23](biomedicine/B23/PROBLEM.md) | 治疗性肽筛选中，重复分数会让候选多样性看起来更高吗？ | [P35](#p35) | 方法迁移 | [固定模型输入齐备](biomedicine/B23/PROBLEM.md#基准输入) |
| [B24](biomedicine/B24/PROBLEM.md) | mRNA 选项编码中的分组约束会让量子优化器高估可行率吗？ | [P35](#p35) | 方法迁移 | [固定模型输入齐备](biomedicine/B24/PROBLEM.md#基准输入) |
| [B25](biomedicine/B25/PROBLEM.md) | 单铁氢化酶两步氢活化中，动态关联修正会交换两个局部势垒的次序吗？ | [P33](#p33) | 方法迁移 | [部分输入](biomedicine/B25/PROBLEM.md#基准输入) |
| [B26](biomedicine/B26/PROBLEM.md) | 光系统 II 的微小自旋能隙能承受多大的交换参数误差？ | [P29](#p29) | 方法迁移 | [固定模型输入齐备](biomedicine/B26/PROBLEM.md#基准输入) |
| [B27](biomedicine/B27/PROBLEM.md) | 顺铂首次水合的电子势垒对相对论处理有多敏感？ | [P47](#p47) | 方法迁移 | [部分输入](biomedicine/B27/PROBLEM.md#基准输入) |
| [B28](biomedicine/B28/PROBLEM.md) | 维生素 B12 的 Co–C 键拉长时，小子空间会漏掉哪支自由基态？ | [P15](#p15) | 方法迁移 | [部分输入](biomedicine/B28/PROBLEM.md#基准输入) |
| [B29](biomedicine/B29/PROBLEM.md) | 视黄醛模型中，一个很小的激发能误差会改变顺反分支吗？ | [P07](#p07) | 方法迁移 | [固定模型输入齐备](biomedicine/B29/PROBLEM.md#基准输入) |
| [B30](biomedicine/B30/PROBLEM.md) | DNA 光修复模型中，两根环丁烷键有可分辨的先后断裂倾向吗？ | [P15](#p15) | 方法迁移 | [部分输入](biomedicine/B30/PROBLEM.md#基准输入) |
| [B31](biomedicine/B31/PROBLEM.md) | 细胞色素 c 氧化酶中，O–O 拉伸时哪条自旋支先变得有利？ | [P48](#p48) | 方法迁移 | [部分输入](biomedicine/B31/PROBLEM.md#基准输入) |
| [B32](biomedicine/B32/PROBLEM.md) | 血蓝蛋白双铜氧桥的能量达标时，自旋关联还会失真吗？ | [P29](#p29) | 方法迁移 | [固定模型输入齐备](biomedicine/B32/PROBLEM.md#基准输入) |
| [B33](biomedicine/B33/PROBLEM.md) | 隐花色素色氨酸链的电子转移速率，主要受构象还是电子结构误差控制？ | [P19](#p19) | 方法迁移 | [部分输入](biomedicine/B33/PROBLEM.md#基准输入) |
| [C07](extensions/C07/PROBLEM.md) | 自由基对两个复合率不同时，最省测量的生物磁响应读出还有效吗？ | [P41](#p41) | 方法迁移 | [固定模型输入齐备](extensions/C07/PROBLEM.md#基准输入) |
| [C08](extensions/C08/PROBLEM.md) | RNA 假结评分的最优解偏离参考结构，图化简会放大偏差吗？ | [P43](#p43) | 方法迁移 | [固定模型输入齐备](extensions/C08/PROBLEM.md#基准输入) |
| [C10](extensions/C10/PROBLEM.md) | 药物研发的多目标采购网络中，最低成本路径会重复使用库存吗？ | [P37](#p37) | 方法迁移 | [固定模型输入齐备](extensions/C10/PROBLEM.md#基准输入) |
| [C17](extensions/C17/PROBLEM.md) | 阿司匹林两种晶型的稳定性排序能承受多大的低频振动误差？ | [P36](#p36) | 方法迁移 | [部分输入](extensions/C17/PROBLEM.md#基准输入) |
| [F07](model-dynamics/F07/PROBLEM.md) | 光敏分子模型穿过锥形交叉后，波包的干涉暗纹还能被读出吗？ | [P46](#p46) | 方法迁移 | [固定模型输入齐备](model-dynamics/F07/PROBLEM.md#基准输入) |
| [F09](model-dynamics/F09/PROBLEM.md) | 联苯构象反演中，哪次额外的核自旋测量能拆开两个耦合？ | [P28](#p28) | 方法迁移 | [固定模型输入齐备](model-dynamics/F09/PROBLEM.md#基准输入) |
| [F10](model-dynamics/F10/PROBLEM.md) | 核酸碱基光谱计算中，量子采样值得用在哪些振动组态上？ | [P17](#p17) | 方法迁移 | [部分输入](model-dynamics/F10/PROBLEM.md#基准输入) |
| [F18](model-dynamics/F18/PROBLEM.md) | 生物色素二聚体的二维谱交叉峰，能区分环境记忆和布居转移吗？ | [P20](#p20) | 方法迁移 | [固定模型输入齐备](model-dynamics/F18/PROBLEM.md#基准输入) |

## 论文与题号

按 Crossref 正式在线发表日（published-online）筛选 2026-08-25 至 2026-12-25，含首尾。按量子化学、量子模拟、量子优化、材料和药物应用等题名检索，逐项复核 DOI 与发表日期。按正式 DOI 去重，预印本日期不计入窗口。各题另列原案例早期的模型和输入来源。这是选题用的文献集，没有穷尽相关工作，也未证明所有新任务在全球尚无人完成。

**核对范围**　出版摘要 3 篇，出版正文 4 篇，作者版正文 37 篇，摘要与同组早期稿 1 篇，出版摘要与补充材料 2 篇，出版摘要与作者数据 1 篇。页码按链接版本的 PDF 顺序，作者版和早期稿的参数可能与终稿有别。只核到摘要的条目，不据此推断全文没有做过某项对照。

### P01

Yu 等 · 2026-12-24 · International Journal of Quantum Chemistry · 期刊论文 · 出版摘要

[Adaptive CVaR‐VQE With Riemannian Manifold Optimization for Protein Conformational Energy Optimization](https://doi.org/10.1002/qua.70362)

论文在包括 APRLRFY 的短肽格点测试中比较了自适应 CVaR、固定尾部风险目标和多种变分优化器，报告最低能命中概率的改善。　[B10](biomedicine/B10/PROBLEM.md)

### P02

Hirsch 等 · 2026-12-18 · Physical Review Letters · 期刊论文 · [作者版正文 · 第 1、5、21–23 页](https://arxiv.org/abs/2607.19467v1)

[Quantum simulation of semiconductor excitons in ultracold dipolar Fermi gases](https://doi.org/10.1103/hhxc-qm52)

作者提出用六角光晶格中的偶极费米子模拟半导体激子。调制谱和显微读出分别约束激发能与空间结构。调制分析假定每个原胞采用相同的驱动。　[M24](applied-materials/M24/PROBLEM.md) · [M25](applied-materials/M25/PROBLEM.md)

### P03

Hung 等 · 2026-12-18 · APS Open Science · 期刊论文 · [作者版正文 · 第 1、9、17 页](https://arxiv.org/abs/2512.02516v2)

[Improved Ising meson spectroscopy simulation on a noisy digital quantum device](https://doi.org/10.1103/5w8p-rc1z)

作者在 IBM Torino 上用原生分数角门和张量网络压缩测 Ising 激发谱。不同初态有助于激发弱信号。边界条件对照中，主峰近似稳定，弱谱线仍有差异。　[F22](model-dynamics/F22/PROBLEM.md)

### P04

Giudici 等 · 2026-12-18 · Advanced Quantum Technologies · 期刊论文 · 出版摘要

[Solving Job Shop Scheduling by Iterative Quantum Annealing](https://doi.org/10.1002/qute.70573)

作者把作业车间排程拆成迭代经典预处理和量子退火步骤，在较难实例上仍观察到明显最优性差距。　[C13](extensions/C13/PROBLEM.md)

### P05

Bay-Smidt 等 · 2026-12-16 · Quantum · 期刊论文 · [作者版正文 · 第 5、11–13、15 页](https://arxiv.org/abs/2605.00745v3)

[Quantum simulation of nanographenes and Trotter error cancellation](https://doi.org/10.22331/q-2026-12-16-2304)

纳米石墨烯 π 电子模型的相邻低能态可出现 Trotter 误差抵消。作者指出这不适用于任意能级对。主要检验固定核构型的垂直激发，部分大体系开销来自外推。　[B17](biomedicine/B17/PROBLEM.md) · [M15](applied-materials/M15/PROBLEM.md)

### P06

Kim 等 · 2026-12-14 · Modern Physics Letters B · 期刊论文 · 出版摘要

[Benchmarking Hybrid Quantum-Classical Impurity Solvers for Two-Site Dynamical Mean-Field Theory](https://doi.org/10.1142/s0217984926410071)

作者在两位点 DMFT 中比较 VQD 与子空间搜索求解粒子及空穴态，分别检验读出校正、后选择和双副本蒸馏。　[F11](model-dynamics/F11/PROBLEM.md) · [F13](model-dynamics/F13/PROBLEM.md)

### P07

Sundar 等 · 2026-12-11 · Journal of Chemical Theory and Computation · 期刊论文 · [作者版正文 · 第 8–9、11 页](https://arxiv.org/abs/2604.05380v1)

[Molecular Excited States using Quantum Subspace Methods: Accuracy, Resource Reduction, and Error-Mitigated Hardware Implementation of q-sc-EOM](https://doi.org/10.1021/acs.jctc.6c00888)

作者在 IBM Torino 上对最小基组 H₂ 的 q-sc-EOM 做误差缓解，每次用十万次读出、独立重复五次。图 11 中一个激发根改善，其他根略变差，平均误差没有整体降低。　[B22](biomedicine/B22/PROBLEM.md) · [B29](biomedicine/B29/PROBLEM.md) · [C04](extensions/C04/PROBLEM.md) · [F17](model-dynamics/F17/PROBLEM.md) · [M08](applied-materials/M08/PROBLEM.md) · [M16](applied-materials/M16/PROBLEM.md)

### P08

Bornet 等 · 2026-12-09 · Physical Review Letters · 期刊论文 · [作者版正文 · 第 1–2、5、13 页](https://arxiv.org/abs/2602.14323v3)

[Dirac spin liquid candidate in a Rydberg quantum simulator](https://doi.org/10.1103/wl5y-j61f)

作者在 114 个 Rydberg 原子的 kagome 阵列中测关联及扰动响应，检验 Dirac 自旋液体候选态。边缘和体内的关联不同，有限尺寸限制了相的判别。　[F04](model-dynamics/F04/PROBLEM.md)

### P09

Wang 等 · 2026-12-08 · Physical Review B · 期刊论文 · [作者版正文 · 第 5、7、19、22 页](https://arxiv.org/abs/2602.09098v1)

[Anomalous spin transport in integrable random quantum circuits](https://doi.org/10.1103/t6d5-s6l2)

作者用无限温 tDMRG 和广义流体力学研究可积随机线路。靠近对偶幺正点时，弹道成分与超扩散波包可同时出现。只拟合一个指数可能忽略另一支。　[F05](model-dynamics/F05/PROBLEM.md)

### P10

Wang 等 · 2026-12-07 · npj Quantum Information · 期刊论文 · [作者版正文 · 第 6、8–10 页](https://arxiv.org/abs/2512.03898v5)

[A quantum algorithm with polylogarithmic depth per Trotter step for the extended Hubbard model](https://doi.org/10.1038/s41534-026-01387-9)

作者将二维扩展 Hubbard 的长程项按空间层级展开。在给定精度下，可逆多极计算给出单个 Trotter 步的多对数深度。该结论不包含完成输运测量所需的全部步数与读出。　[C05](extensions/C05/PROBLEM.md)

### P11

Rofougaran 等 · 2026-11-30 · Journal of Chemical Theory and Computation · 期刊论文 · [作者版正文 · 第 10–11 页](https://arxiv.org/abs/2605.02056v3)

[Benchmarking Quantum Trial Wave Functions for Phaseless Auxiliary-Field Quantum Monte Carlo](https://doi.org/10.1021/acs.jctc.6c01211)

H₁₀ 链键长为 1.4 Å 时，ADAPT-UCCSD 增加算符能继续降低变分能量，但超过某一点后 ph-AFQMC 的能量误差反而增大。图 4 展示了这种非单调性。　[F12](model-dynamics/F12/PROBLEM.md)

### P12

Apel 等 · 2026-11-25 · Physical Review Research · 期刊论文 · [作者版正文 · 第 1、7–8、26 页](https://arxiv.org/abs/2601.17732v1)

[Quantum fast-forwarding fermion-boson interactions via the polaron transform](https://doi.org/10.1103/c233-6588)

作者借极化子变换把 Hubbard–Holstein 模拟对玻色截断的复杂度依赖降到多对数。文中分别核算编码、演化和反算，截断本身造成的物理误差仍需检查。　[F06](model-dynamics/F06/PROBLEM.md) · [M14](applied-materials/M14/PROBLEM.md) · [M22](applied-materials/M22/PROBLEM.md)

### P13

Park 等 · 2026-11-25 · Journal of Computational Chemistry · 期刊论文 · [摘要与同组早期稿 · 第 6–7 页](https://arxiv.org/abs/2608.06415v1)

[Hardware‐Assisted Sample‐Based Quantum Diagonalization for Molecular Potential‐Energy Curves](https://doi.org/10.1002/jcc.70586)

出版摘要报告了水分子的独立验证和 RHF 制态对照。同一组作者的早期稿题名不同，式 (13) 用批次最低能与轨道占据共同判断收敛。来自同一读出池的重抽样不能记成新的制态。　[B04](biomedicine/B04/PROBLEM.md) · [M21](applied-materials/M21/PROBLEM.md) · [M23](applied-materials/M23/PROBLEM.md)

### P14

Julià-Farré 等 · 2026-11-24 · Physical Review Research · 期刊论文 · [作者版正文 · 第 1、6、8–9 页](https://arxiv.org/abs/2510.05897v1)

[Hybrid quantum-classical analog simulation of two-dimensional Fermi-Hubbard models with neutral atoms within an auxiliary-spin approximation](https://doi.org/10.1103/s7tq-rz7c)

作者用自洽耦合的费米子与辅助自旋近似二维 Hubbard 系统。附录比较原辅助自旋哈密顿量和 Rydberg 阵列实现的体内准粒子权重，可与前一步模型近似分开检验。　[F01](model-dynamics/F01/PROBLEM.md) · [F03](model-dynamics/F03/PROBLEM.md)

### P15

Ham 等 · 2026-11-24 · Journal of Chemical Theory and Computation · 期刊论文 · [出版摘要与补充材料 · 补充材料第 12 页，表 S2](https://doi.org/10.1021/acs.jctc.6c01125.s001)

[Compact and Accurate Quantum-Centric Excited-State Simulations via Perturbative Configuration Selection: Closed- and Open-Shell Molecular Benchmarks](https://doi.org/10.1021/acs.jctc.6c01125)

作者用多态二阶微扰筛选压缩激发态 SQD 子空间。在包含 LiO₂ 的五组分子测试中，个别拉伸几何误差仍较大。　[B28](biomedicine/B28/PROBLEM.md) · [B30](biomedicine/B30/PROBLEM.md) · [C01](extensions/C01/PROBLEM.md) · [F15](model-dynamics/F15/PROBLEM.md) · [M12](applied-materials/M12/PROBLEM.md)

### P16

Jayee 等 · 2026-11-23 · The Journal of Chemical Physics · 期刊论文 · [作者版正文 · 第 4、7–8 页](https://arxiv.org/abs/2605.01016v1)

[Quantum flow algorithm: Quantum simulations of chemical systems using reduced quantum resources and constant depth quantum circuits](https://doi.org/10.1063/5.0342621)

QFlow 把电子结构和 Hubbard 问题拆成小活性空间。实例中只取单、双激发时能量较早趋稳。增加高阶激发需更多循环，作者提出按需增加高阶项。　[M30](applied-materials/M30/PROBLEM.md)

### P17

Konyshev 等 · 2026-11-21 · Scientific Reports · 期刊论文 · [出版正文 · 第 3、7 页](https://www.nature.com/articles/s41598-026-81252-z.pdf#page=7)

[Coherent state sampling for molecular vibronic spectra](https://doi.org/10.1038/s41598-026-81252-z)

作者在位移主导的线性耦合模型下，将 Huang–Rhys 因子映射为平均光子数。图 5 按完整构型统计收敛。N 个振动模式生成 P 个构型需要 NP 个单模样本。　[F10](model-dynamics/F10/PROBLEM.md)

### P18

Ichikawa 等 · 2026-11-20 · EPJ Quantum Technology · 期刊论文 · [作者版正文 · 第 5–7 页](https://arxiv.org/abs/2503.09356v1)

[Optimal elemental configuration search in crystal using quantum approximate optimization algorithm](https://doi.org/10.1140/epjqt/s40507-026-00602-y)

作者用团簇展开和 QAOA 模拟 Au–Cu 晶体。针对 32 个原子优化的固定角在较小体系中仍有效，从小体系向大体系迁移则可能过拟合。两种方向需分别验证。　[C09](extensions/C09/PROBLEM.md) · [M06](applied-materials/M06/PROBLEM.md)

### P19

Das 等 · 2026-11-18 · Journal of Chemical Theory and Computation · 期刊论文 · [作者版正文 · 第 7、13、32 页](https://arxiv.org/abs/2607.28548v1)

[Quantum Computing-Enabled Ab Initio Molecular Dynamics Simulations](https://doi.org/10.1021/acs.jctc.6c01546)

作者在 STO-3G 下将 SQD 与解析梯度接入 QM/MM 动力学，逐点对照 FCI 能量与核力。所需采样批量依赖体系，单个分子的收敛结果不足以确定其他体系的预算。　[B06](biomedicine/B06/PROBLEM.md) · [B33](biomedicine/B33/PROBLEM.md) · [C16](extensions/C16/PROBLEM.md)

### P20

Iqbal Tomal · 2026-11-17 · Physica Scripta · 期刊论文 · [出版摘要与作者数据 · v0.2.0 · results/estimator_characterization.json · data.grids](https://github.com/tom32bit/Benchmarking-Non-Markovianity-Measures-in-Digital-Quantum-Simulation-of-Open-Quantum-Systems/blob/612a72da25cb221f99968d7515452913e70acf13/results/estimator_characterization.json)

[Benchmarking non-Markovianity measures in digital quantum simulation of open quantum systems](https://doi.org/10.1088/1402-4896/aebfd9)

论文在经典密度矩阵模拟器上比较各类记忆度量。赝模截断、有限采样和慢噪声都会影响迹距离回流。数据声明给出代码及运行记录 v0.2.0。　[B14](biomedicine/B14/PROBLEM.md) · [F18](model-dynamics/F18/PROBLEM.md)

### P21

K. S. V. 等 · 2026-11-12 · The Journal of Chemical Physics · 期刊论文 · [作者版正文 · 第 37–39 页](https://arxiv.org/abs/2604.01983v3)

[Toward chemically accurate quantum simulations on quantum hardware: A quantum-HPC hybrid approach](https://doi.org/10.1063/5.0354467)

作者版在金刚烷胺上分 11 个片段做 DMET-SQD，并比较四档读出。第 37 页对每个片段取 4 个占据轨道和 4 个空轨道。出版摘要也提到配体样分子的 4e4o，复算时需按体系核对。　[B19](biomedicine/B19/PROBLEM.md)

### P22

Han 等 · 2026-11-11 · Journal of Chemical Theory and Computation · 期刊论文 · [出版正文 · 第 2.5、3.3 节](https://pmc.ncbi.nlm.nih.gov/articles/PMC13811393/)

[A Charge-Consistent Long-Range Machine-Learned Interatomic Potential Compatible with Quantum Linear System Algorithms](https://doi.org/10.1021/acs.jctc.6c01621)

作者将远程电荷转移纳入势函数，在部分推断测试中用 HHL 求解 ACKS2。时钟位从 1 到 16，分别核对电荷向量和能量偏差。氟化氢用约束降到二维线性系统。　[M10](applied-materials/M10/PROBLEM.md)

### P23

Anand 等 · 2026-11-10 · Quantum · 期刊论文 · [作者版正文 · 第 1–2 页](https://arxiv.org/abs/2511.16558v3)

[Simulating Gaussian boson sampling on graphs in polynomial time](https://doi.org/10.22331/q-2026-11-10-2268)

作者对图上顶点子集的一类理想高斯玻色采样分布给出经典多项式算法。式 (1) 的权重含完美匹配数的平方，固定子集大小时可约去公共因子。真实阈值点击还需检验探测模型。　[B11](biomedicine/B11/PROBLEM.md)

### P24

Fomichev 等 · 2026-11-10 · Quantum · 期刊论文 · [作者版正文 · 第 8–10、14 页](https://arxiv.org/abs/2506.15784v3)

[Fast simulations of X-ray absorption spectroscopy for battery materials on a quantum computer](https://doi.org/10.22331/q-2026-11-10-2265)

研究用压缩双因子分解和非均匀时间采样降低电池材料 XAS 的模拟成本。作者把 Trotter 误差分析集中在峰位，明确把峰强误差控制留作后续工作。　[M04](applied-materials/M04/PROBLEM.md) · [M05](applied-materials/M05/PROBLEM.md)

### P25

Zhang 等 · 2026-11-06 · Proceedings of the AAAI Symposium Series · 会议论文 · [作者版正文 · 第 4 页及表 1](https://pcao3.web.engr.illinois.edu/files/aaai26-horizon.pdf#page=4)

[Horizon-Conditioned Proposals for Rare-Event Estimation with Variational and Hybrid Quantum Circuits](https://doi.org/10.1609/aaaiss.v10i1.43499)

在两项可枚举的稀有事件实验里，作者比较六种 Born 机配置和逐状态回归。八个初始化种子下回归方案保持优势，但不同初始化的方差缩减幅度明显不同。　[B21](biomedicine/B21/PROBLEM.md) · [C14](extensions/C14/PROBLEM.md)

### P26

Kanasugi 等 · 2026-10-28 · PRX Quantum · 期刊论文 · [作者版正文 · 第 1–3、32–33 页](https://arxiv.org/abs/2603.22778v3)

[Enabling chemically accurate quantum phase estimation in the early fault-tolerant regime via unitary weight concentration](https://doi.org/10.1103/863w-jxzp)

作者以单辅助位 QPE 和随机化演化估算铁硫簇、P450 和 CO₂ 催化模型的容错开销。分析假设已知初态与基态重叠模方的正下界。获得这种初态是独立问题。　[B01](biomedicine/B01/PROBLEM.md) · [B02](biomedicine/B02/PROBLEM.md) · [M01](applied-materials/M01/PROBLEM.md) · [M07](applied-materials/M07/PROBLEM.md) · [M13](applied-materials/M13/PROBLEM.md) · [M19](applied-materials/M19/PROBLEM.md)

### P27

Liu 等 · 2026-10-28 · Chinese Physics B · 期刊论文 · [出版正文 · 第 2、4、6 页，式 (4)–(5) 和图 4–5](https://cpb.iphy.ac.cn/en/article/pdf/preview/10.1088/1674-1056/aeba6a.pdf)

[Winding-Number Measurements in a Noisy Quantum Simulation](https://doi.org/10.1088/1674-1056/aeba6a)

作者测量有限动量网格上的绕数，发现相边界附近相邻赝自旋接近反向时，微小方向误差也能导致整数跳变。　[F21](model-dynamics/F21/PROBLEM.md)

### P28

Yi 等 · 2026-10-22 · Quantum · 期刊论文 · [作者版正文 · 第 2–6 页](https://arxiv.org/abs/2509.03288v4)

[A Symmetry-Enabled Direct Quantum Protocol for Many-Body Green's Functions](https://doi.org/10.22331/q-2026-10-22-2245)

论文利用对称性与特定淬火恢复两点关联的实部和虚部。费米子例子用到粒子数宇称，需检验初态扇区和算符变换，才可将辅助位开销从对照中扣除。　[F02](model-dynamics/F02/PROBLEM.md) · [F09](model-dynamics/F09/PROBLEM.md) · [F14](model-dynamics/F14/PROBLEM.md)

### P29

Tounsi 等 · 2026-10-21 · Physical Review Research · 期刊论文 · [作者版正文 · 第 7–9、11 页](https://arxiv.org/abs/2509.18029v3)

[Probing the ground state of the antiferromagnetic Heisenberg model on the kagome lattice using geometrically informed variational quantum eigensolver](https://doi.org/10.1103/82g5-bsvp)

作者在 kagome 反铁磁的小单元上测试几何启发的 VQE。静态自旋结构因子对噪声可比能量更不敏感，能量与关联的误差需要各自测量。　[B26](biomedicine/B26/PROBLEM.md) · [B32](biomedicine/B32/PROBLEM.md)

### P30

Patra 等 · 2026-10-19 · The Journal of Chemical Physics · 期刊论文 · [作者版正文 · 第 9–10、14 页](https://arxiv.org/abs/2511.22158v4)

[Quantum simulation of ligand-like molecules through sample-based quantum diagonalization in density matrix embedding framework](https://doi.org/10.1063/5.0338676)

作者对低对称性配体样分子采用 DMET-SQD。等额读出用作各片段的对照，但浴轨道截断对不同片段的比特数和线路深度影响不同。　[B03](biomedicine/B03/PROBLEM.md) · [B07](biomedicine/B07/PROBLEM.md) · [B15](biomedicine/B15/PROBLEM.md) · [M11](applied-materials/M11/PROBLEM.md)

### P31

Christensen 等 · 2026-10-13 · Physical Review A · 期刊论文 · [作者版正文 · 第 2–3、5 页](https://arxiv.org/abs/2509.12717v2)

[Ancilla-train quantum algorithm for simulating non-Markovian open quantum systems](https://doi.org/10.1103/dc52-844x)

论文从高斯环境的浴关联函数构造依次与系统相互作用的辅助比特，讨论有限长度截断的可控误差。辅助比特数量与演化时间步长是不同的收敛参数。　[C03](extensions/C03/PROBLEM.md) · [F08](model-dynamics/F08/PROBLEM.md) · [M28](applied-materials/M28/PROBLEM.md)

### P32

Kumar 等 · 2026-10-12 · Journal of the American Chemical Society · 期刊论文 · [出版摘要与补充材料 · 补充材料 S5–S7、S15–S16 页](https://doi.org/10.1021/jacs.6c12123.s001)

[Simulating Chemical Reaction Dynamics Using Sample-Based Quantum Diagonalization: A Quantum-Centric Supercomputing Approach](https://doi.org/10.1021/jacs.6c12123)

研究将 SQD 用于核力、振动与短时反应轨迹，涉及质子交换、SN2 和共享质子水二聚体，包含硬件与噪声模型两类证据。　[B05](biomedicine/B05/PROBLEM.md) · [C06](extensions/C06/PROBLEM.md) · [C18](extensions/C18/PROBLEM.md)

### P33

Zheng 等 · 2026-10-07 · The Journal of Physical Chemistry A · 期刊论文 · [作者版正文 · 第 8–11 页](https://arxiv.org/abs/2504.02340v3)

[Perturbative Variational Quantum Eigensolver via Reduced Density Matrices](https://doi.org/10.1021/acs.jpca.6c02624)

论文以约化密度矩阵给活性空间 VQE 做微扰修正。在 F₂ 的解离曲线上，内外空间耦合使对角近似的可靠性下降，需与保留耦合的修正比较。　[B16](biomedicine/B16/PROBLEM.md) · [B25](biomedicine/B25/PROBLEM.md) · [M02](applied-materials/M02/PROBLEM.md) · [M20](applied-materials/M20/PROBLEM.md)

### P34

Adhikary 等 · 2026-10-06 · Quantum Science and Technology · 期刊论文 · [作者版正文 · 第 2–3 页](https://arxiv.org/abs/2512.16879v1)

[Advantage of warm starts for electron–phonon systems on quantum computers](https://doi.org/10.1088/2058-9565/aea43f)

作者对单电子 Holstein 模型用电子位置控制声子位移。式 (6)、(9) 给出强耦合振幅和试探态，式 (10) 另给变分选择。初态重叠提高可减少理想相位估计重试次数。　[M27](applied-materials/M27/PROBLEM.md)

### P35

Linn 等 · 2026-09-28 · Physical Review Applied · 期刊论文 · [作者版正文 · 第 9 页](https://arxiv.org/abs/2508.02369v2)

[Designing lattice proteins with variational quantum algorithms](https://doi.org/10.1103/kpf7-fx7t)

格点蛋白设计实验中，深线路在有噪声时失去部分优势。作者用无噪模拟的参数热启动了较浅的硬件高效线路。参数取得成本及噪声下的排序要单独考察。　[B23](biomedicine/B23/PROBLEM.md) · [B24](biomedicine/B24/PROBLEM.md)

### P36

Ligorio 等 · 2026-09-28 · Journal of Chemical Theory and Computation · 期刊论文 · [作者版正文 · 第 6、33–34 页](https://arxiv.org/abs/2607.22850v1)

[ViBra: Configuration Interaction for Anharmonic Vibrational Spectroscopy and Quantum-Sampled Configuration Spaces](https://doi.org/10.1021/acs.jctc.6c01564)

ViBra 提供两条后处理路径。可以在量子采样的振动组态中直接对角化，也可先做 EN-PT2 引导的经典扩展。两条路径的精度差不能全归因于量子采样。　[C17](extensions/C17/PROBLEM.md)

### P37

Saini 等 · 2026-09-22 · Quantum Machine Intelligence · 期刊论文 · [作者版正文 · 第 6、11–12 页](https://arxiv.org/abs/2511.08657v1)

[Dynamic depth quantum approximate optimization algorithm for solving constrained shortest path problem](https://doi.org/10.1007/s42484-026-00442-0)

作者在受约束最短路问题中动态选择 QAOA 深度并迁移已有层参数，提出继续测试其他收敛标准与参数继承方式。　[C10](extensions/C10/PROBLEM.md)

### P38

Loco 等 · 2026-09-21 · Physical Review Research · 期刊论文 · [作者版正文 · 第 8–10 页](https://arxiv.org/abs/2512.08390v2)

[Practical protein-pocket hydration-site prediction for drug discovery on a quantum computer](https://doi.org/10.1103/gyqr-mv1h)

作者从 3D-RISM 水密度构造 QUBO，用门式处理器预测口袋水位点，与晶体水位置比较。分辨率和降维也会影响定位精度，所以优化误差与位置误差应分开。　[B20](biomedicine/B20/PROBLEM.md)

### P39

Li 等 · 2026-09-19 · Journal of Chemical Theory and Computation · 期刊论文 · [作者版正文 · 第 2、4 页](https://arxiv.org/abs/2512.19870v3)

[Dissipative Quantum Algorithms for Excited-State Quantum Chemistry](https://doi.org/10.1021/acs.jctc.6c01298)

作者设计不同先验下的耗散通道以选择性制备激发态。能量靶向方案依赖已有的能级估计，先验偏离目标时能否保持态身份仍需检验。　[M09](applied-materials/M09/PROBLEM.md)

### P40

Jennings 等 · 2026-09-18 · PRX Quantum · 期刊论文 · [作者版正文 · 第 4、7–8、19 页](https://arxiv.org/abs/2512.03758v2)

[End-to-End Quantum Algorithm for Nonlinear Fluid Dynamics with Bounded Quantum Advantage](https://doi.org/10.1103/xysy-q3fp)

作者分析非线性流体计算中的条件数、历史态归一化与可观测量读出。边界阻力和部分体内量的读出代价不同，估算总成本时必须先指定输出。　[C15](extensions/C15/PROBLEM.md)

### P41

Ranjan Das 等 · 2026-09-17 · Quantum Science and Technology · 期刊论文 · [作者版正文 · 第 3 页](https://arxiv.org/abs/2605.10708v3)

[Gate-level quantum simulation of nonunitary linear dynamics with hybrid oscillator-qubit architecture](https://doi.org/10.1088/2058-9565/aea2c6)

混合振子与量子比特方案通过振子制备和后选择表示非幺正演化。截断维数的收敛依赖目标函数的光滑与衰减条件，减少离散辅助位还要考虑后选择成功率。　[C07](extensions/C07/PROBLEM.md) · [M18](applied-materials/M18/PROBLEM.md)

### P42

Catalá 等 · 2026-09-11 · Physical Review A · 期刊论文 · [作者版正文 · 第 5、7 页](https://arxiv.org/abs/2601.18839v3)

[Quantum computing demonstration of the polaron-molecule transition on a noisy intermediate-scale quantum device](https://doi.org/10.1103/2kdj-6pdz)

作者在极化子模型中用受控演化和 Ramsey 干涉测量两种演化的重叠，再对时间信号做傅里叶变换提取谱。题库把干涉测谱方法迁移到配对淬火，探针和初态均有变化。　[F19](model-dynamics/F19/PROBLEM.md)

### P43

Schuetz 等 · 2026-09-10 · Physical Review Research · 期刊论文 · [作者版正文 · 第 4、6–7 页](https://arxiv.org/abs/2503.12551v3)

[Quantum-informed reduction algorithm for the maximum independent set problem](https://doi.org/10.1103/nh3b-1wv5)

qReduMIS 用低能样本的一点边缘概率辅助经典图化简。某个顶点被选中的机会和一次采到整个最大独立集的概率不同，需分别计量。　[C08](extensions/C08/PROBLEM.md)

### P44

Mandrà 等 · 2026-09-08 · PRX Quantum · 期刊论文 · [作者版正文 · 第 4、11–12 页](https://arxiv.org/abs/2511.23438v2)

[A Heuristic for Matrix Product State Simulation of Out-of-Equilibrium Dynamics of Two-Dimensional Quantum Spin Systems](https://doi.org/10.1103/qq2m-v44w)

作者用保真度信息修正有限键维 MPS 对二维自旋系统磁化与关联的估计。图中部分误差来自外推，迁移到其他观测量时仍需独立参照。　[F23](model-dynamics/F23/PROBLEM.md)

### P45

Courtney 等 · 2026-09-08 · The Journal of Physical Chemistry Letters · 期刊论文 · [出版正文 · 式 (12) 与 Computational Methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC13618049/)

[Real-Time Simulation of Low-Energy Quantum Scattering with Quantum Circuits](https://doi.org/10.1021/acs.jpclett.6c02134)

He–He 散射算例用无噪声态矢读取相移，与 Numerov 和对数导数法比较。式 (12) 给出盒长对动量分辨率的限制。读出需避开周期边界回卷。　[F16](model-dynamics/F16/PROBLEM.md)

### P46

Szczepanik 等 · 2026-09-07 · Quantum Science and Technology · 期刊论文 · [作者版正文 · 第 16、18、20–22 页](https://arxiv.org/abs/2510.19062v2)

[Simulating high-accuracy nuclear motion Hamiltonians using discrete variable representation and Walsh–Hadamard QROM on fault-tolerant quantum computers](https://doi.org/10.1088/2058-9565/ae9d1b)

论文用离散变量表示与 Walsh–Hadamard QROM 编码振转哈密顿量，以 J=0 的水分子估算分块编码的 T 门和辅助位开销。该开销不能直接代替一次动力学或谱测量的总成本。　[B18](biomedicine/B18/PROBLEM.md) · [F07](model-dynamics/F07/PROBLEM.md) · [F20](model-dynamics/F20/PROBLEM.md)

### P47

Zak · 2026-08-28 · International Journal of Quantum Chemistry · 期刊论文 · [作者版正文 · 第 2、5、23–24 页](https://arxiv.org/abs/2601.18898v1)

[Fault‐Tolerant Quantum Simulation of the Pauli‐Breit Hamiltonian for Ab Initio Hybrid Quantum‐Classical Molecular Design With Applications to Photodynamic Therapy](https://doi.org/10.1002/qua.70269)

Pauli–Breit 方案处理一体和二体自旋轨道耦合，并以光敏剂为应用示例，讨论有效算符与显式相互作用。具体分子的跃迁或速率尚需矩阵元和态密度。　[B27](biomedicine/B27/PROBLEM.md) · [M26](applied-materials/M26/PROBLEM.md) · [M29](applied-materials/M29/PROBLEM.md)

### P48

Larsson 等 · 2026-08-25 · The Journal of Chemical Physics · 期刊论文 · [作者版正文 · 第 12–13、16 页](https://arxiv.org/abs/2604.17925v1)

[State-averaged quantum algorithms for multiconfigurational surface chemistry: A benchmark on Rh@TiO2(110)](https://doi.org/10.1063/5.0339816)

Rh 掺杂 TiO₂ 吸附 NO 的嵌入模型存在多个态交叉。作者在固定轨道下测试态平均算法，发现交叉附近误差和初始化相关，扩大拟设仍可能遇到优化困难。　[B08](biomedicine/B08/PROBLEM.md) · [B31](biomedicine/B31/PROBLEM.md) · [M03](applied-materials/M03/PROBLEM.md)
