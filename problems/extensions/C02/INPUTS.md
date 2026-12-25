# C02 v5 · 五点统一基准输入

下载[本题资料包](https://frontiers.qiangua.dpdns.org/bundle/C02)，进入 `problems/extensions/C02/inputs/`。每行是一套独立的哈密顿量。主评分使用原文件给定的基和轨道顺序，所有选态方法共享。可直接读取 FCIDUMP，无须重新做 SCF 或 AVAS。

| R / Å | 坐标 | 活性空间积分 | 轨道系数 | 逐点清单 |
|---|---|---|---|---|
| 2.15 | [R215.xyz](inputs/R215.xyz) | [R215.FCIDUMP](inputs/R215.FCIDUMP) | [R215.orbitals.csv](inputs/R215.orbitals.csv) | [R215.sha256](inputs/R215.sha256) |
| 2.40 | [R240.xyz](inputs/R240.xyz) | [R240.FCIDUMP](inputs/R240.FCIDUMP) | [R240.orbitals.csv](inputs/R240.orbitals.csv) | [R240.sha256](inputs/R240.sha256) |
| 2.70 | [R270.xyz](inputs/R270.xyz) | [R270.FCIDUMP](inputs/R270.FCIDUMP) | [R270.orbitals.csv](inputs/R270.orbitals.csv) | [R270.sha256](inputs/R270.sha256) |
| 3.10 | [R310.xyz](inputs/R310.xyz) | [R310.FCIDUMP](inputs/R310.FCIDUMP) | [R310.orbitals.csv](inputs/R310.orbitals.csv) | [R310.sha256](inputs/R310.sha256) |
| 3.60 | [R360.xyz](inputs/R360.xyz) | [R360.FCIDUMP](inputs/R360.FCIDUMP) | [R360.orbitals.csv](inputs/R360.orbitals.csv) | [R360.sha256](inputs/R360.sha256) |

## 校验与读取

[总清单](inputs/SHA256SUMS)的 SHA-256 为 `dde04f096417b8fd0207d2db9899a682b2afa8e544de0a6b139373f490521be4`。在 inputs 目录逐级核验，每个点的 `input_sha256` 取总清单中对应的 64 位值。请保留原始字节及 LF 换行。

```sh
shasum -a 256 -c SHA256SUMS
for file in R*.sha256; do shasum -a 256 -c "$file" || exit 1; done
```

Linux 可将 `shasum -a 256` 换成 `sha256sum`。下例用 PySCF 2.13.1 读取锚点，其他四点替换文件名。

```python
from pyscf import ao2mo
from pyscf.tools import fcidump

data = fcidump.read("R215.FCIDUMP", verbose=False)
norb = data["NORB"]
h1 = data["H1"]
eri = ao2mo.restore(1, data["H2"], norb)
constant = data["ECORE"]
```

- 每点 20 个原子，坐标单位 Å。中性单重态，活性空间 14 电子、11 个空间轨道，7α 和 7β。FCIDUMP 文件的轨道编号从 1 开始，数组从 0 开始。
- 能量单位 Ha。单电子项包含冻结占据轨道的有效势。双电子项为化学家记号 (ij|kl)，使用八重对称压缩。末行四个索引为 0，给出含核排斥和冻结核贡献的常数项。计算总能时只加一次。
- CSV 无表头，184 行 × 11 列。行对应 PySCF 2.13.1 按 XYZ 原子顺序生成的球谐 def2-SVP 原子轨道，Sn 用 def2-SVP ECP。列依次为 7 个占据和 4 个空轨道，组内按 Fock 本征值升序。每列绝对值最大的系数取正。
- 五组文件由题库按[建模规则](BACKGROUND.md)独立构造。论文提供方法依据。作者的 SnO 真机数据与锡氧笼薄膜实验可用于拓展研究，均不参与主评分。评审使用同一套积分留存的单重态 CASCI 参照。参赛者提交 `E_Ha`，保留 `E_ref_Ha` 和 `delta_mHa` 两列为空。
