"""Published model checks followed by separate tests of the proposed applications."""
from itertools import combinations, product

import numpy as np
from scipy.linalg import eigh, expm

from common import require


def zeros(_, reference):
    """C3 form factor, then all zeros of a four-channel linewidth difference."""
    from numpy.polynomial import Polynomial
    phases = np.exp(2j*np.pi*np.arange(3)/3)
    uniform = abs(np.sum(phases))
    broken = abs(phases @ [1., 1., 1.1])
    require(uniform < 1e-14 and abs(broken-.1) < 1e-14, "等强三键相消失败")
    shifts = np.array([-40, -10, 20, 60])
    weights = np.array([[1, 9, 1, 1], [4, 1, 9, 4]])
    rows = []
    for keep in (range(4), range(3), range(1, 3)):
        def width(eta):
            values = 2*eta*(weights[:, keep] @ (1/(shifts[keep]**2+eta**2)))
            require(min(values) >= 0, "负线宽")
            return values
        numerator = Polynomial([0])
        for j in keep:
            term = Polynomial([int(weights[0, j]-weights[1, j])])
            for i in keep:
                if i != j:
                    term *= Polynomial([shifts[i]**2, 1])
            numerator += term
        crossings = sorted(np.sqrt(z.real) for z in numerator.roots()
                           if abs(z.imag) < 1e-8 and 25 <= z.real <= 1600)
        for eta in crossings:
            require(abs(np.diff(width(eta))[0]) < 1e-11, "交点回代失败")
        for r in reference:
            if len(keep) != 3:
                tag = "width_AB_meV" if len(keep) == 4 else "two_nearest_AB_meV"
                require(np.max(abs(width(r["eta_meV"])-r[tag])) < 1e-12, "通道选择有误")
        rows.append(dict(channels=len(keep), roots_meV=crossings, count=len(crossings),
                         A_minus_B_at_40_meV=-np.diff(width(40))[0]))
    return dict(equal_bond=uniform, perturbed_bond=broken, scans=rows)


def lines(_, reference):
    # Eq. (1) on a small chain. Use the connected spectrum of a central Z.
    word = np.arange(256)
    spin = 1.-2*((word[:, None] >> np.arange(8)) & 1)
    peaks = []
    for ring in (False, True):
        diagonal = -np.sum(spin[:, 1:]*spin[:, :-1], axis=1) - .3*spin.sum(axis=1)
        if ring:
            diagonal -= spin[:, 0]*spin[:, -1]
        h = np.diag(diagonal)
        for i in range(8):
            h[word, word ^ (1 << i)] = -1.
        e, u = eigh(h)
        strength = (u.T @ (spin[:, 3]*u[:, 0]))**2
        gap, weight = np.unique(np.round(e[1:]-e[0], 10), return_inverse=True)
        weight = np.bincount(weight, weights=strength[1:])
        require(abs(np.sum(weight)+strength[0]-1) < 1e-11, "谱权不守恒")
        order = np.argsort(-weight)
        peaks.append(dict(ring=ring, gap=gap[order[:3]], weight=weight[order[:3]]))
    fits = []
    for x, z in zip(reference[::2], reference[1::2]):
        require(x["axis"] == "x" and z["axis"] == "z" and x["D_meV"] == z["D_meV"],
                "分偏振谱线次序有误")
        ex, ez = (p["peaks_before_broadening"][0]["gap_meV"] for p in (x, z))
        # For J>0 on this branch: 2*Ex = sqrt((2D-J)^2 + 8J^2) - J.
        d = ez-ex
        j = (ex+d+np.sqrt((ex+d)**2+8*(ex**2-d**2)))/4
        require(max(abs(j-1), abs(d-x["D_meV"])) < 2e-11, "双峰反演失败")
        fits.append(dict(single_peak_J_meV=ex, predicted_minus_z_meV=ex-ez,
                         recovered_J_meV=j, recovered_D_meV=d))
    return dict(ising=peaks, dimer=fits)


def loops(_, reference):
    from lattices import _lattice
    a = np.arange(6)*np.pi/3
    hexagon = np.c_[np.cos(a), np.sin(a)]
    xy = np.vstack([hexagon, hexagon+np.roll(hexagon, -1, axis=0)])
    basis = [sum(1 << k for k in occ) for occ in combinations(range(12), 6)]
    address = {w: i for i, w in enumerate(basis)}
    corr = []
    for short in (True, False):
        h = np.zeros((924, 924))
        for i, j in combinations(range(12), 2):
            r = np.linalg.norm(xy[i]-xy[j])
            if short and r > 1.001:
                continue
            mask = (1 << i) | (1 << j)
            for p, w in enumerate(basis):
                if (w & mask) not in (0, mask):
                    h[p, address[w ^ mask]] = r**-3
        e, u = eigh(h)
        ground = u[:, e < e[0]+1e-9]
        zz = 1.-2*((np.array(basis)[:, None] >> np.arange(12)) & 1)
        mat = zz.T @ (np.mean(ground**2, axis=1)[:, None]*zz)
        require(np.max(abs(mat.sum(axis=1))) < 1e-9, "总磁化扇区选择失败")
        center = np.mean([mat[i, (i+1) % 6] for i in range(6)])
        outer = np.mean([mat[(i+j) % 6, 6+i] for i in range(6) for j in (0, 1)])
        corr.append(dict(nearest_only=short, energy=e[0], multiplicity=ground.shape[1],
                         core_ZZ=center, edge_ZZ=outer, edge_minus_core=outer-center))
    z = [j for j, (axis, _) in enumerate(_lattice()[0]) if axis == "Z"]
    tests = []
    for row in reference["rows"]:
        a, b, c = row["views"]
        diagnostic = []
        for arm in (b, c):
            diff = np.abs(np.subtract(arm["bonds"], a["bonds"]))
            diagnostic.append(dict(state=arm["state"], z_shift=max(diff[z]), any_shift=max(diff),
                                   changed_loops=int(np.sum(np.abs(np.subtract(
                                       arm["loops"], a["loops"])) > .5))))
        tests.append(dict(Jz=row["Jz"], pairs=diagnostic))
    return dict(kagome=corr, cylinder=tests)
def gates(_, reference):
    # P R_XXX(lambda) is exp[-i dt (S.S - 1/4)] for lambda = tan(dt/2).
    swap = np.eye(4)[[0, 2, 1, 3]]
    rows = []
    for r in reference:
        if r["delta"] != 1 or r["Jt"] != 4:
            continue
        n = r["L"]
        word = np.array([w for w in range(1 << n) if w.bit_count() == n//2])
        ix = np.full(1 << n, -1)
        ix[word] = np.arange(len(word))
        perm = []
        for i in range(n-1):
            exchange = ((word >> i) ^ (word >> (i+1))) & 1
            perm.append(ix[word ^ (exchange*(3 << i))])
        right = np.array([int(w >> (n//2)).bit_count() for w in word])
        for steps in (4, 16, 64):
            dt = 4/steps
            lam = np.tan(dt/2)
            gate = (np.eye(4)-1j*lam*swap)/(1-1j*lam)
            require(np.max(abs(gate.conj().T @ gate-np.eye(4))) < 1e-13 and
                    np.max(abs(gate-expm(-.5j*dt*(swap-np.eye(4))))) < 1e-13, "XXX 门失配")
            psi = (right == 0).astype(complex)
            for _ in range(steps):
                for layer in (0, 1):
                    for p in perm[layer::2]:
                        psi = (psi-1j*lam*psi[p])/(1-1j*lam)
            prob = np.bincount(right, weights=np.abs(psi)**2)
            require(abs(prob.sum()-1) < 1e-11, "畴壁传播丢失概率")
            rows.append(dict(L=n, steps=steps, lambda_XXX=lam,
                             TV=.5*sum(abs(prob-r["right_up_distribution"])),
                             mean_error=prob @ np.arange(len(prob))-r["mean"]))
    return rows


def potential(_, reference):
    from scipy.special import eval_legendre
    from scipy.spatial.distance import cdist
    box = np.array(list(product((-.5, .5), repeat=2)))
    delta = (box[:, None, :]-box).reshape(-1, 2)
    radius = np.linalg.norm(delta, axis=1)
    cosine = -delta[:, 0]/np.where(radius, radius, 1.)
    exact = 1/np.linalg.norm(delta+[4., 0], axis=1)
    errors = []
    for p in (0, 2, 4, 8):
        approx = sum(eval_legendre(l, cosine)*(radius/4)**l for l in range(p+1))/4
        bound = (max(radius)/4)**(p+1)/(4-max(radius))
        require(max(abs(exact-approx)) <= bound+1e-14, "多极尾项超界")
        errors.append(dict(order=p, max_error=max(abs(exact-approx)), bound=bound))

    # Conditional block m_p + m_e = 0. The thermal electron trace removes
    # the proton coherences within this block. Keep the mixture diagonal at t=0.
    dk, volume = reference["dk_au"], 861.328194
    rows = []
    for k in (1, 2, 4):
        q = np.array(list(product(range(-k, k+1), repeat=3)))
        q2 = np.sum(q*q, axis=1)
        kinetic = .5*dk**2*q2
        electron = np.exp(-kinetic*27.211386245988)
        proton = np.exp(-dk**2*q2/50)
        w = (electron/sum(electron))*(proton/sum(proton))
        block = sum(w)
        w /= block
        r2 = cdist(q, q, "sqeuclidean")
        np.fill_diagonal(r2, np.inf)
        interaction = -4*np.pi/(volume*dk**2*r2)
        series = []
        for b in (1400, 2800, -1400):
            # Subtract the common boost energy before propagation.
            proj = dk**2*(q2+2*b*q[:, 0])/(2*1836)
            diag = proj+kinetic
            e, u = eigh(interaction+np.diag(diag))
            unitary = (u*np.exp(-8j*e)) @ u.T
            final = abs(unitary)**2 @ w
            rho = (unitary*w) @ unitary.conj().T
            drift = abs(w @ diag-final @ diag-np.sum(interaction*rho))
            require(drift < 1e-10 and abs(sum(final)-1) < 1e-10, "守恒检查失败")
            # Free evolution leaves all diagonal populations invariant.
            series.append(dict(b=b, loss_Ha=proj @ (w-final),
                               electron_gain_Ha=kinetic @ (final-w), free_loss_Ha=0.,
                               final_boundary=sum(final[np.max(abs(q), axis=1) == k])))
        require(abs(series[0]["loss_Ha"]-series[2]["loss_Ha"]) < 1e-10, "反射检验失败")
        rows.append(dict(K=k, conditional_block_probability=block, arms=series))
    return dict(expansion=errors, block=rows)


def _singlet(h, g, core, electrons):
    from pyscf import fci
    n = len(h)
    solver = fci.direct_spin1.FCI()
    solver.verbose = 0
    solver.conv_tol = 1e-14
    solver.conv_tol_residual = 1e-8
    solver.lindep = 1e-18
    solver.max_cycle = 180
    e, u = solver.kernel(h, g, n, electrons)
    h2 = fci.direct_spin1.absorb_h1e(h, g, n, electrons, .5)
    residual = np.linalg.norm(fci.direct_spin1.contract_2e(h2, u, n, electrons)-e*u)
    s2 = fci.spin_op.spin_square0(u, n, electrons)[0]
    require(solver.converged and residual < 1e-7 and abs(s2) < 1e-8, f"FCI 未收敛或非单重态 {solver.converged}, r={residual}, S²={s2}")
    return dict(total_Ha=e+core, residual_Ha=residual, S2=s2)


def pair_basis(inputs, reference):
    from active import arrays, records
    from pyscf import gto, scf, ao2mo
    table = []
    for distance, published in ((2., -4.2860), (3., -3.9447)):
        mol = gto.M(atom=[("H", (0, 0, j*distance)) for j in range(8)],
                    unit="Bohr", basis="sto-3g", verbose=0)
        mf = scf.RHF(mol).run()
        c = mf.mo_coeff
        r = _singlet(c.T @ mf.get_hcore() @ c, ao2mo.kernel(mol, c), mol.energy_nuc(), 8)
        table.append(dict(r, bohr=distance, table_Ha=published,
                          delta_microHa=1e6*(r["total_Ha"]-published)))
    gaps = {}
    for model, fit in zip(records(inputs), reference, strict=True):
        require(model["name"] == fit["name"], "轨道标签失配")
        r = _singlet(*arrays(model), model["ecore_Ha"], model["active_electrons"])
        err = 1e3*(fit["paired_Ha"]-r["total_Ha"])
        require(err > -1e-7 and abs(err-fit.get("pairing_error_mHa", err)) < 1e-6,
                "配对空间变分检验失败")
        gaps[model["name"]] = dict(r, penalty_mHa=err)
    diff = [gaps[f"A3-FNO{v}"]["penalty_mHa"]-gaps[f"A2-FNO{v}"]["penalty_mHa"]
            for v in (3, 6)]
    return dict(H8=table, models=gaps, penalty_A3_minus_A2_mHa=diff,
                double_difference_mHa=diff[1]-diff[0])
