# CryptoGraphy (`Q-FORGE`) — Quantum JWT Cryptanalysis Workbench

> **UNISYS PS-06 // QUANTUM CRYPTANALYSIS** — Interactive full-stack workbench demonstrating a live **"Harvest Now, Forge Later"** attack using **IBM Qiskit Shor's Algorithm** against Toy-RSA JWT authentication, contrasted with a 1-click **Post-Quantum Cryptography (NIST FIPS 204 / ML-DSA Module-LWE)** defense.

<p align="center">
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-interactive-lab-walkthrough">Interactive Walkthrough</a> •
  <a href="#%EF%B8%8F-architecture--attack-flow">Architecture</a> •
  <a href="#-api-reference">API Reference</a> •
  <a href="#-project-structure">Project Structure</a> •
  <a href="#-running-tests">Tests</a>
</p>

---

## Overview

**CryptoGraphy** simulates a realistic authentication and key-recovery scenario end to end with **zero mocked quantum results**:

1. **Welcome Screen** (`WelcomePage.jsx`): Full-viewport launch screen (`Launch Workbench` button or `Enter` key) that transitions directly into the 3-pane workbench.
2. **Tab 1 — Live Hijack** (`LiveHijackTab.jsx`): 3-pane split workbench featuring the **Victim Bank Portal**, **Wiretap & Shor Attacker**, and **Live Execution Terminal & Math Trace**.
3. **Tab 2 — Circuit & QFT** (`CircuitQftTab.jsx`): Live Qiskit `qc.draw(output='mpl')` circuit diagram, QFT measurement probability histogram, and side-by-side **Ideal vs. Noisy** (`AerSimulator` depolarizing noise) comparison.
4. **Tab 3 — Scalability Lab** (`ScalabilityTab.jsx`): Interactive RSA key-size estimator (`4-bit` to `4096-bit`), classical statevector RAM overflow readout, GNFS vs. Shor `O((log N)³)` log-scale chart, and NIST PQC comparison table.

---

## 🏗️ Architecture & Attack Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as Attacker / Researcher
    participant UI as React Workbench (:5173)
    participant API as FastAPI Victim & Quantum API (:8000)
    participant Qiskit as Qiskit AerSimulator (Shor QPE)

    User->>UI: Launch Workbench (Click / Enter)
    UI->>API: GET /api/victim/public-key (N=55, e)
    User->>API: POST /api/victim/login (alice.mercer)
    API-->>UI: USER JWT + Toy-RSA Encrypted Vault PIN
    User->>API: POST /api/victim/admin-transfer (USER JWT)
    API-->>UI: 403 Forbidden (ADMIN clearance required)

    alt Server Mode = TOY_RSA (Vulnerable)
        User->>API: POST /api/quantum/attack (shots, noise_level, a)
        API->>Qiskit: Build UnitaryGate (a^2^k mod N) + Inverse QFT
        Qiskit-->>API: Phase counts -> Continued fractions -> Period r
        API-->>UI: Factors (p, q), Private d, Decrypted PIN & Forged ADMIN JWT
        User->>API: POST /api/victim/admin-transfer (Forged ADMIN JWT)
        API-->>UI: 200 OK (Transfer Authorized)
    else Server Mode = PQC_LATTICE (Patched)
        User->>API: POST /api/quantum/attack
        API-->>UI: Blocked (No Abelian hidden subgroup in Module-LWE)
    end
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.12+** (with `uv` or `venv`)
- **Node.js 18+** & `npm`

### 1. Start the Backend (`FastAPI` + `Qiskit Aer`)

<details open>
<summary><b>Windows (PowerShell)</b></summary>

```powershell
cd backend
uv venv --python 3.12
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

</details>

<details>
<summary><b>macOS / Linux (Bash)</b></summary>

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

</details>

### 2. Start the Frontend (`React` + `Vite` + `Tailwind CSS v4`)

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser. Vite proxies all `/api/*` requests to `http://127.0.0.1:8000`.

---

## 🧪 Interactive Lab Walkthrough

Check off each step as you run through the full cryptanalysis workflow in the UI:

- [ ] **Step 1 — Enter the Workbench**: Click **Launch Workbench** (or press `Enter`) on the welcome screen.
- [ ] **Step 2 — Capture a Victim Session**: In the left pane (**Victim Bank Portal**), sign in as `alice.mercer`. Observe the `USER` JWT and Toy-RSA encrypted Vault PIN appear in the wiretap pane.
- [ ] **Step 3 — Confirm Access Control**: Click **Execute ₹10,00,000 Admin Transfer** with the `USER` token and verify the server responds with `403 Forbidden`.
- [ ] **Step 4 — Run Live Shor's Algorithm**: Choose a modulus `N` from the top bar (`15, 21, 33, 35, 39, 51, 55, 65, 77`), adjust `shots` (`64..8192`) and `noise_level` (`0%..5%`), and launch the Qiskit attack.
- [ ] **Step 5 — Forge & Hijack**: Inspect recovered `(p, q)`, private exponent `d`, and the decrypted Vault PIN in the terminal trace. Click **Inject Forged ADMIN JWT**, then re-run the admin transfer to observe `200 OK`.
- [ ] **Step 6 — Inspect QFT & Decoherence**: Switch to **Circuit & QFT** to view the generated circuit PNG and click **Compare Ideal vs. Noisy** to see how depolarizing noise flattens constructive interference peaks.
- [ ] **Step 7 — Patch to Post-Quantum Defense**: Toggle the top-right security switch from `[VULNERABLE: TOY-RSA]` to `[PATCHED: PQC LATTICE]`, issue a new session, and re-run the attack to confirm Shor's Algorithm is blocked.
- [ ] **Step 8 — Explore RSA-2048+ Scaling**: Open **Scalability Lab** and drag the bit-width slider up to `4096-bit` to inspect logical qubit counts (Beauregard vs. Gidney) and classical statevector RAM limits.

---

## 🔬 Cryptographic & Quantum Internals

<details>
<summary><b>Toy-RSA Engine (Vulnerable Target)</b></summary>

- **Supported Moduli**: Odd semiprimes `N ∈ [15, 77]` (presets: `15, 21, 33, 35, 39, 51, 55, 65, 77`).
- **JWT Signing**: Computes a 40-bit SHA-256 digest of `header.payload`, chunks it to fit `< N`, and signs each block with `s_i = h_i^d mod N`.
- **Quantum Circuit**: Dynamically constructs exact permutation `UnitaryGate` matrices (`|y⟩ → |(a^(2^k) · y) mod N⟩`), applies an explicit Inverse QFT (Swaps, `cp`, `H` — compatible with Qiskit `1.x` & `2.x`), and extracts period `r` via continued fractions (`fractions.Fraction`).
- **Key Recovery**: Recovers `p, q = gcd(a^(r/2) ± 1, N)`, computes `φ(N) = (p - 1)(q - 1)` and `d = e^(-1) mod φ(N)`, decrypts the captured Vault PIN, and signs a valid `role: "ADMIN"` JWT.

</details>

<details>
<summary><b>PQC Lattice Engine (NIST FIPS 204 / ML-DSA-Inspired Defense)</b></summary>

- **Algebraic Structure**: Cyclotomic polynomial ring $\mathbb{Z}_q[x] / (x^n + 1)$ with `q = 8380417` (`2²³ - 2¹³ + 1`), `n = 64`, `k = 2`, `l = 2`, `η = 2`, `τ = 16`, `γ₁ = 16384`, `γ₂ = (q - 1) / 88 = 95232`, `β = τ · η = 32`.
- **Rejection Sampling Signature**: Verifies `H(μ || HighBits(Az - ct)) == c` and norm bound `‖z‖_∞ < γ₁ - β`.
- **Quantum Resistance**: Module-LWE / SIS has no multiplicative Abelian hidden subgroup, rendering Shor's QFT period-finding inapplicable.

</details>

---

## 📡 API Reference

Interactive Swagger / OpenAPI docs are available automatically at **http://127.0.0.1:8000/docs** when the backend is running.

<details>
<summary><b>All REST Endpoints (<code>/api/*</code>)</b></summary>

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check, active mode, modulus `N`, and preset moduli |
| `GET` | `/api/victim/public-key` | Returns ONLY public key parameters (never exposes `p`, `q`, `d`) |
| `POST` | `/api/victim/config` | Switch `mode` (`TOY_RSA` \| `PQC_LATTICE`) and target odd semiprime `n` (`15..77`) |
| `POST` | `/api/victim/login` | Issue a signed `USER` JWT and encrypted Vault PIN |
| `POST` | `/api/victim/verify-action` | Verify JWT signature and role clearance for an action |
| `POST` | `/api/victim/admin-transfer` | Execute admin vault transfer (`200` for valid `ADMIN`, `403` otherwise) |
| `POST` | `/api/quantum/attack` | Run live Qiskit `AerSimulator` Shor QPE, factor `N`, decrypt PIN, forge `ADMIN` JWT |
| `POST` | `/api/quantum/compare-noise` | Run Ideal (`0%`) vs. Noisy (`noise_level`) QFT histogram comparison |
| `GET` | `/api/scalability?bits=2048` | Compute logical qubits, gate counts, GNFS vs. Shor ops, and statevector RAM (`4..4096` bits) |

</details>

---

## 📁 Project Structure

```text
CryptoGraphy/
├── backend/
│   ├── main.py                # FastAPI server, CORS, and /api/* endpoints
│   ├── crypto_engine.py       # Dynamic Toy-RSA & pure-Python ML-DSA Lattice engines
│   ├── quantum_engine.py      # Qiskit Shor circuit builder, Aer noise model, circuit PNG & scalability
│   ├── test_hijack.py         # End-to-end integration test suite (zero mocks)
│   └── requirements.txt       # Python dependencies (FastAPI, Qiskit, Qiskit Aer, NumPy, Matplotlib)
├── frontend/
│   ├── index.html             # IBM Plex Sans & IBM Plex Mono fonts + root mount
│   ├── package.json           # React 18, Vite 6, Tailwind CSS v4, Recharts, Lucide React
│   ├── vite.config.js         # Dev server (:5173) + /api proxy to :8000
│   └── src/
│       ├── App.jsx            # Welcome gate + workbench state & API orchestration
│       ├── api.js             # Fetch wrapper for /api/* endpoints
│       ├── index.css          # Dark workbench theme tokens & custom scrollbars
│       └── components/
│           ├── WelcomePage.jsx    # Full-viewport launch screen with Enter/click transition
│           ├── TopBar.jsx         # Tab switcher, modulus N selector, Toy-RSA/PQC toggle
│           ├── LiveHijackTab.jsx  # 3-pane Victim Portal, Wiretap/Attacker & Terminal
│           ├── CircuitQftTab.jsx  # Live circuit diagram, QFT counts & noise comparison
│           └── ScalabilityTab.jsx # Bit-width slider, RAM limits & GNFS vs. Shor charts
└── README.md
```

---

## ✅ Running Tests

Run the backend end-to-end integration suite (executes real Qiskit Aer simulations with zero mocks):

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v test_hijack.py
```

Build the frontend production bundle to verify compilation:

```bash
cd frontend
npm run build
```
