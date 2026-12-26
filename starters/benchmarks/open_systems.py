"""Markov controls, memory kernels and optical response.

Density operators use row-major vectorization, including non-Hermitian
operators between laser pulses. Optical readouts are bilinear traces.
"""
from itertools import product
import json

import numpy as np
from scipy import sparse
from scipy.linalg import expm
from scipy.sparse.linalg import expm_multiply
from scipy.special import eval_genlaguerre, gammaln

from common import require

HBAR = .6582119569  # eV fs


def _generator(h, jumps):
    ident = sparse.eye(len(h))
    liouv = -1j*(sparse.kron(h, ident) - sparse.kron(ident, h.T))
    for a in jumps:
        b = a.conj().T @ a
        liouv += sparse.kron(a, a.conj()) - .5*(sparse.kron(b, ident) + sparse.kron(ident, b.T))
    return liouv.tocsr()


def _site_hamiltonian():
    # Starter Eq. S97, with a scalar shift. Times in ms, rates in ms⁻¹.
    h = 2*np.pi*(np.array([[650, 6.304, .8059, .237], [6.304, 645, 6.595, .8059],
                          [.8059, 6.595, 615, 6.304], [.237, .8059, 6.304, 610]]) - 630*np.eye(4))
    return h


def b14(_):
    h = _site_hamiltonian()
    sites = [np.diag(x) for x in np.eye(4)]
    rows = []
    for rate in (0., .1, 5.):
        gen = _generator(h, [np.sqrt(rate)*n for n in sites])
        pulse = expm(.1*gen.toarray())
        state = np.stack([n.ravel() for n in sites[:2]], axis=1)
        distance, pop = [], []
        for step in range(121):
            a, b = state.T.reshape(2, 4, 4)
            require(max(abs(a.trace()-1), abs(b.trace()-1)) < 1e-10, "初态对迹不守恒")
            distance.append(.5*sum(abs(np.linalg.eigvalsh(a-b))))
            pop.append(a[3, 3].real)
            state = pulse @ state
        rows.append({"site_dephasing_per_ms": rate, "grid_step_ms": .1, "distance": distance,
                     "positive_variation": np.maximum(0, np.diff(distance)).sum(),
                     "site_4": pop, "local_maxima": int(sum(np.diff(np.sign(np.diff(pop))) == -2))})
    return rows


def _capture(v, tau, tiers, sigma=.01):
    """Ornstein-Uhlenbeck stochastic Liouville equation in normalized Hermite modes."""
    x, z = np.array([[0., 1.], [1., 0.]]), np.diag([1., -1.])
    ident = np.eye(2)
    a = np.kron(z, ident)
    h = .010*a + v*(np.kron(ident, x) + np.kron(x, x))
    # Tracing out the sink leaves the anticommutator loss acting on site 11.
    projector = np.diag([0., 0., 0., 1.])
    l0 = _generator(h/HBAR, []) - (sparse.kron(projector, np.eye(4)) +
                                     sparse.kron(np.eye(4), projector))/400.
    coupling = _generator(sigma*a/HBAR, [])
    up = sparse.diags(np.sqrt(np.arange(1, tiers)), 1, shape=(tiers, tiers))
    matrix = sparse.kronsum(l0, sparse.diags(-np.arange(tiers)/tau)) + sparse.kron(up+up.T, coupling)
    seed = np.zeros(16*tiers)
    seed[0] = 1.
    path = expm_multiply(matrix.tocsr(), seed, 0., 400., num=5)
    states = path[[1, 2, 4], :16].reshape(3, 4, 4)
    captured = 1 - np.trace(states, axis1=1, axis2=2).real
    require(np.min(np.linalg.eigvalsh(states)) > -1e-7 and np.min(np.diff(np.r_[0, captured])) > -1e-8,
            "截断产生非物理密度或捕获概率下降")
    return captured


def c03(_):
    rows = []
    for v, tau, tiers in product((.03, .04, .05), (10., 100.), (12, 24, 48)):
        rows.append({"V_eV": v, "tau_fs": tau, "tiers": tiers,
                     "captured": _capture(v, tau, tiers)})
    return {"time_fs": [100, 200, 400], "rows": rows}


def _displaced_thermal(d, nbar, alpha):
    # Project the infinite displaced state first. A truncated displacement
    # exponential would reflect high occupations back into the Fock space.
    m, n = np.indices((d, 64))
    lo, hi = np.minimum(m, n), np.maximum(m, n)
    power = hi-lo
    amplitude = (np.exp(.5*(gammaln(lo+1)-gammaln(hi+1)-alpha**2)) *
                 np.where(m >= n, alpha, -alpha)**power * eval_genlaguerre(lo, power, alpha**2))
    thermal = (nbar/(nbar+1))**np.arange(64)/(nbar+1)
    rho = (amplitude*thermal) @ amplitude.T
    return rho/rho.trace(), 1-rho.trace()


def _rate(pop):
    """Eq. 6 with both moments integrated on the same linear interpolant."""
    t = np.linspace(0., 35., len(pop))
    dt = np.diff(t)
    y0, y1 = pop[:-1], pop[1:]
    i0 = dt @ (y0+y1)/2
    i1 = dt @ (t[:-1]*(y0+y1)/2 + dt*(y0+2*y1)/6)
    return (i0/i1 - 2/t[-1])/(2*np.pi)


def f08(_):
    """Fixed-λ single-mode comparator. No assumption of dark-mode separability."""
    g = np.sqrt(2.65)
    rows = []
    for d in (12, 16, 24):
        a = np.kron(np.eye(2), np.diag(np.sqrt(np.arange(1, d)), 1))
        n = a.T @ a
        z = np.kron(np.diag([1., -1.]), np.eye(d))
        x = np.kron([[0., 1.], [1., 0.]], np.eye(d))
        h = .2*x + 2*z + n + g/2*z @ (a+a.T)
        gen = _generator(h, [np.sqrt(.036*1.2)*a, np.sqrt(.036*.2)*a.T,
                             np.sqrt(.016)*n, np.sqrt(.0014)*z])
        rho, deficit = _displaced_thermal(d, .2, -g/2)
        seed = np.kron(np.diag([1., 0.]), rho).ravel()
        path = expm_multiply(gen, seed, start=0., stop=70*np.pi, num=141).reshape(-1, 2*d, 2*d)
        trace_error = np.max(abs(np.trace(path, axis1=1, axis2=2)-1))
        pop = np.trace(path[:, :d, :d], axis1=1, axis2=2).real
        minimum = np.linalg.eigvalsh(path).min()
        require(trace_error < 1e-9 and minimum > -1e-10, "密度矩阵不合格")
        rows.append({"d": d, "P_D_quarter_cycles": pop, "rate_71_nodes": _rate(pop[::2]),
                     "rate_141_nodes": _rate(pop), "max_trace_error": trace_error,
                     "min_eigenvalue": minimum, "initial_norm_deficit": deficit})
    return rows


def _response(j, d, waits):
    """Direct superoperator propagation with unit parallel dipoles.

    d=1 denotes the Markov model, d>1 the Fock size of each local pseudomode.
    Summing the site dipoles before propagation sums all 16 site choices.
    """
    gamma, omega = .05908, .1
    ident = np.eye(2)
    a = np.array([[0., 1.], [0., 0.]])
    local = [np.kron(np.kron(i, k), np.eye(d*d)) for i, k in ((a, ident), (ident, a))]
    left, right = [op.T @ op for op in local]
    # Since [H,N]=0, rotating each coherence removes exactly the two carriers.
    h = (1.55-1.505)*left + (1.46-1.505)*right + j*(local[0].T @ local[1] + local[1].T @ local[0])
    if d == 1:
        jumps = [np.sqrt(gamma/4)*(np.eye(4) - 2*n) for n in (left, right)]
    else:
        mode = np.diag(np.sqrt(np.arange(1, d)), 1)
        jumps = []
        for n, b in zip((left, right), (np.kron(mode, np.eye(d)), np.kron(np.eye(d), mode))):
            op = np.kron(np.eye(4), b)
            h += np.sqrt(gamma*omega/2)*n @ (op+op.T)
            jumps.append(np.sqrt(2*omega)*op)
    liouv = _generator(h, jumps)/HBAR
    plus = (local[0]+local[1]).T
    ket = sparse.kron(plus, np.eye(len(h)), format="csr")
    bra = sparse.kron(np.eye(len(h)), plus.T, format="csr")
    rho = np.zeros_like(h)
    rho[0, 0] = 1.
    coherence = expm_multiply(liouv, (rho @ plus.T).ravel(), start=0, stop=110, num=12)
    # Evolve the detection functional backwards using the ordinary transpose.
    read = expm_multiply(liouv.T, plus.ravel(), start=0, stop=110, num=12)
    ground, excited = bra @ coherence.T, ket @ coherence.T
    # Fold the third pulse into the detection functional. The negative
    # excited-state absorption contribution is retained explicitly.
    gsb = (ket.T @ read.T).T
    se_esa = ((bra.T-ket.T) @ read.T).T
    prepared = local[0].T @ rho @ local[0]
    initial = np.column_stack((ground, excited, prepared.ravel()))
    result = []
    for tw in waits:
        evolved = initial if tw == 0 else expm_multiply(tw*liouv, initial)
        response = -1j*(evolved[:, :12].T @ gsb.T + evolved[:, 12:24].T @ se_esa.T)
        spectrum = np.fft.fftshift(np.fft.ifft(np.fft.fft(response, n=36, axis=0), n=36, axis=1))/4
        state = evolved[:, -1].reshape(h.shape)
        require(abs(state.trace()-1) < 1e-9 and np.linalg.eigvalsh(state).min() > -1e-9, "布居传播错误")
        result.append((response, spectrum, np.trace(right @ state).real))
    return result


def f18(_):
    # Report the complex, unnormalized cell integrals in four fixed 3×3 windows.
    grid = 1.505 + 2*np.pi*HBAR*np.fft.fftshift(np.fft.fftfreq(36, 10.))
    windows = []
    for center in (1.55, 1.46):
        k = np.argmin(abs(grid-center))
        windows.append(slice(k-1, k+2))
    waits = [0, 10, 20, 40, 80]
    rows = []
    for j, d in product((0., -.01), (1, 2, 3, 4)):
        for t, (response, spectrum, pop) in zip(waits, _response(j, d, waits)):
            integrals = np.array([spectrum[a, b].sum()*(grid[1]-grid[0])**2
                                  for a, b in product(windows, repeat=2)])
            rows.append({"J_eV": j, "model": "Markov" if d == 1 else "memory", "d": d,
                         "waiting_fs": t, "site_2_population": pop,
                         "integrals_real": integrals.real, "integrals_imag": integrals.imag,
                         "response_max_abs": abs(response).max()})
    return {"window_order": ["11", "12", "21", "22"], "axis_eV": grid,
            "memory_cutoff_converged": False, "rows": rows}
def _color(dt):
    """Recreate the 500 four-site paths from the published starter's phases."""
    step = dt*1e-6
    length = round(.2/step)
    modes = np.arange(1, 5001)
    w = 10*np.pi*modes
    beta = 1.055e-34/(1.381e-23*5e-5)
    gamma = 9e4*np.pi
    amp = np.sqrt(4*20*np.pi*gamma*10*w/(np.tanh(.5*beta*w)*(w*w+gamma*gamma)))
    rng = np.random.default_rng(202610041421)
    steps = round(.012/step)
    noise = np.empty((steps, 500, 4))
    for lo in range(0, 500, 10):
        phases = rng.uniform(0., 2*np.pi, size=(10, 4, len(modes)))
        positive = np.zeros((10, 4, length//2+1), complex)
        positive[:, :, modes] = (.5*length*amp)*np.exp(1j*(phases+np.pi*modes/length))
        noise[:, lo:lo+10, :] = np.fft.irfft(positive, n=length, axis=2)[:, :, :steps].transpose(2, 0, 1)
    return noise


def _trace_distance(noise, dt, branch):
    dt_s = dt*1e-6
    h = 1000*_site_hamiltonian()
    psi = np.broadcast_to(np.eye(4, 2), (500, 4, 2)).astype(complex)
    p, trace = [], []
    idx = np.arange(4)
    def sample():
        require(abs(psi.conj().transpose(0, 2, 1) @ psi-np.eye(2)).max() < 1e-9,
                "初态没有共同的幺正传播")
        term = psi[:, :, :1] @ psi[:, :, :1].conj().transpose(0, 2, 1)
        p.append(np.diagonal(term, axis1=1, axis2=2).real.mean(axis=0))
        term -= psi[:, :, 1:] @ psi[:, :, 1:].conj().transpose(0, 2, 1)
        blocks = np.stack([term[:250].mean(0), term[250:].mean(0), term.mean(0)])
        trace.append(.5*abs(np.linalg.eigvalsh(blocks)).sum(axis=1))
    sample()
    for i, values in enumerate(noise, 1):
        site = (np.column_stack([values[:, :2], -values[:, 1::-1]]) if branch == 2
                else values-values.mean(1, keepdims=True))
        instant = np.broadcast_to(h, (500, 4, 4)).copy()
        instant[:, idx, idx] += site
        e, rot = np.linalg.eigh(instant)
        psi = rot @ (np.exp(-1j*dt_s*e[:, :, None])*(rot.transpose(0, 2, 1) @ psi))
        if i % (100//dt) == 0:
            sample()
    require(len(trace) == 121 and np.max(trace) < 1+1e-9, "迹距离时间轴或上界不符")
    return dict(step_us=dt, rank=branch, mean_site4=np.trapz(np.array(p)[:, 3])/120,
                site_populations=p,
                distance_variation=np.maximum(0, np.diff(trace, axis=0)).sum(0),
                last_distance=trace[-1])


def memory_test(inputs, reference):
    ratios = []
    for group in json.loads(inputs["B14.json"])["records"]:
        row = {"grid": group["grid"], "scale": group["scale"]}
        for method in ("raw", "thr_plugin"):
            count = group["n"]
            stats = group[method]
            avg = stats["total"]/count
            std = np.sqrt((stats["total_sq"]-count*avg**2)/(count-1))
            a, b = avg-group["state"], avg-group["measured"]
            require(abs(a-stats["reported_bias_state"]) < 1e-10 and
                    abs(b-stats["reported_bias_measured"]) < 1e-10, "与作者发布的分组不符")
            row[method] = dict(mean=avg, std=std, bias_state=a, bias_measured=b)
        ratios.append(row)
    require(len(ratios) == 8, "估计器对照表不全")
    # Optimistic setting, the Helstrom basis is assumed known at every time.
    rng = np.random.default_rng(71)
    null = reference[1]
    require(null["positive_variation"] < 1e-9, "空白对照有回流")
    trials = rng.binomial(4096, (.5+.5*np.asarray(null["distance"])).clip(0, 1), (1000, 121))
    measured = np.maximum(0, 2*trials/4096-1)
    variation = np.maximum(0, np.diff(measured, axis=1)).sum(1)
    threshold = np.quantile(variation[:500], .95, method="higher")
    colored = []
    for dt in (10, 5):
        noise = _color(dt)
        for rank in (2, 3):
            colored.append(_trace_distance(noise, dt, rank))
    grid_diff = max(abs(np.array(x.pop("site_populations"))-y.pop("site_populations")).max()
                    for x, y in zip(colored[:2], colored[2:], strict=True))
    return dict(source_groups=ratios, dt_max_site_drift=grid_diff,
                markov_mean=variation[500:].mean(), threshold=threshold,
                false_alarm=np.mean(variation[500:] > threshold), trajectories=colored)
