"""B22 入门：母体 BODIPY-1 光敏剂的双态 SS-ADAPT-VQE 与有限测量预算。

做四件事，仅依赖 numpy、scipy、pyscf，全部在笔记本 CPU 上完成：
1. 核对题库和热身目录的母体 BODIPY-1（21 原子）坐标及 SHA-256；
2. 经典基线：真空 RHF/cc-pVDZ（231 AO），在共享 canonical RHF 前沿轨道做 CAS(4e,4o) 精确单重态对角化，
   核验 ⟨S²⟩ = 0、S₀→S₁ 垂直激发能与跃迁偶极振子强度（加 --all 再算 CAS6/CAS8 检验活性空间偏移）；
3. 量子端：8 自旋轨道 Jordan–Wigner 编码（Ms=0 扇区 36 维），从正交单重态参考态出发，
   以权重 2:1 运行共享酉双态 SS-ADAPT-VQE（12 个守粒子数与总自旋的单重态算符池，解析伴随梯度）；
4. 测量审计：用张量 Walsh–Hadamard 迹变换将 256×256 JW 哈密顿量精确分解为 361 个 Pauli 项（atol=1e-12），
   对 360 个非恒等项执行每项 256 / 4096 / 16384 shots 的 32 次独立二项采样，复现等分预算仍超 0.05 eV 门的结论。

运行：python starters/B22/run.py [--all] [--out results.json]
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
for _env_key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_env_key, "1")
os.environ.setdefault("OMP_NUM_THREADS", "4")

import numpy as np
from pyscf import ao2mo, fci, gto, mcscf, scf
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import check, question_input, verified_bytes  # noqa: E402

HARTREE_TO_EV = 27.211386245988
BODIPY1_XYZ_SHA256 = "a0fe9820e46647a114ec98ac7d9327f6de3859ce4fe9db8d775fdaedd9554039"

# 单量子比特 2×2 块向 {I, X, Y, Z} 展开的迹投影矩阵
T_PAULI_1Q = 0.5 * np.array(
    [
        [1.0, 0.0, 0.0, 1.0],
        [0.0, 1.0, 1.0, 0.0],
        [0.0, 1.0j, -1.0j, 0.0],
        [1.0, 0.0, 0.0, -1.0],
    ],
    dtype=np.complex128,
)


def fermion_step(bits: int, mode: int, create: bool) -> tuple[int, int] | None:
    occupied = (bits >> mode) & 1
    if occupied == int(create):
        return None
    sign = -1 if (bits & ((1 << mode) - 1)).bit_count() % 2 else 1
    return bits ^ (1 << mode), sign


def apply_fermion_string(bits: int, operations: list[tuple[int, bool]]) -> tuple[int, int] | None:
    phase = 1
    for mode, create in operations:
        out = fermion_step(bits, mode, create)
        if out is None:
            return None
        bits, sign = out
        phase *= sign
    return bits, phase


def build_jw_hamiltonian(h1: np.ndarray, eri: np.ndarray) -> np.ndarray:
    """按分块 α(0..m-1) 后 β(m..2m-1) 的 Jordan–Wigner 顺序构造不含核能的 2^(2m) 稠密哈密顿量。"""
    m = len(h1)
    dim = 1 << (2 * m)
    terms: list[tuple[float, list[tuple[int, bool]]]] = []
    for p, q in np.ndindex(h1.shape):
        val = float(h1[p, q])
        if abs(val) > 0.0:
            for spin in range(2):
                terms.append((val, [(q + spin * m, False), (p + spin * m, True)]))
    for p, q, r, s in np.ndindex(eri.shape):
        val = float(eri[p, q, r, s])
        if abs(val) > 0.0:
            for sigma in range(2):
                for tau in range(2):
                    terms.append(
                        (
                            0.5 * val,
                            [
                                (q + sigma * m, False),
                                (s + tau * m, False),
                                (r + tau * m, True),
                                (p + sigma * m, True),
                            ],
                        )
                    )
    dense = np.zeros((dim, dim), dtype=np.float64)
    for bits in range(dim):
        for coeff, ops in terms:
            out = apply_fermion_string(bits, ops)
            if out is not None:
                dense[out[0], bits] += coeff * out[1]
    return dense


def pauli_decompose_n_qubits(mat: np.ndarray, n_qubits: int, atol: float = 1e-12) -> tuple[list[str], np.ndarray, np.ndarray]:
    """用逐比特张量缩并（Walsh–Hadamard 迹变换）精确提取全部 |c_P| > atol 的 Pauli 项。"""
    axes_perm = [idx for q in range(n_qubits) for idx in (q, q + n_qubits)]
    tensor = mat.astype(np.complex128).reshape((2,) * (2 * n_qubits)).transpose(axes_perm).reshape((4,) * n_qubits)
    for ax in range(n_qubits):
        tensor = np.tensordot(T_PAULI_1Q, tensor, axes=([1], [ax]))
        tensor = np.moveaxis(tensor, 0, ax)
    flat = tensor.ravel().real
    nz = np.flatnonzero(np.abs(flat) > atol)
    alphabet = "IXYZ"
    labels = []
    for idx in nz:
        v = int(idx)
        chars = []
        for _ in range(n_qubits):
            chars.append(alphabet[v & 3])
            v >>= 2
        labels.append("".join(reversed(chars)))
    return labels, flat[nz].copy(), nz


def pauli_expectations_from_state(psi: np.ndarray, n_qubits: int, nz_indices: np.ndarray) -> np.ndarray:
    """对 2^n 维纯态矢精确计算指定非零 Pauli 串的期望值 ⟨ψ|P|ψ⟩。"""
    rho = np.outer(psi, psi.conj())
    axes_perm = [idx for q in range(n_qubits) for idx in (q, q + n_qubits)]
    tensor = rho.reshape((2,) * (2 * n_qubits)).transpose(axes_perm).reshape((4,) * n_qubits)
    two_t = 2.0 * T_PAULI_1Q
    for ax in range(n_qubits):
        tensor = np.tensordot(two_t, tensor, axes=([1], [ax]))
        tensor = np.moveaxis(tensor, 0, ax)
    return tensor.ravel().real[nz_indices].copy()


def run_casci_singlet(mf: scf.hf.RHF, mol: gto.Mole, n_orb: int) -> dict:
    """在共享 canonical RHF 前沿轨道运行 CAS(n,n) 单重态 CASCI，返回前两根能量、能隙与振子强度。"""
    t0 = time.time()
    cas = mcscf.CASCI(mf, n_orb, n_orb)
    cas.canonicalization = False
    cas.fcisolver = fci.direct_spin0.FCI(mol)
    cas.fcisolver.nroots = 3
    cas.fcisolver.conv_tol = 1e-10
    cas.fcisolver.max_cycle = 150
    cas.kernel()

    h1, ecore = cas.get_h1eff()
    eri = ao2mo.restore(1, cas.get_h2eff(), n_orb)
    mo_act = mf.mo_coeff[:, cas.ncore : cas.ncore + n_orb]
    dip_ints = np.einsum("pi,xpq,qj->xij", mo_act, mol.intor("int1e_r", comp=3), mo_act)

    s2_vals = [float(fci.spin_op.spin_square(ci, n_orb, (n_orb // 2, n_orb // 2))[0]) for ci in cas.ci]
    if not (all(abs(s2) < 1e-6 for s2 in s2_vals) and bool(np.all(cas.fcisolver.converged))):
        raise RuntimeError("CASCI 未收敛或未得到单重态")

    energies = np.asarray(cas.e_tot, dtype=np.float64)
    tdm1 = fci.direct_spin1.trans_rdm1(cas.ci[0], cas.ci[1], n_orb, (n_orb // 2, n_orb // 2))
    mu = np.einsum("xij,ji->x", dip_ints, tdm1)
    gap_ha = float(energies[1] - energies[0])
    osc = float((2.0 / 3.0) * gap_ha * (mu @ mu))
    return {
        "norb": n_orb,
        "h1": h1,
        "eri": eri,
        "ecore": float(ecore),
        "dipoles": dip_ints,
        "energies_ha": energies,
        "gap_ev": gap_ha * HARTREE_TO_EV,
        "osc": osc,
        "elapsed_s": time.time() - t0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="B22 母体 BODIPY-1 双态 SS-ADAPT-VQE 与有限测量预算基准")
    parser.add_argument("--all", action="store_true", help="同时计算 CAS(6e,6o) 与 CAS(8e,8o) 活性空间对照")
    parser.add_argument("--out", type=Path, default=HERE / "results.json", help="结果 JSON 输出路径")
    args = parser.parse_args()

    xyz = verified_bytes(HERE / "bodipy1.xyz", BODIPY1_XYZ_SHA256)
    if xyz != question_input(HERE, "bodipy1.xyz"):
        raise ValueError("B22 题库与热身的母体几何不同")
    atom_spec = "\n".join(xyz.decode("utf-8").splitlines()[2:])

    t_rhf = time.time()
    mol = gto.M(atom=atom_spec, basis="cc-pvdz", charge=0, spin=0, verbose=0, max_memory=4000)
    mf = scf.RHF(mol)
    mf.max_cycle = 100
    mf.conv_tol = 1e-10
    mf.kernel()
    if not mf.converged:
        raise RuntimeError("BODIPY-1 RHF/cc-pVDZ 未收敛")
    print(f"RHF/cc-pVDZ（{mol.natm} 原子，{mol.nao_nr()} AO）：E_RHF = {mf.e_tot:.10f} Ha（{time.time() - t_rhf:.1f}s）")

    spaces = (4, 6, 8) if args.all else (4,)
    cas_rows: dict[int, dict] = {}
    print(f"\n{'空间':>8} {'S0/Ha':>18} {'S1/Ha':>18} {'能隙/eV':>12} {'振子强度':>12} {'耗时/s':>8}")
    for n_orb in spaces:
        row = run_casci_singlet(mf, mol, n_orb)
        cas_rows[n_orb] = row
        print(
            f"{f'CAS({n_orb},{n_orb})':>8} {row['energies_ha'][0]:18.10f} {row['energies_ha'][1]:18.10f}"
            f" {row['gap_ev']:12.6f} {row['osc']:12.6f} {row['elapsed_s']:8.1f}"
        )

    # 8 比特 JW 编码与 Ms=0（Nα=2, Nβ=2，36 维）双态 SS-ADAPT-VQE
    t_vqe = time.time()
    cas4 = cas_rows[4]
    m = 4
    dim = 1 << (2 * m)
    h_full = build_jw_hamiltonian(cas4["h1"], cas4["eri"])
    alpha_strs = list(map(int, fci.cistring.make_strings(range(m), 2)))
    indices = np.array([a + (b << m) for a in alpha_strs for b in alpha_strs], dtype=int)
    h_sec = h_full[np.ix_(indices, indices)]
    ecore = cas4["ecore"]

    def op_matrix(ops: list[tuple[int, bool]]) -> np.ndarray:
        z = np.zeros((dim, dim), dtype=np.float64)
        for b in range(dim):
            res = apply_fermion_string(b, ops)
            if res is not None:
                z[res[0], b] = res[1]
        return z

    def spin_free_e(p: int, q: int) -> np.ndarray:
        return op_matrix([(q, False), (p, True)]) + op_matrix([(q + m, False), (p + m, True)])

    s_plus = sum(op_matrix([(p + m, False), (p, True)]) for p in range(m))
    s_minus = s_plus.T
    s_z = np.diag([0.5 * ((b & 15).bit_count() - (b >> 4).bit_count()) for b in range(dim)])
    s2_sec = (0.5 * (s_plus @ s_minus + s_minus @ s_plus) + s_z @ s_z)[np.ix_(indices, indices)]

    ev_sec, vec_sec = np.linalg.eigh(h_sec)
    spin_sec = np.einsum("ij,ij->j", vec_sec, s2_sec @ vec_sec)
    singlet_idx = np.flatnonzero(np.abs(spin_sec) < 1e-6)[:2]
    ref_e = ev_sec[singlet_idx]
    if not (float(np.max(np.abs(ref_e + ecore - cas4["energies_ha"][:2]))) < 1e-8):
        raise RuntimeError("CAS(4,4) 低能根与独立对角化不一致")

    pool = []
    for p, q in itertools.combinations(range(m), 2):
        for label, t_op in (
            ("orbital", spin_free_e(p, q)),
            ("pair", op_matrix([(q, False), (q + m, False), (p + m, True), (p, True)])),
        ):
            g_op = t_op - t_op.T
            g_small = g_op[np.ix_(indices, indices)]
            w_eig, v_eig = np.linalg.eigh(1j * g_small)
            pool.append({"label": f"{label}-{p}-{q}", "G": g_small, "w": w_eig, "v": v_eig})

    x_ref = np.zeros((len(indices), 2), dtype=np.float64)
    hf_det = 3 + (3 << 4)
    x_ref[int(np.where(indices == hf_det)[0][0]), 0] = 1.0
    single_exc = spin_free_e(2, 1)[np.ix_(indices, indices)] @ x_ref[:, 0]
    x_ref[:, 1] = single_exc / np.linalg.norm(single_exc)

    weights = np.array([2.0, 1.0])
    chosen: list[int] = []
    angles = np.zeros(0, dtype=np.float64)

    def pool_rotation(k: int, theta: float) -> np.ndarray:
        item = pool[k]
        return (item["v"] * np.exp(-1j * theta * item["w"])) @ item["v"].conj().T

    def objective(theta_vec: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
        states = [x_ref.astype(np.complex128)]
        for k, th in zip(chosen, theta_vec):
            states.append(pool_rotation(k, float(th)) @ states[-1])
        y = states[-1]
        back = (h_sec @ y) * weights
        val = float(np.sum(y.conj() * back).real)
        grads = []
        for idx in range(len(theta_vec) - 1, -1, -1):
            grads.append(2.0 * float(np.sum(back.conj() * (pool[chosen[idx]]["G"] @ states[idx + 1])).real))
            back = pool_rotation(chosen[idx], float(theta_vec[idx])).conj().T @ back
        return val, np.array(grads[::-1], dtype=np.float64), y

    for _ in range(24):
        _, _, y_cur = objective(angles)
        pool_grads = np.array([2.0 * np.sum(((h_sec @ y_cur) * weights).conj() * (p["G"] @ y_cur)).real for p in pool])
        best_k = int(np.argmax(np.abs(pool_grads)))
        if float(np.max(np.abs(pool_grads))) < 1e-6:
            break
        chosen.append(best_k)
        angles = np.r_[angles, 0.0]
        fit = minimize(
            lambda a: objective(a)[:2],
            angles,
            jac=True,
            method="L-BFGS-B",
            options={"maxiter": 300, "ftol": 1e-13, "gtol": 1e-8},
        )
        angles = fit.x

    _, _, y_opt = objective(angles)
    e_adapt = np.einsum("ij,ij->j", y_opt.conj(), h_sec @ y_opt).real
    s2_adapt = np.einsum("ij,ij->j", y_opt.conj(), s2_sec @ y_opt).real
    if not (float(np.max(np.abs(s2_adapt))) < 1e-6 and float(abs(np.vdot(y_opt[:, 0], y_opt[:, 1]))) < 1e-10):
        raise RuntimeError("变分态未通过单重态和正交性检查")

    mu_ops = [
        sum(cas4["dipoles"][axis, p, q] * spin_free_e(p, q) for p, q in itertools.product(range(m), repeat=2))
        for axis in range(3)
    ]
    mu_adapt = np.array([np.vdot(y_opt[:, 0], op[np.ix_(indices, indices)] @ y_opt[:, 1]) for op in mu_ops])
    gap_adapt_ha = float(e_adapt[1] - e_adapt[0])
    gap_adapt_ev = gap_adapt_ha * HARTREE_TO_EV
    osc_adapt = float((2.0 / 3.0) * gap_adapt_ha * np.vdot(mu_adapt, mu_adapt).real)
    print(
        f"\nSS-ADAPT-VQE（{len(chosen)} 步收敛，{time.time() - t_vqe:.2f}s）："
        f"gap = {gap_adapt_ev:.6f} eV（误差 {abs(gap_adapt_ev - cas4['gap_ev']):.2e} eV），"
        f"振子强度 = {osc_adapt:.6f}"
    )

    # 精确 361 项 Pauli 分解与有限测量采样
    labels, coeffs, nz_idx = pauli_decompose_n_qubits(h_full, 8, atol=1e-12)
    nonidentity_count = sum(lbl != "I" * 8 for lbl in labels)
    full_states = []
    for root in range(2):
        sv = np.zeros(dim, dtype=np.complex128)
        sv[indices] = y_opt[:, root]
        full_states.append(sv)
    expectations = np.stack([pauli_expectations_from_state(sv, 8, nz_idx) for sv in full_states])

    rmse_by_budget: dict[int, float] = {}
    print(f"\nPauli 分解：总项数 {len(labels)}，非恒等项 {nonidentity_count}")
    print(f"{'每项 shots':>12} {'32次能隙RMSE/eV':>18} {'解析标准差/eV':>16}")
    for budget in (256, 4096, 16384):
        est_roots = []
        var_total = 0.0
        for root in range(2):
            rng = np.random.default_rng(220401 + 100000 * root + budget)
            vals = np.full(32, ecore, dtype=np.float64)
            for lbl, c_val, exp_val in zip(labels, coeffs, expectations[root]):
                if lbl == "I" * 8:
                    vals += c_val
                    continue
                cnt = rng.binomial(budget, np.clip(0.5 * (1.0 + exp_val), 0.0, 1.0), size=32)
                vals += c_val * (2.0 * cnt / budget - 1.0)
                var_total += (c_val * c_val) * max(0.0, 1.0 - exp_val * exp_val) / budget
            est_roots.append(vals)
        gap_samples_ev = (est_roots[1] - est_roots[0]) * HARTREE_TO_EV
        rmse_ev = float(np.sqrt(np.mean((gap_samples_ev - cas4["gap_ev"]) ** 2)))
        analytic_se_ev = float(np.sqrt(var_total) * HARTREE_TO_EV)
        rmse_by_budget[budget] = rmse_ev
        print(f"{budget:12d} {rmse_ev:18.6f} {analytic_se_ev:16.6f}")

    results: dict[str, float | int] = {
        "E_RHF": float(mf.e_tot),
        "gap_CAS4": cas4["gap_ev"],
        "gap_SSADAPT": gap_adapt_ev,
        "oscillator_strength_CAS4": cas4["osc"],
        "oscillator_strength_SSADAPT": osc_adapt,
        "adapt_iterations": len(chosen),
        "nonidentity_paulis": nonidentity_count,
        "shot_gap_rmse_256": rmse_by_budget[256],
        "shot_gap_rmse_4096": rmse_by_budget[4096],
        "shot_gap_rmse_16384": rmse_by_budget[16384],
    }
    if args.all:
        results["gap_CAS6"] = cas_rows[6]["gap_ev"]
        results["gap_CAS8"] = cas_rows[8]["gap_ev"]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    sys.exit(0 if check(results, HERE / "expected.json", "full" if args.all else "quick") else 1)


if __name__ == "__main__":
    main()
