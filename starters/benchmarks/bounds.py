"""A feasible state and a dual certificate for each side of the B32 spin interval."""
import json

import numpy as np
from scipy.linalg import eigh, null_space

from common import require


def _sector(n, electrons, paulis):
    # Construct transitions in parallel by Pauli masks. The solver in spins.py
    # uses explicit transitions one determinant at a time and diagonalises S².
    orbitals = np.arange(n)
    occ = (np.arange(2**n)[:, None] >> orbitals) & 1
    mag = occ[:, ::2] - occ[:, 1::2]
    words = np.flatnonzero((mag.sum(1) == 0) & (occ.sum(1) == electrons))
    idx = np.full(2**n, -1)
    idx[words] = np.arange(len(words))
    ham = np.zeros((len(words),)*2)
    for term in paulis:
        ops = term["ops"]
        flip = sum(1 << i for a, i in ops if a in "XY")
        power = sum(a == "Y" for a, i in ops)
        require(power % 2 == 0, "需要实 Pauli 表")
        parity = occ[words][:, [i for a, i in ops if a in "ZY"]].sum(1) + power//2
        dst = idx[words ^ flip]
        src = np.flatnonzero(dst >= 0)
        ham[dst[src], src] += term["coeff_Ha"] * (-1.)**parity[src]
    require(np.max(abs(ham-ham.T)) < 1e-11, "Pauli 矩阵不对称")
    raised = np.zeros((2**n, len(words)), dtype=np.int8)
    for j in range(n//2):
        down = np.flatnonzero(mag[words, j] == -1)
        raised[words[down] ^ (3 << (2*j)), down] = 1
    spin_zero = null_space(raised[raised.any(axis=1)].astype(float))
    return ham, np.diag(.25*mag[words, 0]*mag[words, 1]), spin_zero


def _extreme(h, a, eps):
    """Maximise <A> subject to <H> <= eps. H here means H-E0.

    The largest eigenvalue of A - μ H plus μ eps bounds every mixed
    state from above. At crossings a mixture brackets the energy budget.
    """
    def trial(mu):
        val, vec = eigh(a-mu*h, subset_by_index=[len(h)-1]*2)
        v = vec[:, 0]
        return mu, v @ h @ v, v @ a @ v, val[0] + mu*eps

    upper = trial(0.)
    if upper[1] <= eps:
        return {"feasible": upper[2], "bound": upper[3], "multiplier": 0.,
                "witness_excess_mHa": [1e3*upper[1]], "witness_weights": [1.]}
    lower = trial(1.)
    while lower[1] > eps:
        require(lower[0] < 1e7, "能量约束无可行点")
        lower = trial(2*lower[0])
    for _ in range(56):
        mid = trial((upper[0]+lower[0])/2)
        if mid[1] > eps:
            upper = mid
        else:
            lower = mid
        p = (eps-lower[1])/(upper[1]-lower[1])
        attained = p*upper[2]+(1-p)*lower[2]
        if -1e-10 < mid[3]-attained < 1e-10:
            break
    require(-1e-9 < mid[3]-attained < 1e-7, "对偶界未闭合")
    return {"feasible": attained, "bound": mid[3], "multiplier": mid[0],
            "witness_excess_mHa": [1e3*upper[1], 1e3*lower[1]], "witness_weights": [p, 1-p]}


def copper(inputs, reference):
    tables = json.loads(inputs["cu2o2_hamiltonians.json"])["hamiltonians"]
    result = []
    for n, electrons in [(6, 4), (8, 4), (14, 10)]:
        h, a, q = _sector(n, electrons, tables[str(n)])
        energy, u = eigh(h, subset_by_index=[0, 0])
        c0 = u[:, 0] @ a @ u[:, 0]
        ref = next(r for r in reference if r["qubits"] == n)
        check = max(abs(energy[0]-ref["singlet_Ha"]), abs(c0-ref["C_singlet"]))
        require(check < 1e-8 and np.linalg.norm(q.T @ u) > 1-1e-9, "单重态参照不符")
        h -= energy[0]*np.eye(len(h))
        a -= c0*np.eye(len(a))
        for kind, x, y in [("M=0", h, a), ("S=0", q.T @ h @ q, q.T @ a @ q)]:
            plus = _extreme(x, y, .001)
            minus = _extreme(x, -y, .001)
            worst = max(plus["feasible"], minus["feasible"])
            bound = max(plus["bound"], minus["bound"])
            result.append({"qubits": n, "sector": kind, "dimension": len(x),
                           "reference_max_difference": check, "energy_budget_mHa": 1.,
                           "C_reference": c0, "increase": plus, "decrease": minus,
                           "max_abs_error": [worst, bound],
                           "verdict": "counterexample" if worst > .01 else (
                               "bounded" if bound <= .01 else "unresolved")})
    return result
