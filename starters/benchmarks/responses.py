"""Spectral functions, finite-mode controls and classical discretisation references."""
import json
from itertools import product

import numpy as np
from scipy import sparse
from scipy.linalg import eigh, expm
from scipy.sparse.linalg import eigsh

from active import _remove, _strings, _units
from common import require


def _lanczos(h, source, limit):
    """Full reorthogonalisation. Zero-norm probes have no spectral measure."""
    weight = np.linalg.norm(source)**2
    if weight < 1e-20:
        return np.empty(0), np.empty(0)
    q = np.zeros((len(source), limit))
    t = np.zeros((limit, limit))
    q[:, 0] = source/np.sqrt(weight)
    for i in range(limit):
        z = h @ q[:, i]
        t[i, i] = q[:, i] @ z
        if i == limit-1:
            break
        for _ in range(2):
            z -= q[:, :i+1] @ (q[:, :i+1].T @ z)
        beta = np.linalg.norm(z)
        if beta < 1e-12:
            break
        t[i+1, i] = t[i, i+1] = beta
        q[:, i+1] = z/beta
    values, vec = eigh(t[:i+1, :i+1])
    return values, weight*vec[0]**2


def _sectors(one, u):
    n = len(one)
    def sector(na, nb):
        def parts(count):
            s = _strings(n, count)
            values = one.ravel() @ _units(n, count)
            return sparse.csr_matrix(values.reshape(len(s), len(s))), np.array(s) & 1
        ha, up = parts(na)
        hb, dn = parts(nb)
        return (sparse.kron(ha, sparse.eye(len(dn))) + sparse.kron(sparse.eye(len(up)), hb)
                + sparse.diags(u*np.kron(up, dn))).tocsr()

    return sector


def _impurity(one, u, a, b, grid):
    n = len(one)
    sector = _sectors(one, u)
    h = sector(a, b)
    val, vec = eigsh(h, k=1, which="SA", v0=np.random.default_rng(91).normal(size=h.shape[0]),
                     tol=1e-13)
    e0, gs = val[0], vec[:, 0]
    require(np.linalg.norm(h @ gs-e0*gs) < 1e-8, "杂质基态残差过大")
    rows = []
    for spin in (0, 1):
        for sign in (1, -1):
            new = [a, b]
            new[spin] += sign
            response = sector(*new)
            target = {x: i for i, x in enumerate(product(*[_strings(n, c) for c in new]))}
            probe = np.zeros(len(target))
            for coef, pair in zip(gs, product(_strings(n, a), _strings(n, b))):
                if (pair[spin] & 1) == (sign == -1):
                    out = list(pair)
                    out[spin] ^= 1
                    probe[target[tuple(out)]] = coef*(-1 if spin and a % 2 else 1)
            spectra = []
            for limit in (36, 72):
                e, w = _lanczos(response, probe, limit)
                centers = (e-e0)*sign
                spec = (w @ (.1/np.pi/((grid[None, :]-centers[:, None])**2+.01)))
                spectra.append(spec)
                exact_moment = sign*probe @ (response @ probe-e0*probe)
                require(abs(w.sum()-probe @ probe) < 1e-9 and abs(w @ centers-exact_moment) < 1e-8,
                        "谱权或一阶矩不符")
            rows.append({"spin": ["up", "down"][spin], "delta_particles": sign, "weight": w.sum(),
                         "first_moment": exact_moment, "finite_area": np.trapz(spec, grid),
                         "L1_change_36_to_72": np.trapz(abs(spectra[0]-spec), grid),
                         "dominant_peak": grid[spec.argmax()] if w.size else None})
        require(abs(sum(x["weight"] for x in rows[-2:])-1) < 1e-9, "加减粒子谱不完备")
    return {"n_up": a, "n_down": b, "dimension": len(gs), "ground_energy": e0, "branches": rows}


def f11(inputs):
    row = json.loads(next(iter(inputs.values())))["records"][0]
    h = np.diag(row["epsilon_eV"])
    h[0, 1:] = h[1:, 0] = row["V_eV"]
    return _impurity(h, row["U_eV"], 3, 2, np.linspace(-10, 15, 501))


def f15(inputs):
    row = json.loads(next(iter(inputs.values())))["records"][0]
    h = -np.diag(row["t"], 1)-np.diag(row["t"], -1)
    h[0, 0] = row["epsilon"]
    return _impurity(h, row["U"], 4, 4, np.linspace(-10, 10, 1001))


def m14(inputs):
    """One total phonon, no independent-mode or bath approximation beyond projection."""
    row = json.loads(next(iter(inputs.values())))["records"][0]
    w, k, v = (np.asarray(row[name]) for name in ("omega", "kappa", "electronic"))
    require(k.shape == (246, 4) and np.all(w > 0), "振动表不全")
    times = np.linspace(0, 30, 151)
    scores = np.linalg.norm(k, axis=1)
    output = []
    for count in (246, 16, 32, 64):
        for weighting in (["all"] if count == 246 else ["coupling", "relaxation"]):
            order = np.argsort(-(scores**2/w if weighting == "relaxation" else scores), kind="stable")[:count]
            dim = count+1
            h = np.kron(v, np.eye(dim))
            for i in range(4):
                block = h[dim*i:dim*(i+1), dim*i:dim*(i+1)]
                block[0, 1:] = block[1:, 0] = k[order, i]/np.sqrt(2)
                block[1:, 1:] += np.diag(w[order])
            e, u = eigh(h)
            psi = u @ (u[0, :, None]*np.exp(-1j*np.outer(e-e[0], times/.6582119569509066)))
            p = np.sum(abs(psi.reshape(4, dim, -1))**2, axis=1)
            require(max(abs(p.sum(axis=0)-1)) < 1e-9, "单声子投影丢失概率")
            if count == 246:
                reference = p
            output.append({"selection": weighting, "modes": count,
                           "excitation_edge_max": max(1-np.sum(abs(psi[::dim])**2, axis=0)),
                           "mean_first_state": np.trapz(p[0], times)/30,
                           "holdout_max_drift": np.max(abs(p-reference)[:, times > 10]),
                           "at_30_fs": p[:, -1]})
    return output


def m18(_):
    out = []
    for r, s in [(1.35, .82), (28.78, .141)]:
        for n in (8, 15):
            rate = np.array([[1, 1/r], [1/s, 1]])/2
            g = np.zeros((n, n))
            for j in range(n):
                row = rate[1-j % 2]
                g[j, j] = -sum(row)
                for i in (0, 1):
                    child = 2*j+1+i
                    if child < n:
                        g[child, j] = row[i]
            initial = np.eye(n)[0]
            reference = expm(5*g) @ initial
            require(max(g.sum(0)) <= 1e-14 and min(reference) >= 0., "外流或浓度错误")
            for steps in (100, 200, 400):
                lhs = np.eye(n)-5*g/steps
                inverse = np.linalg.inv(lhs)
                v, x = initial.copy(), initial.copy()
                error = 0.
                for _ in range(steps):
                    v = inverse @ v
                    # Forward recurrence from each parent, no inverse.
                    for i in range(n):
                        if i:
                            parent = (i-1)//2
                            x[i] += 5/steps*rate[1-parent % 2, (i-1) % 2]*x[parent]
                        x[i] /= lhs[i, i]
                    error = max(error, np.linalg.norm(v-x))
                require(error < 1e-10, "隐式 Euler 递推不符")
                def homo(y):
                    return (y[3]+y[6])/sum(y[3:7]) if sum(y[3:7]) > 1e-14 else None
                out.append({"ratios": [r, s], "size": n, "steps": steps, "lost": 1-sum(x),
                            "homo_dimer_fraction": homo(x), "exact_fraction": homo(reference),
                            "max_solver_difference": error, "discretisation_l2": np.linalg.norm(x-reference)})
    return out


def m22(inputs):
    rows = []
    for row in json.loads(next(iter(inputs.values())))["records"]:
        he, dip, d2 = (np.array(row[i]) for i in ("he", "dipole", "D2"))
        for lam in (0., .1):
            for top in (1, 3, 5, 7):
                n = top+1
                a = np.diag(np.sqrt(np.arange(1, n)), 1)
                x = a+a.T
                h = (np.kron(he+lam**2*d2/2, np.eye(n)) + np.kron(np.eye(3), a.T @ a)
                     - lam/np.sqrt(2)*np.kron(dip, x))
                e, c = eigh(h)
                if not lam:
                    ref = np.sort((np.linalg.eigvalsh(he)[:, None]+np.arange(n)).ravel())
                    require(abs(ref-e).max() < 1e-9, "解耦极限失败")
                pop = np.sum(c[:, :3].reshape(3, n, 3)**2, axis=0)
                rows.append({"R_A": row["R_A"], "lambda": lam, "max_photons": top,
                             "first_three_Ha": e[:3], "gap_21_Ha": e[2]-e[1],
                             "n": np.arange(n) @ pop, "edge": pop[-1]})
    return rows
def selection(inputs, reference):
    """Exact physical-chain determinants, no sample recovery or HF rotation."""
    # SI Table S2, R=2 Å. Ext-SQD before / after the 1e-3 seed weight cutoff.
    published = {"N2": (13690000, 3385600, .0320, 1.289),
                 "CN": (7861464, 2256188, .0130, 1.778)}
    ratios = {name: {"retained": dx/d0, "max_error_ratio": ex/e0}
              for name, (d0, dx, e0, ex) in published.items()}
    row = json.loads(next(iter(inputs.values())))["records"][0]
    one = -np.diag(row["t"], 1)-np.diag(row["t"], -1)
    one[0, 0] = row["epsilon"]
    sector = _sectors(one, row["U"])
    h = sector(4, 4)
    v = np.random.default_rng(91).normal(size=h.shape[0])
    e, u = eigsh(h, k=1, which="SA", v0=v, tol=1e-13)
    require(abs(e[0]-reference["ground_energy"]) < 1e-8, "基态不符")
    src = u[:, 0].reshape(70, 70)
    target = sector(5, 4)
    response = np.zeros((56, 70))
    labels = {x: i for i, x in enumerate(_strings(8, 5))}
    for i, string in enumerate(_strings(8, 4)):
        if not string & 1:
            response[labels[string+1]] = src[i]
    probe = response.ravel()
    weights = []
    x = probe/np.linalg.norm(probe)
    for _ in range(8):
        weights.append(x)
        y = target @ x
        q = np.column_stack(weights)
        for _ in range(2):
            y -= q @ (q.T @ y)
        require(np.linalg.norm(y) > 1e-10, "Krylov 空间提前闭合")
        x = y/np.linalg.norm(y)
    require(abs(q.T @ q-np.eye(8)).max() < 1e-8, "Krylov 向量失正交")
    grid = np.linspace(-10, 10, 1001)

    def measure(idx):
        sub = target[idx, :][:, idx]
        levels, wt = _lanczos(sub, probe[idx], 72)
        centers = levels-e[0]
        return wt.sum(), wt @ centers, wt @ (.1/np.pi/((grid[None, :]-centers[:, None])**2+.01))

    norm, first, ref = measure(np.arange(len(probe)))
    branch = reference["branches"][0]
    require(abs(norm-branch["weight"]) < 1e-9 and abs(first-branch["first_moment"]) < 1e-8,
            "未压缩谱权或第一矩不符")
    samples = {}
    for label, score in (("initial", q[:, 0]**2), ("response", np.mean(q**2, axis=1))):
        order = np.argsort(-np.round(score, 13), kind="stable")
        results = []
        for percent in (10, 25, 50, 100):
            idx = np.sort(order[:len(probe)*percent//100])
            mass, moment, curve = measure(idx)
            results.append(dict(retained=percent, lost_weight=norm-mass,
                                moment_bias=moment-first, L1=np.trapz(abs(curve-ref), grid)))
        require(results[-1]["L1"] < 1e-8, "恢复全空间不符")
        samples[label] = results
    return dict(table_S2=ratios, dimension=len(probe), **samples)
