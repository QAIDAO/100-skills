"""Vibrational controls. Model coordinates and energies follow the respective tasks."""
from itertools import product
from functools import lru_cache
import json

import numpy as np
from scipy import sparse
from scipy.linalg import circulant
from scipy.sparse.linalg import eigsh, expm_multiply
from scipy.special import logsumexp, roots_hermite, roots_legendre

from common import require


def coordinate(d):
    lower = np.diag(np.sqrt(np.arange(1, d)/2), -1)
    return lower + lower.T


def f20(_):
    """Parity and mass scaling on a fixed physical grid against oscillator ED."""
    rows = []
    for b in (0., .05, .2):
        for n, extent in ((64, 8), (128, 8), (256, 16)):
            x = np.linspace(-extent, extent, n, endpoint=False)
            k = 2*np.pi*np.fft.fftfreq(n, 2*extent/n)
            kinetic = circulant(np.fft.ifft(k**2/2).real)
            gaps, check, edge, parity = [], [], [], []
            for mass in (1, 2):
                energies, vec = np.linalg.eigh(kinetic/mass + np.diag(.5*x**2 + b*x**4))
                gaps.append(energies[1]-energies[0])
                edge.append((vec[np.abs(x) > .9*extent, :2]**2).sum(axis=0))
                parity.append((vec[:, :2]*vec[-np.arange(n), :2]).sum(axis=0))
                # x = Q / m**(1/4) in the oscillator basis at ω=m**(−1/2).
                anharmonic = np.linalg.matrix_power(coordinate(100), 4)[:96, :96] * b/mass
                energy = np.linalg.eigvalsh(np.diag((np.arange(96)+.5)/np.sqrt(mass)) + anharmonic)
                check.append(energy[1]-energy[0])
            rows.append({"b": b, "points": n, "extent": extent, "gaps_HD": gaps,
                         "ratio_D_over_H": gaps[1]/gaps[0], "oscillator_gaps_HD": check,
                         "edge_weights": edge, "parities": parity})
    return rows


def _quartic_modes(d, frequencies):
    # Form powers BEFORE projecting, to retain virtual paths through n >= d.
    q = coordinate(d+4)
    q2 = (q @ q)[:d, :d]
    q4 = np.linalg.matrix_power(q, 4)[:d, :d]
    h = [np.diag(w*(np.arange(d)+.5)) + 5*q4 for w in frequencies]
    spectrum = []
    for i, j in product((0, 1), repeat=2):
        a, b = slice(i, None, 2), slice(j, None, 2)
        block = (np.kron(h[0][a, a], np.eye(len(h[1][b, b]))) +
                 np.kron(np.eye(len(h[0][a, a])), h[1][b, b]) +
                 2*np.kron(q2[a, a], q2[b, b]))
        spectrum.extend(np.linalg.eigvalsh(block))
    return np.sort(spectrum)


def c17(_):
    """Synthetic frequencies in cm⁻¹. Zero-point energies already occur in H."""
    r = 8.31446261815324e-3  # kJ/(mol K)
    conversion = .0119626565638697  # hcN_A per cm⁻¹ in kJ/mol
    rows = []
    for d in (12, 18, 24, 32, 40, 48, 56, 64):
        e = conversion * np.array([_quartic_modes(d, w) for w in ((40, 85), (32, 95))])
        for temp in (0., 150., 298.15):
            f = e[:, 0] if not temp else -r*temp*logsumexp(-e/(r*temp), axis=1)
            rows.append({"levels_per_mode": d, "T_K": temp, "F_vib_I_II_kJ_per_mol": f,
                         "delta_F_II_minus_I_kJ_per_mol": .30 + f[1] - f[0]})
    return rows


def _kron(*ops):
    out = sparse.csr_matrix([[1.]])
    for op in ops:
        out = sparse.kron(out, op, format="csr")
    return out


def _attempts(p):
    """Independent ideal projections needed to see the ground state at least once."""
    require(0 <= p <= 1 + 1e-10, "重叠模方不在允许范围")
    if p >= .95:
        return 1
    return int(np.ceil(np.log(.05)/np.log1p(-p))) if p else None


def m27(_):
    rows = []
    for cutoff in (4, 6):
        d = cutoff + 1
        ident = sparse.eye(d)
        hopping = -np.roll(np.eye(4), 1, axis=0)
        hopping = hopping + hopping.T
        electronic = _kron(hopping, sparse.eye(d**4))
        number = np.indices((d,)*4).reshape(4, -1)
        h0 = electronic + sparse.diags(np.tile(number.sum(axis=0), 4))
        coupling = sparse.block_diag([
            _kron(*[np.sqrt(2)*coordinate(d) if i == j else ident for j in range(4)])
            for i in range(4)
        ], format="csr")
        defect = sparse.diags(np.repeat([1., 0., 0., 0.], d**4))
        for v, g in product((0., .5), (0., .5, 1., 1.5)):
            h = h0 + g*coupling - v*defect
            energy, state = eigsh(h, k=1, which="SA", v0=np.random.default_rng(7).normal(size=h.shape[0]),
                                  tol=1e-12)
            psi = state[:, 0]
            prob = psi.reshape(4, -1)**2
            # Uniform electron amplitudes in BOTH trials. Only the phonon
            # state changes. The displaced oscillator is projected onto the
            # same space as the reference, without variational refitting.
            coherent = np.cumprod(np.r_[np.exp(-.5*g*g), -g/np.sqrt(np.arange(1, d))])
            displaced = np.zeros_like(prob)
            for i in range(4):
                displaced[i, np.arange(d)*d**(3-i)] = .5*coherent
            norm = np.linalg.norm(displaced)
            p0 = abs(psi.reshape(4, -1)[:, 0].sum()/2)**2
            p1 = abs(psi @ displaced.ravel()/norm)**2
            rows.append({"max_phonons_per_site": cutoff, "V_over_t": v, "g_over_t": g,
                         "E_over_t": energy[0], "sites": prob.sum(axis=1),
                         "density_displacement": psi @ (coupling @ psi),
                         "bare_overlap_squared": p0, "displaced_overlap_squared": p1,
                         "ideal_attempts_95_bare_displaced": [_attempts(p0), _attempts(p1)],
                         "displaced_weight_outside_basis": max(0., 1-norm**2),
                         "any_edge_weight": prob[:, number.max(axis=0) == cutoff].sum(),
                         "residual": np.linalg.norm(h @ psi - energy[0]*psi)})
    return rows


@lru_cache(maxsize=None)
def _window(d, lo, hi):
    """Integrate products of normalized oscillator functions, not point indicators."""
    x, w = roots_legendre(180)
    x = lo + (hi-lo)*(x+1)/2
    phi = np.zeros((d, len(x)))
    phi[0] = np.exp(-x*x/2)/np.pi**.25
    phi[1] = np.sqrt(2)*x*phi[0]
    for j in range(2, d):
        phi[j] = np.sqrt(2/j)*x*phi[j-1] - np.sqrt((j-1)/j)*phi[j-2]
    return (phi*w) @ phi.T * (hi-lo)/2


def _packet(d, alpha, z, x, y, dt, steps, signs, narrow):
    q, eye = coordinate(d), sparse.eye(d)
    sx = np.array([[0., 1.], [1., 0.]])
    sz = np.diag([1., -1.])
    sy = np.array([[0., -1j], [1j, 0.]])
    n = np.arange(d)
    h0 = sparse.diags(np.tile(np.add.outer(n, n).ravel()+1., 2))
    h = h0 + _kron(z*sz, q, eye) + _kron(x*sx, eye, q) + _kron(y*sy, eye, eye)
    coefficients = np.cumprod(np.r_[np.exp(-abs(alpha)**2/2), alpha/np.sqrt(n[1:])])
    initial = np.zeros((2, d, d, len(signs)), dtype=complex)
    for j, sign in enumerate(signs):
        initial[int(sign < 0), :, 0, j] = coefficients/np.linalg.norm(coefficients)
    path = expm_multiply(-1j*h, initial.reshape(2*d*d, -1), start=0., stop=steps*dt, num=steps+1)
    first = _window(d, 0., 18.)
    second = _window(d, -.25, .25) if narrow else np.eye(d)
    for j, sign in enumerate(signs):
        for k, state in enumerate(path):
            psi = state[:, j].reshape(2, d, d)
            density = abs(psi)**2
            pops = density.sum(axis=(1, 2))
            require(abs(sum(pops)-1) < 1e-9, "波函数范数偏离 1")
            obs = np.einsum("ijk,ijk->i", psi.conj(), first @ psi @ second.T).real
            yield {"d": d, "initial_Z": sign, "step": k, "time": k*dt, "ZQ": z, "XQ": x, "Y": y,
                   "populations_plus_minus": pops, "window_plus_minus": obs,
                   "window": obs.sum(), "last_two_levels_weight": 1-density[:, :-2, :-2].sum()}


def f07(_):
    return [row for d, y in product((32, 40), (0., .2))
            for row in _packet(d, -1.5/np.sqrt(2), 1.5, 1.5, y, np.pi/2, 8, (1, -1), True)
            if row["step"] not in (5, 7)]


def b29(_):
    return [row for d, x, z in product((28, 36), (.3, .2, .4), (1., 1.01))
            for row in _packet(d, (-2+1j)/np.sqrt(2), z, x, 0., 2., 3, (-1,), False)]


def _hermite(x, n):
    """H_j(x)/sqrt(2^j j!), excluding the common Gaussian envelope."""
    polynomials = [np.ones_like(x)]
    if n > 1:
        polynomials.append(np.sqrt(2)*x)
    for j in range(2, n):
        polynomials.append(np.sqrt(2/j)*x*polynomials[-1] - np.sqrt((j-1)/j)*polynomials[-2])
    return np.array(polynomials)


def _vibronic_probabilities(mol, model, dim, order):
    """Integrate two-mode overlaps on R² after completing the square analytically."""
    theta = mol["theta_rad"] if model == "full" else 0.
    c, s = np.cos(theta), np.sin(theta)
    transform = np.array([[c, -s], [s, c]])
    if model != "displacement":
        transform = (np.diag(np.exp(mol["zeta_prime"])) @ transform
                     @ np.diag(np.exp(-np.array(mol["zeta"]))))
    inverse = np.linalg.inv(transform)
    shift = np.sqrt(2)*np.array(mol["alpha"])
    metric = inverse.T @ inverse
    covariance = np.linalg.inv(np.eye(2) + metric)
    mean = covariance @ metric @ shift
    prefactor = (2*np.sqrt(np.linalg.det(covariance)/np.linalg.det(transform))
                 * np.exp(-.5*(mean @ mean + np.linalg.norm(inverse @ (mean-shift))**2)))
    nodes, weights = roots_hermite(order)
    grid = np.array(np.meshgrid(nodes, nodes, indexing="ij")).reshape(2, -1)
    q = mean[:, None] + np.sqrt(2)*np.linalg.cholesky(covariance) @ grid
    qi = inverse @ (q-shift[:, None])
    weight = np.outer(weights, weights).ravel() * (prefactor/np.pi)
    a, b = (_hermite(x, dim) for x in q)
    h, k = (_hermite(x, m+1) for x, m in zip(qi, np.max(mol["initial_fock"], axis=0)))
    return [((a * (weight*h[i]*k[j])) @ b.T)**2 for i, j in mol["initial_fock"]]


def _spectrum(prob, bins):
    weights = np.bincount((bins - bins.min()).ravel(), weights=prob.ravel())
    lost = 1 - np.sum(weights)
    require(-1e-11 <= lost <= 1e-7, "振动 Fock 空间截断未收敛")
    return np.append(weights, max(0., lost))


def f10(inputs):
    """Compare the actual initial Fock states. Only vacuum + displacement is Poisson."""
    data = json.loads(inputs["F10-modes.json"])
    dim = 40
    n = np.indices((dim, dim)).reshape((2, -1))
    rows = []
    for mol in data["molecules"]:
        # Use integral hundredths of cm^-1 to keep lines on bin boundaries stable.
        freq, final = (np.rint(np.array(mol[k])*100).astype(int) for k in ("nu_cm1", "nu_prime_cm1"))
        models = {t: _vibronic_probabilities(mol, t, dim, 48)
                  for t in ("full", "parallel", "displacement")}
        refined = _vibronic_probabilities(mol, "full", dim, 64)
        for i, initial in enumerate(mol["initial_fock"]):
            error = np.max(abs(models["full"][i] - refined[i]))
            require(error < 1e-10, "谐振重叠积分不稳定")
            bins = (final @ n - freq @ initial) // 10000
            target = _spectrum(refined[i], bins)
            weak = (target[:-1] >= .001) & (target[:-1] <= .01)
            row = {"molecule": mol["name"], "initial": initial, "weak_bins": int(sum(weak)),
                   "full_omitted": target[-1], "max_quadrature_change": error,
                   "negative_shift_mass": np.sum(refined[i].ravel()[bins < 0])}
            for model in ("parallel", "displacement"):
                estimate = _spectrum(models[model][i], bins)
                ratio = estimate[:-1][weak] / target[:-1][weak]
                recovered = np.sum((ratio >= .5) & (ratio <= 2.))
                spurious = np.sum((~weak) & (estimate[:-1] >= .001) & (estimate[:-1] <= .01))
                row[model] = {"spectrum_TV": .5*np.sum(abs(target-estimate)), "omitted": estimate[-1],
                              "recalled": recovered, "recall": recovered/len(ratio) if len(ratio) else None,
                              "spurious_weak_bins": spurious}
            rows.append(row)
    return rows
