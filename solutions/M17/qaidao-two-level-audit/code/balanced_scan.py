"""母空间计数平衡扫描：ads(13 占据, 29 虚) 对 MOF(11 占据, k 虚) + CO2(2 占据, 29−k 虚)。

用法：python -B solutions/M17/qaidao-two-level-audit/code/balanced_scan.py [<作者仓库根目录>] [<脚本目录>] [<输出 json>]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import m17_two_level as M  # noqa: E402


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir() else None
    out_path = Path(sys.argv[3]) if len(sys.argv) > 3 else (HERE.parent / 'data' / 'balanced_scan.json')
    p_mof, _ = M.ensure_fcidump('MOF', src, M.DEFAULT_CACHE)
    p_co2, _ = M.ensure_fcidump('CO2', src, M.DEFAULT_CACHE)
    p_ads, _ = M.ensure_fcidump('MOFCO2', src, M.DEFAULT_CACHE)
    mof = M.load_fcidump(p_mof, 142)
    co2 = M.load_fcidump(p_co2, 0)
    ads = M.load_fcidump(p_ads, 148)
    e_ads = M.run_cc(ads[0], ads[1], 13)
    rows = []
    for km in range(11, 30):
        kc = 29 - km
        if kc > 18 or kc < 1:
            continue
        h, g = mof[0][:11 + km, :11 + km], mof[1][:11 + km, :11 + km, :11 + km, :11 + km]
        em = M.run_cc(h, g, 11)
        sub = [6, 7] + list(range(8, 8 + kc))
        hc, gc = M.embed(co2[0], co2[1], sub, [0, 1, 2, 3, 4, 5])
        ec = M.run_cc(hc, gc, 2)
        row = dict(
            MOF_virtual=km,
            CO2_virtual=kc,
            **{f'D_{m}': M.assemble({'MOF': em[m], 'CO2': ec[m], 'MOFCO2': e_ads[m]}) for m in ('MP2', 'CCSD', 'CCSD_T')},
        )
        rows.append(row)
        print(row, flush=True)
    out_path.write_text(json.dumps(rows, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
