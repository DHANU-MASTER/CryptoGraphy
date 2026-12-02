import React, { useEffect, useState, useCallback, useRef } from 'react';
import { ArrowRight } from 'lucide-react';

const SPECS = [
  'QFT PERIOD FINDING',
  'DYNAMIC UNITARY SYNTHESIS',
  'NIST FIPS 204 DEFENSE',
];

export default function WelcomePage({ backendStatus = 'checking', onStartExit, onEnter }) {
  const [leaving, setLeaving] = useState(false);
  const timerRef = useRef(null);

  const handleLaunch = useCallback(() => {
    if (leaving) return;
    setLeaving(true);
    onStartExit?.();
    timerRef.current = window.setTimeout(() => {
      onEnter();
    }, 160);
  }, [leaving, onStartExit, onEnter]);

  useEffect(() => {
    return () => {
      if (timerRef.current) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, []);

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === 'Enter' && !e.repeat) {
        e.preventDefault();
        handleLaunch();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleLaunch]);

  const statusDot =
    backendStatus === 'ready'
      ? 'bg-[#10B981]'
      : backendStatus === 'offline'
      ? 'bg-[#F85149]'
      : 'bg-[#D29922]';
  const statusLabel =
    backendStatus === 'ready'
      ? 'SIMULATOR READY'
      : backendStatus === 'offline'
      ? 'BACKEND OFFLINE'
      : 'CONNECTING AER...';

  return (
    <div
      className={`fixed inset-0 z-50 h-screen w-screen overflow-hidden flex flex-col justify-between bg-[#0A0C0F] text-[#E6EDF3] select-none transition-opacity duration-150 ${
        leaving ? 'opacity-0 pointer-events-none' : 'opacity-100'
      }`}
      style={{
        backgroundImage: 'radial-gradient(#1C2128 1px, transparent 1px)',
        backgroundSize: '24px 24px',
      }}
    >
      {/* Top Bar */}
      <header className="w-full h-[44px] shrink-0 border-b border-[#22262E] bg-[#0A0C0F] px-6 flex items-center justify-between gap-4">
        <span className="font-mono text-xs tracking-wider text-[#8B949E] truncate">
          UNISYS PS-06 // QUANTUM CRYPTANALYSIS
        </span>
        <div className="flex items-center gap-2 shrink-0 bg-[#111419] border border-[#22262E] rounded px-2.5 py-1">
          <span className={`w-2 h-2 rounded-full ${statusDot}`} />
          <span className="font-mono text-[11px] tracking-wider text-[#E6EDF3]">
            {statusLabel}
          </span>
        </div>
      </header>

      {/* Center Content */}
      <main className="flex-1 flex flex-col items-center justify-center px-6">
        <div className="w-full max-w-2xl bg-[#111419] border border-[#22262E] rounded p-8 md:p-10">
          <div className="flex items-center justify-between mb-4">
            <span className="font-mono text-[11px] tracking-wider text-[#8B949E]">
              QISKIT AER // LIVE SHOR WORKBENCH
            </span>
            <span className="font-mono text-[11px] text-[#2F81F7] border border-[#2F81F7]/50 rounded px-2 py-0.5">
              HARVEST NOW, FORGE LATER
            </span>
          </div>

          <h1 className="text-5xl md:text-6xl font-semibold tracking-tight text-[#FFFFFF]">
            CryptoGraphy
          </h1>
          <p className="mt-3 text-sm md:text-base text-[#8B949E] leading-relaxed">
            Live Shor&apos;s Algorithm RSA key recovery, cryptographic JWT forgery, and post-quantum
            Module-LWE verification.
          </p>

          <div className="mt-6 grid grid-cols-3 gap-2.5">
            <div className="bg-[#161B22] border border-[#22262E] rounded p-3">
              <div className="font-mono text-[10px] text-[#8B949E] uppercase">Attack Target</div>
              <div className="font-mono text-xs font-semibold text-[#F85149] mt-1">
                Toy-RSA JWT
              </div>
            </div>
            <div className="bg-[#161B22] border border-[#22262E] rounded p-3">
              <div className="font-mono text-[10px] text-[#8B949E] uppercase">Quantum Engine</div>
              <div className="font-mono text-xs font-semibold text-[#2F81F7] mt-1">
                Shor QPE (Aer)
              </div>
            </div>
            <div className="bg-[#161B22] border border-[#22262E] rounded p-3">
              <div className="font-mono text-[10px] text-[#8B949E] uppercase">PQC Mitigation</div>
              <div className="font-mono text-xs font-semibold text-[#10B981] mt-1">
                ML-DSA FIPS 204
              </div>
            </div>
          </div>

          <div className="mt-7 flex items-center justify-between gap-4">
            <span className="font-mono text-[11px] text-[#6E7681]">
              Press Enter or launch to open 3-pane workbench
            </span>
            <button
              type="button"
              onClick={handleLaunch}
              className="group inline-flex items-center gap-2 px-5 py-2.5 rounded bg-[#2F81F7] hover:bg-[#1F6FEB] text-white text-sm font-medium transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2F81F7]"
            >
              <span>Launch Workbench</span>
              <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
            </button>
          </div>
        </div>
      </main>

      {/* Bottom Bar */}
      <footer className="w-full h-[44px] shrink-0 border-t border-[#22262E] bg-[#0A0C0F] px-6 flex items-center justify-center">
        <div className="flex flex-wrap items-center justify-center gap-x-4 gap-y-1 font-mono text-[11px] tracking-wider text-[#8B949E]">
          {SPECS.map((spec, idx) => (
            <React.Fragment key={spec}>
              {idx > 0 && (
                <span className="text-[#30363D]" aria-hidden="true">
                  |
                </span>
              )}
              <span>{spec}</span>
            </React.Fragment>
          ))}
        </div>
      </footer>
    </div>
  );
}
