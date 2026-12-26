"""Real spatial orbitals. Independent determinant algebra and PySCF contractions.

Each record uses chemists' integrals, Hartrees, closed frozen core included
in the scalar, and α strings before β strings. Use total spin, not Sz alone,
to identify roots. The projected seniority-zero examples are labelled.
"""
from functools import lru_cache
from itertools import combinations
import json
import math

import numpy as np
from scipy import sparse
from scipy.linalg import eigh
from scipy.sparse.linalg import eigsh

from common import require

EV = 27.211386245988


def records(inputs):
    return json.loads(next(iter(inputs.values())))["records"]


def arrays(row):
    one = np.array(row["h1"])
    n = len(one)
    i, j = np.indices((n, n))
    ij = np.maximum(i, j)
    pair = ij*(ij+1)//2 + np.minimum(i, j)
    u, v = pair[:, :, None, None], pair[None, None, :, :]
    high = np.maximum(u, v)
    eri = np.array(row["eri_s8"])[high*(high+1)//2 + np.minimum(u, v)]
    require(abs(one-one.T).max() < 1e-9, "单电子项不对称")
    return one, eri


@lru_cache(maxsize=80)
def _strings(n, count):
    return sorted(sum(1 << i for i in group) for group in combinations(range(n), count))


def _remove(word, bit):
    return word ^ (1 << bit), (-1)**((word & ((1 << bit)-1)).bit_count())


@lru_cache(maxsize=40)
def _units(n, count):
    """Rows p*n+q, flattened one-spin matrix columns. a†_p a_q."""
    strings = _strings(n, count)
    pos = {word: i for i, word in enumerate(strings)}
    size = len(strings)
    idx, col, vals = [], [], []
    for j, word in enumerate(strings):
        for q in range(n):
            if not (word >> q) & 1:
                continue
            rest, sign = _remove(word, q)
            for p in range(n):
                if rest >> p & 1:
                    continue
                out, sign2 = _remove(rest, p)
                idx.append(n*p+q)
                col.append(pos[out]*size+j)
                vals.append(sign*sign2)
    return sparse.csr_matrix((np.array(vals, float), (idx, col)), shape=(n*n, size**2))


def _one_spin(h, eri, count):
    n = len(h)
    dim = len(_strings(n, count))
    units = _units(n, count)
    # Normal ordering a†p aq a†r as contributes δqr a†p as.
    one = (h-.5*np.einsum("pqqs->ps", eri)).ravel() @ units
    tensor = (units.T @ sparse.csr_matrix(eri.reshape(n*n, -1)) @ units).tocoo()
    i, j = np.divmod(tensor.row, dim)
    k, l = np.divmod(tensor.col, dim)
    same = np.zeros((dim, dim))
    m = j == k
    np.add.at(same, (i[m], l[m]), tensor.data[m])
    return sparse.csr_matrix(one.reshape(dim, dim)+.5*same), units, tensor


def _hamiltonian(h, eri, na, nb):
    n = len(h)
    up, alpha, cross = _one_spin(h, eri, na)
    if na != nb:
        down, beta, _ = _one_spin(h, eri, nb)
        cross = (alpha.T @ sparse.csr_matrix(eri.reshape(n*n, -1)) @ beta).tocoo()
    else:
        down = up
    a, b = up.shape[0], down.shape[0]
    i, j = np.divmod(cross.row, a)
    k, l = np.divmod(cross.col, b)
    both = sparse.csr_matrix((cross.data, (b*i+k, b*j+l)), shape=(a*b, a*b))
    return (both+sparse.kron(up, sparse.eye(b))+sparse.kron(sparse.eye(a), down)).tocsr()


@lru_cache(maxsize=40)
def _ladder(n, a, b):
    """S+ from the fixed (a,b) basis to (a+1,b-1), with fermionic signs."""
    sources = {u | (v << n): i for i, (u, v) in enumerate(
        (x, y) for x in _strings(n, a) for y in _strings(n, b))}
    targets = {u | (v << n): i for i, (u, v) in enumerate(
        (x, y) for x in _strings(n, a+1) for y in _strings(n, b-1))}
    i, j, vals = [], [], []
    for w, col in sources.items():
        for bit in range(n):
            if not w >> bit & 1 and w >> (n+bit) & 1:
                rest, sign = _remove(w, n+bit)
                dest, s = _remove(rest, bit)
                i.append(targets[dest])
                j.append(col)
                vals.append(sign*s)
    return sparse.csr_matrix((vals, (i, j)), shape=(len(targets), len(sources)))


def _sectors(row, electrons=None, shifted=None, roots=6):
    """Cross-check the action on a dense probe and low roots via another library."""
    from pyscf import fci
    one, eri = arrays(row)
    if shifted is not None:
        one += shifted
    n = len(one)
    ne = electrons or row["active_electrons"]
    a, b = (ne+1)//2, ne//2
    h = _hamiltonian(one, eri, a, b)
    dim = h.shape[0]
    require(dim <= 5000 and sparse.linalg.norm(h-h.T) < 1e-8, "空间过大或矩阵非对称")
    ref = fci.direct_spin1
    h2 = ref.absorb_h1e(one, eri, n, (a, b), .5)
    probe = np.random.default_rng(320).normal(size=dim)
    probe /= np.linalg.norm(probe)
    check = max(abs(h @ probe-ref.contract_2e(h2, probe, n, (a, b)).ravel()))
    require(check < 1e-8, "显式矩阵与 PySCF 的非平凡向量作用不符")
    if dim <= 500:
        val, vec = eigh(h.toarray())
        _, pspace = ref.pspace(one, eri, n, (a, b), np=dim)
        require(abs(np.linalg.eigvalsh(pspace)[0]-val[0]) < 1e-8, "独立 Slater–Condon 基态不符")
    else:
        val, vec = eigsh(h, k=roots, which="SA", tol=1e-12, v0=probe)
    ladder = _ladder(n, a, b)
    start = 0
    # Resolve exact degeneracy by diagonalising S² inside each block.
    while start < len(val):
        stop = np.searchsorted(val, val[start]+1e-10)
        if stop > start+1:
            proj = ladder @ vec[:, start:stop]
            vec[:, start:stop] = vec[:, start:stop] @ eigh(proj.T @ proj)[1]
        start = stop
    ms = (a-b)/2
    s2 = np.sum((ladder @ vec)**2, axis=0)+ms*(ms+1)
    residual = np.linalg.norm(h @ vec[:, :roots]-vec[:, :roots]*val[:roots], axis=0).max()
    require(residual < 1e-8, "本征残差过大")
    energies = val+row["ecore_Ha"]
    result = {"name": row["name"], "dimension": dim, "energy_Ha": energies[0],
              "S2": s2[:roots], "gaps_eV": (val[:roots]-val[0])*EV,
              "max_action_difference_Ha": check, "residual_Ha": residual}
    return result, energies, vec, s2


def _density(a, b, n, count):
    return (_units(n, count) @ (a @ b.T+a.T @ b).ravel()).reshape(n, n)


def _spectrum(row, nroots):
    result, energies, vec, s2 = _sectors(row, roots=max(nroots, 6))
    good = np.flatnonzero(abs(s2) < 1e-7)[:nroots]
    require(len(good) == nroots, "单重态数量不足")
    result["singlet_Ha"] = energies[good]
    if "dipole_au" in row:
        n = len(row["h1"])
        d = math.isqrt(len(vec))
        gs = vec[:, good[0]].reshape(d, d)
        moments = []
        for j in good:
            dm = _density(gs, vec[:, j].reshape(d, d), n, row["active_electrons"]//2)
            dip = np.einsum("xij,ij->x", np.array(row["dipole_au"]), dm)
            if j == good[0]:
                dip += np.array(row["dipole_constant_au"])
            moments.append(dip)
        if not row["name"].startswith("BODIPY-"):
            result["lowest_singlet_mu_au"] = moments[0]
        strength = np.sum(np.square(np.asarray(moments)[1:]), axis=1)
        result["singlet_transition_strength"] = strength
        result["oscillator_strength"] = 2/3*(energies[good[1:]]-energies[good[0]])*strength
    return result
def b01(inputs):
    row = records(inputs)[0]
    result, e, _, s2 = _sectors(row, roots=8)
    require(np.any(abs(s2) < 1e-7) and np.any(abs(s2-2) < 1e-7), "未找到两种自旋")
    result["triplet_minus_singlet_mHa"] = 1000*(min(e[abs(s2-2) < 1e-7])-min(e[abs(s2) < 1e-7]))
    return result


def b08(inputs):
    return [_spectrum(row, 2) for row in records(inputs)]


def b15(inputs):
    # Both sides must be present. Missing 3dhk changes the ligand ranking.
    data = {r["name"]: _spectrum(r, 1) for r in records(inputs)}
    out = []
    for ligand in ("2zfp", "2zgb", "2zc9", "3dux", "3dhk"):
        off, on = (data[ligand+"-"+label] for label in ("vacuum", "original_ESP"))
        change = on["singlet_Ha"][0]-off["singlet_Ha"][0]
        out.append({"ligand": ligand, "ESP_minus_vacuum_Ha": change, "vacuum": off, "ESP": on})
    return out


def b16(inputs):
    data = {row["name"]: _spectrum(row, 1) for row in records(inputs)}
    e = {k: v["singlet_Ha"][0] for k, v in data.items()}
    return {"activation_Ha": e["TS"]-e["4"], "reaction_Ha": e["5"]+e["6"]+e["H2O"]-e["4"],
            "molecules": data}


def b17(inputs):
    rows = []
    for row in records(inputs):
        r, e, vec, _ = _sectors(row)
        occ = np.array([int(w >> 2 & 1) for w in _strings(4, 2)])
        diag = (occ[:, None]+occ).ravel()
        # The doubly occupied frontier determinant is basis vector zero.
        times = np.arange(41)/2
        psi = vec @ (vec[0, :, None]*np.exp(-1j*np.outer(e-e[0], times)))
        probability = abs(psi)**2
        require(max(abs(probability.sum(0)-1)) < 1e-10, "传播丢失概率")
        pop = diag @ probability
        r.update({"LUMO_occupancy": pop, "time_average": np.trapz(pop, times)/20})
        rows.append(r)
    return {"time_step": .5, "rows": rows,
            "resolvable_test_pairs": sum(abs(a["time_average"]-b["time_average"]) > .02
                                        for a, b in combinations(rows[4:], 2))}


def b19(inputs):
    out = []
    for row in records(inputs):
        result, _, _, _ = _sectors(row, roots=2)
        one, eri = arrays(row)
        occ = row["active_electrons"]//2
        sub = eri[:occ, :occ, :occ, :occ]
        hf = (row["ecore_Ha"]+2*np.trace(one[:occ, :occ])
              + 2*np.einsum("iijj->", sub)-np.einsum("ijji->", sub))
        require(abs(hf-row["RHF_Ha"]) < 1e-8, "冻结核常数与 RHF 不符")
        result["correlation_Ha"] = result["energy_Ha"]-hf
        out.append(result)
    return out


def b22(inputs):
    return _spectrum(records(inputs)[0], 3)


def c04(inputs):
    return [_spectrum(row, 4) for row in records(inputs)]


def f12(inputs):
    out = []
    for row in records(inputs):
        r, _, vec, s2 = _sectors(row)
        # Individual coefficients are gauge dependent inside a degenerate shell.
        j = np.flatnonzero(abs(s2) < 1e-7)[0]
        r.update({"HF_determinant_weight": vec[0, j]**2,
                  "best_determinant_weight": max(vec[:, j]**2),
                  "one_minus_top_four_weight": 1-sum(sorted(vec[:, j]**2)[-4:])})
        out.append(r)
    return out


def m01(inputs):
    data = [_spectrum(row, 1) for row in records(inputs)]
    return {"TS_minus_II_mHa": 1000*(data[1]["singlet_Ha"][0]-data[0]["singlet_Ha"][0]),
            "stations": data}


def m02(inputs):
    data = [_spectrum(row, 1) for row in records(inputs)]
    a, b, ts = [v["singlet_Ha"][0] for v in data]
    return {"cycloaddition_barrier_Ha": ts-a-b, "stations": data}


def m03(inputs):
    return [_spectrum(row, 2) for row in records(inputs)]


def m08(inputs):
    rows = []
    for row in records(inputs):
        for field in (0., -.01, .01, -.03, .03):
            # The last two columns carry the same orbitals in both tensors.
            offset = np.zeros(len(row["h1"]))
            offset[-2:] = field/EV, -field/EV
            r, e, _, s2 = _sectors(row, shifted=np.diag(offset), roots=8)
            singlet = e[abs(s2) < 1e-7]
            triplet = e[abs(s2-2) < 1e-7]
            require(len(singlet) >= 2 and len(triplet), "多重态缺失")
            r.update({"opposite_shift_eV": field, "low_singlet_splitting_eV": EV*(singlet[1]-singlet[0]),
                      "singlet_triplet_eV": EV*(singlet[0]-triplet[0])})
            rows.append(r)
    return rows


def m12(inputs):
    row = records(inputs)[0]
    neutral, anion = [_sectors(row, electrons=ne)[0] for ne in (4, 5)]
    return {"neutral": neutral, "anion": anion,
            "anion_minus_neutral_eV": EV*(anion["energy_Ha"]-neutral["energy_Ha"])}


def m15(inputs):
    data = [_spectrum(row, 1) for row in records(inputs)]
    salt, ion, anion = (v["singlet_Ha"][0] for v in data)
    return {"dissociation_Ha": ion+anion-salt, "endpoints": data}


def _paired(row):
    """Seniority-zero: double occupations only. Validate with a full-FCI matvec."""
    from pyscf import fci
    one, eri = arrays(row)
    count, n = row["active_electrons"]//2, len(one)
    strings = _strings(n, count)
    occ = np.array([[(w >> i) & 1 for i in range(n)] for w in strings])
    h = np.diag(2*occ @ one.diagonal() + np.einsum(
        "bi,ij,bj->b", occ, 2*np.einsum("iijj->ij", eri)-np.einsum("ijji->ij", eri), occ))
    for a, b in combinations(range(len(strings)), 2):
        changed = strings[a] ^ strings[b]
        if changed.bit_count() == 2:
            i, j = (k for k in range(n) if changed >> k & 1)
            h[a, b] = h[b, a] = eri[i, j, i, j]
    e, u = eigh(h, subset_by_index=[0, 0])
    # Take the component within the paired subspace. The complementary
    # norm quantifies leakage, not an energy correction.
    h2 = fci.direct_spin1.absorb_h1e(one, eri, n, count*2, .5)
    total = fci.direct_spin1.contract_2e(h2, np.diag(u[:, 0]), n, count*2)
    residual = np.linalg.norm(np.diag(total)-e[0]*u[:, 0])
    require(residual < 1e-8, "配对投影与未投影的哈密顿量作用不符")
    return {"name": row["name"], "paired_dimension": len(h), "paired_Ha": e[0]+row["ecore_Ha"],
            "projected_residual_Ha": residual, "outside_pair_norm_Ha": np.linalg.norm(
                total-np.diag(np.diag(total))), "occupations": 2*(u[:, 0]**2 @ occ)}


def m20(inputs):
    return _paired(records(inputs)[0])


def m21(inputs):
    return [_spectrum(row, 1) for row in records(inputs)]


def m23(inputs):
    return [_spectrum(row, 1) for row in records(inputs)]


def m30(inputs):
    data = []
    for row in records(inputs):
        r = _paired(row)
        if len(row["h1"]) == 6:
            ref = _spectrum(row, 1)["singlet_Ha"][0]
            r["pairing_error_mHa"] = (r["paired_Ha"]-ref)*1e3
        data.append(r)
    return data
