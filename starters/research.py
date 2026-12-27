"""仅在本机检查参与者自己的 CSV。模板没有答案，检查不构成科学评审。"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _common import problem_file, question_input

VERSIONS = {"B14": 8, "B16": 6, "B22": 7, "C07": 8, "F16": 8}
SPECIES = ("4", "TS", "5", "6", "H2O")
B16_SHOTS = (1024, 4096, 16384, 65536)
B22_SHOTS = (1000000, 10000000)
SI_IDS = (5, 4, 7, 11, 25)
REPEATS = range(1, 33)


def layout(name: str) -> tuple[list[str], list[tuple]]:
    """题号与版本由程序填写，后续键列来自公开题设。其余列留给答题人。"""
    p = json.loads(problem_file(HERE / name).read_bytes())
    if p["id"] != name or p["version"] != VERSIONS[name] or "research" not in p:
        raise ValueError(f"{name} 题面版本变化，请先复核自检规则")
    if name == "B14":
        fields = "model,p4_10,p4_5,p4_2_5,backflow_10,backflow_5,backflow_2_5,controls,false_positives"
        keys = [("paired",), ("centered",)]
    elif name == "B16":
        labels = [f"{method}_{s}_ha" for method in ("casci", "estimate") for s in SPECIES]
        fields = "cas,shots,repeat," + ",".join(labels)
        keys = list(product((2, 4), B16_SHOTS, REPEATS))
    elif name == "B22":
        fields = "si_2019,shots,repeat,geometry_sha256,casci_gap_ev,estimate_gap_ev"
        keys = list(product(SI_IDS, B22_SHOTS, REPEATS))
    elif name == "C07":
        fields = "kt_over_ks,theta_pi8,reference_s,estimate_s,estimate_t"
        keys = list(product(("0.5", "1", "2"), range(9)))
    else:
        fields = "tau_au,energy_ha,in_envelope,out_envelope,reference_p00,estimate_p00"
        keys = [(400,)]
    return ["question", "version", *fields.split(",")], [tuple(map(str, key)) for key in keys]


def template(name: str, path: Path) -> None:
    header, keys = layout(name)
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        for key in keys:
            writer.writerow([name, VERSIONS[name], *key, *([""] * (len(header) - 2 - len(key)))])


def number(value: str) -> Fraction:
    # 十进制转精确分数，避免在 0.10、0.05、1.6 等边界受二进制舍入影响。
    if not value or len(value) > 64 or "_" in value:
        raise ValueError("缺少数值或格式错误")
    try:
        dec = Decimal(value)
    except InvalidOperation:
        raise ValueError("须提供十进制数值") from None
    if not dec.is_finite() or abs(dec.as_tuple().exponent) > 350:
        raise ValueError("数值必须有限且在可表示范围内")
    return Fraction(dec)


def read_table(name: str, path: Path) -> dict:
    header, keys = layout(name)
    width, required = len(keys[0]), set(keys)
    data = {}
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f, strict=True)
        if next(reader, None) != header:
            raise ValueError("列名或顺序与当前模板不符")
        for row in reader:
            label = f"第 {reader.line_num} 行"
            row = [cell.strip() for cell in row]
            if len(row) != len(header) or row[:2] != [name, str(VERSIONS[name])]:
                raise ValueError(f"{label} 列数、题号或版本错误")
            key = tuple(row[2:2 + width])
            if key not in required:
                raise ValueError(f"{label} 不是本题约定的测试条件")
            values = []
            for field, raw in zip(header[2 + width:], row[2 + width:]):
                if field == "geometry_sha256":
                    if not re.fullmatch(r"[a-fA-F0-9]{64}", raw):
                        raise ValueError(f"{label} 需提供几何 SHA-256")
                    values.append(raw.lower())
                elif name == "F16" and field.endswith("_p00") and not raw:
                    values.append(None)
                else:
                    try:
                        values.append(number(raw))
                    except ValueError as exc:
                        raise ValueError(f"{label} {field} · {exc}") from exc
            if name == "F16":
                key = (values.pop(0),)  # 数值相同的能量点即使写法不同也属于重复。
            if key in data:
                raise ValueError(f"{label} 测试条件重复")
            data[key] = values
    if not data:
        raise ValueError("没有数据行")
    if name != "F16" and required != data.keys():
        missing = required - data.keys()
        raise ValueError(f"缺少 {len(missing)} 行，包括 {min(missing)}")
    return data


def b14(data: dict) -> list[str]:
    failures = []
    for (model,), (p10, p5, p25, b10, b5, b25, n, fp) in data.items():
        if not all(0 <= p <= 1 for p in (p10, p5, p25)) or min(b10, b5, b25) < 0:
            raise ValueError(f"{model} 布居或回流量越界")
        if n.denominator != 1 or fp.denominator != 1 or not 0 <= fp <= n or n < 100:
            raise ValueError(f"{model} 需至少 100 次对照与有效误报计数")
        if fp * 20 > n:
            failures.append(f"{model} 误报率超过 5%")
        if abs(p5 - p25) > Fraction("0.002"):
            failures.append(f"{model} 平均布居变化超过 0.002")
        if abs(b5 - b25) > Fraction("0.01"):
            failures.append(f"{model} 回流量变化超过 0.01")
    return failures


def b16(data: dict) -> list[str]:
    def differences(energies):
        reactant, ts, p5, p6, water = energies
        return (ts - reactant, p5 + p6 + water - reactant)

    refs, squared = {}, defaultdict(Fraction)
    for (cas, shots, _), row in data.items():
        ref, estimate = row[:5], row[5:]
        if refs.setdefault(cas, ref) != ref:
            raise ValueError(f"CAS({cas},{cas}) 的同空间基线在预算或重复间变化")
        for obs, x, y in zip(("能垒", "反应能"), differences(ref), differences(estimate)):
            squared[cas, shots, obs] += ((x - y) * 1000) ** 2
    for obs, x, y in zip(("能垒", "反应能"), differences(refs["2"]), differences(refs["4"])):
        drift = abs(x - y) * 1000
        label = "超过 1.6 mHa，注意模型限制" if drift > Fraction("1.6") else "未超过 1.6 mHa"
        print(f"{obs} · 两种活性空间之间的漂移{label}，与读出误差分开报告")
    return [f"CAS({c},{c}) · {s} shots · {o} RMSE 超过 1.6 mHa"
            for (c, s, o), ss in sorted(squared.items()) if ss > len(REPEATS) * Fraction("1.6") ** 2]


def b22(data: dict) -> list[str]:
    hashes, refs, values = {}, {}, defaultdict(list)
    for (si, shots, _), (digest, ref, estimate) in data.items():
        if hashes.setdefault(si, digest) != digest or refs.setdefault(si, ref) != ref:
            raise ValueError(f"SI {si} 的几何或同空间基线不一致")
        if ref < 0:
            raise ValueError("CASCI 激发能不能为负")
        values[si, shots].append(estimate)
    if len(set(hashes.values())) != len(SI_IDS):
        raise ValueError("留出集需要五份不同几何")
    parent = hashlib.sha256(question_input(HERE / "B22", "bodipy1.xyz")).hexdigest()
    if parent in hashes.values():
        raise ValueError("留出集不能使用校准母体的几何")
    failures = []
    pairs = [(a, b) for a, b in combinations(sorted(refs), 2) if abs(refs[a] - refs[b]) > Fraction("0.10")]
    print(f"需保序的参照对 {len(pairs)} 组，按各预算的 32 次均值检查")
    for (si, shots), group in sorted(values.items()):
        if sum((x - refs[si]) ** 2 for x in group) > len(group) * Fraction("0.05") ** 2:
            failures.append(f"SI {si} · {shots} shots · RMSE 超过 0.05 eV")
    for shots in map(str, B22_SHOTS):
        for a, b in pairs:
            if (refs[a] - refs[b]) * (sum(values[a, shots]) - sum(values[b, shots])) <= 0:
                failures.append(f"SI {a}/{b} · {shots} shots · 均值未保序")
    return failures


def c07(data: dict) -> list[str]:
    groups = defaultdict(list)
    failures = []
    for (ratio, angle), (ref, s, t) in sorted(data.items()):
        if not all(0 <= v <= 1 for v in (ref, s, t)):
            raise ValueError("产率超出 [0, 1]")
        if abs(s + t - 1) > Fraction("1e-9"):
            failures.append(f"kT/kS={ratio} · 角点 {angle} · 总产率偏离 1，请检查舍入和尾项")
        if abs(ref - s) > Fraction("0.005"):
            failures.append(f"kT/kS={ratio} · 角点 {angle} · 单重产率误差超过 0.005")
        groups[ratio].append((ref, s))
    for ratio, group in groups.items():
        ref_span, s_span = (max(vals) - min(vals) for vals in zip(*group))
        if abs(ref_span - s_span) > Fraction("0.003"):
            failures.append(f"kT/kS={ratio} · 角向极差误差超过 0.003")
    return failures


def f16(data: dict) -> list[str]:
    if len(data) < 2:
        raise ValueError("单点无法核对能量包络，请提供完整能量网格")
    if any(min(row[:2]) < 0 for row in data.values()):
        raise ValueError("包络权重不能为负")
    peaks = [max(row[i] for row in data.values()) for i in (0, 1)]
    used = failed = 0
    for incoming, outgoing, ref, estimate in data.values():
        if incoming * 10 <= peaks[0] or outgoing * 10 <= peaks[1]:
            continue
        if ref is None or estimate is None or not (0 <= ref <= 1 and 0 <= estimate <= 1):
            raise ValueError("可解析区内必须提供两种 [0, 1] 范围的概率")
        used += 1
        failed += abs(ref - estimate) > Fraction("0.03")
    if not used:
        raise ValueError("没有两个包络均严格高于各自峰值 10% 的能量点")
    print(f"共同可解析点 {used}/{len(data)}，其余点不参与误差比较")
    return [f"{failed} 个可解析点的概率误差超过 0.03"] if failed else []


CHECKS = {"B14": b14, "B16": b16, "B22": b22, "C07": c07, "F16": f16}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", choices=VERSIONS)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template", type=Path, help="新建空白 CSV，拒绝覆盖已有文件")
    mode.add_argument("--data", type=Path, help="读取自己填写的 CSV，仅检查文档列出的数值条件")
    args = parser.parse_args()
    name = args.question
    try:
        if args.template:
            template(name, args.template)
            print(f"已生成 {name} v{VERSIONS[name]} 空表，所有结果由你计算并填写。")
            return 0
        data = read_table(name, args.data)
        failures = CHECKS[name](data)
    except (ValueError, OSError, csv.Error, KeyError) as exc:
        print(f"无法自检 · {exc}", file=sys.stderr)
        return 2
    print(f"{name} v{VERSIONS[name]} · {len(data)} 行 · 仅核对自报数据，不构成评审")
    for issue in failures:
        print(f"  ✗ {issue}")
    if not failures:
        print("已覆盖的数值条件通过。仍需独立复核输入、基线、留出过程和资源记录。")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
