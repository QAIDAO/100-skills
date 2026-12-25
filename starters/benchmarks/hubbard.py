"""Spinful Hubbard and Anderson exact controls in (N_up, N_down) sectors.

All up-spin orbitals precede all down-spin orbitals. Only up-spin creation
operators are required since the ensemble or ground state is spin symmetric.
"""
from functools import lru_cache
from itertools import combinations, product

import numpy as np

from common import require


@lru_cache(maxsize=None)
def _occupations(size, n):
    rows = list(combinations(range(size), n))
    return np.array([[int(i in occupied) for i in range(size)] for occupied in rows])


@lru_cache(maxsize=None)
def _create(size, n, site):
    left, right = _occupations(size, n), _occupations(size, n+1)
    lookup = {tuple(occ): i for i, occ in enumerate(right)}
    c = np.zeros((len(right), len(left)))
    for j, state in enumerate(left):
        if state[site] == 0:
            target = state.copy()
            target[site] = 1
            c[lookup[tuple(target)], j] = (-1)**int(sum(state[:site]))
    return c


def _sector(orbital, interaction, up, down, offset=0.):
    size = len(orbital)

    def one_body(n):
        if n == 0:
            return np.zeros((1, 1))
        c = [_create(size, n-1, i) for i in range(size)]
        return sum(orbital[i, j] * (c[i] @ c[j].T) for i, j in zip(*np.nonzero(orbital)))

    u, d = _occupations(size, up), _occupations(size, down)
    h = np.kron(one_body(up), np.eye(len(d))) + np.kron(np.eye(len(u)), one_body(down))
    h.flat[::len(h)+1] += ((u*interaction) @ d.T).ravel() + offset
    return np.linalg.eigh(h)


def _square(width):
    xy = np.array(list(product(range(2), range(width))))
    distance = abs(xy[:, None, :] - xy[None, :, :]).sum(axis=2)
    return -(distance == 1).astype(float), (-1)**xy.sum(axis=1)


def f01(_):
    rows = []
    for width, repulsion in product((2, 3), (0, 4, 8)):
        orbital, staggered = _square(width)
        size = 2*width
        e, states = _sector(orbital, repulsion, width, width)
        subspace = states[:, e < e[0]+1e-9]
        weight = np.mean(subspace**2, axis=1)
        occ = _occupations(size, width)
        sz = ((occ[:, None, :] - occ[None, :, :])/2).reshape(-1, size)
        corr = sz.T @ (weight[:, None]*sz)
        require(abs(corr.sum()) < 1e-10, "总自旋 z 分量错误")
        double = weight @ (occ @ occ.T).ravel()/size
        require(abs(np.trace(corr)/size - .25*(1 - 2*double)) < 1e-10, "局域矩不一致")
        rows.append({"width": width, "U": repulsion, "E0": e[0],
                     "degeneracy": subspace.shape[1], "double_occupancy": double,
                     "S_pi": staggered @ corr @ staggered/size, "nn_zz": corr[orbital < 0].mean(),
                     "corr": corr})
    return rows


def _lorentz_window(omega, halfwidth, eta):
    return (np.arctan((halfwidth-omega)/eta) + np.arctan((halfwidth+omega)/eta))/np.pi


def _lines(orbital, repulsion):
    """Spin-up spectra averaged over sites, with all thermal spin sectors."""
    size = len(orbital)
    energies, numbers, lines = [], [], []
    # Pair only adjacent up-number sectors, for the same down number.
    start = 0
    for down in range(size+1):
        count = len(_occupations(size, down))
        previous = None
        for up in range(size+1):
            e, vec = _sector(orbital, repulsion, up, down)
            energies.extend(e)
            numbers.extend([up+down]*len(e))
            if previous is not None:
                last, basis = previous
                intensity = np.zeros((len(e), len(last)))
                for site in range(size):
                    c = _create(size, up-1, site)
                    # Apply c† on the up basis, leaving each down determinant intact.
                    target = c @ basis.reshape(len(c.T), -1)
                    intensity += (vec.T @ target.reshape(len(e), -1))**2/size
                i, j = np.where(intensity > 1e-22)
                lines.append((start+i, start-len(last)+j, intensity[i, j]))
            previous = e, vec
            start += len(e)
    final, initial, strength = (np.concatenate(col) for col in zip(*lines))
    return np.array(energies), np.array(numbers), final, initial, strength


def f02(_):
    orbital, _ = _square(3)
    e, n, final, initial, strength = _lines(orbital, 6.)
    require(len(e) == 4**6, "热扇区遗漏")
    rows = []
    for temp, mu in product((.5, .25), np.arange(0., 3.01, .25)):
        grand = e - mu*n
        p = np.exp(-(grand-grand.min())/temp)
        p /= p.sum()
        mean = p @ n
        kappa = p @ ((n-mean)**2)/(6*temp)
        weights = strength * (p[initial] + p[final])
        omega = grand[final] - grand[initial]
        require(abs(weights.sum()-1) < 1e-9, "谱权不守恒")
        rows.append({"T": temp, "mu": mu, "density": mean/6, "kappa": kappa, "m0": weights.sum(),
                     "spectral_weights": {str(eta): weights @ _lorentz_window(omega, .5, eta)
                                          for eta in (.075, .15, .3)}})
    return rows


def _anderson(u, bath, v):
    size = 1 + len(bath)
    m = size//2
    orbital = np.diag([-.5*u, *bath])
    orbital[1:, 0] = orbital[0, 1:] = v
    interaction = np.zeros(size)
    interaction[0] = u
    e, vec = _sector(orbital, interaction, m, m, u/4)
    require(e[1]-e[0] > 1e-9, "非简并基态条件不满足")
    gs = vec[:, 0].reshape(len(_occupations(size, m)), -1)
    poles, weights = [], []
    for sign in (-1, 1):
        c = _create(size, m, 0) if sign == 1 else _create(size, m-1, 0).T
        levels, states = _sector(orbital, interaction, m+sign, m, u/4)
        poles.extend(sign*(levels-e[0]))
        weights.extend((states.T @ (c @ gs).ravel())**2)
    order = np.argsort(poles)
    return e[0], np.array(poles)[order], np.array(weights)[order]


def f13(_):
    rows = []
    for u, v in product((2., 4., 5.5, 5.9, 6., 6.1, 7.), (.2, 1.)):
        _, poles, weights = _anderson(u, [0.], v)
        # G(z) = −m_−2 z − m_−4 z³ + ... . The 1/z term in Σ must cancel.
        m2, m4 = weights @ poles**-2, weights @ poles**-4
        require(abs(1/m2-v*v) < 1e-10, "杂化奇点未抵消")
        rows.append({"U": u, "V": v, "Z_from_poles": m2*m2/m4,
                     "Z_analytic": 36*v**2/(36*v**2 + u**2),
                     "Z_stable_fixed_point": max(0., 1-(u/6)**2)})
    return rows


def f14(_):
    rows = []
    for n in (1, 3, 5):
        bath = np.arange(n, dtype=float) - n//2
        e, poles, weights = _anderson(4., bath, 1/np.sqrt(n))
        active = weights > 1e-12
        rows.append({"bath_sites": n, "E0": e, "moments": [weights @ poles**k for k in range(3)],
                     "window_weight": weights @ _lorentz_window(poles, .25, .1),
                     "poles": poles[active], "weights": weights[active],
                     "omitted_weight": weights[~active].sum()})
    return rows
