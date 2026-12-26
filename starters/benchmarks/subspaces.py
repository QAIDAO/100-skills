"""Frozen orbitals, nested subspaces, and solver-versus-selection diagnostics."""
import json

import numpy as np
from scipy.linalg import block_diag, eigh

from active import _hamiltonian, _strings, arrays, records
from common import require
from model_checks import _singlet


def _canonical_frame(mat):
    """Large occupation defect first, resolve ties by projected input axes."""
    vals, v = eigh(-mat)
    vectors = []
    cut = []
    start = 0
    while start < len(vals):
        stop = np.searchsorted(vals, vals[start]+1e-9)
        block = v[:, start:stop]
        projector = block @ block.T
        for _ in range(stop-start):
            norm = np.diag(projector)
            j = np.flatnonzero(norm >= norm.max()-1e-10)[0]
            w = projector[:, j]/np.sqrt(norm[j])
            vectors.append(w)
            projector -= np.outer(w, w)
            if len(vectors) < stop:
                cut.append(len(vectors))
        start = stop
    u = np.array(vectors).T
    require(np.max(abs(u.T @ u-np.eye(len(vals)))) < 1e-9, "简并基未正交")
    return u, cut


def _orbitals(h, g):
    # Closed-shell MP2 density in the fixed 8e8o parent, not in the full AO space.
    f = h+2*np.einsum("pqii->pq", g[:, :, :4, :4])-np.einsum("piiq->pq", g[:, :4, :4, :])
    eps = f.diagonal()
    require(np.max(abs(f-np.diag(eps))) < 2e-5 and eps[4]-eps[3] > 1e-4,
            "母空间须来自有隙的 RHF 正则轨道")
    d = eps[:4, None]-eps[None, 4:]
    t = g[:4, 4:, :4, 4:].transpose(0, 2, 1, 3)/(d[:, None, :, None]+d[None, :, None, :])
    anti = 2*t-t.swapaxes(2, 3)
    holes = 2*np.einsum("kiab,kjab->ij", t, anti)
    particles = 2*np.einsum("ijca,ijcb->ab", t, anti)
    require(abs(np.trace(holes)-np.trace(particles)) < 1e-11, "MP2 粒子数改变")
    return {"frontier": (np.diag(eps[:4]), -np.diag(eps[4:])),
            "MP2": (holes, particles)}


def _freeze(h, g, core, n):
    # Occupied and virtual blocks are each ordered from most to least relevant.
    frozen = slice(n, 4)
    active = list(range(n))+list(range(4, 4+n))
    v = g[frozen, frozen, frozen, frozen]
    const = core+2*np.trace(h[frozen, frozen])+2*np.einsum("iijj", v)-np.einsum("ijji", v)
    one = h+2*np.einsum("pqii->pq", g[:, :, frozen, frozen])
    one -= np.einsum("piiq->pq", g[:, frozen, frozen, :])
    return one[np.ix_(active, active)], g[np.ix_(active, active, active, active)], const


def selection(inputs, reference):
    rows = []
    for row, ref in zip(records(inputs), reference, strict=True):
        h, g = arrays(row)
        require(row["name"] == ref["name"] and ref["S2"][0] < 1e-8, "母空间基态未确认")
        out = {"name": row["name"], "correlation_mHa": 1e3*ref["correlation_Ha"]}
        for method, (a, b) in _orbitals(h, g).items():
            occ, cut_a = _canonical_frame(a)
            virt, cut_b = _canonical_frame(b)
            u = block_diag(occ, virt)
            h1 = u.T @ h @ u
            h2 = np.einsum("ijkl,ip,jq,kr,ls->pqrs", g, u, u, u, u, optimize=True)
            seq = []
            for n in (2, 3, 4):
                one, two, core = _freeze(h1, h2, row["ecore_Ha"], n)
                sub = two[:n, :n, :n, :n]
                mean = core+2*np.trace(one[:n, :n])+2*np.einsum("iijj", sub)-np.einsum("ijji", sub)
                require(abs(mean-row["RHF_Ha"]) < 1e-8, "冻结后 RHF 不守恒")
                r = _singlet(one, two, core, n*2)
                delta = 1e3*(r["total_Ha"]-ref["energy_Ha"])
                require(delta >= -1e-6 and (not seq or delta <= seq[-1]["loss_mHa"]+1e-6)
                        and (n < 4 or abs(delta) < 1e-6), "嵌套或基不变性检验失败")
                seq.append(dict(orbitals=n*2, loss_mHa=delta, cuts_tie=n in cut_a+cut_b,
                                correlation_mHa=delta+out["correlation_mHa"]))
            out[method] = seq
        denom = out["frontier"][1]["loss_mHa"]
        out["relative_reduction"] = 1-out["MP2"][1]["loss_mHa"]/denom if denom > 1e-7 else None
        rows.append(out)
    # One circuit per fragment and iteration is a stated accounting convention.
    # The last two configurations are upper bounds ("within four iterations").
    return dict(fragment_qubits=2*(4+4), shot_bounds=[11*a*b for a, b in
                ((500, 6), (1000, 11), (5000, 4), (10000, 4))], comparison=rows)


def corrections(inputs, reference):
    # Project the central two orbitals within the four-orbital determinant space.
    words = _strings(4, 2)
    inside = np.array([(a & 9) == (b & 9) == 1 for a in words for b in words])
    require(inside.sum() == 4, "低阶活性空间不符")
    states = {}
    for row in json.loads(inputs["B16.json"])["larger_space"]:
        matrix = _hamiltonian(*arrays(row), 2, 2).toarray()
        name = row["name"]
        e, v = eigh(matrix[np.ix_(inside, inside)])
        e0 = e[0]+row["ecore_Ha"]
        err = abs(e0-reference["molecules"][name]["singlet_Ha"][0])
        require(err < 1e-6, "回缩后能量不符")
        coupling = matrix[np.ix_(~inside, inside)] @ v[:, 0]
        denom = matrix[np.ix_(~inside, ~inside)]-np.eye(32)*e[0]
        gap = np.linalg.eigvalsh(denom).min()
        require(gap > 1e-6, "出现近零或负分母，不能使用二阶展开")
        # The perturbers here are external determinants, not a contracted RDM basis.
        diag = -(coupling**2 @ (1/np.diag(denom)))
        coupled = -coupling @ np.linalg.solve(denom, coupling)
        exact = _singlet(*arrays(row), row["ecore_Ha"], 4)["total_Ha"]
        require(abs(eigh(matrix, eigvals_only=True)[0]+row["ecore_Ha"]-exact) < 1e-8,
                "全组态基态复核失败")
        states[name] = dict(nested_error_Ha=err, denominator_gap_Ha=gap,
                            values_Ha=np.array([e0, e0+diag, e0+coupled, exact]))
    e = {key: item["values_Ha"] for key, item in states.items()}
    barrier = (e["TS"]-e["4"])*627.509474
    reaction = (e["5"]+e["6"]+e["H2O"]-e["4"])*627.509474
    return dict(states=states, order=["2e2o", "diagonal", "coupled", "4e4o"],
                barrier_kcal_mol=barrier, reaction_kcal_mol=reaction,
                barrier_bias=barrier[:-1]-barrier[-1], reaction_bias=reaction[:-1]-reaction[-1])
