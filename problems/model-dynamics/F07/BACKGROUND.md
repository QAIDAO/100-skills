# F07｜锥形交叉与分子光化学：几何相位及参数化非绝热动力学

<!-- VISUALS:START -->
## 可视化导读

![F07 研究对象与机制：锥形交叉附近的非绝热转移](mechanism.svg)

**图 1 · 锥形交叉附近的非绝热转移。** 交叉邻域中电子与核运动耦合。波包密度、电子态布居 Pα(t)、几何相位干涉。图形为依据本案文献重绘的概念关系，不表示实际原子坐标、实测曲线或数值比例。

![F07 量子与经典分工及证据边界](workflow.svg)

**图 2 · 计算与验证路径。** 离子内部两能级表示电子态，两运动模表示选定核振动。。**证据边界：** 不能据少模式布居曲线证明反应产率或真实体系全部自由度准确。

图解依据：[R1 · Direct observation of geometric-phase interference in dynamics around a conical intersection](https://www.nature.com/articles/s41557-023-01300-3)；[R2 · Quantum simulation of conical intersections using trapped ions](https://www.nature.com/articles/s41557-023-01303-0)；[R3 · Experimental Quantum Simulation of Chemical Dynamics](https://arxiv.org/html/2409.04044v2)。解释性连线与图形布局由本库整理，未复制论文原图。

[机制图 SVG](mechanism.svg) · [流程图 SVG](workflow.svg)
<!-- VISUALS:END -->

## 价值与可决策问题

光稳定性、光开关和能量转换材料常需知道激发态如何快速回到另一电子态。本例的高价值输入是经典电子结构导出的少态振电子模型，输出是电子布居与相干核波包。它可检验忽略几何相位或关键振动是否改变机制判断；尚不能直接给出 OLED 寿命或药物光毒性评分。

## 体系与数学目标

在线性振电子耦合近似中，H=Σₖωₖa†ₖaₖ+Σαβ|α〉〈β|[Eαβ+Σₖgαβ,k(aₖ+a†ₖ)]。两绝热势面在特定核坐标相遇形成锥形交叉；核波包两条路径的相位差会影响干涉。设备中的振动频率与分子频率通过比例缩放对应，模拟器毫秒不能直接作为化学毫秒。应同时存原始单位和无量纲化参数。[R1][R3]

## 混合工作流

经典计算先确定 diabatic 势、电子态、关键振动和初始光激发；将耦合/频率缩放成离子激光参数；制备初始运动相干态与内部态；实施原生自旋—运动耦合；重复读取电子布居或运动波包。后处理回到分子时间单位并与同一截断模型比较。量子模拟器不会自动提供正确的势面或溶剂环境，模型输入的误差须独立审计。

## 文献证据和细节

2023 Sydney 等工作直接观察工程化锥形交叉周围运动波包的几何相位干涉；Duke 等的独立论文通过态制备和运动态测量观察几何相位表现。两者是不同实验，不应合成一句“实测分子所有反应”。[R1][R2]

Navickas 等 2025 JACS 工作对丙二烯阳离子、丁三烯阳离子与吡嗪选择两个电子态及两个振动模式，用分子电子结构参数生成可编程演化。不同势面形状带来不同布居动力学；正文给出参数表，公开数据入口另见 Zenodo 13948671。[R3]

## 经典基线、资源和外推限制

双模模型能被精确数值求解，正适合可信验证，但不支持量子优势结论。推荐同 diabatic 基与相同初态的网格/MCTDH/Fock 传播；不要拿另一势面上的 surface hopping 当唯一基线。扩大模式数后要检查原子运动加热、相干时间、模式串扰、Lamb–Dicke 近似和读出统计。少模模型未包含的核坐标可能改变退相干和产物分支，生物大分子推广尤其需要环境模型。

## 建议试点：吡嗪双模

输入 R3 表 I 参数、电子态定义、光激发初态和数据集；先对照频率使用 ω 还是 ω/2π，构建截断 Fock Hamiltonian；增大每模截断到 P(t) 稳定后再与实验对照；保留理想、校准误差和退相干三个版本。验收：态布居守恒、时间映射一致、有限截断误差小于实验误差；误差预算不依赖事后调整势面。停止：模型与实验初态不匹配、参数单位不闭合、少模结论随新增重要模式翻转。此试点是建议，当前未下载或执行数据重现。

## 下一步

从一个已有公开双模基准开始，再由具体光功能材料选择关键模式。最优交付物是“哪些自由度决定目标布居”的可解释结论，以及把它扩展到材料环境所需的输入清单。

## 参考文献与访问深度

- **[R1]** [Direct observation of geometric-phase interference in dynamics around a conical intersection](https://www.nature.com/articles/s41557-023-01300-3)，2023；期刊论文；访问：`abstract`。支持：动态波包绕锥形交叉的干涉；摘要经 arXiv:2211.07320 核查。
- **[R2]** [Quantum simulation of conical intersections using trapped ions](https://www.nature.com/articles/s41557-023-01303-0)，2023；期刊论文；访问：`abstract`。支持：另一组离子实验的几何相位及运动态测量。
- **[R3]** [Experimental Quantum Simulation of Chemical Dynamics](https://arxiv.org/html/2409.04044v2)，2025；预印本；访问：`full_text`。支持：三种分子的双模非绝热动力学、参数表与实验过程；JACS 2025 DOI 10.1021/jacs.5c03336。
