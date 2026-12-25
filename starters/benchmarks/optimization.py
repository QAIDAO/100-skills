"""Exact small problems and calibrated finite-budget comparisons."""
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from itertools import combinations, product
import io
import json
import math
import re
from zipfile import ZipFile

import numpy as np
from scipy.sparse import load_npz

from common import file_buffer, require


def b20(inputs):
    """Read only the numeric block of the pinned Q71 file. Never deserialize the pickle."""
    blob = file_buffer(inputs).read()
    require(blob[142:147] == b"B\x88\x9d\x00\x00", "Q71 数据段位置错误")
    q = np.frombuffer(blob, dtype="<f8", count=71**2, offset=147).reshape(71, 71)
    require(np.isfinite(q).all(), "非有限系数")
    # Solve exactly for the binary floating-point coefficients. A common power
    # of two lets the bounding and pruning use Python's unbounded integers.
    ratios = [[float(x).as_integer_ratio() for x in row] for row in q]
    scale = max(d for row in ratios for _, d in row)
    coeff = [[n * (scale // d) for n, d in row] for row in ratios]
    pair = [[coeff[i][j] + coeff[j][i] for j in range(71)] for i in range(71)]
    require(all(pair[i][j] >= 0 for i, j in combinations(range(71), 2)), "存在负交叉项，需要其他下界")
    best, selected, nodes = 0, (), 0

    def visit(current, candidates, chosen):
        nonlocal best, selected, nodes
        nodes += 1
        if current < best:
            best, selected = current, chosen
        # Dropping every remaining nonnegative pair interaction gives a lower bound.
        if current + sum(v for _, v in candidates) >= best:
            return
        vertex, change = min(candidates, key=lambda t: t[1])
        others = [(i, cost) for i, cost in candidates if i != vertex]
        take = [(i, cost + pair[vertex][i]) for i, cost in others if cost + pair[vertex][i] < 0]
        visit(current + change, take, chosen + (vertex,))
        visit(current, others, chosen)

    visit(0, [(i, row[i]) for i, row in enumerate(coeff) if row[i] < 0], ())
    mask = np.zeros(71)
    mask[list(selected)] = 1
    require(abs(mask @ q @ mask - best / scale) < 1e-10, "最优见证回代失败")
    return {"uniform_mean": (q.sum() + q.trace()) / 4, "exact_min": best / scale,
            "selected_zero_based": sorted(selected), "branch_nodes": nodes}


def _cell_archive(archive, cell):
    scale = 100_000

    def arr(name):
        member = f"data/LFP_{cell}/DWave_data/input/{name}.txt"
        values = [Decimal(x) * scale for x in archive.read(member).decode("ascii").split()]
        require(all(x == int(x) for x in values), "系数超出五位十进制精度")
        return np.array(values, dtype=np.float64)

    constant = arr("cConstNew").item()
    fields = [arr("aVecNew_" + s) for s in ("Li", "e")]
    within = [np.triu(arr(f"bMatNew_{s}_{s}").reshape(16, 16), 1) for s in ("Li", "e")]
    across = arr("bMatNew_Li_e").reshape(16, 16)
    bound = abs(constant) + sum(abs(m).sum() for m in (*fields, *within, across))
    require(bound < 2**53, "整数内积不再保证能由 binary64 精确表示")
    return constant, fields, within, across


def _sector(model, number):
    constant, fields, within, across = model
    items = list(combinations(range(16), number))
    x = np.zeros((len(items), 16))
    x[np.arange(len(items))[:, None], items] = 1
    lithium, electrons = [x @ h + (x * (x @ m)).sum(axis=1) for h, m in zip(fields, within)]
    # Build the cross energy using two eight-bit subset tables. In particular,
    # no 12870 x 12870 dense matrix is retained for the half-filled sector.
    masks = (x @ (1 << np.arange(16))).astype(int)
    table = ((np.arange(256)[:, None] >> np.arange(8)) & 1).astype(float)
    first, second, ties, witness = math.inf, math.inf, 0, None
    coupling = across @ x.T
    low, high = table @ coupling[:8], table @ coupling[8:]
    for start in range(0, len(x), 96):
        block = masks[start:start+96]
        energy = low[block & 255] + high[block >> 8]
        energy += (constant + lithium[start:start+96])[:, None]
        energy += electrons
        level = energy.min()
        if level < first:
            second, first, ties = first, level, 0
            i, j = np.unravel_index(energy.argmin(), energy.shape)
            witness = (items[start+i], items[j])
        if level == first:
            ties += np.count_nonzero(energy == first)
            second = min(second, np.min(energy, where=energy > first, initial=math.inf))
        else:
            second = min(second, level)
    a, b = witness
    value = constant + sum(fields[0][list(a)]) + sum(fields[1][list(b)])
    value += sum(within[k][i, j] for k, mask in enumerate(witness) for i, j in combinations(mask, 2))
    value += sum(across[i, j] for i in a for j in b)
    require(value == first, "未通过独立逐项重算")
    return {"N_each": number, "configurations": len(items) ** 2, "energy_eV_16FU": first / 100_000,
            "degeneracy": ties, "gap_meV_per_FU": (second-first) / 1600,
            "Li_and_e_sites_zero_based": witness}


def m06(inputs):
    names = ("1x2x2", "1x4x1")
    models = {}
    if "data.zip" in inputs:
        with ZipFile(file_buffer(inputs)) as archive:
            models = {cell: _cell_archive(archive, cell) for cell in names}
    else:
        data = json.loads(inputs["M06-coefficients.json"])["cells"]
        for cell in names:
            row = data[cell]
            models[cell] = (row["constant"], np.array(row["linear"], float),
                            np.array(row["upper"], float), np.array(row["cross"], float))
    return {cell: [_sector(model, n) for n in (4, 8, 12)] for cell, model in models.items()}


def _contacts(word):
    # Tutorial mask: the two most significant bits are auxiliary. Insert the
    # fixed turns in little-endian order and walk the tetrahedral lattice.
    bits = "0100" + word[-1] + "1" + word[-7:-1][::-1]
    directions = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)])
    steps = [(-1)**k * directions[int(bits[2*k:2*k+2], 2)] for k in range(6)]
    xyz = np.cumsum([(0, 0, 0), *steps], axis=0)
    if len(set(map(tuple, xyz))) < 7:
        return None
    return tuple((i, j) for i, j in combinations(range(7), 2)
                 if j > i+1 and (xyz[i] - xyz[j]) @ (xyz[i] - xyz[j]) == 3)


def b10(inputs):
    notebook = json.load(file_buffer(inputs))
    terms = []
    for cell in notebook["cells"]:
        for output in cell.get("outputs", []):
            text = "".join(output.get("text", output.get("data", {}).get("text/plain", [])))
            terms.extend(re.findall(r"(?m)^([+-]?)\s*([0-9.]+)\s*\*\s*([IZ]{9})\s*$", text))
    require(len(terms) == 77, "教程打印的 I/Z 项数已改变")
    diagonal = np.zeros(512)
    for sign, value, pauli in terms:
        mask = int(pauli.replace("I", "0").replace("Z", "1"), 2)
        diagonal += float(sign + value) * np.array([(-1)**((x & mask).bit_count()) for x in range(512)])
    words = [format(x, "09b") for x in range(512)]
    contacts = [_contacts(word) for word in words]
    winners = np.flatnonzero(abs(diagonal - diagonal.min()) < 1e-9)
    counter = Counter(c for c in contacts if c is not None)
    ground_graphs = {contacts[x] for x in winners if contacts[x] is not None}
    return {"terms": len(terms), "legal": sum(counter.values()), "contact_graphs": len(counter),
            "ground_energy": diagonal.min(), "ground_words": [words[x] for x in winners],
            "ground_contact_graphs_zero_based": sorted(ground_graphs),
            "uniform_word_ground_rate": len(winners) / 512,
            "uniform_word_ground_contact_rate": sum(counter[c] for c in ground_graphs) / 512,
            "uniform_graph_ground_contact_rate": len(ground_graphs) / len(counter)}


def _maximum_cliques(adj):
    # Enumerate all cliques in strictly increasing vertex order. No result is
    # made available to the proposal or repair stages.
    best = []

    def walk(chosen, remaining):
        if not remaining:
            if not best or len(best[0]) < len(chosen):
                best.clear()
            if not best or len(best[0]) == len(chosen):
                best.append(chosen)
        while remaining:
            vertex = min(remaining)
            remaining.remove(vertex)
            walk(chosen + (vertex,), remaining & adj[vertex])
    walk((), set(range(len(adj))))
    return set(best)


def _repair(selected, adj):
    """Shrink by lowest induced degree, then grow by largest global degree."""
    members = set(selected)
    if not members:
        return ()
    while True:
        degree, vertex = min((len(members & adj[v]), v) for v in members)
        if degree == len(members) - 1:
            break
        members.remove(vertex)
    candidates = set.intersection(*(adj[i] for i in members))
    while candidates:
        vertex = min(candidates, key=lambda i: (-len(adj[i]), i))
        members.add(vertex)
        candidates &= adj[vertex]
    return tuple(sorted(members))


def b11(inputs):
    graph = load_npz(io.BytesIO(inputs["TACE-AS_A.npz"])).toarray().astype(int)
    samples = load_npz(io.BytesIO(inputs["TACE-AS.npz"])).toarray()
    require(graph.shape == (24, 24) and graph.sum() == 324 and np.array_equal(graph, graph.T)
            and not graph.trace() and samples.shape == (50_000, 24), "图或点击表尺寸错误")
    adj = [set(np.flatnonzero(row)) for row in graph]
    cliques = _maximum_cliques(adj)
    # Conditioned on four distinct vertices, the common squeezing scale drops out.
    weights, event = [], []
    for a, b, c, d in combinations(range(24), 4):
        matching = graph[a, b]*graph[c, d] + graph[a, c]*graph[b, d] + graph[a, d]*graph[b, c]
        weights.append(matching**2)
        event.append(matching == 3)  # all six edges present
    # Threshold clicks are a separate distribution, including empty samples.
    test = samples[10_000:]
    random = np.random.default_rng(4421).exponential(size=test.shape)
    choices = [np.argsort(random, axis=1), np.argsort(random / graph.sum(axis=0), axis=1)]
    outcomes = np.zeros((len(test), 3, 2), dtype=float)
    for row, entry in enumerate(test):
        chosen = np.flatnonzero(entry)
        for arm, subset in enumerate((chosen, *(x[row, :len(chosen)] for x in choices))):
            raw = set(subset)
            outcomes[row, arm, 0] = bool(raw) and all(raw - {i} <= adj[i] for i in raw)
            outcomes[row, arm, 1] = _repair(raw, adj) in cliques
    blocks = outcomes[:, :, 1].reshape(40, 1000, 3).mean(axis=1)
    diffs = blocks[:, :1] - blocks[:, 1:]
    # Bonferroni-adjusted two-sided intervals for both paired contrasts.
    from scipy.stats import t
    width = t.ppf(1 - .05 / 4, 39) * diffs.std(axis=0, ddof=1) / math.sqrt(40)
    return {"max_size": len(next(iter(cliques))), "max_count": len(cliques),
            "ideal_collision_free_four": {"subsets": len(weights), "clique_uniform": np.mean(event),
                                          "clique_matching_squared": np.average(event, weights=weights)},
            "arms": ["threshold", "uniform", "degree"], "test_mean_clicks": test.sum(axis=1).mean(),
            "nonempty_clique_rate": outcomes[:, :, 0].mean(axis=0),
            "repaired_maximum_rate": outcomes[:, :, 1].mean(axis=0),
            "paired_simultaneous_95": np.stack((diffs.mean(axis=0)-width, diffs.mean(axis=0)+width), axis=1)}


def b21(_):
    paths = {"ABDF": 3.0, "ACDF": 3.2, "ACEF": 3.2}
    rows = []
    for tau in (0.25, 0.5, 1.0, 2.0):
        weights = {k: math.exp(-v/tau) for k, v in paths.items()}
        through_b = weights["ABDF"] / sum(weights.values())
        rows.append({"tau": tau, "B": through_b, "C": 1-through_b, "shortest_path_TV": 1-through_b})
    return {"channel_crossing_tau": .2/math.log(2), "rows": rows}


def b23(_):
    def score(i):
        k = i if i < 56 else i - 24
        # Shift the reference point to the origin. All boxes use units 1/210.
        return k % 8, 3 - (k // 8 % 4), (3*k+1) % 11

    def volume(group):
        return math.prod(map(min, zip(*(score(i) for i in group))))

    def union(trio):
        return (sum(volume((i,)) for i in trio) - sum(volume(pair) for pair in combinations(trio, 2))
                + volume(trio))

    indices = range(32, 64)
    front = [i for i in indices if not any(score(i) != score(j) and all(
        a <= b for a, b in zip(score(i), score(j))) for j in indices)]
    triples = {c: union(c) for c in combinations(indices, 3)}
    best = max(triples.values())
    ties = [c for c, v in triples.items() if v == best]
    return {"holdout_triples": len(triples), "distinct_vectors": len(set(map(score, indices))),
            "pareto_ids": front, "hypervolume_fraction": str(Fraction(best, 210)),
            "best_example": ties[0], "best_count": len(ties)}


def b24(_):
    results = []
    for n in (4, 8):
        def cost(js):
            return sum((i + 2*j) % 5 for i, j in enumerate(js)) + 2 * sum(
                a == b for a, b in zip(js, js[1:]))

        counts = Counter(cost(js) for js in product(range(3), repeat=n))
        dp = [2*j for j in range(3)]
        for i in range(1, n):
            dp = [(i+2*j) % 5 + min(old + 2*(prev == j) for prev, old in enumerate(dp)) for j in range(3)]
        require(min(counts) == min(dp), "动态规划与穷举不符")
        results.append({"groups": n, "feasible": sum(counts.values()), "optimum": min(dp),
                        "degeneracy": counts[min(dp)], "unconditional_uniform_feasibility": 3**n / 2**(3*n)})
    return results


def c10(_):
    rows = []
    for cap, goals in product((3, 2), product((1, 2), repeat=2)):
        feasible = []
        for x, y, z, w in product(range(5), repeat=4):
            a, b, c = x + 2*y, x+w, z+w
            if a > cap or b > 4 or c > 4 or x+z < goals[0] or y+w < goals[1]:
                continue
            price = 4*a + 5*b + 9*c + x + 2*y + 3*z + w + 2*sum(v > 0 for v in (x, y, z, w))
            feasible.append((price, (a, b, c), (x, y, z, w)))
        value, buy, flow = min(feasible)
        rows.append({"A_capacity": cap, "demand": goals, "cost": value, "purchase_ABC": buy,
                     "edge_batches": flow, "number_of_optima": sum(v == value for v, _, _ in feasible)})
    return rows


def check_schedule(model, table, wait):
    """Validate every operation independently, including work outside the optimized window."""
    jobs = model["jobs"]
    require(len(table) == sum(map(len, jobs)), "工序总数不符")
    scheduled = {(j, i): (m, start, end) for j, i, m, start, end in table}
    machines = defaultdict(list)
    expired = []
    for j, job in enumerate(jobs):
        ready = 0
        for i, choices in enumerate(job):
            require((j, i) in scheduled, "缺失工序")
            m, start, end = scheduled[j, i]
            durations = {c["machine"]: c["processing"] for c in choices}
            require(m in durations and start >= ready and end - start == durations[m], "工序不可执行")
            if i == 1 and start - ready > wait:
                expired.append(j)
            ready = end
            machines[m].append((start, end))
    for slots in machines.values():
        slots.sort()
        require(all(x[1] <= y[0] for x, y in zip(slots, slots[1:])), "机器时间重叠")
    return {"wait_limit": wait, "expired_jobs": expired, "makespan": max(row[-1] for row in table)}


def c13(inputs):
    model = json.load(file_buffer(inputs))
    jobs = model["jobs"]
    machine = [0] * model["machines"]
    ready = [0] * len(jobs)
    step = [0] * len(jobs)
    table = []
    # Earliest finishing operation; break ties by start, job, then machine.
    while len(table) < sum(map(len, jobs)):
        options = []
        for j, job in enumerate(jobs):
            if step[j] < len(job):
                for c in job[step[j]]:
                    m = c["machine"]
                    start = max(ready[j], machine[m])
                    options.append((start + c["processing"], start, j, m))
        end, start, j, m = min(options)
        table.append([j, step[j], m, start, end])
        ready[j] = machine[m] = end
        step[j] += 1
    work = [sum(min(c["processing"] for c in op) for op in job) for job in jobs]
    return {"rule": "earliest_finish", "lower_bound_makespan": max(max(work), math.ceil(sum(work)/len(machine))),
            "checks": [check_schedule(model, table, w) for w in (2, 5, 10)],
            "columns": ["job", "operation", "machine", "start", "end"], "table": table}


def c09(_):
    """Periodic, constant-shift Lennard-Jones energy before continuous relaxation."""
    rows = []
    epsilon, sigma, cutoff = 0.014, 3.65, 9.91

    def lj(r2):
        term = (sigma**2 / r2) ** 3
        return 4 * epsilon * term * (term-1)

    for scale in (1, 0.98, 1.02):
        side = 5.653 * scale
        sites = np.array(list(product((0, .5), repeat=3))) * side
        extent = math.ceil(cutoff / side + .5)
        images = np.array(list(product(range(-extent, extent+1), repeat=3))) * side
        mat = np.zeros((8, 8))
        for a, b in product(range(8), repeat=2):
            squared = np.sum((sites[a] - sites[b] + images)**2, axis=1)
            inside = squared[(squared > 0) & (squared < cutoff**2)]
            mat[a, b] = sum(lj(inside) - lj(cutoff**2))
        bits = np.array(list(product(range(2), repeat=8)))
        energy = np.einsum("bi,ij,bj->b", bits, mat, bits) / 2
        clipped = np.minimum(mat, 1.0)
        np.fill_diagonal(clipped, np.diag(mat))
        capped = np.einsum("bi,ij,bj->b", bits, clipped, bits) / 2
        winners = bits[abs(energy - energy.min()) < 1e-10]
        rows.append({"side_A": side, "discrete_min_eV": energy.min(), "discrete_masks": winners,
                     "capped_min_eV": capped.min(), "max_cap_shift_eV": np.max(energy-capped)})
    return rows
