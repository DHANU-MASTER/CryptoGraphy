import React, { useState } from 'react';
import { ShieldAlert, ShieldCheck, Cpu, Activity, Layers } from 'lucide-react';

const PRESET_MODULI = [15, 21, 33, 35, 39, 51, 55, 65, 77];

export default function TopBar({
  activeTab,
  setActiveTab,
  serverMode,
  modulusN,
  publicKey,
  onToggleMode,
  onChangeModulus,
  onShowWelcome,
  busyConfig,
}) {
  const [customN, setCustomN] = useState('');
  const [customError, setCustomError] = useState('');

  const handleCustomSubmit = async (e) => {
    e.preventDefault();
    setCustomError('');
    const parsed = parseInt(customN, 10);
    if (Number.isNaN(parsed) || parsed < 15 || parsed > 77 || parsed % 2 === 0) {
      setCustomError('Odd semiprime 15..77');
      return;
    }
    const ok = await onChangeModulus(parsed);
    if (!ok) {
      setCustomError('Invalid semiprime');
    } else {
      setCustomN('');
    }
  };

  const tabs = [
    { id: 'hijack', label: 'Live Hijack', icon: Activity },
    { id: 'circuit', label: 'Circuit & QFT', icon: Cpu },
    { id: 'scalability', label: 'Scalability Lab', icon: Layers },
  ];

  const isPqc = serverMode === 'PQC_LATTICE';

  return (
    <header className="h-[44px] shrink-0 bg-[#111419] border-b border-[#22262E] px-3 flex items-center justify-between gap-3 select-none">
      {/* Left Brand */}
      <button
        type="button"
        onClick={onShowWelcome}
        className="flex items-center gap-2.5 min-w-0 hover:opacity-85 transition-opacity cursor-pointer"
        title="Return to CryptoGraphy overview"
      >
        <div className="w-2 h-2 rounded-full bg-[#2F81F7] shrink-0" />
        <span className="font-mono text-xs font-semibold tracking-wider text-[#E6EDF3] truncate">
          CryptoGraphy // QUANTUM JWT CRYPTANALYSIS
        </span>
      </button>

      {/* Center Tab Switcher */}
      <nav className="flex items-center bg-[#0A0C0F] border border-[#22262E] rounded p-0.5 gap-0.5">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded transition-colors cursor-pointer ${
                active
                  ? 'bg-[#161B22] text-[#E6EDF3] border border-[#22262E]'
                  : 'text-[#8B949E] hover:text-[#E6EDF3] border border-transparent'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </nav>

      {/* Right Controls: Modulus N & Security Mode Toggle */}
      <div className="flex items-center gap-2 shrink-0">
        <div className="flex items-center gap-1.5 bg-[#161B22] border border-[#22262E] rounded px-2 py-1">
          <span className="font-mono text-[11px] text-[#8B949E]">N=</span>
          <select
            aria-label="Modulus N preset"
            value={PRESET_MODULI.includes(modulusN) ? modulusN : 'custom'}
            disabled={busyConfig}
            onChange={(e) => {
              if (e.target.value !== 'custom') {
                setCustomError('');
                onChangeModulus(Number(e.target.value));
              }
            }}
            className="bg-transparent font-mono text-xs text-[#E6EDF3] focus:outline-none cursor-pointer tabular-nums"
          >
            {PRESET_MODULI.map((val) => (
              <option key={val} value={val} className="bg-[#161B22] text-[#E6EDF3]">
                {val}
              </option>
            ))}
            {!PRESET_MODULI.includes(modulusN) && (
              <option value="custom" className="bg-[#161B22] text-[#E6EDF3]">
                {modulusN}
              </option>
            )}
          </select>
          {!isPqc && publicKey?.e && (
            <span className="hidden md:inline font-mono text-[10px] text-[#6E7681] pl-1 border-l border-[#22262E] tabular-nums">
              e={publicKey.e}
            </span>
          )}
        </div>

        <form onSubmit={handleCustomSubmit} className="hidden xl:flex items-center gap-1">
          <input
            type="text"
            value={customN}
            onChange={(e) => {
              setCustomN(e.target.value);
              setCustomError('');
            }}
            placeholder="Custom N"
            className="w-[74px] bg-[#161B22] border border-[#22262E] rounded px-2 py-1 font-mono text-[11px] text-[#E6EDF3] placeholder-[#6E7681] focus:outline-none focus:border-[#2F81F7] tabular-nums"
          />
          {customError && (
            <span className="font-mono text-[10px] text-[#F85149]">{customError}</span>
          )}
        </form>

        <button
          type="button"
          disabled={busyConfig}
          onClick={() => onToggleMode(isPqc ? 'TOY_RSA' : 'PQC_LATTICE')}
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded border font-mono text-[11px] font-semibold tracking-tight transition-colors cursor-pointer ${
            isPqc
              ? 'bg-[#10B981]/15 border-[#10B981] text-[#10B981] hover:bg-[#10B981]/25'
              : 'bg-[#F85149]/15 border-[#F85149] text-[#F85149] hover:bg-[#F85149]/25'
          }`}
          title="Toggle between Vulnerable Toy-RSA and Patched Post-Quantum ML-DSA Lattice"
        >
          {isPqc ? (
            <>
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>PATCHED: PQC LATTICE (FIPS 204)</span>
            </>
          ) : (
            <>
              <ShieldAlert className="w-3.5 h-3.5" />
              <span>VULNERABLE: TOY-RSA</span>
            </>
          )}
        </button>
      </div>
    </header>
  );
}
