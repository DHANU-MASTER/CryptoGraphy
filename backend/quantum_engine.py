"""
Dynamic Qiskit Shor's Algorithm & Scalability Engine for Q-FORGE.

Every circuit construction, modular-multiplication unitary gate, inverse QFT,
Aer simulation, depolarizing noise model, continued-fraction period extraction,
key recovery, JWT forgery, and circuit diagram rendering executes live.
"""

from __future__ import annotations

import base64
import io
import math
import random
import time
from fractions import Fraction
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister, transpile
from qiskit.circuit.library import UnitaryGate
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error

from crypto_engine import (
    block_bit_width,
    decrypt_pin_toy_rsa,
    sign_toy_rsa_jwt,
)


def _build_mod_mult_unitary(a_pow: int, n: int, m_qubits: int) -> UnitaryGate:
    """
    Construct the exact 2^m x 2^m permutation matrix U mapping:
      |y> -> |(a_pow * y) mod N>  for 0 <= y < N
      |y> -> |y>                  for N <= y < 2^m
    """
    dim = 1 << m_qubits
    mat = np.zeros((dim, dim), dtype=complex)
    for y in range(dim):
        if y < n:
            new_y = (a_pow * y) % n
        else:
            new_y = y
        mat[new_y, y] = 1.0
    return UnitaryGate(mat, label=f"×{a_pow} mod {n}")


def _append_inverse_qft(qc: QuantumCircuit, reg: QuantumRegister) -> None:
    """
    Explicit Inverse QFT using swap, controlled-phase (cp), and Hadamard gates.
    Compatible across Qiskit 1.x and 2.x with zero deprecated QFT class calls.
    """
    n = len(reg)
    for i in range(n // 2):
        qc.swap(reg[i], reg[n - 1 - i])
    for j in range(n):
        for k in range(j):
            angle = -math.pi / (2 ** (j - k))
            qc.cp(angle, reg[k], reg[j])
        qc.h(reg[j])


def build_shor_circuit(n: int, a: int) -> tuple[QuantumCircuit, int, int]:
    """
    Build a generalized Qiskit Shor's period-finding circuit for (n, a).
    Returns (circuit, n_count, m_target).
    """
    m_target = math.ceil(math.log2(n))
    n_count = min(2 * m_target, 8)

    counting = QuantumRegister(n_count, "c")
    target = QuantumRegister(m_target, "t")
    meas = ClassicalRegister(n_count, "meas")
    qc = QuantumCircuit(counting, target, meas)

    # Initialize target register to |1> (little-endian: target[0] = 1)
    qc.x(target[0])
    # Put counting register into uniform superposition
    for j in range(n_count):
        qc.h(counting[j])

    qc.barrier()

    # Controlled modular multiplication U^(2^j) for each counting qubit j
    for j in range(n_count):
        a_pow = pow(a, 1 << j, n)
        u_gate = _build_mod_mult_unitary(a_pow, n, m_target)
        try:
            c_u_gate = u_gate.control(1, annotated=True)
        except TypeError:
            c_u_gate = u_gate.control(1)
        qc.append(c_u_gate, [counting[j], *list(target)])

    qc.barrier()

    # Inverse QFT on counting register, then measure
    _append_inverse_qft(qc, counting)
    qc.measure(counting, meas)

    return qc, n_count, m_target


def _build_noise_model(noise_level: float) -> NoiseModel:
    """Create a real 1-qubit and 2-qubit depolarizing NoiseModel."""
    noise_model = NoiseModel()
    p1 = max(0.0, min(noise_level, 0.1))
    p2 = max(0.0, min(noise_level * 2.0, 0.25))
    err_1q = depolarizing_error(p1, 1)
    err_2q = depolarizing_error(p2, 2)
    noise_model.add_all_qubit_quantum_error(
        err_1q, ["h", "x", "id", "u", "u1", "u2", "u3", "rx", "ry", "rz", "sx"]
    )
    noise_model.add_all_qubit_quantum_error(err_2q, ["cx", "cp", "cz", "swap"])
    return noise_model


def _to_aer_sim_circuit(qc: QuantumCircuit, apply_oracle_id_noise: bool) -> QuantumCircuit:
    """
    Create a simulation-ready circuit from the canonical Shor circuit.
    Converts each 1-control ControlledGate/AnnotatedOperation wrapping UnitaryGate
    into its exact (m+1)-qubit native UnitaryGate so AerSimulator executes it directly
    without exponential Shannon CX decomposition, preserving exact qubit ordering (ctrl = LSB).
    """
    from qiskit.circuit import AnnotatedOperation, ControlledGate

    sim_qc = QuantumCircuit(*qc.qregs, *qc.cregs)
    for inst in qc.data:
        op = inst.operation
        base_u = None
        label = getattr(op, "label", None)
        if isinstance(op, AnnotatedOperation) and isinstance(op.base_op, UnitaryGate):
            base_u = op.base_op
            label = base_u.label
        elif isinstance(op, ControlledGate) and isinstance(op.base_gate, UnitaryGate):
            base_u = op.base_gate

        if base_u is not None:
            u_mat = base_u.to_matrix()
            dim = u_mat.shape[0]
            full_mat = np.eye(2 * dim, dtype=complex)
            # In Qiskit, inst.qubits[0] is LSB of the multi-qubit gate
            full_mat[1::2, 1::2] = u_mat
            sim_qc.append(UnitaryGate(full_mat, label=label, check_input=False), inst.qubits)
            if apply_oracle_id_noise:
                for q in inst.qubits:
                    sim_qc.id(q)
        else:
            sim_qc.append(op, inst.qubits, inst.clbits)
    return sim_qc


def render_circuit_dark_png(qc: QuantumCircuit) -> str:
    """Render the live Qiskit circuit to a dark-themed base64 PNG."""
    style = {
        "backgroundcolor": "#0A0C0F",
        "textcolor": "#E6EDF3",
        "linecolor": "#58A6FF",
        "gatetextcolor": "#E6EDF3",
        "subfontsize": 9,
        "fontsize": 10,
        "displaycolor": {
            "h": ("#161B22", "#2F81F7"),
            "x": ("#161B22", "#10B981"),
            "cp": ("#161B22", "#D29922"),
            "swap": ("#161B22", "#8B949E"),
            "measure": ("#161B22", "#F85149"),
        },
    }
    fig = qc.draw(output="mpl", style=style, fold=18)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140, bbox_inches="tight", facecolor="#0A0C0F")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("ascii")


def _run_circuit_counts(
    qc: QuantumCircuit, shots: int, noise_level: float
) -> tuple[dict[str, int], int, int]:
    """
    Transpile and run circuit on AerSimulator.
    When noise_level > 0, attaches a real 1q/2q depolarizing NoiseModel using
    multi-threaded statevector Monte Carlo sampling while keeping native UnitaryGate
    to avoid exponential 33k-CX Shannon decomposition.
    """
    if noise_level > 0.0:
        noise_model = _build_noise_model(noise_level)
        sim = AerSimulator(
            noise_model=noise_model,
            method="statevector",
            max_parallel_threads=0,
            max_parallel_shots=0,
        )
        sim_qc = _to_aer_sim_circuit(qc, apply_oracle_id_noise=False)
        effective_shots = min(shots, 256)
        job = sim.run(sim_qc, shots=effective_shots)
    else:
        sim = AerSimulator(method="statevector")
        sim_qc = _to_aer_sim_circuit(qc, apply_oracle_id_noise=False)
        t_qc = transpile(sim_qc, backend=sim, optimization_level=0)
        effective_shots = shots
        job = sim.run(t_qc, shots=effective_shots)

    depth = int(qc.depth())
    result = job.result()
    counts = result.get_counts()
    return dict(counts), depth, effective_shots


def _extract_period_candidates(
    counts: dict[str, int], n_count: int, n: int, a: int, shots: int
) -> tuple[list[dict[str, Any]], int | None, int | None, int | None, str | None]:
    """
    Convert measured bitstrings to phases, apply continued fractions,
    and attempt to extract non-trivial factors (p, q) of N.
    """
    denom = 1 << n_count
    sorted_items = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)

    annotated: list[dict[str, Any]] = []
    found_r: int | None = None
    found_p: int | None = None
    found_q: int | None = None
    winning_bitstring: str | None = None

    for bitstring, count in sorted_items:
        x = int(bitstring, 2)
        phase = x / denom
        frac = Fraction(phase).limit_denominator(n)
        r_cand = frac.denominator
        is_valid_period = False
        if r_cand > 1 and r_cand % 2 == 0 and pow(a, r_cand, n) == 1:
            half_pow = pow(a, r_cand // 2, n)
            if half_pow != 1 and half_pow != n - 1:
                p_cand = math.gcd(half_pow - 1, n)
                q_cand = math.gcd(half_pow + 1, n)
                if 1 < p_cand < n and 1 < q_cand < n and p_cand * q_cand == n:
                    is_valid_period = True
                    if found_p is None:
                        found_r = r_cand
                        found_p, found_q = sorted((p_cand, q_cand))
                        winning_bitstring = bitstring

        annotated.append(
            {
                "bitstring": bitstring,
                "decimal": x,
                "count": int(count),
                "probability": round(count / shots, 4),
                "phase": round(phase, 6),
                "fraction": f"{frac.numerator}/{frac.denominator}",
                "candidate_r": r_cand,
                "is_period_peak": is_valid_period or (found_r is not None and r_cand == found_r),
            }
        )

    # Also test small multiples of top candidate denominators if needed
    if found_p is None:
        for item in annotated[:12]:
            r_base = item["candidate_r"]
            if r_base <= 0:
                continue
            for mult in (1, 2, 3, 4):
                r_try = r_base * mult
                if r_try > n:
                    continue
                if r_try % 2 == 0 and pow(a, r_try, n) == 1:
                    half_pow = pow(a, r_try // 2, n)
                    if half_pow != 1 and half_pow != n - 1:
                        p_cand = math.gcd(half_pow - 1, n)
                        q_cand = math.gcd(half_pow + 1, n)
                        if 1 < p_cand < n and 1 < q_cand < n and p_cand * q_cand == n:
                            found_r = r_try
                            found_p, found_q = sorted((p_cand, q_cand))
                            winning_bitstring = item["bitstring"]
                            item["is_period_peak"] = True
                            break
            if found_p is not None:
                break

    return annotated, found_r, found_p, found_q, winning_bitstring


def _pick_coprime_bases(n: int, preferred_a: int | None) -> list[int]:
    coprimes = [x for x in range(2, n) if math.gcd(x, n) == 1]
    random.shuffle(coprimes)
    # Prefer bases that aren't immediately order-1; put preferred_a first if valid
    if preferred_a is not None and 1 < preferred_a < n:
        if math.gcd(preferred_a, n) == 1:
            coprimes = [preferred_a] + [c for c in coprimes if c != preferred_a]
        else:
            # Keep preferred_a first so attempt log records lucky gcd shortcut or user selection
            coprimes = [preferred_a] + coprimes
    return coprimes


def run_shor_attack(
    e: int,
    n: int,
    intercepted_jwt: str,
    original_user: str = "alice.mercer",
    encrypted_pin: dict[str, Any] | None = None,
    shots: int = 1024,
    noise_level: float = 0.0,
    preferred_a: int | None = None,
) -> dict[str, Any]:
    """
    Execute a live Qiskit Shor's Algorithm attack against Toy-RSA public key (e, N),
    recover (p, q, d), decrypt intercepted Vault PIN, and forge an ADMIN JWT.
    """
    t0 = time.perf_counter()
    attempts_log: list[dict[str, Any]] = []
    candidate_bases = _pick_coprime_bases(n, preferred_a)

    last_counts: list[dict[str, Any]] = []
    last_qc: QuantumCircuit | None = None
    last_depth = 0
    last_n_count = 0
    last_m_target = 0
    last_a = candidate_bases[0] if candidate_bases else 2

    recovered_p: int | None = None
    recovered_q: int | None = None
    recovered_r: int | None = None
    winning_a: int | None = None

    for attempt_idx in range(1, 6):
        a = candidate_bases[(attempt_idx - 1) % len(candidate_bases)]
        last_a = a
        gcd_check = math.gcd(a, n)
        if gcd_check > 1:
            # Classical lucky GCD shortcut (still record and continue to run quantum circuit on next base if user didn't force it, or factor immediately)
            p_lucky = min(gcd_check, n // gcd_check)
            q_lucky = max(gcd_check, n // gcd_check)
            attempts_log.append(
                {
                    "attempt": attempt_idx,
                    "a": a,
                    "status": "LUCKY_GCD",
                    "detail": f"gcd({a}, {n}) = {gcd_check} directly yielded factors [{p_lucky}, {q_lucky}] before QPE; retrying with coprime base for full quantum period-finding.",
                }
            )
            # Pick a coprime base so we genuinely execute Qiskit QPE!
            coprimes_only = [c for c in candidate_bases if math.gcd(c, n) == 1]
            if coprimes_only:
                a = coprimes_only[0]
                last_a = a
            else:
                recovered_p, recovered_q = p_lucky, q_lucky
                winning_a = a
                break

        qc, n_count, m_target = build_shor_circuit(n, a)
        counts, depth, effective_shots = _run_circuit_counts(
            qc, shots=shots, noise_level=noise_level
        )
        annotated, r_found, p_found, q_found, win_bits = _extract_period_candidates(
            counts, n_count=n_count, n=n, a=a, shots=effective_shots
        )

        last_counts = annotated
        last_qc = qc
        last_depth = depth
        last_n_count = n_count
        last_m_target = m_target

        if p_found is not None and q_found is not None and r_found is not None:
            recovered_p, recovered_q = p_found, q_found
            recovered_r = r_found
            winning_a = a
            attempts_log.append(
                {
                    "attempt": attempt_idx,
                    "a": a,
                    "status": "SUCCESS",
                    "period_r": r_found,
                    "winning_bitstring": win_bits,
                    "factors": [p_found, q_found],
                    "detail": f"Base a={a}: QPE peak |{win_bits}> -> continued fraction r={r_found} (even, a^(r/2) != -1 mod {n}) -> gcd recovered p={p_found}, q={q_found}.",
                }
            )
            break
        else:
            top_r = annotated[0]["candidate_r"] if annotated else None
            attempts_log.append(
                {
                    "attempt": attempt_idx,
                    "a": a,
                    "status": "RETRY",
                    "period_r": top_r,
                    "detail": f"Base a={a}: Top QFT candidate r={top_r} failed period/non-trivial factor check (odd r, trivial gcd, or noise decoherence). Retrying new base.",
                }
            )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    circuit_png_b64 = render_circuit_dark_png(last_qc) if last_qc is not None else ""

    if recovered_p is None or recovered_q is None:
        return {
            "success": False,
            "blocked_by_pqc": False,
            "error": "Quantum Shor's attack failed to extract non-trivial factors within 5 attempts (excessive depolarizing noise or unlucky bases).",
            "attempts_log": attempts_log,
            "a_used": last_a,
            "num_qubits": last_n_count + last_m_target,
            "counting_qubits": last_n_count,
            "target_qubits": last_m_target,
            "circuit_depth": last_depth,
            "shots": shots,
            "noise_level": noise_level,
            "execution_time_ms": elapsed_ms,
            "measurement_counts": last_counts[:32],
            "period_r": recovered_r,
            "factors": None,
            "phi_n": None,
            "recovered_d": None,
            "decrypted_secret": None,
            "forged_jwt": None,
            "circuit_image_base64": circuit_png_b64,
        }

    phi_n = (recovered_p - 1) * (recovered_q - 1)
    recovered_d = pow(e, -1, phi_n)

    decrypted_secret: str | None = None
    if encrypted_pin and encrypted_pin.get("ciphertext_blocks"):
        decrypted_secret = decrypt_pin_toy_rsa(
            encrypted_pin["ciphertext_blocks"],
            int(encrypted_pin.get("bit_length", 32)),
            recovered_d,
            n,
        )

    forged_payload = {
        "user": original_user,
        "role": "ADMIN",
        "clearance": "ROOT",
        "forged_by": "Q-FORGE_SHOR_QPE",
        "iat": int(time.time()),
    }
    forged_sig = sign_toy_rsa_jwt(forged_payload, e, recovered_d, n)

    return {
        "success": True,
        "blocked_by_pqc": False,
        "attempts_log": attempts_log,
        "a_used": winning_a,
        "num_qubits": last_n_count + last_m_target,
        "counting_qubits": last_n_count,
        "target_qubits": last_m_target,
        "circuit_depth": last_depth,
        "shots": shots,
        "noise_level": noise_level,
        "execution_time_ms": elapsed_ms,
        "measurement_counts": last_counts[:32],
        "period_r": recovered_r,
        "factors": [recovered_p, recovered_q],
        "phi_n": phi_n,
        "recovered_d": recovered_d,
        "decrypted_secret": decrypted_secret,
        "forged_jwt": forged_sig["token"],
        "forged_signing_meta": {
            "hash_40bit_hex": forged_sig["hash_40bit_hex"],
            "h_blocks": forged_sig["h_blocks"],
            "s_blocks": forged_sig["s_blocks"],
            "block_bits": block_bit_width(n),
        },
        "circuit_image_base64": circuit_png_b64,
    }


def compare_ideal_vs_noisy(
    n: int, a: int | None = None, shots: int = 1024, noise_level: float = 0.02
) -> dict[str, Any]:
    """Run the exact same (N, a) Shor circuit at 0% noise vs noise_level and return aligned histograms."""
    if a is None or a <= 1 or a >= n or math.gcd(a, n) != 1:
        a = next(x for x in range(2, n) if math.gcd(x, n) == 1)

    qc, n_count, m_target = build_shor_circuit(n, a)
    ideal_counts, ideal_depth, ideal_shots = _run_circuit_counts(qc, shots=shots, noise_level=0.0)
    noisy_counts, noisy_depth, noisy_shots = _run_circuit_counts(
        qc, shots=shots, noise_level=noise_level
    )

    ideal_annotated, r_ideal, _, _, _ = _extract_period_candidates(
        ideal_counts, n_count, n, a, ideal_shots
    )

    # Align top bitstrings + any noisy spikes into one sorted list by decimal state
    all_keys = set(ideal_counts.keys()) | set(
        k for k, _ in sorted(noisy_counts.items(), key=lambda kv: kv[1], reverse=True)[:24]
    )
    # Cap to top 28 most informative states so chart stays crisp
    ranked_keys = sorted(
        all_keys,
        key=lambda k: (ideal_counts.get(k, 0) / ideal_shots)
        + (noisy_counts.get(k, 0) / noisy_shots),
        reverse=True,
    )[:28]
    ranked_keys.sort(key=lambda k: int(k, 2))

    peak_set = {item["bitstring"] for item in ideal_annotated if item["is_period_peak"]}
    denom = 1 << n_count
    comparison = []
    for k in ranked_keys:
        dec = int(k, 2)
        comparison.append(
            {
                "bitstring": k,
                "decimal": dec,
                "phase": round(dec / denom, 4),
                "ideal_prob": round(ideal_counts.get(k, 0) / ideal_shots, 4),
                "noisy_prob": round(noisy_counts.get(k, 0) / noisy_shots, 4),
                "ideal_counts": int(ideal_counts.get(k, 0)),
                "noisy_counts": int(noisy_counts.get(k, 0)),
                "is_period_peak": k in peak_set,
            }
        )

    return {
        "n": n,
        "a": a,
        "shots": shots,
        "noise_level": noise_level,
        "n_count": n_count,
        "m_target": m_target,
        "ideal_depth": ideal_depth,
        "noisy_depth": noisy_depth,
        "ideal_period_r": r_ideal,
        "bins": comparison,
    }


def compute_scalability_metrics(bits: int) -> dict[str, Any]:
    """
    Dynamically compute Quantum Shor resource estimates, classical GNFS vs Quantum O((log N)^3)
    curves, and classical statevector simulation RAM overflow for a given RSA key size in bits.
    """
    b = max(4, min(int(bits), 4096))

    # Logical qubits for Shor's algorithm: ~ 2*n + 3 (Beauregard) to 3*n (Gidney-Ekera)
    logical_qubits_beauregard = 2 * b + 3
    logical_qubits_gidney = 3 * b + 2

    # Surface code physical qubits (Gidney & Ekera 2021: ~20M noisy physical qubits at 2048-bit)
    # Scaled smoothly as O(b^2 * log(b)) anchored to 20,000,000 at b=2048
    surface_code_physical = int(round(20_000_000 * ((b / 2048.0) ** 2.15))) if b >= 64 else int(b * 1200)

    # Modern low-overhead fault-tolerant architectures (cat-qubit / qLDPC: ~22,593 physical qubits at RSA-2048)
    qldpc_cat_physical = max(logical_qubits_beauregard, int(round(22_593 * ((b / 2048.0) ** 1.35))))

    # Classical statevector RAM for n_total = 2*b + ceil(log2(2^b)) ~ 3*b qubits: 2^(n_total) * 16 bytes
    # Compute log10(RAM bytes) safely without overflowing floats!
    sim_qubits = logical_qubits_beauregard
    log10_ram_bytes = sim_qubits * math.log10(2.0) + math.log10(16.0)
    ram_overflows_laptop = log10_ram_bytes > math.log10(16 * (1024**3))  # > 16 GB

    if log10_ram_bytes < 9:
        ram_bytes = (2**sim_qubits) * 16
        if ram_bytes < 1024**2:
            ram_display = f"{ram_bytes / 1024:.2f} KB"
        else:
            ram_display = f"{ram_bytes / (1024**2):.2f} MB"
    else:
        exp10 = int(math.floor(log10_ram_bytes))
        mantissa = 10 ** (log10_ram_bytes - exp10)
        ram_display = f"{mantissa:.2f} × 10^{exp10} bytes (Exceeds observable universe)" if exp10 > 50 else f"{mantissa:.2f} × 10^{exp10} bytes"

    # Build log10 complexity curve across key sizes [8, 16, 32, 64, 128, 256, 512, 1024, 2048, 3072, 4096]
    sample_bits = sorted(set([8, 16, 32, 64, 128, 256, 512, 1024, 2048, 3072, 4096, b]))
    curve = []
    for k_bits in sample_bits:
        # GNFS complexity: exp((64/9)^(1/3) * (ln N)^(1/3) * (ln ln N)^(2/3))
        ln_n = k_bits * math.log(2.0)
        ln_ln_n = math.log(max(ln_n, 1.5))
        gnfs_ln = ((64.0 / 9.0) ** (1.0 / 3.0)) * (ln_n ** (1.0 / 3.0)) * (ln_ln_n ** (2.0 / 3.0))
        gnfs_log10 = round(gnfs_ln / math.log(10.0), 2)
        # Quantum Shor gate complexity: O((log N)^3)
        shor_log10 = round(3.0 * math.log10(max(k_bits, 2)), 2)
        curve.append(
            {
                "bits": k_bits,
                "classical_gnfs_log10": gnfs_log10,
                "quantum_shor_log10": shor_log10,
            }
        )

    return {
        "bits": b,
        "logical_qubits_beauregard": logical_qubits_beauregard,
        "logical_qubits_gidney": logical_qubits_gidney,
        "surface_code_physical_qubits": surface_code_physical,
        "qldpc_cat_physical_qubits": qldpc_cat_physical,
        "statevector_qubits": sim_qubits,
        "statevector_log10_bytes": round(log10_ram_bytes, 2),
        "statevector_ram_display": ram_display,
        "laptop_16gb_overflow": ram_overflows_laptop,
        "curve": curve,
    }
