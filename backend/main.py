"""
Q-FORGE // Live Quantum JWT Hijack & Cryptanalysis Lab - FastAPI Backend
"""

from __future__ import annotations

import time
from typing import Any, Literal

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from crypto_engine import (
    PRESET_MODULI,
    VictimServerState,
    b64url_decode,
    validate_odd_semiprime,
)
from quantum_engine import (
    compare_ideal_vs_noisy,
    compute_scalability_metrics,
    run_shor_attack,
)
import json

app = FastAPI(
    title="Q-FORGE // Live Quantum JWT Hijack & Cryptanalysis Lab",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global live Victim Server instance
victim_server = VictimServerState(mode="TOY_RSA", n=55)


class VictimConfigRequest(BaseModel):
    mode: Literal["TOY_RSA", "PQC_LATTICE"] = "TOY_RSA"
    n: int | None = Field(default=None, description="Odd semiprime modulus N in [15, 77]")


class VictimLoginRequest(BaseModel):
    username: str = Field(default="alice.mercer", min_length=1, max_length=64)


class AdminTransferRequest(BaseModel):
    token: str | None = None
    amount: int = Field(default=1_000_000, gt=0)
    recipient: str = Field(default="OFFSHORE-VAULT-09")


class VerifyActionRequest(BaseModel):
    token: str
    action: str = Field(default="ADMIN_TRANSFER")


class QuantumAttackRequest(BaseModel):
    e: int | None = None
    n: int | None = None
    intercepted_jwt: str
    original_user: str | None = None
    encrypted_pin: dict[str, Any] | None = None
    shots: int = Field(default=1024, ge=64, le=8192)
    noise_level: float = Field(default=0.0, ge=0.0, le=0.05)
    a: int | None = None


class NoiseCompareRequest(BaseModel):
    n: int = Field(default=55, ge=15, le=77)
    a: int | None = None
    shots: int = Field(default=1024, ge=64, le=4096)
    noise_level: float = Field(default=0.02, ge=0.0, le=0.05)


def _extract_token(body_token: str | None, authorization: str | None) -> str:
    if body_token and body_token.strip():
        return body_token.strip()
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    raise HTTPException(status_code=401, detail="Missing JWT token.")


def _extract_user_from_jwt(jwt_token: str) -> str:
    try:
        parts = jwt_token.strip().split(".")
        if len(parts) >= 2:
            payload = json.loads(b64url_decode(parts[1]).decode("utf-8"))
            return str(payload.get("user") or payload.get("sub") or "alice.mercer")
    except Exception:
        pass
    return "alice.mercer"


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "mode": victim_server.mode,
        "n": victim_server.n,
        "preset_moduli": PRESET_MODULI,
    }


@app.post("/api/victim/config")
def configure_victim(req: VictimConfigRequest) -> dict[str, Any]:
    try:
        if req.n is not None:
            validate_odd_semiprime(req.n)
        victim_server.configure(mode=req.mode, n=req.n)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "status": "configured",
        "preset_moduli": PRESET_MODULI,
        "public_key": victim_server.public_key_info(),
    }


@app.get("/api/victim/public-key")
def get_public_key() -> dict[str, Any]:
    # Strictly exposes ONLY public parameters (never p, q, d)
    return {
        "public_key": victim_server.public_key_info(),
        "preset_moduli": PRESET_MODULI,
    }


@app.post("/api/victim/login")
def victim_login(req: VictimLoginRequest) -> dict[str, Any]:
    return victim_server.issue_user_session(req.username)


@app.post("/api/victim/verify-action")
def verify_action(req: VerifyActionRequest) -> dict[str, Any]:
    verification = victim_server.verify_jwt(req.token)
    if not verification["valid"]:
        raise HTTPException(
            status_code=403,
            detail={
                "granted": False,
                "action": req.action,
                "verification": verification,
            },
        )
    payload = verification["payload"]
    role = payload.get("role", "USER")
    if req.action.upper().startswith("ADMIN") and role != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail={
                "granted": False,
                "action": req.action,
                "reason": f"Cryptographic signature valid, but role '{role}' lacks ADMIN clearance.",
                "verification": verification,
            },
        )
    return {
        "granted": True,
        "action": req.action,
        "role": role,
        "user": payload.get("user"),
        "verification": verification,
    }


@app.post("/api/victim/admin-transfer")
def admin_transfer(
    req: AdminTransferRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    token = _extract_token(req.token, authorization)
    verification = victim_server.verify_jwt(token)

    if not verification.get("valid"):
        raise HTTPException(
            status_code=403,
            detail={
                "status": "REJECTED",
                "http_code": 403,
                "reason": verification.get("reason", "Invalid signature"),
                "verification": verification,
            },
        )

    payload = verification.get("payload", {})
    role = payload.get("role", "USER")
    if role != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail={
                "status": "FORBIDDEN",
                "http_code": 403,
                "reason": f"Access Denied: Token signature is valid, but role is '{role}'. ADMIN clearance required.",
                "role": role,
                "verification": verification,
            },
        )

    audit_entry = {
        "event": "ADMIN_VAULT_TRANSFER_EXECUTED",
        "timestamp": int(time.time()),
        "authorized_user": payload.get("user", "unknown"),
        "role_verified": role,
        "clearance": payload.get("clearance", "ADMIN"),
        "amount": req.amount,
        "currency": "INR",
        "recipient": req.recipient,
        "algorithm_verified": victim_server.mode,
        "cryptographic_status": "100% AUTHENTIC SIGNATURE ACCEPTED",
        "verification_details": verification,
    }
    victim_server.audit_log.append(audit_entry)
    return {
        "status": "SUCCESS",
        "http_code": 200,
        "message": f"Transfer of {req.amount:,} authorized for ADMIN '{payload.get('user')}'.",
        "audit_log": audit_entry,
    }


@app.post("/api/quantum/attack")
def quantum_attack(req: QuantumAttackRequest) -> dict[str, Any]:
    if victim_server.mode == "PQC_LATTICE":
        return {
            "success": False,
            "blocked_by_pqc": True,
            "algorithm": "PQC_LATTICE",
            "scheme": "ML-DSA (FIPS 204 / Module-LWE)",
            "error": "SHOR'S ALGORITHM INAPPLICABLE — POST-QUANTUM DEFENSE ACTIVE",
            "failure_trace": [
                {
                    "stage": "TARGET_INSPECTION",
                    "status": "ABORTED",
                    "detail": "Intercepted JWT uses ML-DSA-LATTICE over cyclotomic ring Z_q[x]/(x^64 + 1).",
                },
                {
                    "stage": "SUBGROUP_CHECK",
                    "status": "FAILED",
                    "detail": "Module-LWE / Short Integer Solution (SIS) lacks a multiplicative Abelian hidden subgroup or periodic order r.",
                },
                {
                    "stage": "QPE_READINESS",
                    "status": "BLOCKED",
                    "detail": "Quantum Fourier Transform (QFT) produces no constructive period peaks; cannot extract secret vectors (s1, s2).",
                },
                {
                    "stage": "FORGERY_CHECK",
                    "status": "PREVENTED",
                    "detail": "Any forged ADMIN payload fails H(mu || HighBits(Az - ct)) == c and ||z||_inf < gamma1 - beta.",
                },
            ],
            "pqc_public_key": victim_server.lattice_kp.public_summary(),
        }

    target_n = req.n if req.n is not None else victim_server.n
    target_e = req.e if req.e is not None else victim_server.e
    try:
        validate_odd_semiprime(target_n)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    original_user = req.original_user or _extract_user_from_jwt(req.intercepted_jwt)

    return run_shor_attack(
        e=target_e,
        n=target_n,
        intercepted_jwt=req.intercepted_jwt,
        original_user=original_user,
        encrypted_pin=req.encrypted_pin,
        shots=req.shots,
        noise_level=req.noise_level,
        preferred_a=req.a,
    )


@app.post("/api/quantum/compare-noise")
def quantum_compare_noise(req: NoiseCompareRequest) -> dict[str, Any]:
    if victim_server.mode == "PQC_LATTICE":
        raise HTTPException(
            status_code=409,
            detail="Server is in PQC_LATTICE mode; QFT period comparison applies to Toy-RSA.",
        )
    try:
        validate_odd_semiprime(req.n)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return compare_ideal_vs_noisy(
        n=req.n,
        a=req.a,
        shots=req.shots,
        noise_level=req.noise_level,
    )


@app.get("/api/scalability")
def scalability(bits: int = Query(default=2048, ge=4, le=4096)) -> dict[str, Any]:
    return compute_scalability_metrics(bits)
