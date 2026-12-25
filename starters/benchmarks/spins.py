"""Symmetry-resolved reference calculations for finite spin models."""
from collections import defaultdict
from itertools import combinations, product
import json
import math

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import eigsh
from scipy.special import ndtr
from scipy.optimize import brentq

from common import require


def _projectors(spin2):
    """Group the Casimir eigenvectors before resolving energy degeneracies."""
    spectrum, basis = np.linalg.eigh(spin2)
    labels = np.rint(np.sqrt(1 + 4*spectrum) - 1).astype(int)
    require(np.max(abs(labels * (labels + 2) / 4 - spectrum)) < 1e-9, "总自旋谱错误")
    return {int(twos): basis[:, labels == twos] for twos in sorted(set(labels))}


def b26(_):
    # Each half-odd-integer multiplet has exactly one state with M=1/2.
    twice = (3, 3, 3, 4)
    local = np.array(twice) / 2
    pairs = list(combinations(range(4), 2))
    states = [p for p in product(*(range(-s, s+1, 2) for s in twice)) if sum(p) == 1]
    index = {x: i for i, x in enumerate(states)}
    ops = np.zeros((6, len(states), len(states)))
    for k, (a, b) in enumerate(pairs):
        for pos, state in enumerate(states):
            m = np.array(state) / 2
            ops[k, pos, pos] = m[a]*m[b]
            if state[a] < twice[a] and state[b] > -twice[b]:
                target = list(state)
                target[a] += 2
                target[b] -= 2
                dest = index[tuple(target)]
                up = (local[a]-m[a])*(local[a]+m[a]+1)
                down = (local[b]+m[b])*(local[b]-m[b]+1)
                ops[k, pos, dest] = ops[k, dest, pos] = math.sqrt(up*down) / 2
    spin2 = np.eye(len(states)) * sum(local*(local+1)) + 2 * ops.sum(axis=0)
    bases = _projectors(spin2)
    require(sum((s+1)*q.shape[1] for s, q in bases.items()) == 320, "多重态总数不完整")
    blocks = {s: -2*(q.T @ ops @ q) for s, q in bases.items()}
    models = {"1b": [30.5, 12.9, 4.5, 36.5, 1.3, -7.3], "2b": [32.6, 11.7, 4.0, 37.3, 1.5, -2.6]}
    rows = []
    for label, edges in models.items():
        changes = [(None, 0)] + list(product(range(6), (-.5, -.1, .1, .5)))
        for k, delta in changes:
            j = np.array(edges)
            if k is not None:
                j[k] += delta
            h = -2 * np.einsum("i,ijk->jk", j, ops)
            require(np.max(abs(h @ spin2 - spin2 @ h)) < 1e-9, "总自旋不守恒")
            levels = []
            for spin, block in blocks.items():
                e, vec = np.linalg.eigh(np.einsum("i,ijk->jk", j, block))
                levels.append((float(e[0]), spin, vec[:, 0] @ block @ vec[:, 0]))
            levels.sort(key=lambda x: x[:2])
            if k is None:
                centers = levels.copy()
            e0, s0, _ = levels[0]
            e1, s1, _ = levels[1]
            first_order = min((e + (delta*deriv[k] if k is not None else 0), s) for e, s, deriv in centers)
            rows.append({"model": label, "edge": None if k is None else "J%d%d" % tuple(i+1 for i in pairs[k]),
                         "shift_cm-1": delta, "ground_cm-1": e0, "ground_2S": s0, "next_2S": s1,
                         "gap_cm-1": e1-e0, "linear_prediction_2S": first_order[1]})
    return {"M_half_dimension": len(states), "multiplicities_by_2S": {s: q.shape[1] for s, q in bases.items()},
            "rows": rows}


def _pauli_residual(n, terms, words, coeff, energy):
    """Apply the Pauli strings in the full basis, checking leakage out of the block."""
    words = np.asarray(words)
    residual = np.zeros(1 << n, complex)
    residual[words] = -energy*coeff
    for term in terms:
        flip = 0
        phase = term["coeff_Ha"]*coeff.astype(complex)
        for letter, bit in term["ops"]:
            if letter in ("X", "Y"):
                flip |= 1 << bit
            if letter in ("Y", "Z"):
                phase *= (1 - 2*((words >> bit) & 1)) * (1j if letter == "Y" else 1)
        residual[words ^ flip] += phase
    return np.linalg.norm(residual)


def b32(inputs):
    ops = json.loads(inputs["cu2o2_hamiltonians.json"])["hamiltonians"]
    results = []
    for n, ne in ((6, 4), (8, 4), (14, 10)):
        # The source uses left-to-right logical labels. Index each spin orbital directly.
        masks = [sum(1 << i for i in occ) for occ in combinations(range(0, n, 2), ne // 2)]
        words = [u + 2*d for u, d in product(masks, repeat=2)]
        idx = {w: i for i, w in enumerate(words)}
        ham = np.zeros((len(words), len(words)), complex)
        corr = np.empty(len(words))
        raised = {}
        for col, word in enumerate(words):
            for term in ops[str(n)]:
                factor = term["coeff_Ha"]
                out = word
                for letter, bit in term["ops"]:
                    sign = 1 - 2*((word >> bit) & 1)
                    if letter in ("X", "Y"):
                        out ^= 1 << bit
                    if letter in ("Z", "Y"):
                        factor *= sign * (1j if letter == "Y" else 1)
                if out in idx:
                    ham[idx[out], col] += factor
            def mz(i):
                return (((word >> i) & 1) - ((word >> (i+1)) & 1)) / 2
            corr[col] = mz(0) * mz(2)
            for i in range(0, n, 2):
                if mz(i) < 0:
                    key = word ^ (3 << i)
                    if key not in raised:
                        raised[key] = np.zeros(len(words))
                    raised[key][col] = 1
        require(np.linalg.norm(ham.imag) < 1e-10 and np.linalg.norm(ham-ham.T) < 1e-9, "哈密顿量异常")
        ham = ham.real
        ladder = np.stack(list(raised.values()))
        spin2 = ladder.T @ ladder
        require(np.linalg.norm(ham @ spin2 - spin2 @ ham) < 1e-8, "Pauli 表不守恒总自旋")
        roots, residuals = [], []
        for s, q in _projectors(spin2).items():
            if s in (0, 2):
                e, v = np.linalg.eigh(q.T @ ham @ q)
                psi = q @ v[:, 0]
                roots.append((e[0], (psi**2) @ corr))
                residuals.append(_pauli_residual(n, ops[str(n)], words, psi, e[0]))
                if s == 2:
                    # S+ |1,0> = sqrt(2) |1,1>. Time reversal leaves Sz1 Sz2 unchanged.
                    plus = ladder @ psi / math.sqrt(2)
                    require(abs(plus @ plus - 1) < 1e-10, "三重态升算符归一错误")
                    # Flip both spin labels on every orbital. The parity from
                    # swapping the two occupied spin orbitals is essential.
                    swapped = [sum(((w >> i) & 1) << (i ^ 1) for i in range(n)) for w in raised]
                    phase = np.array([(-1)**sum((w >> i) & (w >> (i+1)) & 1
                                                for i in range(0, n, 2)) for w in raised])
                    residuals.extend([_pauli_residual(n, ops[str(n)], list(raised), plus, e[0]),
                                      _pauli_residual(n, ops[str(n)], swapped, phase*plus, e[0])])
                    cp = sum(wgt * (((w & 1) - ((w >> 1) & 1)) *
                                    (((w >> 2) & 1) - ((w >> 3) & 1))) / 4
                             for wgt, w in zip(plus**2, raised))
        (es, cs), (et, ct) = roots
        require(max(residuals) < 1e-8, "全空间本征残差或三重态简并检验失败")
        mixtures = [{"fraction": f, "energy_error_mHa": 1e3*f*(et-es),
                     "C_error_M0": f*(ct-cs), "C_error_unpolarized": f*((ct+2*cp)/3-cs)}
                    for f in (0, .01, .05, .10)]
        results.append({"qubits": n, "particles": ne, "dimension_M0": len(words),
                        "singlet_Ha": es, "triplet_Ha": et, "C_singlet": cs, "C_triplet_M0": ct,
                        "C_triplet_M1": cp, "max_full_space_residual_Ha": max(residuals), "mixtures": mixtures})
    return results


def _xxz(n, delta, periodic=False):
    # Bit j is spin-up at site j. Work only in total Sz=0.
    basis = np.array([sum(1 << j for j in row) for row in combinations(range(n), n//2)])
    z = ((basis[:, None] >> np.arange(n)) & 1) - 0.5
    index = np.zeros(2**n, int)
    index[basis] = np.arange(len(basis))
    h = sparse.csr_matrix((len(basis), len(basis)))
    for i in range(n if periodic else n-1):
        j = (i+1) % n
        unlike, = np.nonzero(z[:, i] != z[:, j])
        rev = index[basis[unlike] ^ ((1 << i) + (1 << j))]
        h += sparse.diags(delta*z[:, i]*z[:, j])
        h += sparse.csr_matrix((np.full(len(rev), .5), (rev, unlike)), shape=h.shape)
    return h, z


def f05(_):
    rows = []
    for n, delta in product((8, 12), (0, .5, 1, 1.5)):
        h, z = _xxz(n, delta)
        moved = (z[:, n//2:] > 0).sum(axis=1)
        state = (moved == 0).astype(complex)
        for time in (0, .5, 1, 2, 4):
            psi = sparse.linalg.expm_multiply(-1j*time*h, state)
            p = np.bincount(moved, weights=abs(psi)**2)
            require(abs(p.sum() - 1) < 1e-10, "转移分布未归一")
            rows.append({"L": n, "delta": delta, "Jt": time, "right_up_distribution": p,
                         "mean": p @ np.arange(len(p))})
    return rows


def _spectral_measure(h, seed, limit):
    norm = np.linalg.norm(seed)
    # Lanczos with full reorthogonalization, seeded by O_q|0>.
    v = seed / norm
    basis = np.empty((min(limit, len(seed)), len(seed)), dtype=seed.dtype)
    diag, off = [], []
    for i in range(len(basis)):
        basis[i] = v
        w = h @ v
        diag.append(float(np.vdot(v, w).real))
        w -= diag[-1] * v
        if i:
            w -= off[-1] * basis[i-1]
        q = basis[:i+1]
        w -= (q @ w.conj()).conj() @ q
        beta = np.linalg.norm(w)
        if beta < 1e-11 or i == len(basis)-1:
            break
        off.append(beta)
        v = w / beta
    tri = np.diag(diag) + np.diag(off, 1) + np.diag(off, -1)
    values, vectors = np.linalg.eigh(tri)
    weights = vectors[0]**2 * norm**2
    require(abs(weights @ values - np.vdot(seed, h @ seed)) < 1e-9, "首矩不守恒")
    return values, weights


def f23(_, limit=96):
    rows = []
    for n in (8, 12, 16):
        h, z = _xxz(n, 1, periodic=True)
        values, eigen = eigsh(h, k=1, which="SA", tol=1e-13, v0=np.random.default_rng(21).normal(size=h.shape[0]))
        ground = eigen[:, 0]
        for q in (1, .5):
            seed = (z @ np.exp(1j*np.pi*q*np.arange(n))) * ground / math.sqrt(n)
            poles, weights = _spectral_measure(h, seed, limit)
            gaps = poles - values[0]
            def point(probability):
                def diff(x):
                    return weights @ ndtr((x-gaps)/.1) - probability*weights.sum()
                return brentq(diff, min(gaps)-1, max(gaps)+1)
            rows.append({"L": n, "q_over_pi": q, "E0_over_J": values[0],
                         "static_weight": weights.sum(), "p10_J": point(.10), "p90_J": point(.90),
                         "negative_tail": weights @ ndtr(-gaps/.1), "krylov_dimension": len(weights)})
    return rows


def f22(_):
    z = np.diag([1., 0., -1.])
    plus = np.diag([math.sqrt(2)]*2, 1)
    x, y = (plus + plus.T)/2, (plus - plus.T)/(2j)
    exchange = sum(np.kron(op, op) for op in (x, y, z)).real
    rows = []
    for d in (-.2, 0, .2):
        h = exchange + d*(np.kron(z@z, np.eye(3)) + np.kron(np.eye(3), z@z))
        e, v = np.linalg.eigh(h)
        for name, op in (("x", x), ("z", z)):
            probe = np.kron(op, np.eye(3)) - np.kron(np.eye(3), op)
            signal = probe @ v[:, 0]
            strengths = defaultdict(float)
            for gap, weight in zip(e-e[0], (v.T @ signal)**2):
                strengths[round(float(gap), 12)] += weight
            require(abs(sum(strengths.values()) - signal @ signal) < 1e-12, "强度和错误")
            rows.append({"D_meV": d, "axis": name, "peaks_before_broadening": [
                {"gap_meV": gap, "weight": weight} for gap, weight in strengths.items() if weight > 1e-12]})
    return rows


def f09(_):
    x = np.array([[0, 1], [1, 0]])
    y = np.array([[0, -1j], [1j, 0]])
    z = np.diag([1, -1])
    eye = np.eye(2)

    def op(a, b, c):
        return np.kron(a, np.kron(b, c))

    xc, z1, x1, x2 = op(x, eye, eye), op(eye, z, eye), op(eye, x, eye), op(eye, eye, x)
    rows = []
    for delta in (0, -10, 10, -30, 30):
        a, b = (237.27 + delta)*2/9, (-129.40 - delta)*2/9
        h = (2*np.pi/4000) * (a*op(z, z, eye) + b*op(z, eye, z)
                              - 2753.91*(op(eye, x, x) - op(eye, y, y)))
        e, v = np.linalg.eigh(h)
        curves = []
        for time in np.arange(21)/10:
            u = (v * np.exp(-1j*e*time)) @ v.conj().T
            w = xc @ u.conj().T @ z1 @ u
            echo = np.trace(w @ w).real / 8
            free = [np.trace(a @ u.conj().T @ a @ u).real/8 for a in (x1, x2)]
            curves.append([echo, *free])
        curves = np.array(curves)
        if not delta:
            ref = curves
        rows.append({"delta_Hz": delta, "max_abs_change": abs(curves-ref).max(axis=0),
                     "values_t_2ms": curves[-1]})
    return {"columns": ["OTOC", "X1_autocorrelation", "X2_autocorrelation"], "rows": rows}


def c07(_):
    """Integrate the 8-state radical pair by a Sylvester solve and the dual equation."""
    from scipy.linalg import solve_sylvester

    eye = np.eye(2)
    axes = np.array([[[0, 1], [1, 0]], [[0, -1j], [1j, 0]], [[1, 0], [0, -1]]])/2
    e1 = np.kron(axes, np.eye(4))
    e2 = np.kron(eye, np.kron(axes, eye))
    nucleus = np.kron(np.eye(4), axes)
    singlet = np.array([0., 1., -1., 0.])/np.sqrt(2)
    ps = np.kron(np.outer(singlet, singlet), eye)
    pt = np.eye(8) - ps
    psi = np.kron(singlet, np.array([1., -1.])/np.sqrt(2))
    initial = np.outer(psi, psi)
    hf = 1e-4*(e1[0] @ nucleus[0] + e1[1] @ nucleus[1] + 2*e1[2] @ nucleus[2])
    rows = []
    for j in range(9):
        theta = np.pi*j/8
        field = 5e-5*(np.sin(theta)*(e1[0]+e2[0]) + np.cos(theta)*(e1[2]+e2[2]))
        h = (9.27e-24/1.054571817e-34)*(field + hf)
        for ratio in (1., .5, 2.):
            ks, kt = 1e4, 1e4*ratio
            gen = -1j*h - .5*(ks*ps + kt*pt)
            adjoint = gen.conj().T
            integral = solve_sylvester(gen, adjoint, -initial)
            ys, yt = ks*np.trace(ps @ integral).real, kt*np.trace(pt @ integral).real
            effect = solve_sylvester(adjoint, gen, -ks*ps)
            require(abs(ys+yt-1) < 1e-9 and min(ys, yt) >= 0, "产率不守恒")
            require(abs(psi @ effect @ psi - ys) < 1e-9, "对偶效应不一致")
            if ratio == 1.:
                # Independent uniform survival kernel in the Hamiltonian eigenbasis.
                energy, vec = np.linalg.eigh(h)
                state = vec.conj().T @ psi
                rho = np.outer(state, state.conj())*ks/(ks+1j*np.subtract.outer(energy, energy))
                equal = np.trace(ps @ vec @ rho @ vec.conj().T).real
                require(abs(equal-ys) < 1e-9, "等速率极限错误")
            rows.append({"angle_over_pi": j/8, "kT_over_kS": ratio,
                         "singlet": ys, "triplet": yt, "equal_rate_approximation": equal})
    return rows


def _groups(energies, tol=1e-9):
    """Sorted energies. Compare against the first level of each group."""
    starts = [0]
    for i, value in enumerate(energies):
        if value > energies[starts[-1]] + tol:
            starts.append(i)
    return starts


def _positive_lines(blocks, probes, initial):
    # Dephase in joint energy and Sz eigenspaces. Keep coherences *within*
    # degenerate initial spaces and sum probabilities over final states.
    frequencies, weights = [], []
    expected = 0.
    for (e, v), (f, w), raise_op, psi in zip(blocks, blocks[1:], probes, initial):
        starts = _groups(e)
        prepared = np.add.reduceat(v * psi, starts, axis=1)
        excited = raise_op @ prepared
        expected += np.sum(excited**2)
        frequencies.extend((f[:, None] - e[starts]).ravel())
        weights.extend(((w.T @ excited)**2).ravel())
    require(abs(sum(weights) - expected) < 1e-9, "S⁺ 谱权重和规则失败")
    freq, mass = np.array(frequencies), np.array(weights)
    pos = np.flatnonzero(freq > 1e-9)
    pos = pos[np.argsort(freq[pos])]
    require(pos.size > 0 and sum(mass[pos]) > 0, "无正频权重")
    starts = _groups(freq[pos])
    lines = freq[pos][starts]
    fractions = np.add.reduceat(mass[pos], starts) / np.sum(mass[pos])
    visible = np.flatnonzero(fractions >= .01)
    return {"positive_weight": np.sum(mass[pos]), "total_weight": expected,
            "brightest_EW": lines[np.argmax(fractions)],
            "lowest_visible_EW": lines[visible[0]] if len(visible) else None,
            "visible_EW_and_fraction": list(zip(lines[visible], fractions[visible]))}


def f19(_):
    """BCS quench. Bit i is one for spin up at site i, zero for spin down."""
    n = 8
    omega = np.linspace(-.5, .5, n)
    times = np.arange(17) / 2
    sectors = [[z for z in range(1 << n) if z.bit_count() == k] for k in range(n+1)]
    probes = []
    for a, b in zip(sectors, sectors[1:]):
        index = {z: i for i, z in enumerate(b)}
        op = np.zeros((len(b), len(a)))
        for j, z in enumerate(a):
            for i in range(n):
                if not z & (1 << i):
                    op[index[z | (1 << i)], j] = 1
        probes.append(op)
    rows = []
    for ratio in (.228915662651, .8, 1.44578313253):
        blocks = []
        for k, basis in enumerate(sectors):
            z = np.array([[((b >> i) & 1) - .5 for i in range(n)] for b in basis])
            h = np.diag(z @ omega)
            if k:
                h += (ratio/n) * (probes[k-1] @ probes[k-1].T)
            blocks.append(np.linalg.eigh(h))
        levels = np.sort(np.concatenate([e for e, _ in blocks]))
        gap = levels[_groups(levels)[1]] - levels[0]
        for flipped in (False, True):
            amplitudes, trajectory = [], []
            for basis, (e, v) in zip(sectors, blocks):
                signs = np.array([-1 if flipped and not (b & 1) else 1 for b in basis])
                coeff = v.T @ (signs / 2**(n/2))
                amplitudes.append(coeff)
                trajectory.append(v @ (coeff[:, None] * np.exp(-1j * np.outer(e, times))))
            s = sum(np.sum(b.conj() * (op @ a), axis=0)
                    for a, b, op in zip(trajectory, trajectory[1:], probes)) * (2/n)
            rows.append({"chi_N_over_EW": ratio, "flipped_site_0": flipped, "gap_EW": gap,
                         "tau": times, "X_per_site": s.real, "Y_per_site": s.imag, "g": abs(s),
                         **_positive_lines(blocks, probes, amplitudes)})
    return rows
