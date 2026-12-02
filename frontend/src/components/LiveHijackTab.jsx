import React, { useState } from 'react';
import {
  Lock,
  Unlock,
  Terminal,
  Radio,
  KeyRound,
  ArrowRight,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Trash2,
} from 'lucide-react';

function decodeJwtParts(token) {
  if (!token) return null;
  const parts = token.split('.');
  if (parts.length !== 3) return null;
  const safeDecode = (seg) => {
    try {
      const b64 = seg.replace(/-/g, '+').replace(/_/g, '/');
      const pad = '='.repeat((4 - (b64.length % 4)) % 4);
      return JSON.parse(atob(b64 + pad));
    } catch {
      return null;
    }
  };
  return {
    headerRaw: parts[0],
    payloadRaw: parts[1],
    sigRaw: parts[2],
    header: safeDecode(parts[0]),
    payload: safeDecode(parts[1]),
  };
}

export default function LiveHijackTab({
  serverMode,
  publicKey,
  session,
  activeJwt,
  isHijacked,
  transferResult,
  attackResult,
  logs,
  shots,
  setShots,
  noiseLevel,
  setNoiseLevel,
  baseA,
  setBaseA,
  busyLogin,
  busyTransfer,
  busyAttack,
  onLogin,
  onAdminTransfer,
  onRunAttack,
  onInjectForgedJwt,
  onInspectCircuit,
  onClearLogs,
}) {
  const [username, setUsername] = useState('alice.mercer');
  const [amount, setAmount] = useState(1000000);
  const [recipient, setRecipient] = useState('OFFSHORE-VAULT-09');

  const decodedActive = decodeJwtParts(activeJwt);
  const decodedIntercepted = decodeJwtParts(session?.jwt);
  const activeRole = decodedActive?.payload?.role || session?.role || 'NONE';

  const handleLoginSubmit = (e) => {
    e.preventDefault();
    onLogin(username);
  };

  return (
    <div className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-12 divide-y lg:divide-y-0 lg:divide-x divide-[#22262E]">
      {/* PANE 1: VICTIM BANK PORTAL */}
      <section className="lg:col-span-4 flex flex-col min-h-0 bg-[#111419]">
        <div className="h-9 shrink-0 px-3 border-b border-[#22262E] flex items-center justify-between bg-[#111419]">
          <div className="flex items-center gap-2">
            <Lock className="w-3.5 h-3.5 text-[#8B949E]" />
            <span className="font-mono text-[11px] font-semibold tracking-wider text-[#E6EDF3]">
              PANE 01 // VICTIM BANK PORTAL
            </span>
          </div>
          <span
            className={`font-mono text-[10px] px-1.5 py-0.5 rounded border ${
              serverMode === 'PQC_LATTICE'
                ? 'border-[#10B981]/50 text-[#10B981] bg-[#10B981]/10'
                : 'border-[#D29922]/50 text-[#D29922] bg-[#D29922]/10'
            }`}
          >
            {serverMode}
          </span>
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-3">
          {/* Login Card */}
          <div className="bg-[#0A0C0F] border border-[#22262E] rounded p-3 space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-[#E6EDF3]">
                1. Standard User Authentication
              </span>
              <span className="font-mono text-[10px] text-[#8B949E]">POST /api/victim/login</span>
            </div>
            <form onSubmit={handleLoginSubmit} className="flex gap-2">
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Username"
                className="flex-1 bg-[#161B22] border border-[#22262E] rounded px-2.5 py-1.5 font-mono text-xs text-[#E6EDF3] focus:outline-none focus:border-[#2F81F7]"
              />
              <button
                type="submit"
                disabled={busyLogin}
                className="px-3 py-1.5 bg-[#2F81F7] hover:bg-[#388BFD] disabled:opacity-50 text-[#FFFFFF] text-xs font-medium rounded cursor-pointer transition-colors shrink-0"
              >
                {busyLogin ? 'Signing...' : 'Login & Issue JWT'}
              </button>
            </form>
          </div>

          {/* Active Session Status */}
          <div className="bg-[#0A0C0F] border border-[#22262E] rounded p-3 space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-[#E6EDF3]">Active Portal Session</span>
              {session ? (
                <span
                  className={`font-mono text-[11px] font-semibold px-2 py-0.5 rounded border tabular-nums ${
                    activeRole === 'ADMIN'
                      ? 'bg-[#F85149]/15 border-[#F85149] text-[#F85149]'
                      : 'bg-[#2F81F7]/15 border-[#2F81F7] text-[#2F81F7]'
                  }`}
                >
                  {activeRole === 'ADMIN' && isHijacked
                    ? 'ROLE: ADMIN [HIJACKED]'
                    : `ROLE: ${activeRole} | BALANCE: ₹${Number(session.balance || 500).toLocaleString('en-IN')}`}
                </span>
              ) : (
                <span className="font-mono text-[11px] text-[#6E7681]">UNAUTHENTICATED</span>
              )}
            </div>

            {session ? (
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="bg-[#161B22] border border-[#22262E] rounded p-2">
                  <div className="text-[10px] text-[#8B949E] uppercase">Account Holder</div>
                  <div className="font-mono text-xs text-[#E6EDF3] mt-0.5 truncate">
                    {decodedActive?.payload?.user || session.username}
                  </div>
                </div>
                <div className="bg-[#161B22] border border-[#22262E] rounded p-2">
                  <div className="text-[10px] text-[#8B949E] uppercase">Ledger Balance</div>
                  <div className="font-mono text-xs text-[#E6EDF3] mt-0.5 tabular-nums">
                    ₹{Number(session.balance || 500).toLocaleString('en-IN')}
                  </div>
                </div>
                <div className="col-span-2 bg-[#161B22] border border-[#22262E] rounded p-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#8B949E] uppercase">
                      Encrypted Vault PIN ({session.algorithm === 'PQC_LATTICE' ? 'PQC-SEALED' : 'Toy-RSA Ciphertext'})
                    </span>
                    <span className="font-mono text-[10px] text-[#D29922]">SEALED: ****</span>
                  </div>
                  <div className="font-mono text-[11px] text-[#8B949E] mt-1 break-all tabular-nums">
                    {session.encrypted_vault_pin?.ciphertext_blocks?.length
                      ? `c_blocks = [${session.encrypted_vault_pin.ciphertext_blocks.join(', ')}]`
                      : `sealed_hex = ${session.encrypted_vault_pin?.ciphertext_hex || 'N/A'}`}
                  </div>
                  {attackResult?.success && attackResult?.decrypted_secret && (
                    <div className="mt-1.5 pt-1.5 border-t border-[#22262E] font-mono text-[11px] text-[#F85149] font-semibold tabular-nums">
                      BREACHED BY SHOR (d={attackResult.recovered_d}): PIN = {attackResult.decrypted_secret}
                    </div>
                  )}
                </div>
                <div className="col-span-2 bg-[#161B22] border border-[#22262E] rounded p-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#8B949E] uppercase">Submitted Token Source</span>
                    <span
                      className={`font-mono text-[10px] ${
                        isHijacked ? 'text-[#F85149]' : 'text-[#10B981]'
                      }`}
                    >
                      {isHijacked ? 'INJECTED FORGED ADMIN JWT' : 'LEGITIMATE USER JWT'}
                    </span>
                  </div>
                  <div className="font-mono text-[10px] text-[#8B949E] mt-1 truncate">
                    {activeJwt}
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-xs text-[#6E7681] font-mono py-3 text-center border border-dashed border-[#22262E] rounded">
                Authenticate as a user to obtain a signed JWT & encrypted vault secret.
              </div>
            )}
          </div>

          {/* Admin Vault Action */}
          <div className="bg-[#0A0C0F] border border-[#22262E] rounded p-3 space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-[#E6EDF3]">
                2. Privileged Admin Vault Action
              </span>
              <span className="font-mono text-[10px] text-[#8B949E]">
                POST /api/victim/admin-transfer
              </span>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-[10px] text-[#8B949E] mb-1">Amount (INR)</label>
                <input
                  type="number"
                  value={amount}
                  onChange={(e) => setAmount(Number(e.target.value) || 1000000)}
                  className="w-full bg-[#161B22] border border-[#22262E] rounded px-2 py-1 font-mono text-xs text-[#E6EDF3] tabular-nums focus:outline-none focus:border-[#2F81F7]"
                />
              </div>
              <div>
                <label className="block text-[10px] text-[#8B949E] mb-1">Target Account</label>
                <input
                  type="text"
                  value={recipient}
                  onChange={(e) => setRecipient(e.target.value)}
                  className="w-full bg-[#161B22] border border-[#22262E] rounded px-2 py-1 font-mono text-xs text-[#E6EDF3] focus:outline-none focus:border-[#2F81F7]"
                />
              </div>
            </div>

            <button
              type="button"
              disabled={!activeJwt || busyTransfer}
              onClick={() => onAdminTransfer(amount, recipient)}
              className="w-full py-2 px-3 bg-[#161B22] hover:bg-[#1F252E] disabled:opacity-40 border border-[#30363D] text-[#E6EDF3] text-xs font-semibold rounded cursor-pointer transition-colors flex items-center justify-center gap-2"
            >
              {activeRole === 'ADMIN' ? (
                <Unlock className="w-3.5 h-3.5 text-[#F85149]" />
              ) : (
                <Lock className="w-3.5 h-3.5 text-[#8B949E]" />
              )}
              <span>
                {busyTransfer ? 'Verifying Signature...' : 'Execute ₹10,00,000 Admin Transfer'}
              </span>
            </button>

            {transferResult && (
              <div
                className={`p-2.5 rounded border text-xs font-mono space-y-1 ${
                  transferResult.ok
                    ? 'bg-[#F85149]/10 border-[#F85149] text-[#E6EDF3]'
                    : 'bg-[#161B22] border-[#D29922] text-[#D29922]'
                }`}
              >
                <div className="flex items-center justify-between font-semibold">
                  <span className="flex items-center gap-1.5">
                    {transferResult.ok ? (
                      <CheckCircle2 className="w-3.5 h-3.5 text-[#F85149]" />
                    ) : (
                      <XCircle className="w-3.5 h-3.5 text-[#D29922]" />
                    )}
                    <span>
                      {transferResult.ok
                        ? 'HTTP 200 OK // TRANSFER AUTHORIZED'
                        : `HTTP ${transferResult.status || 403} FORBIDDEN`}
                    </span>
                  </span>
                </div>
                <div className="text-[11px] leading-relaxed text-[#E6EDF3]/90">
                  {transferResult.message}
                </div>
                {transferResult.audit && (
                  <div className="pt-1.5 border-t border-[#F85149]/30 text-[10px] space-y-1">
                    <div className="text-[#10B981] font-semibold">
                      AUDIT: {transferResult.audit.cryptographic_status} ({transferResult.audit.algorithm_verified})
                    </div>
                    {transferResult.audit.verification_details?.expected_h_blocks && (
                      <div className="text-[#8B949E] break-all tabular-nums">
                        h_blocks = [{transferResult.audit.verification_details.expected_h_blocks.join(', ')}] == pow(s_i, {publicKey?.e}, {publicKey?.n})
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </section>

      {/* PANE 2: WIRETAP & QUANTUM ATTACKER */}
      <section className="lg:col-span-4 flex flex-col min-h-0 bg-[#111419]">
        <div className="h-9 shrink-0 px-3 border-b border-[#22262E] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Radio className="w-3.5 h-3.5 text-[#2F81F7]" />
            <span className="font-mono text-[11px] font-semibold tracking-wider text-[#E6EDF3]">
              PANE 02 // WIRETAP & SHOR ATTACKER
            </span>
          </div>
          <span className="font-mono text-[10px] text-[#8B949E]">HARVEST NOW, FORGE LATER</span>
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-3">
          {/* Intercepted Public Key */}
          <div className="bg-[#0A0C0F] border border-[#22262E] rounded p-3 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-[#E6EDF3]">
                Intercepted Server Public Key
              </span>
              <span className="font-mono text-[10px] text-[#8B949E]">
                {publicKey?.algorithm || 'TOY_RSA'}
              </span>
            </div>
            {publicKey?.algorithm === 'PQC_LATTICE' ? (
              <div className="bg-[#161B22] border border-[#10B981]/40 rounded p-2 font-mono text-[11px] space-y-1">
                <div className="text-[#10B981] font-semibold">
                  {publicKey.pqc_params?.scheme} ({publicKey.pqc_params?.dimensions})
                </div>
                <div className="text-[#8B949E]">Ring: {publicKey.pqc_params?.ring}</div>
                <div className="text-[#8B949E] truncate">
                  t[0..7]: [{publicKey.pqc_params?.t_preview?.join(', ')}]
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-3 gap-2 font-mono">
                <div className="bg-[#161B22] border border-[#22262E] rounded p-2">
                  <div className="text-[10px] text-[#8B949E]">Modulus N</div>
                  <div className="text-xs text-[#E6EDF3] font-semibold tabular-nums">
                    {publicKey?.n ?? 55}
                  </div>
                </div>
                <div className="bg-[#161B22] border border-[#22262E] rounded p-2">
                  <div className="text-[10px] text-[#8B949E]">Exponent e</div>
                  <div className="text-xs text-[#E6EDF3] font-semibold tabular-nums">
                    {publicKey?.e ?? 7}
                  </div>
                </div>
                <div className="bg-[#161B22] border border-[#22262E] rounded p-2">
                  <div className="text-[10px] text-[#8B949E]">Block Width k</div>
                  <div className="text-xs text-[#E6EDF3] font-semibold tabular-nums">
                    {publicKey?.block_bits ?? 5}-bit
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Intercepted JWT */}
          <div className="bg-[#0A0C0F] border border-[#22262E] rounded p-3 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-[#E6EDF3]">Intercepted Wiretap JWT</span>
              <div className="flex items-center gap-2 font-mono text-[10px]">
                <span className="text-[#2F81F7]">HDR</span>
                <span className="text-[#D29922]">PAY</span>
                <span className="text-[#10B981]">SIG</span>
              </div>
            </div>
            {decodedIntercepted ? (
              <div className="space-y-2">
                <div className="bg-[#161B22] border border-[#22262E] rounded p-2 font-mono text-[11px] break-all leading-relaxed">
                  <span className="text-[#2F81F7]">{decodedIntercepted.headerRaw}</span>
                  <span className="text-[#6E7681]">.</span>
                  <span className="text-[#D29922]">{decodedIntercepted.payloadRaw}</span>
                  <span className="text-[#6E7681]">.</span>
                  <span className="text-[#10B981]">{decodedIntercepted.sigRaw}</span>
                </div>
                <div className="bg-[#161B22] border border-[#22262E] rounded px-2 py-1.5 font-mono text-[10px] text-[#8B949E] truncate">
                  Decoded: {JSON.stringify(decodedIntercepted.payload)}
                </div>
              </div>
            ) : (
              <div className="text-xs text-[#6E7681] font-mono py-2 text-center border border-dashed border-[#22262E] rounded">
                Waiting for Victim login traffic on wire...
              </div>
            )}
          </div>

          {/* Quantum Attack Parameters & Execute */}
          <div className="bg-[#0A0C0F] border border-[#22262E] rounded p-3 space-y-2.5">
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="block text-[10px] text-[#8B949E] mb-1">Aer Shots</label>
                <select
                  value={shots}
                  onChange={(e) => setShots(Number(e.target.value))}
                  className="w-full bg-[#161B22] border border-[#22262E] rounded px-2 py-1 font-mono text-xs text-[#E6EDF3] tabular-nums focus:outline-none"
                >
                  {[256, 512, 1024, 2048].map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[10px] text-[#8B949E] mb-1">Base a (Opt)</label>
                <input
                  type="text"
                  value={baseA}
                  onChange={(e) => setBaseA(e.target.value)}
                  placeholder="Auto"
                  className="w-full bg-[#161B22] border border-[#22262E] rounded px-2 py-1 font-mono text-xs text-[#E6EDF3] placeholder-[#6E7681] tabular-nums focus:outline-none focus:border-[#2F81F7]"
                />
              </div>
              <div>
                <div className="flex justify-between text-[10px] text-[#8B949E] mb-1">
                  <span>Noise</span>
                  <span className="font-mono text-[#D29922] tabular-nums">
                    {(noiseLevel * 100).toFixed(1)}%
                  </span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={0.05}
                  step={0.005}
                  value={noiseLevel}
                  onChange={(e) => setNoiseLevel(parseFloat(e.target.value))}
                  className="w-full accent-[#D29922] cursor-pointer mt-1"
                />
              </div>
            </div>

            <button
              type="button"
              disabled={!session || busyAttack}
              onClick={onRunAttack}
              className="w-full py-2 px-3 bg-[#2F81F7] hover:bg-[#388BFD] disabled:opacity-40 text-[#FFFFFF] text-xs font-semibold rounded cursor-pointer transition-colors"
            >
              {busyAttack
                ? 'Running Qiskit AerSimulator QPE...'
                : "1. Run Shor's Quantum Attack"}
            </button>
          </div>

          {/* Quantum Recovery Output */}
          {attackResult && (
            <div className="bg-[#0A0C0F] border border-[#22262E] rounded p-3 space-y-2.5">
              {attackResult.blocked_by_pqc ? (
                <div className="bg-[#10B981]/10 border border-[#10B981] rounded p-2.5 space-y-1.5">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-[#10B981]">
                    <AlertTriangle className="w-4 h-4 shrink-0" />
                    <span>ATTACK BLOCKED BY PQC LATTICE</span>
                  </div>
                  <p className="font-mono text-[11px] text-[#E6EDF3]/90 leading-relaxed">
                    {attackResult.error}
                  </p>
                  <div className="space-y-1 pt-1">
                    {attackResult.failure_trace?.map((item, idx) => (
                      <div key={idx} className="font-mono text-[10px] text-[#8B949E]">
                        <span className="text-[#10B981]">[{item.stage}]</span> {item.detail}
                      </div>
                    ))}
                  </div>
                </div>
              ) : attackResult.success ? (
                <>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-[#F85149] flex items-center gap-1.5">
                      <KeyRound className="w-3.5 h-3.5" />
                      <span>Private Key & Secret Recovered</span>
                    </span>
                    <span className="font-mono text-[10px] text-[#8B949E] tabular-nums">
                      {attackResult.execution_time_ms} ms
                    </span>
                  </div>

                  <div className="grid grid-cols-4 gap-1.5 font-mono text-center">
                    <div className="bg-[#161B22] border border-[#22262E] rounded p-1.5">
                      <div className="text-[10px] text-[#8B949E]">Period r</div>
                      <div className="text-xs font-semibold text-[#2F81F7] tabular-nums">
                        {attackResult.period_r}
                      </div>
                    </div>
                    <div className="bg-[#161B22] border border-[#22262E] rounded p-1.5">
                      <div className="text-[10px] text-[#8B949E]">Factors p,q</div>
                      <div className="text-xs font-semibold text-[#10B981] tabular-nums">
                        {attackResult.factors?.join('×')}
                      </div>
                    </div>
                    <div className="bg-[#161B22] border border-[#22262E] rounded p-1.5">
                      <div className="text-[10px] text-[#8B949E]">Recovered d</div>
                      <div className="text-xs font-semibold text-[#F85149] tabular-nums">
                        {attackResult.recovered_d}
                      </div>
                    </div>
                    <div className="bg-[#161B22] border border-[#22262E] rounded p-1.5">
                      <div className="text-[10px] text-[#8B949E]">Vault PIN</div>
                      <div className="text-xs font-semibold text-[#D29922] tabular-nums">
                        {attackResult.decrypted_secret || 'N/A'}
                      </div>
                    </div>
                  </div>

                  <div>
                    <div className="text-[10px] text-[#8B949E] font-mono mb-1">
                      FORGED ADMIN JWT (role: ADMIN, clearance: ROOT)
                    </div>
                    <div className="bg-[#161B22] border border-[#F85149]/50 rounded p-2 font-mono text-[10px] text-[#F85149] break-all max-h-20 overflow-y-auto">
                      {attackResult.forged_jwt}
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={onInjectForgedJwt}
                    className="w-full py-2 px-3 bg-[#F85149] hover:bg-[#FF635B] text-[#FFFFFF] text-xs font-semibold rounded cursor-pointer transition-colors flex items-center justify-center gap-1.5"
                  >
                    <span>2. Inject Forged Admin JWT into Victim</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={onInspectCircuit}
                    className="w-full py-1.5 px-3 bg-[#161B22] hover:bg-[#1F252E] border border-[#22262E] text-[#8B949E] hover:text-[#E6EDF3] font-mono text-[11px] rounded cursor-pointer transition-colors"
                  >
                    Inspect Qiskit Circuit &amp; QFT Histogram →
                  </button>
                </>
              ) : (
                <div className="bg-[#D29922]/10 border border-[#D29922] rounded p-2.5 font-mono text-xs text-[#D29922]">
                  {attackResult.error}
                </div>
              )}
            </div>
          )}
        </div>
      </section>

      {/* PANE 3: LIVE EXECUTION TERMINAL & MATH TRACE */}
      <section className="lg:col-span-4 flex flex-col min-h-0 bg-[#0A0C0F]">
        <div className="h-9 shrink-0 px-3 border-b border-[#22262E] bg-[#111419] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Terminal className="w-3.5 h-3.5 text-[#10B981]" />
            <span className="font-mono text-[11px] font-semibold tracking-wider text-[#E6EDF3]">
              PANE 03 // EXECUTION TERMINAL & MATH TRACE
            </span>
          </div>
          <button
            type="button"
            onClick={onClearLogs}
            className="text-[#8B949E] hover:text-[#E6EDF3] p-1 rounded cursor-pointer"
            title="Clear trace log"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-3 font-mono text-[11px] leading-relaxed space-y-1.5">
          {logs.length === 0 ? (
            <div className="text-[#6E7681]">
              [READY] Awaiting Victim Portal login and Qiskit Shor execution...
            </div>
          ) : (
            logs.map((entry) => {
              const levelColor =
                entry.level === 'error'
                  ? 'text-[#F85149]'
                  : entry.level === 'success'
                  ? 'text-[#10B981]'
                  : entry.level === 'warn'
                  ? 'text-[#D29922]'
                  : entry.level === 'accent'
                  ? 'text-[#2F81F7]'
                  : 'text-[#8B949E]';
              return (
                <div
                  key={entry.id}
                  className="border-b border-[#22262E]/50 pb-1.5 last:border-b-0"
                >
                  <span className="text-[#6E7681] mr-2">[{entry.ts}]</span>
                  <span className={`font-semibold mr-2 ${levelColor}`}>{entry.tag}</span>
                  <span className="text-[#E6EDF3] break-words whitespace-pre-wrap">
                    {entry.message}
                  </span>
                </div>
              );
            })
          )}
        </div>
      </section>
    </div>
  );
}
