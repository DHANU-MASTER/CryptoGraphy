import React from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
} from 'recharts';
import { Layers, AlertTriangle, ShieldCheck } from 'lucide-react';

const KEY_PRESETS = [8, 64, 512, 1024, 2048, 3072, 4096];

export default function ScalabilityTab({ bits, setBits, scalability }) {
  const data = scalability;

  return (
    <div className="flex-1 min-h-0 overflow-y-auto p-3 space-y-3 bg-[#0A0C0F]">
      {/* Key Size Control */}
      <div className="bg-[#111419] border border-[#22262E] rounded p-3 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Layers className="w-4 h-4 text-[#2F81F7]" />
            <span className="font-mono text-xs font-semibold tracking-wider text-[#E6EDF3]">
              SHOR&apos;S ALGORITHM RESOURCE & CLASSICAL RAM SCALABILITY ESTIMATOR
            </span>
          </div>
          <p className="text-xs text-[#8B949E]">
            Compare classical General Number Field Sieve (GNFS) vs. Quantum O((log N)³) complexity and
            statevector simulation memory limits.
          </p>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <div className="flex items-center gap-1">
            {KEY_PRESETS.map((preset) => (
              <button
                key={preset}
                type="button"
                onClick={() => setBits(preset)}
                className={`px-2 py-1 rounded font-mono text-[11px] border cursor-pointer tabular-nums ${
                  bits === preset
                    ? 'bg-[#2F81F7] border-[#2F81F7] text-[#FFFFFF]'
                    : 'bg-[#161B22] border-[#22262E] text-[#8B949E] hover:text-[#E6EDF3]'
                }`}
              >
                {preset}b
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2 min-w-[180px]">
            <input
              type="range"
              min={4}
              max={4096}
              step={4}
              value={bits}
              onChange={(e) => setBits(Number(e.target.value))}
              className="w-full accent-[#2F81F7] cursor-pointer"
            />
            <span className="font-mono text-xs font-semibold text-[#E6EDF3] w-16 text-right tabular-nums">
              {bits}-bit
            </span>
          </div>
        </div>
      </div>

      {/* Resource Readouts */}
      {data && (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
          <div className="bg-[#111419] border border-[#22262E] rounded p-3">
            <div className="font-mono text-[10px] text-[#8B949E] uppercase">
              Logical Qubits (Beauregard / Gidney)
            </div>
            <div className="font-mono text-lg font-semibold text-[#E6EDF3] mt-1 tabular-nums">
              {data.logical_qubits_beauregard.toLocaleString()} /{' '}
              {data.logical_qubits_gidney.toLocaleString()}
            </div>
            <div className="text-[11px] text-[#8B949E] mt-1 font-mono">
              2n + 3 to 3n + 2 fault-tolerant logical qubits
            </div>
          </div>

          <div className="bg-[#111419] border border-[#22262E] rounded p-3">
            <div className="font-mono text-[10px] text-[#8B949E] uppercase">
              Surface-Code Physical Qubits
            </div>
            <div className="font-mono text-lg font-semibold text-[#D29922] mt-1 tabular-nums">
              {data.surface_code_physical_qubits.toLocaleString()}
            </div>
            <div className="text-[11px] text-[#8B949E] mt-1 font-mono">
              Gidney-Ekerå 2021 planar architecture (~20M @ 2048-bit)
            </div>
          </div>

          <div className="bg-[#111419] border border-[#22262E] rounded p-3">
            <div className="font-mono text-[10px] text-[#8B949E] uppercase">
              Cat-Qubit / qLDPC Physical Qubits
            </div>
            <div className="font-mono text-lg font-semibold text-[#10B981] mt-1 tabular-nums">
              {data.qldpc_cat_physical_qubits.toLocaleString()}
            </div>
            <div className="text-[11px] text-[#8B949E] mt-1 font-mono">
              Low-overhead FTQC (~22,593 physical @ RSA-2048)
            </div>
          </div>

          <div className="bg-[#111419] border border-[#22262E] rounded p-3">
            <div className="flex items-center justify-between">
              <span className="font-mono text-[10px] text-[#8B949E] uppercase">
                Classical Statevector RAM (2^(2n)×16B)
              </span>
              {data.laptop_16gb_overflow ? (
                <span className="font-mono text-[10px] text-[#F85149] flex items-center gap-1">
                  <AlertTriangle className="w-3 h-3" /> 16GB OOM
                </span>
              ) : (
                <span className="font-mono text-[10px] text-[#10B981]">FITS IN RAM</span>
              )}
            </div>
            <div className="font-mono text-sm font-semibold text-[#F85149] mt-1.5 tabular-nums">
              {data.statevector_ram_display}
            </div>
            <div className="text-[11px] text-[#8B949E] mt-1 font-mono tabular-nums">
              10^{data.statevector_log10_bytes} bytes for {data.statevector_qubits} simulated qubits
            </div>
          </div>
        </div>
      )}

      {/* Complexity Chart + NIST Comparison Table */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3">
        <div className="xl:col-span-7 bg-[#111419] border border-[#22262E] rounded flex flex-col">
          <div className="h-9 px-3 border-b border-[#22262E] flex items-center justify-between">
            <span className="font-mono text-[11px] font-semibold tracking-wider text-[#E6EDF3]">
              LOG10 OPERATIONS: CLASSICAL GNFS VS. QUANTUM SHOR O((log N)³)
            </span>
            <span className="font-mono text-[10px] text-[#8B949E]">Y-AXIS = log10(ops)</span>
          </div>
          <div className="p-3 h-[310px]">
            {data?.curve && (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.curve} margin={{ top: 10, right: 16, left: -8, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#22262E" />
                  <XAxis
                    dataKey="bits"
                    tick={{ fill: '#8B949E', fontSize: 10, fontFamily: 'IBM Plex Mono' }}
                    stroke="#22262E"
                    label={{
                      value: 'RSA Modulus Size (Bits)',
                      position: 'insideBottom',
                      offset: -12,
                      fill: '#8B949E',
                      fontSize: 10,
                    }}
                  />
                  <YAxis
                    tick={{ fill: '#8B949E', fontSize: 10, fontFamily: 'IBM Plex Mono' }}
                    stroke="#22262E"
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#161B22',
                      border: '1px solid #22262E',
                      borderRadius: '4px',
                      fontFamily: 'IBM Plex Mono',
                      fontSize: '11px',
                      color: '#E6EDF3',
                    }}
                    formatter={(val, name) => [`10^${val} ops`, name]}
                  />
                  <Legend
                    wrapperStyle={{ fontFamily: 'IBM Plex Mono', fontSize: '11px', color: '#8B949E' }}
                  />
                  <ReferenceLine x={bits} stroke="#2F81F7" strokeDasharray="3 3" />
                  <Line
                    type="monotone"
                    dataKey="classical_gnfs_log10"
                    name="Classical GNFS (Sub-exponential)"
                    stroke="#10B981"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="quantum_shor_log10"
                    name="Quantum Shor (Polynomial)"
                    stroke="#F85149"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* RSA vs NIST PQC Table */}
        <div className="xl:col-span-5 bg-[#111419] border border-[#22262E] rounded flex flex-col">
          <div className="h-9 px-3 border-b border-[#22262E] flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-3.5 h-3.5 text-[#10B981]" />
              <span className="font-mono text-[11px] font-semibold tracking-wider text-[#E6EDF3]">
                CRYPTOGRAPHIC HARDNESS COMPARISON
              </span>
            </div>
            <span className="font-mono text-[10px] text-[#8B949E]">NIST PQC STANDARDS</span>
          </div>
          <div className="p-3 overflow-x-auto">
            <table className="w-full text-left border-collapse font-mono text-[11px]">
              <thead>
                <tr className="border-b border-[#22262E] text-[#8B949E]">
                  <th className="py-2 pr-2 font-medium">Scheme</th>
                  <th className="py-2 px-2 font-medium">Hard Problem</th>
                  <th className="py-2 px-2 font-medium">Shor Status</th>
                  <th className="py-2 pl-2 font-medium">JWT Size</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#22262E]/70">
                <tr>
                  <td className="py-2.5 pr-2 text-[#F85149] font-semibold">RSA-2048 (RS256)</td>
                  <td className="py-2.5 px-2 text-[#E6EDF3]">Integer Factorization</td>
                  <td className="py-2.5 px-2 text-[#F85149]">BROKEN (O(n³))</td>
                  <td className="py-2.5 pl-2 text-[#8B949E]">~256 B sig</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-2 text-[#F85149] font-semibold">ECDSA P-256 (ES256)</td>
                  <td className="py-2.5 px-2 text-[#E6EDF3]">Elliptic Curve DLP</td>
                  <td className="py-2.5 px-2 text-[#F85149]">BROKEN (O(n³))</td>
                  <td className="py-2.5 pl-2 text-[#8B949E]">~64 B sig</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-2 text-[#10B981] font-semibold">ML-DSA-65 (FIPS 204)</td>
                  <td className="py-2.5 px-2 text-[#E6EDF3]">Module-LWE / SIS</td>
                  <td className="py-2.5 px-2 text-[#10B981]">RESISTANT</td>
                  <td className="py-2.5 pl-2 text-[#8B949E]">3,309 B sig</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-2 text-[#10B981] font-semibold">ML-KEM-768 (FIPS 203)</td>
                  <td className="py-2.5 px-2 text-[#E6EDF3]">Module-LWE KEM</td>
                  <td className="py-2.5 px-2 text-[#10B981]">RESISTANT</td>
                  <td className="py-2.5 pl-2 text-[#8B949E]">1,088 B ct</td>
                </tr>
                <tr>
                  <td className="py-2.5 pr-2 text-[#10B981] font-semibold">SLH-DSA (FIPS 205)</td>
                  <td className="py-2.5 px-2 text-[#E6EDF3]">Stateless Hash Tree</td>
                  <td className="py-2.5 px-2 text-[#10B981]">RESISTANT</td>
                  <td className="py-2.5 pl-2 text-[#8B949E]">~17 KB sig</td>
                </tr>
              </tbody>
            </table>

            <div className="mt-3 p-2.5 bg-[#0A0C0F] border border-[#22262E] rounded font-mono text-[11px] text-[#8B949E] leading-relaxed">
              <span className="text-[#E6EDF3] font-semibold">Why Shor Fails on Lattices: </span>
              Shor&apos;s QPE solves the Abelian Hidden Subgroup Problem (order-finding in Z_N*).
              Module-LWE operates over non-periodic short-vector geometry in Z_q[x]/(x^n + 1), leaving
              no periodic phase for QFT interference to amplify.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
