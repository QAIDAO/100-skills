"""Measurements, discretisation and short-time moment bounds."""
import json
import math

import numpy as np
from scipy.constants import alpha, physical_constants
from scipy.linalg import expm
from scipy.optimize import least_squares

from common import require


def _rows(inputs):
    for name in sorted(inputs):
        yield from json.loads(inputs[name])["records"]


def b18(inputs):
    """Survival = E cos(t(X-X')), X and X' iid spectral energies.

    1-u²/2 <= cos(u) <= 1-u²/2+u⁴/24. Two Hamiltonian applications
    suffice to bound the exact survival without assuming X is Gaussian.
    """
    parity = np.array([(-1.)**i.bit_count() for i in range(1 << 18)])
    out = []
    for row in _rows(inputs):
        x, z, weights = np.transpose(row["terms"])
        x, z = x.astype(int), z.astype(int)
        for start in (0, 1):
            # Group equal final basis states before squaring amplitudes.
            a = np.bincount(x ^ start, weights*parity[z & start], minlength=1 << 18)
            mu = a[start]
            a[start] = 0.
            v = a @ a
            b = -mu*a
            for seed in np.flatnonzero(a):
                np.add.at(b, x ^ seed, weights*parity[z & seed]*a[seed])
            require(abs(b[start]-v) < 1e-8, "二阶矩的两种收缩不一致")
            m4 = b @ b
            bounds = []
            for t in (.05, .1, .2):
                lo = 1-t*t*v
                hi = lo+t**4*(2*m4+6*v*v)/24
                bounds.append({"time": t, "lower": max(0., lo), "upper": min(1., hi)})
            out.append({"geometry": row["geometry"], "start": start, "n_terms": len(x),
                        "mean_Ha": mu, "variance_Ha2": v, "fourth_central_Ha4": m4,
                        "survival_bounds": bounds})
    return out


def c06(inputs):
    h = np.asarray(next(_rows(inputs))["H_Ha"])
    require(abs(h-h.T).max() < 1e-10, "输入矩阵不对称")
    e, u = np.linalg.eigh(h)
    au_fs = .024188843265857
    # Unwrap the eigenphases on a declared half-open interval about the centre.
    shift = np.mean(e[[0, -1]])
    dt = min(1., 2**math.floor(math.log2(.95*2*np.pi*au_fs/np.ptp(e))))
    n = int(16384/dt)
    t = np.arange(n+1)*dt
    phase = np.exp(-1j*np.outer((e-shift)/au_fs, t))
    out = []
    for j in (0, 1):
        coeff = u[j]**2
        signal = coeff @ phase
        trial = expm(-1j*(h-shift*np.eye(8))*dt/au_fs)
        second = [np.linalg.matrix_power(trial, k)[j, j] for k in (1, 16, 128, n)]
        diff = abs(second-signal[[1, 16, 128, n]]).max()
        require(diff < 1e-8, "谱传播与矩阵指数不符")
        peak = abs(np.fft.ifft(signal[:-1])).argmax()
        out.append({"initial_x": j+1, "residues": coeff, "max_expm_difference": diff,
                    "strongest_fft_Ha": shift+2*np.pi*au_fs*np.fft.fftfreq(n, dt)[peak],
                    "resolution_16_samples_Ha": 2*np.pi*au_fs/(16*dt)})
    return {"eigenvalues_Ha": e, "dt_fs": dt, "energy_center_Ha": shift,
            "window_fs": 16384, "rows": out}


def c08(inputs):
    """Anonymous fixed graph only. Enumerate and cross-check with a graph traversal."""
    a = next(_rows(inputs))
    n = len(a["linear"])
    require(n == 18, "仅适用于发布的匿名图")
    words = np.arange(2**n)
    edges = np.zeros((n, n), dtype=int)
    masks = [0]*n
    valid = np.ones(2**n, dtype=bool)
    for i, j, value, conflict in a["pairs"]:
        edges[i, j] = value
        if conflict:
            valid &= ((words >> i) & (words >> j) & 1) == 0
            masks[i] |= 1 << j
            masks[j] |= 1 << i
    feasible = words[valid]
    x = (feasible[:, None] >> np.arange(n)) & 1
    scores = x @ a["linear"] + np.sum(x*(x @ edges), axis=1)
    other = {}

    def visit(allowed, word, val):
        if not allowed:
            other[word] = val
            return
        bit = allowed & -allowed
        i = bit.bit_length()-1
        value = a["linear"][i]+sum(edges[j, i] for j in range(i) if word >> j & 1)
        visit(allowed-bit, word, val)
        visit((allowed-bit) & ~masks[i], word+bit, val+value)

    visit(2**n-1, 0, 0)
    require(other == dict(zip(feasible, scores)), "枚举与图遍历不符")
    optimum = scores.min()
    return {"vertices": n, "feasible_count": len(feasible), "optimum": optimum,
            "optimal_zero_based": [np.flatnonzero(v) for v in x[scores == optimum]]}


def _critical(n, y, sem, sigma, side, free, trim):
    # Fit a positive amplitude at distance 0.05 from the moving critical point.
    x = n[2:len(n)-trim]
    data, err = y[2:len(n)-trim], sem[2:len(n)-trim]
    limit = n[0]
    lo, hi = ((limit+1e-5, 1.) if side == "low" else (1., limit-1e-5))
    def predict(p, den):
        nc, scale, constant = p[:3]
        gamma = p[3] if free else 1.396
        return constant + scale*(((nc-den)**2+sigma**2)/.05**2)**(-gamma/2)
    trials = []
    for frac in (.2, .5, .8):
        initial = [lo+frac*(hi-lo), 4., 0.]
        bounds = ([lo, 0., -np.inf], [hi, np.inf, np.inf])
        if free:
            initial.append(1.396)
            bounds[0].append(.2)
            bounds[1].append(4.)
        result = least_squares(lambda p: (predict(p, x)-data)/err, initial, bounds=bounds,
                               max_nfev=3000, ftol=1e-12, xtol=1e-12, gtol=1e-12)
        if result.success:
            trials.append(result)
    require(trials, "非线性拟合未收敛")
    fit = min(trials, key=lambda t: t.cost)
    # Control uses the nearest four retained points and the same SEM weights.
    line = np.polyfit(x[:4], data[:4], 1, w=1/err[:4])
    hold = (predict(fit.x, n[:2])-y[:2])/sem[:2]
    linear = (np.polyval(line, n[:2])-y[:2])/sem[:2]
    return {"side": side, "sigma": sigma, "free_gamma": free, "outer_points_removed": trim,
            "nc": fit.x[0], "gamma": fit.x[3] if free else 1.396, "chi2": 2*fit.cost,
            "boundary": bool(np.any(fit.active_mask)), "holdout_z": hold, "linear_z": linear,
            "delta_log_likelihood": .5*(linear @ linear-hold @ hold)}


def f03(inputs):
    rows = list(_rows(inputs))
    n, y, sem = np.array([[r[k] for k in ("n", "S", "SEM")] for r in rows]).T
    require(len(n) == 46 and np.all(sem > 0), "密度记录或标准误不合格")
    output = []
    for side, order in [("low", np.flatnonzero(n < .915)[::-1]), ("high", np.flatnonzero(n > 1.108))]:
        for gamma_free in (False, True):
            for sigma in (0., .002, .005):
                for trim in (0, 1):
                    output.append(_critical(n[order], y[order], sem[order], sigma, side, gamma_free, trim))
    return output


def f16(inputs):
    # Use the identical frequency grid for all windows. Zero-padding does not
    # improve physical resolution. No external flux factor is inferred here.
    rows = []
    for row in _rows(inputs):
        for method in ("C_Chebyshev", "C_Strang"):
            re, im = np.asarray(row[method])
            for half in (600, 1200):
                t = np.arange(-half, half+1)
                z = (re+1j*im)[1200-half:1201+half].copy()
                z[[0, -1]] /= 2
                padded = np.zeros(4096, complex)
                padded[t] = z
                spectrum = np.fft.ifft(padded)*len(padded)
                j = np.arange(128, 1025, 32)
                manual = np.exp(2j*np.pi*np.outer(j, t)/len(padded)) @ z
                error = max(abs(spectrum[j]-manual))
                require(error < 1e-8*max(1, max(abs(manual))), "FFT 与直接积分不符")
                require(abs(np.linalg.norm(spectrum)/64-np.linalg.norm(z)) < 1e-8, "频域归一化错误")
                rows.append({"tau_au": row["preparation_au"], "method": method, "half_width_au": half,
                             "resolution_Ha": np.pi/half, "max_dft_difference": error,
                             "probe_norm": np.linalg.norm(manual), "time_edge_max": max(abs(z[[0, -1]]))*2})
    return rows


def m16(inputs):
    modern = physical_constants["atomic unit of time"][0]
    ev = physical_constants["Hartree energy in eV"][0]
    rows = []
    for label, a, au in [("article", 1/137, 2.4189e-17), ("CODATA", alpha, modern)]:
        for power in (1, 2):
            ratio = []
            covered = []
            for row in _rows(inputs):
                e, d = float(row["energy_eV"]), float(row["column_value"])
                def lifetime(x, strength):
                    return au/(4/3*a**3*(x/ev)**3*strength**power)
                half_e, half_d = [.5*10**(-len(row[name].split(".")[1]))
                                  for name in ("energy_eV", "column_value")]
                ref, radius = row["reported_tau_s"], row["tau_rounding_half_width_s"]
                ratio.append(lifetime(e, d)/ref)
                covered.append(lifetime(e+half_e, d+half_d) <= ref+radius and
                               lifetime(e-half_e, d-half_d) >= ref-radius)
            rows.append({"constants": label, "power": power, "covered_rows": sum(covered),
                         "ratios": ratio, "max_relative_error": max(abs(np.array(ratio)-1))})
    return rows
