"""Sector-resolved tests on an 18-spin cylinder and a projected Chern band."""
from functools import lru_cache
from itertools import combinations, product

import numpy as np
from scipy import sparse
from scipy.linalg import eigh
from scipy.sparse.linalg import eigsh

from common import require


def _lattice():
    def site(x, y, b=0):
        return 6*y+2*(x % 3)+b

    def pauli(vertices, letters):
        x = sum(1 << i for i, op in zip(vertices, letters) if op != "Z")
        z = sum(1 << i for i, op in zip(vertices, letters) if op != "X")
        return x, z, (-1)**(letters.count("Y")//2)

    bonds, loops, vertices = [], [], []
    for x, y in product(range(3), range(3)):
        for label, dest in [("Z", (x, y)), ("X", (x+1, y)), ("Y", (x, y+1))]:
            if dest[1] < 3:
                bonds.append((label, pauli([site(x, y), site(*dest, 1)], label*2)))
        if y < 2:
            face = [site(x, y), site(x+1, y, 1), site(x+1, y), site(x+1, y+1, 1),
                    site(x, y+1), site(x, y+1, 1)]
            vertices.append(face)
            loops.append(pauli(face, "ZYXZYX"))
    vertices.append(list(range(6)))
    loops.append(pauli(vertices[-1], "Y"*6))
    return bonds, loops, vertices


def f04(_):
    bonds, loops, vertices = _lattice()
    require(len(bonds) == 24 and len(loops) == 7, "格点数目错误")
    for a, b, _ in loops:
        for x, z, _ in loops+[p for _, p in bonds]:
            require(((x & b).bit_count()+(z & a).bit_count()) % 2 == 0, "非守恒环路")
    parity = np.array([(-1)**w.bit_count() for w in range(1 << 18)], dtype=np.int8)
    words = np.flatnonzero(parity == 1)
    index = np.zeros(1 << 18, int)
    index[words] = np.arange(len(words))
    # Produce orbits of the seven commuting strings. Their bit flips are
    # independent. Normalised equal-sign projections span one flux sector.
    representatives = words.copy()
    for x, z, sign in loops:
        representatives = np.minimum(representatives, representatives[index[words ^ x]])
    reps = np.unique(representatives)
    orbit = reps.copy()
    signs = np.ones(len(reps))
    for x, z, sign in loops:
        signs = np.r_[signs, signs*sign*parity[orbit & z]]
        orbit = np.r_[orbit, orbit ^ x]
    require(len(np.unique(orbit)) == len(orbit) == len(words), "环路投影重复或不完备")
    q = sparse.csr_matrix((signs/np.sqrt(128), (index[orbit], np.arange(len(orbit)) % len(reps))),
                          shape=(len(words), len(reps)))


    def apply(axis, coeff):
        total = sparse.csr_matrix(q.shape)
        for letter, (x, z, sign) in bonds:
            if letter == axis:
                a = q[index[words ^ x]]
                total += a.multiply((-sign*parity[(words ^ x) & z])[:, None])
        return total*coeff

    xy = apply("X", 1.)+apply("Y", 1.)
    zz = apply("Z", 1.)
    rows = []
    for jz in (1., .5, 2.5):
        hq = xy+jz*zz
        k = q.T @ hq
        val, vec = eigsh(k, k=1, which="SA", tol=1e-11,
                         v0=np.random.default_rng(83).normal(size=k.shape[0]))
        psi = q @ vec[:, 0]
        res = np.linalg.norm(hq @ vec[:, 0]-val[0]*psi)
        require(res < 1e-8, "未在全集中得到本征态")
        def observe(state, p, dephase=False):
            x, z, sign = p
            if dephase and x:
                return 0.
            return state @ (state[index[words ^ x]]*sign*parity[words & z])
        views = []
        for arm, state in (("sector", psi), ("dephased", psi), ("Z0", psi*parity[words & 1])):
            values = [observe(state, p, arm == "dephased") for p in loops]
            local = [observe(state, p, arm == "dephased") for _, p in bonds]
            views.append({"state": arm, "loops": values, "bonds": local})
        require(np.allclose(views[0]["loops"], 1., atol=1e-8), "扇区投影不符")
        rows.append({"Jz": jz, "sector_energy": val[0], "residual": res, "views": views})
    return {"plaquettes_then_cycle": vertices, "even_sector_dimension": len(words),
            "projected_dimension": len(reps), "rows": rows}


@lru_cache(maxsize=1)
def _band_basis():
    points = np.array(list(product(range(3), range(4))))
    size = np.array([3, 4])
    pairs = np.array(list(combinations(range(12), 2)))
    states = np.array(list(combinations(range(12), 4)))
    # Sum of crystal momenta is conserved in the uniform vector potential gauge.
    blocks = []
    total = points[states].sum(1) % size
    pair_id = {tuple(p): i for i, p in enumerate(pairs)}
    for momentum in points:
        idx = np.flatnonzero(np.all(total == momentum, axis=1))
        # Pair annihilation leaves a two-electron spectator determinant.
        moves = [[] for _ in range(len(pairs))]
        for col, state in enumerate(states[idx]):
            for r, s in combinations(range(4), 2):
                remaining = tuple(x for j, x in enumerate(state) if j not in (r, s))
                moves[pair_id[remaining]].append((col, pair_id[tuple(state[[r, s]])], (-1)**(r+s-1)))
        indices = []
        for group in moves:
            for (i, a, s), (j, b, t) in product(group, repeat=2):
                indices.append([i, j, a, b, s*t])
        blocks.append((idx, np.array(indices).T))
    return size, points, pairs, states, blocks


def _band(m, twist):
    size, points, pairs, states, blocks = _band_basis()
    k = (points*2*np.pi+twist)/size
    x, y = k.T
    z = m+np.cos(x)+np.cos(y)
    off = np.sin(x)-1j*np.sin(y)
    spinor = np.linalg.eigh(np.array([[z, off], [off.conjugate(), -z]]).transpose(2, 0, 1))[1][:, :, 0]
    # Form antisymmetric pair amplitudes on each nearest-neighbour bond,
    # including both internal components on either end. Sum unit repulsions.
    phase = np.exp(2j*np.pi*(points/size) @ points.T)/np.sqrt(12)
    wave = phase[:, :, None]*spinor[:, None, :]
    left = np.arange(12).reshape(3, 4)
    sites = [(i, j) for ax in (0, 1) for i, j in zip(left.ravel(), np.roll(left, -1, axis=ax).ravel())]
    i, j = np.array(sites).T
    a, b = pairs.T
    pair_wave = (wave[a][:, i, :, None]*wave[b][:, j, None, :]
                 - wave[b][:, i, :, None]*wave[a][:, j, None, :]).reshape(len(pairs), -1)
    repulsion = pair_wave.conj() @ pair_wave.T
    levels = []
    for idx, (i, j, a, b, sign) in blocks:
        h = np.zeros((len(idx), len(idx)), complex)
        np.add.at(h, (i, j), repulsion[a, b]*sign)
        require(abs(h-h.conj().T).max() < 1e-10, "投影相互作用不厄米")
        val, vec = eigh(h, subset_by_index=[0, 3])
        levels.extend((e, idx, col) for e, col in zip(val, vec.T))
    levels.sort(key=lambda row: row[0])
    coeff = np.zeros((len(states), 3), complex)
    for col, (e, idx, vector) in enumerate(levels[:3]):
        coeff[idx, col] = vector
    return levels[3][0]-levels[2][0], spinor, coeff


def _link(first, second, axis, seam):
    # Across a 2π seam, shift the ket momenta by +1, including determinant
    # permutation parity. Inside the grid, momentum labels coincide.
    size, points, _, states, _ = _band_basis()
    perm = np.arange(12).reshape(3, 4)
    if seam:
        perm = np.roll(perm, -1, axis=axis)
    moved = perm.ravel()[states]
    order = np.argsort(moved, axis=1)
    sign = np.prod([np.sign(order[:, j]-order[:, i]) for i, j in combinations(range(4), 2)], axis=0)
    pos = {tuple(row): i for i, row in enumerate(states)}
    idx = [pos[tuple(row)] for row in np.sort(moved, axis=1)]
    overlap = np.sum(first[1][perm.ravel()].conj()*second[1], axis=1)
    factor = sign*np.prod(overlap[states], axis=1)
    return first[2][idx].conj().T @ (factor[:, None]*second[2])


def _mesh(m, n):
    grid = {(x, y): _band(m, 2*np.pi*np.array([x, y])/n) for x, y in product(range(n), repeat=2)}
    gap = min(v[0] for v in grid.values())
    smallest = 1.
    link = np.empty((n, n, 2), complex)
    rng = np.random.default_rng(737)
    unitaries = {key: np.linalg.qr(rng.normal(size=(3, 3))+1j*rng.normal(size=(3, 3)))[0] for key in grid}
    rotated = link.copy()
    for key, state in grid.items():
        for axis in (0, 1):
            dest = list(key)
            dest[axis] = (key[axis]+1) % n
            target = tuple(dest)
            x = _link(state, grid[target], axis, dest[axis] == 0)
            smallest = min(smallest, np.linalg.svd(x, compute_uv=False)[-1])
            link[key][axis] = np.linalg.det(x)
            rotated[key][axis] = np.linalg.det(unitaries[key].conj().T @ x @ unitaries[target])
    row = {"m": m, "mesh": n, "min_gap_34": gap, "min_link_singular": smallest, "chern": None}
    if gap > 1e-8 and smallest > 1e-7:
        def angles(a):
            u, v = a[:, :, 0], a[:, :, 1]
            return np.angle(u*np.roll(v, -1, axis=0)*np.roll(u, -1, axis=1).conj()*v.conj())
        f = angles(link)
        require(np.max(abs(np.exp(1j*f)-np.exp(1j*angles(rotated)))) < 1e-7, "三态规范检查失败")
        row.update({"chern": f.sum()/(2*np.pi), "max_abs_plaquette_phase": np.max(abs(f))})
    return row


def f21(_):
    return [_mesh(m, 6) for m in (-1., -1.9, -2.1)]
def _site_wave(spinor):
    size, points, _, _, _ = _band_basis()
    phase = np.exp(2j*np.pi*(points/size) @ points.T)/np.sqrt(len(points))
    return (phase[:, :, None]*spinor[:, None, :]).reshape(len(points), -1)


def _real_space(first, second, axis, seam):
    """Validate links using full Slater minors and a position-space gauge change."""
    size, points, _, states, _ = _band_basis()
    bra = _site_wave(first[1])
    ket = _site_wave(second[1])
    if seam:
        ket *= np.repeat(np.exp(2j*np.pi*points[:, axis]/size[axis]), 2)
    overlap = bra.conj() @ ket.T
    out = np.zeros((3, 3), complex)
    for base in range(0, len(states), 32):
        subset = states[base:base+32]
        block = overlap[subset[:, None, :, None], states[None, :, None, :]]
        out += first[2][base:base+32].conj().T @ np.linalg.det(block) @ second[2]
    return out


def _all_sectors(state):
    """Projected real-space pair annihilation, without any momentum-sector assumption."""
    size, points, pairs, occ, _ = _band_basis()
    wave = _site_wave(state[1])
    grid = np.arange(12).reshape(*size)
    edges = [(2*i+a, 2*j+b) for axis in range(2)
             for i, j in zip(grid.ravel(), np.roll(grid, -1, axis).ravel())
             for a, b in product(range(2), repeat=2)]
    mat = np.zeros((len(edges), len(pairs), len(occ)), complex)
    rows = {tuple(s): i for i, s in enumerate(pairs)}
    i, j = np.array(edges).T
    for col, conf in enumerate(occ):
        for r, s in combinations(range(4), 2):
            a, b = conf[[r, s]]
            v = rows[tuple(np.delete(conf, [r, s]))]
            mat[:, v, col] = (-1)**(r+s-1)*(wave[a, i]*wave[b, j]-wave[b, i]*wave[a, j])
    op = mat.reshape(-1, len(occ))
    h = op.conj().T @ op
    e = eigh(h, eigvals_only=True, subset_by_index=[0, 3])
    residual = np.linalg.norm(h @ state[2]-state[2]*e[:3])
    return max(abs((e[3]-e[2])-state[0]), residual)


def _filled_band(m, n):
    """Positive control where all links are nonsingular for the specified m."""
    grid = np.indices((n, n))*2*np.pi/n
    x, y = grid
    off = np.sin(x)-1j*np.sin(y)
    z = m+np.cos(x)+np.cos(y)
    spinors = np.linalg.eigh(np.array([[z, off], [off.conj(), -z]]).transpose(2, 3, 0, 1))[1][..., 0]
    a, b = [np.sum(spinors.conj()*np.roll(spinors, -1, axis=i), axis=-1) for i in (0, 1)]
    f = np.angle(a*np.roll(b, -1, axis=0)*np.roll(a, -1, axis=1).conj()*b.conj())
    return f.sum()/(2*np.pi)


def refine(_, reference):
    rows = list(reference)
    for n in (12, 24):
        rows.extend(_mesh(m, n) for m in (-1., -1.9, -2.1))
    state = _band(-1., [.37, .64])
    difference = _all_sectors(state)
    require(difference < 1e-8, "实空间投影与分块结果不符")
    errors = []
    for axis, seam in product((0, 1), (False, True)):
        y = np.array([.37, .64])
        x = y.copy()
        x[axis] += (2*np.pi if seam else 0)-.13
        first = _band(-1., x)
        direct = _real_space(first, state, axis, seam)
        error = abs(direct-_link(first, state, axis, seam)).max()
        require(error < 1e-8, "跨缝行列式复核不符")
        errors.append({"axis": axis, "seam": seam, "link_error": error})
    return {"meshes": rows, "links": errors, "full_sector_difference": difference,
            "antiperiodic_chain": _winding(),
            "filled_lower_band_chern": [_filled_band(m, 24) for m in (-1., -1.9, -2.1)]}
def _winding():
    """Liu & You, Eqs. 4–5 and Fig. 4. This 1D invariant is distinct from Chern."""
    from scipy.optimize import brentq

    def read(n, a, b=0.):
        k = -np.pi + (np.arange(n)+.5)*2*np.pi/n
        z = 1-a*np.exp(1j*k)-b*np.exp(2j*k)
        require(min(abs(z)) > 1e-12, "能隙闭合")
        links = np.roll(z, -1)*z.conjugate()
        phase = np.angle(links)
        margin = np.pi-max(abs(phase))
        turns = sum(phase)/(2*np.pi)
        require(abs(round(turns)-turns) < 1e-10, "相位和不封闭")
        return dict(winding=None if margin < 1e-10 else round(turns), margin_over_pi=margin/np.pi,
                    central_dot=links[n//2-1].real, central_cross=links[n//2-1].imag)

    rows = []
    for n in (16, 32):
        boundary = brentq(lambda a: read(n, a)["central_cross"], .9, 1.1, xtol=1e-14)
        middle = read(n, boundary)
        require(middle["central_dot"] < 0 and middle["winding"] is None and
                abs(boundary-1/np.cos(np.pi/n)) < 1e-12, "未找到反向链接")
        rows.append(dict(N=n, transition=boundary, test=read(n, 1.01), at_boundary=middle))
    pair = [read(16, .5, b) for b in (.58, .62)]
    require(all(x["winding"] == 1 for x in pair), "理想绕数不符")
    return dict(grids=rows, figure5=pair)
