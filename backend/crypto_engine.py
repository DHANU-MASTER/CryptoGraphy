"""
Dynamic Cryptographic Engines for Q-FORGE:
1. Toy-RSA JWT & Vault PIN Engine (vulnerable to Shor's Algorithm).
2. Pure-Python Module-LWE / Dilithium-style Lattice Signature Engine (PQC_LATTICE).
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import secrets
import time
from dataclasses import dataclass, field
from typing import Any

import numpy as np

PRESET_MODULI = [15, 21, 33, 35, 39, 51, 55, 65, 77]

# --- Module-LWE (ML-DSA / Dilithium-inspired) Parameters ---
PQC_N = 64
PQC_Q = 8380417  # 2^23 - 2^13 + 1 (Dilithium prime)
PQC_K = 2
PQC_L = 2
PQC_ETA = 2
PQC_TAU = 16
PQC_GAMMA1 = 16384  # 2^14
PQC_GAMMA2 = (PQC_Q - 1) // 88  # 95232
PQC_BETA = PQC_TAU * PQC_ETA  # 32


def b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def _is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0:
        return False
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def validate_odd_semiprime(n: int) -> tuple[int, int]:
    """
    Validate that n is an odd semiprime (product of two distinct odd primes) in [15, 77].
    Used ONLY internally on the Victim Server side during key generation.
    """
    if not isinstance(n, int) or n < 15 or n > 77 or n % 2 == 0:
        raise ValueError("Modulus N must be an odd semiprime between 15 and 77.")
    for p in range(3, int(math.isqrt(n)) + 1, 2):
        if n % p == 0:
            q = n // p
            if p != q and _is_prime(p) and _is_prime(q):
                return (p, q)
            raise ValueError(f"N={n} is not a product of two distinct odd primes.")
    raise ValueError(f"N={n} is prime, not a semiprime.")


def choose_public_exponent(phi: int) -> int:
    """Select a small public exponent e coprime to phi(N), preferring d != e when possible."""
    candidates = [7, 5, 3, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43]
    valid = [e for e in candidates if 1 < e < phi and math.gcd(e, phi) == 1]
    if not valid:
        for e in range(3, phi, 2):
            if math.gcd(e, phi) == 1:
                valid.append(e)
                break
    if not valid:
        raise ValueError(f"No valid public exponent found for phi={phi}")
    for e in valid:
        if pow(e, -1, phi) != e:
            return e
    return valid[0]


def block_bit_width(n: int) -> int:
    """Largest integer k such that 2^k < N."""
    return (n - 1).bit_length() - 1


def chunk_bits(bitstring: str, k: int) -> list[int]:
    return [int(bitstring[i : i + k], 2) for i in range(0, len(bitstring), k)]


def unchunk_bits(blocks: list[int], total_bits: int, k: int) -> str:
    parts: list[str] = []
    remaining = total_bits
    for blk in blocks:
        width = min(k, remaining)
        parts.append(format(blk, f"0{width}b"))
        remaining -= width
    return "".join(parts)


def compute_jwt_hash_blocks(signing_input: str, n: int) -> tuple[str, list[int], int]:
    """Compute SHA-256(header.payload), extract first 40 bits, split into k-bit blocks (< N)."""
    digest = hashlib.sha256(signing_input.encode("utf-8")).digest()
    first_five = digest[:5]
    val_40 = int.from_bytes(first_five, "big")
    bitstring = format(val_40, "040b")
    k = block_bit_width(n)
    blocks = chunk_bits(bitstring, k)
    return first_five.hex(), blocks, k


def sign_toy_rsa_jwt(payload: dict[str, Any], e: int, d: int, n: int) -> dict[str, Any]:
    """Dynamically sign a JWT using chunked 40-bit SHA-256 + Toy-RSA modular exponentiation."""
    k = block_bit_width(n)
    header = {"alg": "TOY-RSA-SHA256", "typ": "JWT", "k": k}
    header_b64 = b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}"

    hash_hex, h_blocks, _ = compute_jwt_hash_blocks(signing_input, n)
    s_blocks = [pow(h, d, n) for h in h_blocks]

    byte_w = max(1, (n.bit_length() + 7) // 8)
    sig_bytes = b"".join(s.to_bytes(byte_w, "big") for s in s_blocks)
    sig_b64 = b64url_encode(sig_bytes)

    return {
        "token": f"{signing_input}.{sig_b64}",
        "hash_40bit_hex": hash_hex,
        "h_blocks": h_blocks,
        "s_blocks": s_blocks,
        "block_bits": k,
    }


def verify_toy_rsa_jwt(token: str, e: int, n: int) -> dict[str, Any]:
    """Mathematically verify every signature block s_i^e mod N == h_i against SHA-256(header.payload)."""
    parts = token.strip().split(".")
    if len(parts) != 3:
        return {"valid": False, "reason": "Malformed JWT: expected 3 dot-separated segments."}

    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(b64url_decode(header_b64).decode("utf-8"))
        payload = json.loads(b64url_decode(payload_b64).decode("utf-8"))
        sig_bytes = b64url_decode(sig_b64)
    except Exception as exc:
        return {"valid": False, "reason": f"JWT decoding error: {exc}"}

    if header.get("alg") != "TOY-RSA-SHA256":
        return {
            "valid": False,
            "reason": f"Algorithm mismatch: server requires TOY-RSA-SHA256, got {header.get('alg')}.",
            "header": header,
            "payload": payload,
        }

    signing_input = f"{header_b64}.{payload_b64}"
    hash_hex, expected_h, k = compute_jwt_hash_blocks(signing_input, n)
    byte_w = max(1, (n.bit_length() + 7) // 8)

    if len(sig_bytes) != len(expected_h) * byte_w:
        return {
            "valid": False,
            "reason": f"Signature block count mismatch: expected {len(expected_h)} blocks.",
            "header": header,
            "payload": payload,
        }

    s_blocks = [
        int.from_bytes(sig_bytes[i * byte_w : (i + 1) * byte_w], "big")
        for i in range(len(expected_h))
    ]
    recovered_h = [pow(s, e, n) for s in s_blocks]
    matches = [r == h for r, h in zip(recovered_h, expected_h)]
    valid = all(matches)

    return {
        "valid": valid,
        "reason": "All SHA-256 RSA signature blocks verified."
        if valid
        else "Cryptographic signature verification failed: s_i^e mod N != h_i.",
        "header": header,
        "payload": payload,
        "hash_40bit_hex": hash_hex,
        "expected_h_blocks": expected_h,
        "recovered_h_blocks": recovered_h,
        "s_blocks": s_blocks,
        "block_bits": k,
        "block_matches": matches,
    }


def encrypt_pin_toy_rsa(pin: str, e: int, n: int) -> dict[str, Any]:
    """Encrypt a short ASCII secret (e.g., 4-digit Vault PIN) using k-bit block Toy-RSA."""
    raw = pin.encode("utf-8")
    bits = "".join(format(b, "08b") for b in raw)
    k = block_bit_width(n)
    m_blocks = chunk_bits(bits, k)
    c_blocks = [pow(m, e, n) for m in m_blocks]
    return {
        "ciphertext_blocks": c_blocks,
        "bit_length": len(bits),
        "block_bits": k,
        "ciphertext_hex": "".join(f"{c:02x}" for c in c_blocks),
    }


def decrypt_pin_toy_rsa(ciphertext_blocks: list[int], bit_length: int, d: int, n: int) -> str:
    """Decrypt Toy-RSA k-bit blocks using private exponent d."""
    k = block_bit_width(n)
    m_blocks = [pow(c, d, n) for c in ciphertext_blocks]
    bits = unchunk_bits(m_blocks, bit_length, k)
    raw = bytes(int(bits[i : i + 8], 2) for i in range(0, len(bits), 8))
    return raw.decode("utf-8", errors="replace")


# ==============================================================================
# Pure-Python Module-LWE / Dilithium-Style Lattice Signature (PQC_LATTICE)
# ==============================================================================

def _poly_mul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Multiply two polynomials in Z_q[x]/(x^N + 1) using exact integer convolution."""
    conv = np.convolve(a.astype(np.int64), b.astype(np.int64))
    res = conv[:PQC_N].copy()
    res[: PQC_N - 1] -= conv[PQC_N:]
    return np.mod(res, PQC_Q)


def _mat_vec_mul(mat: list[list[np.ndarray]], vec: list[np.ndarray]) -> list[np.ndarray]:
    out = []
    for row in mat:
        acc = np.zeros(PQC_N, dtype=np.int64)
        for a_ij, v_j in zip(row, vec):
            acc = (acc + _poly_mul(a_ij, v_j)) % PQC_Q
        out.append(acc)
    return out


def _poly_vec_mul(scalar_poly: np.ndarray, vec: list[np.ndarray]) -> list[np.ndarray]:
    return [_poly_mul(scalar_poly, v) for v in vec]


def _center_mod(arr: np.ndarray) -> np.ndarray:
    """Map [0, q-1] to [-(q-1)/2, (q-1)/2]."""
    half = PQC_Q // 2
    return np.where(arr > half, arr - PQC_Q, arr)


def _inf_norm_vec(vec: list[np.ndarray]) -> int:
    return max(int(np.max(np.abs(_center_mod(v)))) for v in vec)


def _decompose_high_low(r_vec: list[np.ndarray]) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Dilithium-style Decompose(r, 2*gamma2) into (HighBits, LowBits)."""
    step = 2 * PQC_GAMMA2
    high_list: list[np.ndarray] = []
    low_list: list[np.ndarray] = []
    for r in r_vec:
        r_mod = np.mod(r, PQC_Q).astype(np.int64)
        r0 = np.mod(r_mod, step)
        r0 = np.where(r0 > PQC_GAMMA2, r0 - step, r0)
        diff = r_mod - r0
        # Handle boundary wrap at q - 1 (exact Dilithium Decompose rule)
        at_top = diff == (PQC_Q - 1)
        r1 = np.where(at_top, 0, diff // step)
        r0 = np.where(at_top, r0 - 1, r0)
        high_list.append(r1.astype(np.int64))
        low_list.append(r0.astype(np.int64))
    return high_list, low_list


def _expand_matrix_a(rho: bytes) -> list[list[np.ndarray]]:
    """Deterministically expand public seed rho into k x l matrix A over R_q."""
    mat: list[list[np.ndarray]] = []
    for i in range(PQC_K):
        row: list[np.ndarray] = []
        for j in range(PQC_L):
            xof = hashlib.shake_256(rho + bytes([i, j])).digest(PQC_N * 4)
            raw = np.frombuffer(xof, dtype=np.uint32).astype(np.int64)
            row.append(np.mod(raw, PQC_Q))
        mat.append(row)
    return mat


def _sample_challenge_poly(c_seed: bytes) -> np.ndarray:
    """Deterministically map 32-byte c_seed to a sparse polynomial in {-1, 0, 1} with weight tau."""
    xof = hashlib.shake_256(c_seed).digest(256)
    poly = np.zeros(PQC_N, dtype=np.int64)
    signs = int.from_bytes(xof[:8], "big")
    used: set[int] = set()
    idx = 8
    count = 0
    while count < PQC_TAU:
        if idx >= len(xof):
            xof = hashlib.shake_256(c_seed + idx.to_bytes(2, "big")).digest(256)
            idx = 0
        pos = xof[idx] % PQC_N
        idx += 1
        if pos not in used:
            used.add(pos)
            sign = 1 if ((signs >> count) & 1) == 0 else -1
            poly[pos] = sign % PQC_Q
            count += 1
    return poly


def _encode_high_bits(w1: list[np.ndarray]) -> bytes:
    return b"".join(arr.astype(np.int32).tobytes() for arr in w1)


@dataclass
class LatticeKeypair:
    rho: bytes
    A: list[list[np.ndarray]]
    t: list[np.ndarray]
    s1: list[np.ndarray]
    s2: list[np.ndarray]
    pk_digest: str = field(init=False)

    def __post_init__(self) -> None:
        t_bytes = b"".join(arr.astype(np.int32).tobytes() for arr in self.t)
        self.pk_digest = hashlib.sha256(self.rho + t_bytes).hexdigest()

    def public_summary(self) -> dict[str, Any]:
        t_bytes = b"".join(arr.astype(np.int32).tobytes() for arr in self.t)
        return {
            "scheme": "ML-DSA-SIM (Module-LWE)",
            "ring": f"Z_{PQC_Q}[x]/(x^{PQC_N} + 1)",
            "dimensions": f"{PQC_K}x{PQC_L}",
            "q": PQC_Q,
            "n_ring": PQC_N,
            "gamma1": PQC_GAMMA1,
            "gamma2": PQC_GAMMA2,
            "tau": PQC_TAU,
            "rho_hex": self.rho.hex(),
            "t_preview": [int(v) for v in self.t[0][:8]],
            "t_b64_prefix": b64url_encode(t_bytes)[:48] + "...",
            "pk_fingerprint": self.pk_digest[:24],
        }


def generate_lattice_keypair() -> LatticeKeypair:
    rho = secrets.token_bytes(32)
    A = _expand_matrix_a(rho)
    rng = np.random.default_rng()
    s1 = [np.mod(rng.integers(-PQC_ETA, PQC_ETA + 1, size=PQC_N, dtype=np.int64), PQC_Q) for _ in range(PQC_L)]
    s2 = [np.mod(rng.integers(-PQC_ETA, PQC_ETA + 1, size=PQC_N, dtype=np.int64), PQC_Q) for _ in range(PQC_K)]
    As1 = _mat_vec_mul(A, s1)
    t = [(a_i + s_i) % PQC_Q for a_i, s_i in zip(As1, s2)]
    return LatticeKeypair(rho=rho, A=A, t=t, s1=s1, s2=s2)


def sign_lattice_jwt(payload: dict[str, Any], kp: LatticeKeypair) -> dict[str, Any]:
    header = {"alg": "ML-DSA-LATTICE", "typ": "JWT", "ring": f"Zq[x]/(x^{PQC_N}+1)"}
    header_b64 = b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}"

    mu = hashlib.sha256(kp.pk_digest.encode("ascii") + signing_input.encode("utf-8")).digest()
    rng = np.random.default_rng()

    rejections = 0
    for _ in range(256):
        y = [
            np.mod(rng.integers(-(PQC_GAMMA1 - 1), PQC_GAMMA1 + 1, size=PQC_N, dtype=np.int64), PQC_Q)
            for _ in range(PQC_L)
        ]
        w = _mat_vec_mul(kp.A, y)
        w1, _ = _decompose_high_low(w)
        c_seed = hashlib.sha256(mu + _encode_high_bits(w1)).digest()
        c_poly = _sample_challenge_poly(c_seed)

        cs1 = _poly_vec_mul(c_poly, kp.s1)
        z = [(y_i + cs1_i) % PQC_Q for y_i, cs1_i in zip(y, cs1)]
        if _inf_norm_vec(z) >= PQC_GAMMA1 - PQC_BETA:
            rejections += 1
            continue

        cs2 = _poly_vec_mul(c_poly, kp.s2)
        w_minus_cs2 = [(w_i - cs2_i) % PQC_Q for w_i, cs2_i in zip(w, cs2)]
        w1_check, r0 = _decompose_high_low(w_minus_cs2)
        if max(int(np.max(np.abs(r0_i))) for r0_i in r0) >= PQC_GAMMA2 - PQC_BETA:
            rejections += 1
            continue
        if any(not np.array_equal(a, b) for a, b in zip(w1_check, w1)):
            rejections += 1
            continue

        z_centered = [_center_mod(z_i).astype(np.int32).tolist() for z_i in z]
        sig_obj = {"c": b64url_encode(c_seed), "z": z_centered}
        sig_b64 = b64url_encode(json.dumps(sig_obj, separators=(",", ":")).encode("utf-8"))
        return {
            "token": f"{signing_input}.{sig_b64}",
            "rejection_samples": rejections,
            "z_inf_norm": _inf_norm_vec(z),
            "c_seed_hex": c_seed.hex()[:16],
        }

    raise RuntimeError("Lattice signature rejection sampling exceeded maximum attempts.")


def verify_lattice_jwt(token: str, kp: LatticeKeypair) -> dict[str, Any]:
    parts = token.strip().split(".")
    if len(parts) != 3:
        return {"valid": False, "reason": "Malformed JWT: expected 3 segments."}

    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(b64url_decode(header_b64).decode("utf-8"))
        payload = json.loads(b64url_decode(payload_b64).decode("utf-8"))
        sig_obj = json.loads(b64url_decode(sig_b64).decode("utf-8"))
    except Exception as exc:
        return {"valid": False, "reason": f"JWT decoding error: {exc}"}

    if header.get("alg") != "ML-DSA-LATTICE":
        return {
            "valid": False,
            "reason": f"PQC Rejection: Server is patched to ML-DSA-LATTICE; rejected legacy '{header.get('alg')}' token.",
            "header": header,
            "payload": payload,
        }

    try:
        c_seed = b64url_decode(sig_obj["c"])
        z_raw = sig_obj["z"]
        if len(z_raw) != PQC_L or any(len(poly) != PQC_N for poly in z_raw):
            return {"valid": False, "reason": "Invalid lattice signature vector dimensions."}
        z_centered = [np.array(poly, dtype=np.int64) for poly in z_raw]
    except Exception as exc:
        return {"valid": False, "reason": f"Malformed lattice signature payload: {exc}"}

    if max(int(np.max(np.abs(zi))) for zi in z_centered) >= PQC_GAMMA1 - PQC_BETA:
        return {"valid": False, "reason": "Lattice norm bound violation: ||z||_inf >= gamma1 - beta."}

    z_mod = [np.mod(zi, PQC_Q) for zi in z_centered]
    c_poly = _sample_challenge_poly(c_seed)
    Az = _mat_vec_mul(kp.A, z_mod)
    ct = _poly_vec_mul(c_poly, kp.t)
    w_prime = [(az_i - ct_i) % PQC_Q for az_i, ct_i in zip(Az, ct)]
    w1_prime, _ = _decompose_high_low(w_prime)

    signing_input = f"{header_b64}.{payload_b64}"
    mu = hashlib.sha256(kp.pk_digest.encode("ascii") + signing_input.encode("utf-8")).digest()
    expected_c_seed = hashlib.sha256(mu + _encode_high_bits(w1_prime)).digest()

    if c_seed != expected_c_seed:
        return {
            "valid": False,
            "reason": "ML-DSA verification failed: H(mu || HighBits(Az - ct)) != c.",
            "header": header,
            "payload": payload,
        }

    return {
        "valid": True,
        "reason": "ML-DSA Module-LWE lattice signature verified.",
        "header": header,
        "payload": payload,
    }


@dataclass
class VictimServerState:
    mode: str = "TOY_RSA"  # "TOY_RSA" | "PQC_LATTICE"
    n: int = 55
    e: int = 7
    _p: int = 5
    _q: int = 11
    _d: int = 23
    lattice_kp: LatticeKeypair = field(default_factory=generate_lattice_keypair)
    vault_pin: str = "4829"
    audit_log: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.configure(self.mode, self.n)

    def configure(self, mode: str, n: int | None = None) -> None:
        if mode not in ("TOY_RSA", "PQC_LATTICE"):
            raise ValueError("Mode must be 'TOY_RSA' or 'PQC_LATTICE'.")
        self.mode = mode
        if n is not None:
            p, q = validate_odd_semiprime(n)
            phi = (p - 1) * (q - 1)
            e = choose_public_exponent(phi)
            d = pow(e, -1, phi)
            self.n = n
            self._p = p
            self._q = q
            self.e = e
            self._d = d
        if mode == "PQC_LATTICE":
            self.lattice_kp = generate_lattice_keypair()

    def public_key_info(self) -> dict[str, Any]:
        if self.mode == "TOY_RSA":
            return {
                "algorithm": "TOY_RSA",
                "e": self.e,
                "n": self.n,
                "n_bits": self.n.bit_length(),
                "block_bits": block_bit_width(self.n),
            }
        return {
            "algorithm": "PQC_LATTICE",
            "n": self.n,
            "pqc_params": self.lattice_kp.public_summary(),
        }

    def issue_user_session(self, username: str) -> dict[str, Any]:
        clean_user = username.strip() or "alice.mercer"
        # Deterministic or fresh 4-digit PIN per login so attacker genuinely decrypts it
        pin = f"{secrets.randbelow(9000) + 1000}"
        self.vault_pin = pin
        payload = {
            "user": clean_user,
            "role": "USER",
            "balance": 500,
            "iat": int(time.time()),
        }
        if self.mode == "TOY_RSA":
            signed = sign_toy_rsa_jwt(payload, self.e, self._d, self.n)
            enc_pin = encrypt_pin_toy_rsa(pin, self.e, self.n)
            return {
                "algorithm": "TOY_RSA",
                "username": clean_user,
                "role": "USER",
                "balance": 500,
                "jwt": signed["token"],
                "signing_meta": {
                    "hash_40bit_hex": signed["hash_40bit_hex"],
                    "block_bits": signed["block_bits"],
                    "num_blocks": len(signed["s_blocks"]),
                },
                "encrypted_vault_pin": enc_pin,
                "public_key": self.public_key_info(),
            }
        else:
            signed = sign_lattice_jwt(payload, self.lattice_kp)
            # In PQC mode, seal vault PIN with SHAKE-256 keyed by server PQC secret
            seal_key = hashlib.sha256(self.lattice_kp.pk_digest.encode() + b":vault").digest()
            pin_bytes = pin.encode("utf-8")
            sealed_hex = bytes(b ^ seal_key[i] for i, b in enumerate(pin_bytes)).hex()
            return {
                "algorithm": "PQC_LATTICE",
                "username": clean_user,
                "role": "USER",
                "balance": 500,
                "jwt": signed["token"],
                "signing_meta": {
                    "rejection_samples": signed["rejection_samples"],
                    "z_inf_norm": signed["z_inf_norm"],
                    "c_seed_hex": signed["c_seed_hex"],
                },
                "encrypted_vault_pin": {
                    "scheme": "PQC-SEALED",
                    "ciphertext_hex": sealed_hex,
                    "ciphertext_blocks": [],
                    "bit_length": 32,
                    "block_bits": 0,
                },
                "public_key": self.public_key_info(),
            }

    def verify_jwt(self, token: str) -> dict[str, Any]:
        if self.mode == "TOY_RSA":
            return verify_toy_rsa_jwt(token, self.e, self.n)
        return verify_lattice_jwt(token, self.lattice_kp)
