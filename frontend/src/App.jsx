import React, { useEffect, useState, useCallback } from 'react';
import { api } from './api';
import TopBar from './components/TopBar';
import LiveHijackTab from './components/LiveHijackTab';
import CircuitQftTab from './components/CircuitQftTab';
import ScalabilityTab from './components/ScalabilityTab';
import WelcomePage from './components/WelcomePage';

function nowTs() {
  const d = new Date();
  return d.toTimeString().split(' ')[0];
}

export default function App() {
  const [showWelcome, setShowWelcome] = useState(true);
  const [workbenchMounted, setWorkbenchMounted] = useState(false);
  const [backendStatus, setBackendStatus] = useState('checking');
  const [activeTab, setActiveTab] = useState('hijack');
  const [serverMode, setServerMode] = useState('TOY_RSA');
  const [modulusN, setModulusN] = useState(55);
  const [publicKey, setPublicKey] = useState(null);

  const [session, setSession] = useState(null);
  const [activeJwt, setActiveJwt] = useState('');
  const [isHijacked, setIsHijacked] = useState(false);
  const [transferResult, setTransferResult] = useState(null);
  const [attackResult, setAttackResult] = useState(null);
  const [compareData, setCompareData] = useState(null);

  const [shots, setShots] = useState(1024);
  const [noiseLevel, setNoiseLevel] = useState(0.0);
  const [baseA, setBaseA] = useState('');

  const [scalabilityBits, setScalabilityBits] = useState(2048);
  const [scalability, setScalability] = useState(null);

  const [logs, setLogs] = useState([]);
  const [busyConfig, setBusyConfig] = useState(false);
  const [busyLogin, setBusyLogin] = useState(false);
  const [busyTransfer, setBusyTransfer] = useState(false);
  const [busyAttack, setBusyAttack] = useState(false);
  const [busyCompare, setBusyCompare] = useState(false);

  const pushLog = useCallback((tag, message, level = 'info') => {
    setLogs((prev) => [
      ...prev,
      {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        ts: nowTs(),
        tag,
        message,
        level,
      },
    ]);
  }, []);

  useEffect(() => {
    api
      .getPublicKey()
      .then((res) => {
        setBackendStatus('ready');
        setPublicKey(res.public_key);
        setServerMode(res.public_key.algorithm);
        if (res.public_key.n) setModulusN(res.public_key.n);
        pushLog(
          'SYSTEM',
          `Connected to Victim Server (${res.public_key.algorithm}, N=${res.public_key.n || 55}).`,
          'accent'
        );
      })
      .catch((err) => {
        setBackendStatus('offline');
        pushLog('ERROR', `Backend unreachable: ${err.message}`, 'error');
      });
  }, [pushLog]);

  useEffect(() => {
    api
      .getScalability(scalabilityBits)
      .then(setScalability)
      .catch(() => {});
  }, [scalabilityBits]);

  const handleConfigure = async (mode, n) => {
    setBusyConfig(true);
    try {
      const res = await api.configureVictim(mode, n);
      setPublicKey(res.public_key);
      setServerMode(res.public_key.algorithm);
      if (res.public_key.n) setModulusN(res.public_key.n);
      setSession(null);
      setActiveJwt('');
      setIsHijacked(false);
      setTransferResult(null);
      setAttackResult(null);
      setCompareData(null);
      pushLog(
        'CONFIG',
        mode === 'PQC_LATTICE'
          ? `Server patched to PQC_LATTICE (ML-DSA-SIM over Z_8380417[x]/(x^64+1)).`
          : `Server configured to TOY_RSA with public key (e=${res.public_key.e}, N=${res.public_key.n}).`,
        mode === 'PQC_LATTICE' ? 'success' : 'warn'
      );
      return true;
    } catch (err) {
      pushLog('CONFIG_ERR', err.message, 'error');
      return false;
    } finally {
      setBusyConfig(false);
    }
  };

  const handleLogin = async (username) => {
    setBusyLogin(true);
    setTransferResult(null);
    setAttackResult(null);
    try {
      const res = await api.loginVictim(username);
      setSession(res);
      setActiveJwt(res.jwt);
      setIsHijacked(false);
      setPublicKey(res.public_key);
      pushLog(
        'VICTIM_AUTH',
        `Issued ${res.algorithm} JWT for '${res.username}' (role=USER, balance=500). Wiretap captured token + encrypted vault PIN.`,
        'info'
      );
    } catch (err) {
      pushLog('LOGIN_ERR', err.message, 'error');
    } finally {
      setBusyLogin(false);
    }
  };

  const handleAdminTransfer = async (amount, recipient) => {
    setBusyTransfer(true);
    try {
      const res = await api.adminTransfer(activeJwt, amount, recipient);
      setTransferResult({
        ok: true,
        status: 200,
        message: res.message,
        audit: res.audit_log,
      });
      pushLog(
        'VICTIM_200',
        `ADMIN TRANSFER ACCEPTED! Server verified signature blocks (${res.audit_log.algorithm_verified}) and authorized ₹${amount.toLocaleString('en-IN')} to ${recipient}.`,
        'error'
      );
    } catch (err) {
      const detail = err.data?.detail || {};
      const msg = detail.reason || err.message;
      setTransferResult({
        ok: false,
        status: err.status || 403,
        message: msg,
      });
      pushLog('VICTIM_403', msg, 'warn');
    } finally {
      setBusyTransfer(false);
    }
  };

  const handleRunAttack = async () => {
    if (!session) return;
    setBusyAttack(true);
    const parsedA = baseA.trim() ? parseInt(baseA.trim(), 10) : null;
    pushLog(
      'QISKIT_INIT',
      `Launching Qiskit AerSimulator Shor QPE (N=${publicKey?.n ?? modulusN}, shots=${shots}, noise=${(
        noiseLevel * 100
      ).toFixed(1)}%${parsedA ? `, a=${parsedA}` : ''})...`,
      'accent'
    );
    try {
      const res = await api.runQuantumAttack({
        e: publicKey?.e,
        n: publicKey?.n ?? modulusN,
        intercepted_jwt: session.jwt,
        original_user: session.username,
        encrypted_pin: session.encrypted_vault_pin,
        shots,
        noise_level: noiseLevel,
        a: Number.isInteger(parsedA) ? parsedA : null,
      });
      setAttackResult(res);

      if (res.blocked_by_pqc) {
        pushLog('PQC_BLOCKED', res.error, 'success');
        res.failure_trace?.forEach((t) => {
          pushLog(`PQC_${t.stage}`, t.detail, 'success');
        });
        return;
      }

      res.attempts_log?.forEach((att) => {
        pushLog(
          `SHOR_TRY_${att.attempt}`,
          att.detail,
          att.status === 'SUCCESS' ? 'success' : 'warn'
        );
      });

      if (res.success) {
        const topPeaks = (res.measurement_counts || [])
          .slice(0, 4)
          .map((c) => `|${c.bitstring}> (p=${c.probability}, ${c.fraction})`)
          .join(', ');
        pushLog(
          'QFT_PEAKS',
          `${res.num_qubits} qubits (${res.counting_qubits}c + ${res.target_qubits}t), depth=${res.circuit_depth}, ${res.execution_time_ms}ms. Top peaks: ${topPeaks}`,
          'accent'
        );
        pushLog(
          'KEY_RECOVERY',
          `p=${res.factors[0]}, q=${res.factors[1]} -> phi(N)=${res.phi_n} -> d=${res.recovered_d} | Decrypted Vault PIN='${res.decrypted_secret}'`,
          'error'
        );
        pushLog(
          'JWT_FORGED',
          `Signed forged ADMIN JWT (40-bit SHA-256=${res.forged_signing_meta?.hash_40bit_hex}, blocks=${res.forged_signing_meta?.h_blocks?.join(
            ','
          )} -> s=${res.forged_signing_meta?.s_blocks?.join(',')})`,
          'error'
        );
      } else {
        pushLog('SHOR_FAIL', res.error, 'warn');
      }
    } catch (err) {
      pushLog('ATTACK_ERR', err.message, 'error');
    } finally {
      setBusyAttack(false);
    }
  };

  const handleInjectForgedJwt = () => {
    if (!attackResult?.forged_jwt) return;
    setActiveJwt(attackResult.forged_jwt);
    setIsHijacked(true);
    setTransferResult(null);
    pushLog(
      'HIJACK_INJECT',
      `Injected forged ADMIN JWT into Victim Portal session! Click "Execute ₹10,00,000 Admin Transfer" to verify server acceptance.`,
      'error'
    );
  };

  const handleCompareNoise = async () => {
    setBusyCompare(true);
    try {
      const targetNoise = noiseLevel > 0 ? noiseLevel : 0.02;
      const parsedA = attackResult?.a_used || (baseA.trim() ? parseInt(baseA.trim(), 10) : null);
      const res = await api.compareNoise({
        n: publicKey?.n ?? modulusN,
        a: parsedA,
        shots,
        noise_level: targetNoise,
      });
      setCompareData(res);
      pushLog(
        'NOISE_COMPARE',
        `Compared Ideal (0%) vs. Noisy (${(targetNoise * 100).toFixed(
          1
        )}%) QFT distribution for N=${res.n}, a=${res.a}, r=${res.ideal_period_r}.`,
        'accent'
      );
    } catch (err) {
      pushLog('COMPARE_ERR', err.message, 'error');
    } finally {
      setBusyCompare(false);
    }
  };

  return (
    <div className="h-screen w-screen flex flex-col bg-[#0A0C0F] text-[#E6EDF3] overflow-hidden">
      {showWelcome && (
        <WelcomePage
          backendStatus={backendStatus}
          onStartExit={() => setWorkbenchMounted(true)}
          onEnter={() => setShowWelcome(false)}
        />
      )}

      {workbenchMounted && (
        <>
          <TopBar
            activeTab={activeTab}
            setActiveTab={setActiveTab}
            serverMode={serverMode}
            modulusN={modulusN}
            publicKey={publicKey}
            onToggleMode={(mode) => handleConfigure(mode, modulusN)}
            onChangeModulus={(n) => handleConfigure(serverMode, n)}
            onShowWelcome={() => setShowWelcome(true)}
            busyConfig={busyConfig}
          />

          {/* Compact Kill-Chain Pipeline Strip */}
          <div className="h-[28px] shrink-0 bg-[#0A0C0F] border-b border-[#22262E] px-3 flex items-center justify-between font-mono text-[10px] select-none">
            <div className="flex items-center gap-3 overflow-x-auto">
              {[
                { label: '1. VICTIM LOGIN', done: Boolean(session) },
                { label: '2. WIRETAP CAPTURE', done: Boolean(session?.jwt) },
                {
                  label: serverMode === 'PQC_LATTICE' ? '3. SHOR BLOCKED (PQC)' : '3. SHOR KEY RECOVERY',
                  done: Boolean(attackResult?.success),
                  blocked: Boolean(attackResult?.blocked_by_pqc),
                },
                { label: '4. ADMIN JWT FORGED', done: Boolean(attackResult?.forged_jwt) },
                { label: '5. VAULT HIJACKED (200 OK)', done: Boolean(transferResult?.ok) },
              ].map((step, idx) => (
                <div key={step.label} className="flex items-center gap-2 shrink-0">
                  {idx > 0 && <span className="text-[#30363D]">→</span>}
                  <span
                    className={
                      step.blocked
                        ? 'text-[#10B981] font-semibold'
                        : step.done
                        ? idx >= 2
                          ? 'text-[#F85149] font-semibold'
                          : 'text-[#2F81F7] font-semibold'
                        : 'text-[#6E7681]'
                    }
                  >
                    {step.label}
                  </span>
                </div>
              ))}
            </div>
            <span className="hidden md:inline text-[#6E7681] tabular-nums">
              {serverMode === 'PQC_LATTICE' ? 'ML-DSA Z_8380417[x]/(x^64+1)' : `TOY-RSA N=${modulusN}`}
            </span>
          </div>

          {activeTab === 'hijack' && (
            <LiveHijackTab
              serverMode={serverMode}
              publicKey={publicKey}
              session={session}
              activeJwt={activeJwt}
              isHijacked={isHijacked}
              transferResult={transferResult}
              attackResult={attackResult}
              logs={logs}
              shots={shots}
              setShots={setShots}
              noiseLevel={noiseLevel}
              setNoiseLevel={setNoiseLevel}
              baseA={baseA}
              setBaseA={setBaseA}
              busyLogin={busyLogin}
              busyTransfer={busyTransfer}
              busyAttack={busyAttack}
              onLogin={handleLogin}
              onAdminTransfer={handleAdminTransfer}
              onRunAttack={handleRunAttack}
              onInjectForgedJwt={handleInjectForgedJwt}
              onInspectCircuit={() => setActiveTab('circuit')}
              onClearLogs={() => setLogs([])}
            />
          )}

          {activeTab === 'circuit' && (
            <CircuitQftTab
              modulusN={modulusN}
              noiseLevel={noiseLevel}
              attackResult={attackResult}
              compareData={compareData}
              busyCompare={busyCompare}
              onCompareNoise={handleCompareNoise}
            />
          )}

          {activeTab === 'scalability' && (
            <ScalabilityTab
              bits={scalabilityBits}
              setBits={setScalabilityBits}
              scalability={scalability}
            />
          )}
        </>
      )}
    </div>
  );
}
