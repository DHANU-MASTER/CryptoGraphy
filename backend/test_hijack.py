"""
End-to-End Integration Tests for Q-FORGE (Zero Mocks).
Tests the live Victim Server, real Qiskit AerSimulator Shor's Algorithm,
cryptographic JWT forgery, Vault PIN decryption, and PQC ML-DSA Lattice defense.
"""

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _run_full_hijack_flow(modulus_n: int, expected_factors: list[int]) -> None:
    # 1. Configure Victim Server with target modulus N (TOY_RSA)
    cfg_resp = client.post("/api/victim/config", json={"mode": "TOY_RSA", "n": modulus_n})
    assert cfg_resp.status_code == 200, cfg_resp.text
    pub = cfg_resp.json()["public_key"]
    assert pub["algorithm"] == "TOY_RSA"
    assert pub["n"] == modulus_n
    # Confirm private parameters p, q, d are NEVER leaked
    assert "p" not in pub and "q" not in pub and "d" not in pub

    pub_resp = client.get("/api/victim/public-key")
    assert pub_resp.status_code == 200
    assert "d" not in pub_resp.json()["public_key"]

    # 2. Authenticate as standard USER & verify admin-transfer returns 403
    login_resp = client.post("/api/victim/login", json={"username": "alice.mercer"})
    assert login_resp.status_code == 200, login_resp.text
    session = login_resp.json()
    assert session["role"] == "USER"
    assert session["balance"] == 500
    user_jwt = session["jwt"]
    enc_pin = session["encrypted_vault_pin"]
    assert len(enc_pin["ciphertext_blocks"]) > 0

    forbidden_resp = client.post(
        "/api/victim/admin-transfer",
        json={"token": user_jwt, "amount": 1000000, "recipient": "OFFSHORE-VAULT-09"},
    )
    assert forbidden_resp.status_code == 403, forbidden_resp.text

    # Also confirm tampered JWT without valid RSA signature fails 403
    parts = user_jwt.split(".")
    tampered_jwt = f"{parts[0]}.{parts[1]}.AAAA"
    tampered_resp = client.post(
        "/api/victim/admin-transfer",
        json={"token": tampered_jwt, "amount": 1000000},
    )
    assert tampered_resp.status_code == 403

    # 3. Run real Qiskit AerSimulator Shor's Algorithm attack
    attack_resp = client.post(
        "/api/quantum/attack",
        json={
            "e": pub["e"],
            "n": modulus_n,
            "intercepted_jwt": user_jwt,
            "original_user": "alice.mercer",
            "encrypted_pin": enc_pin,
            "shots": 1024,
            "noise_level": 0.0,
        },
    )
    assert attack_resp.status_code == 200, attack_resp.text
    attack = attack_resp.json()
    assert attack["success"] is True, attack
    assert sorted(attack["factors"]) == sorted(expected_factors)
    assert attack["recovered_d"] is not None
    assert attack["decrypted_secret"] is not None
    assert len(attack["decrypted_secret"]) == 4
    assert attack["decrypted_secret"].isdigit()
    assert len(attack["circuit_image_base64"]) > 1000
    assert len(attack["measurement_counts"]) > 0
    forged_jwt = attack["forged_jwt"]
    assert forged_jwt and forged_jwt.count(".") == 2

    # 4. Inject forged ADMIN JWT into Victim Server and assert 200 OK
    hijack_resp = client.post(
        "/api/victim/admin-transfer",
        json={"token": forged_jwt, "amount": 1000000, "recipient": "OFFSHORE-VAULT-09"},
    )
    assert hijack_resp.status_code == 200, hijack_resp.text
    hijack_data = hijack_resp.json()
    assert hijack_data["status"] == "SUCCESS"
    assert hijack_data["audit_log"]["role_verified"] == "ADMIN"
    assert hijack_data["audit_log"]["cryptographic_status"] == "100% AUTHENTIC SIGNATURE ACCEPTED"

    # Also verify /api/victim/verify-action accepts forged ADMIN token
    verify_resp = client.post(
        "/api/victim/verify-action",
        json={"token": forged_jwt, "action": "ADMIN_TRANSFER"},
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["granted"] is True


def test_hijack_n55() -> None:
    _run_full_hijack_flow(55, [5, 11])


def test_hijack_n35() -> None:
    _run_full_hijack_flow(35, [5, 7])


def test_hijack_n77_and_noisy_comparison() -> None:
    _run_full_hijack_flow(77, [7, 11])
    cmp_resp = client.post(
        "/api/quantum/compare-noise",
        json={"n": 55, "shots": 512, "noise_level": 0.02},
    )
    assert cmp_resp.status_code == 200, cmp_resp.text
    cmp_data = cmp_resp.json()
    assert cmp_data["ideal_period_r"] is not None
    assert len(cmp_data["bins"]) > 0


def test_pqc_lattice_blocks_shor_and_forgeries() -> None:
    # 5. Switch server to PQC_LATTICE and verify Shor's attack is blocked
    cfg_resp = client.post("/api/victim/config", json={"mode": "PQC_LATTICE", "n": 55})
    assert cfg_resp.status_code == 200, cfg_resp.text
    assert cfg_resp.json()["public_key"]["algorithm"] == "PQC_LATTICE"

    login_resp = client.post("/api/victim/login", json={"username": "alice.mercer"})
    assert login_resp.status_code == 200, login_resp.text
    pqc_session = login_resp.json()
    assert pqc_session["algorithm"] == "PQC_LATTICE"
    pqc_jwt = pqc_session["jwt"]

    # Confirm legitimate USER PQC token verifies cleanly for non-admin action, rejected for admin
    user_verify = client.post(
        "/api/victim/verify-action",
        json={"token": pqc_jwt, "action": "VIEW_BALANCE"},
    )
    assert user_verify.status_code == 200, user_verify.text
    assert user_verify.json()["granted"] is True

    admin_denied = client.post(
        "/api/victim/admin-transfer",
        json={"token": pqc_jwt, "amount": 1000000},
    )
    assert admin_denied.status_code == 403

    # Attempt Shor attack against PQC_LATTICE -> must return structured PQC block
    attack_resp = client.post(
        "/api/quantum/attack",
        json={
            "n": 55,
            "intercepted_jwt": pqc_jwt,
            "original_user": "alice.mercer",
            "shots": 512,
            "noise_level": 0.0,
        },
    )
    assert attack_resp.status_code == 200, attack_resp.text
    attack = attack_resp.json()
    assert attack["success"] is False
    assert attack["blocked_by_pqc"] is True
    assert len(attack["failure_trace"]) >= 3


def test_scalability_estimator() -> None:
    resp = client.get("/api/scalability?bits=2048")
    assert resp.status_code == 200
    data = resp.json()
    assert data["bits"] == 2048
    assert data["qldpc_cat_physical_qubits"] == 22593
    assert data["laptop_16gb_overflow"] is True
    assert len(data["curve"]) >= 10
