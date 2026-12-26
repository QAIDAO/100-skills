"""Sampling budgets, discretization, level identity and reference controls."""
from collections import Counter
from itertools import combinations
from math import comb, sqrt

import numpy as np

from common import require


def duplicates(_, reference):
    # The anonymous table has 24 distinct rows. The first eight occur twice.
    from fractions import Fraction
    counts = Counter(tuple(sorted(x % 24 for x in triple))
                     for triple in combinations(range(32), 3))
    total = sum(counts.values())
    require(total == reference["holdout_triples"] and reference["distinct_vectors"] == 24,
            "匿名表尺寸有误")
    repeats = sum(c for triple, c in counts.items() if len(set(triple)) < 3)
    tv = sum(abs(Fraction(c, total)-(Fraction(1, comb(24, 3)) if len(set(t)) == 3 else 0))
             for t, c in counts.items())/2
    trial = 10000
    return dict(trials=20*trial, iid_max_se=.5/sqrt(20*trial),
                same_score_count=repeats, same_score_probability=repeats/total,
                distinct_score_triples=comb(24, 3), group_TV=float(tv))


def fourier(inputs, reference):
    from measurements import _rows
    dk = [2*np.pi/L for L in (128., 256.)]
    data = []
    for r in _rows(inputs):
        spectra = {}
        for method in ("C_Chebyshev", "C_Strang"):
            a, b = np.array(r[method])
            z = a+1j*b
            for t in (600, 1200):
                y = z[1200-t:1201+t].copy()
                y[[0, -1]] *= .5
                def band(n):
                    v = np.zeros(n, complex)
                    v[np.arange(-t, t+1)] = y
                    return np.fft.ifft(v)[np.arange(128, 1025)*(n//4096)]*n
                spectra[method, t] = band(4096)
                require(max(abs(spectra[method, t]-band(8192))) < 1e-10*max(1, np.linalg.norm(y)),
                        "补零改变共用频率值")
        target = spectra["C_Chebyshev", 1200]
        def diff(method, t):
            return np.linalg.norm(spectra[method, t]-target)/np.linalg.norm(target)
        data.append(dict(tau=r["preparation_au"], shorter=diff("C_Chebyshev", 600),
                         algorithm=diff("C_Strang", 1200),
                         shortened_alternative=diff("C_Strang", 600)))
    require(data[-1]["tau"] == 400 and abs(reference[-1]["resolution_Ha"]-np.pi/1200) < 1e-12,
            "缺少留出条件")
    return dict(dk_over_k0=dk, scans=data)


def walsh(_, reference):
    from scipy.linalg import hadamard, circulant, eigvalsh
    n = 64
    x = np.linspace(-8., 8., n, endpoint=False)
    k = 2*np.pi*np.fft.fftfreq(n, .25)
    kinetic = circulant(np.fft.ifft(k**2/2).real)
    w = hadamard(n).astype(np.int64)
    rows = []
    for ref in reference:
        if ref["points"] != n:
            continue
        samples = np.rint(4096*(x**2/2+ref["b"]*x**4)).astype(np.int64)
        coeff = w @ samples
        require(np.array_equal(w @ coeff, n*samples), "Walsh 逆变换不符")
        order = np.argsort(-abs(coeff), kind="stable")
        for size in (4, 16, 32, 64):
            keep = order[:size]
            v = w[:, keep] @ coeff[keep]/(n*4096)
            gaps = np.array([np.diff(eigvalsh(kinetic/m+np.diag(v)))[0] for m in (1, 2)])
            delta = max(abs(gaps/ref["gaps_HD"]-1))
            ratio = abs(gaps[1]/gaps[0]-ref["ratio_D_over_H"])
            rows.append(dict(b=ref["b"], limit=size, nonzero=int(np.count_nonzero(coeff[keep])),
                             max_relative_error=delta, ratio_error=ratio,
                             passed=bool(delta <= .005 and ratio <= .003)))
    return rows
def phases(_, reference):
    from scipy.optimize import brentq
    lz = np.diag([1., 0., -1.])
    lp = np.diag([np.sqrt(2)]*2, 1)
    sp = np.array([[0., 1.], [0., 0.]])
    ls = np.kron(lz, np.diag([.5, -.5]))+.5*(np.kron(lp, sp.T)+np.kron(lp.T, sp))
    spectrum = np.linalg.eigvalsh(ls)
    require(max(abs(spectrum-[-1, -1, .5, .5, .5, .5])) < 1e-12, "L·S 角动量分解错误")
    def blocks(lam):
        a = np.array([[0., .05*lam], [.05*lam, .4]])
        b = np.array([[.03, .12*lam], [.12*lam, .13]])
        return np.linalg.eigvalsh([a, b])[:, 0]
    root = brentq(lambda x: np.diff(blocks(x))[0], 0, 1)
    rows = []
    for bits in range(5, 11):
        n = 1 << bits
        delta, wrong, success = [], 0, []
        for r in reference:
            if r["lambda"] in (0., .5):
                continue
            values = blocks(r["lambda"])
            centers = values+.2
            diff = centers[:, None]-np.arange(n)/n
            law = (np.sinc(n*diff)/np.sinc(diff))**2
            require(max(abs(law.sum(axis=1)-1)) < 1e-10, "QPE 非归一分布")
            target = r["B_minus_A_meV"]
            require(abs(np.diff(values)[0]*1e3-target) < 1e-10, "目标缺口不符")
            read = np.diff(law.argmax(axis=1))[0]*1e3/n
            delta.append(abs(read-target))
            wrong += int(abs(target) > 10 and read*target <= 0)
            pair_law = np.correlate(law[1], law[0], "full")
            grid = np.arange(1-n, n)*1e3/n
            success.append(pair_law[abs(grid-target) <= 5+1e-11].sum())
        rows.append(dict(bits=bits, max_mode_error_meV=max(delta), wrong_sign=wrong,
                         worst_single_pair_success=min(success)))
    return dict(LS=spectrum, crossing=root, results=rows)


def rotate(inputs, reference):
    from active import EV, _sectors, _hamiltonian, arrays, records
    out = []
    for row, ref in zip(records(inputs), reference, strict=True):
        _, energies, states, s2 = _sectors(row, roots=36)
        pair = np.flatnonzero(abs(s2) < 1e-7)[:2]
        psi = states[:, pair] @ (np.array([[1, 1], [1, -1]])/np.sqrt(2))
        small = psi.T @ (_hamiltonian(*arrays(row), 2, 2) @ psi)
        target = ref["singlet_Ha"]-row["ecore_Ha"]
        require(max(abs(target-np.linalg.eigvalsh(small))) < 1e-8, "子空间复算不符")
        out.append(dict(extension_A=float(row["name"]), gap_eV=np.diff(energies[pair])[0]*EV,
                        average_error_eV=EV*(np.trace(small)-sum(target))/2,
                        raw_gap_eV=EV*abs(np.diff(small.diagonal())[0]),
                        root_error_eV=EV*abs(small[0, 0]-target[0])))
    low = min(out[1:-1], key=lambda r: r["gap_eV"])
    return dict(reported_relative_change=1-.11/.12, rows=out,
                min_interior_gap_A=low["extension_A"], min_interior_gap_eV=low["gap_eV"],
                worst_interior_eV=max(v["root_error_eV"] for v in out[1:-1]))
