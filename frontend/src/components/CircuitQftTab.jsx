import React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
  Legend,
} from 'recharts';
import { Cpu, GitCompare, Activity } from 'lucide-react';

export default function CircuitQftTab({
  modulusN,
  noiseLevel,
  attackResult,
  compareData,
  busyCompare,
  onCompareNoise,
}) {
  const countsData = (attackResult?.measurement_counts || []).slice(0, 24).map((item) => ({
    ...item,
    label: `${item.bitstring} (${item.decimal})`,
  }));

  const compareBins = compareData?.bins || [];

  return (
    <div className="flex-1 min-h-0 overflow-y-auto p-3 space-y-3 bg-[#0A0C0F]">
      {/* Top Telemetry Strip */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-2">
        <div className="bg-[#111419] border border-[#22262E] rounded p-2.5">
          <div className="text-[10px] font-mono text-[#8B949E] uppercase">Modulus / Base</div>
          <div className="font-mono text-sm font-semibold text-[#E6EDF3] mt-0.5 tabular-nums">
            N={modulusN} / a={attackResult?.a_used ?? '—'}
          </div>
        </div>
        <div className="bg-[#111419] border border-[#22262E] rounded p-2.5">
          <div className="text-[10px] font-mono text-[#8B949E] uppercase">Total Qubits</div>
          <div className="font-mono text-sm font-semibold text-[#E6EDF3] mt-0.5 tabular-nums">
            {attackResult?.num_qubits ?? '—'}{' '}
            {attackResult ? `(${attackResult.counting_qubits}c + ${attackResult.target_qubits}t)` : ''}
          </div>
        </div>
        <div className="bg-[#111419] border border-[#22262E] rounded p-2.5">
          <div className="text-[10px] font-mono text-[#8B949E] uppercase">Circuit Depth</div>
          <div className="font-mono text-sm font-semibold text-[#E6EDF3] mt-0.5 tabular-nums">
            {attackResult?.circuit_depth ?? '—'}
          </div>
        </div>
        <div className="bg-[#111419] border border-[#22262E] rounded p-2.5">
          <div className="text-[10px] font-mono text-[#8B949E] uppercase">Recovered Period r</div>
          <div className="font-mono text-sm font-semibold text-[#10B981] mt-0.5 tabular-nums">
            {attackResult?.period_r ?? '—'}
          </div>
        </div>
        <div className="bg-[#111419] border border-[#22262E] rounded p-2.5">
          <div className="text-[10px] font-mono text-[#8B949E] uppercase">Aer Noise Rate</div>
          <div className="font-mono text-sm font-semibold text-[#D29922] mt-0.5 tabular-nums">
            {((attackResult?.noise_level ?? noiseLevel) * 100).toFixed(1)}%
          </div>
        </div>
        <div className="bg-[#111419] border border-[#22262E] rounded p-2.5">
          <div className="text-[10px] font-mono text-[#8B949E] uppercase">Runtime</div>
          <div className="font-mono text-sm font-semibold text-[#2F81F7] mt-0.5 tabular-nums">
            {attackResult?.execution_time_ms ? `${attackResult.execution_time_ms} ms` : '—'}
          </div>
        </div>
      </div>

      {/* Live Circuit PNG */}
      <div className="bg-[#111419] border border-[#22262E] rounded overflow-hidden">
        <div className="h-9 px-3 border-b border-[#22262E] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Cpu className="w-3.5 h-3.5 text-[#2F81F7]" />
            <span className="font-mono text-[11px] font-semibold tracking-wider text-[#E6EDF3]">
              LIVE QISKIT CIRCUIT DIAGRAM (CONTROLLED MODULAR MULTIPLICATION + INVERSE QFT)
            </span>
          </div>
          <span className="font-mono text-[10px] text-[#8B949E]">qc.draw(output=&apos;mpl&apos;)</span>
        </div>
        <div className="p-3 bg-[#0A0C0F] flex items-center justify-center min-h-[220px]">
          {attackResult?.circuit_image_base64 ? (
            <img
              src={`data:image/png;base64,${attackResult.circuit_image_base64}`}
              alt="Live Qiskit Shor Circuit"
              className="max-w-full h-auto rounded border border-[#22262E]"
            />
          ) : (
            <div className="font-mono text-xs text-[#6E7681]">
              Run Shor&apos;s Quantum Attack in Tab 1 to render the live Qiskit circuit diagram.
            </div>
          )}
        </div>
      </div>

      {/* Histograms Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-3">
        {/* Latest Attack QFT Histogram */}
        <div className="bg-[#111419] border border-[#22262E] rounded flex flex-col">
          <div className="h-9 px-3 border-b border-[#22262E] flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="w-3.5 h-3.5 text-[#10B981]" />
              <span className="font-mono text-[11px] font-semibold tracking-wider text-[#E6EDF3]">
                QFT MEASUREMENT PROBABILITY DISTRIBUTION
              </span>
            </div>
            <span className="font-mono text-[10px] text-[#10B981]">GREEN = PERIOD PEAKS (s/r)</span>
          </div>
          <div className="p-3 h-[300px]">
            {countsData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={countsData} margin={{ top: 8, right: 12, left: -12, bottom: 28 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#22262E" />
                  <XAxis
                    dataKey="decimal"
                    tick={{ fill: '#8B949E', fontSize: 10, fontFamily: 'IBM Plex Mono' }}
                    stroke="#22262E"
                    label={{
                      value: 'Measured State x (Decimal)',
                      position: 'insideBottom',
                      offset: -18,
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
                    formatter={(value, _name, props) => [
                      `${(value * 100).toFixed(2)}% (${props.payload.count} shots) | frac ${props.payload.fraction}`,
                      `State |${props.payload.bitstring}>`,
                    ]}
                  />
                  <Bar dataKey="probability" radius={[2, 2, 0, 0]}>
                    {countsData.map((entry, idx) => (
                      <Cell
                        key={`cell-${idx}`}
                        fill={entry.is_period_peak ? '#10B981' : '#2F81F7'}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center font-mono text-xs text-[#6E7681]">
                No measurement counts yet. Execute an attack to inspect QFT peaks.
              </div>
            )}
          </div>
        </div>

        {/* Ideal vs Noisy Decoherence Comparison */}
        <div className="bg-[#111419] border border-[#22262E] rounded flex flex-col">
          <div className="h-9 px-3 border-b border-[#22262E] flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 min-w-0">
              <GitCompare className="w-3.5 h-3.5 text-[#D29922] shrink-0" />
              <span className="font-mono text-[11px] font-semibold tracking-wider text-[#E6EDF3] truncate">
                IDEAL (0%) VS. NOISY ({((noiseLevel > 0 ? noiseLevel : 0.02) * 100).toFixed(1)}%) DECOHERENCE
              </span>
            </div>
            <button
              type="button"
              disabled={busyCompare}
              onClick={onCompareNoise}
              className="px-2.5 py-1 bg-[#2F81F7] hover:bg-[#388BFD] disabled:opacity-40 text-[#FFFFFF] font-mono text-[11px] font-medium rounded cursor-pointer shrink-0"
            >
              {busyCompare ? 'Simulating...' : 'Compare Ideal vs. Noisy'}
            </button>
          </div>
          <div className="p-3 h-[300px]">
            {compareBins.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={compareBins} margin={{ top: 8, right: 12, left: -12, bottom: 28 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#22262E" />
                  <XAxis
                    dataKey="decimal"
                    tick={{ fill: '#8B949E', fontSize: 10, fontFamily: 'IBM Plex Mono' }}
                    stroke="#22262E"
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
                  />
                  <Legend
                    wrapperStyle={{ fontFamily: 'IBM Plex Mono', fontSize: '11px', color: '#8B949E' }}
                  />
                  <Bar
                    dataKey="ideal_prob"
                    name="Ideal (0.0% noise)"
                    fill="#10B981"
                    radius={[2, 2, 0, 0]}
                  />
                  <Bar
                    dataKey="noisy_prob"
                    name={`Noisy (${(compareData.noise_level * 100).toFixed(1)}% depol.)`}
                    fill="#D29922"
                    radius={[2, 2, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center font-mono text-xs text-[#6E7681] text-center px-6">
                Click &quot;Compare Ideal vs. Noisy&quot; to run the exact same (N, a) circuit at 0%
                vs. current noise slider and visualize decoherence flattening QFT peaks.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Continued Fractions & Period Recovery Breakdown */}
      {countsData.length > 0 && (
        <div className="bg-[#111419] border border-[#22262E] rounded overflow-hidden">
          <div className="h-9 px-3 border-b border-[#22262E] flex items-center justify-between">
            <span className="font-mono text-[11px] font-semibold tracking-wider text-[#E6EDF3]">
              CONTINUED FRACTIONS &amp; PHASE-TO-PERIOD CONVERGENTS (TOP 10 MEASURED STATES)
            </span>
            <span className="font-mono text-[10px] text-[#8B949E]">
              Fraction(x / 2^n).limit_denominator(N)
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse font-mono text-[11px] tabular-nums">
              <thead>
                <tr className="border-b border-[#22262E] text-[#8B949E] bg-[#0A0C0F]">
                  <th className="py-2 px-3 font-medium">State |x⟩</th>
                  <th className="py-2 px-3 font-medium">Decimal</th>
                  <th className="py-2 px-3 font-medium">Counts</th>
                  <th className="py-2 px-3 font-medium">Prob</th>
                  <th className="py-2 px-3 font-medium">Phase x/2^n</th>
                  <th className="py-2 px-3 font-medium">Continued Fraction</th>
                  <th className="py-2 px-3 font-medium">Candidate r</th>
                  <th className="py-2 px-3 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#22262E]/70">
                {countsData.slice(0, 10).map((row) => (
                  <tr key={row.bitstring} className="hover:bg-[#161B22]/60">
                    <td className="py-1.5 px-3 text-[#E6EDF3]">|{row.bitstring}⟩</td>
                    <td className="py-1.5 px-3 text-[#8B949E]">{row.decimal}</td>
                    <td className="py-1.5 px-3 text-[#E6EDF3]">{row.count}</td>
                    <td className="py-1.5 px-3 text-[#E6EDF3]">{(row.probability * 100).toFixed(2)}%</td>
                    <td className="py-1.5 px-3 text-[#8B949E]">{row.phase}</td>
                    <td className="py-1.5 px-3 text-[#2F81F7]">{row.fraction}</td>
                    <td className="py-1.5 px-3 text-[#E6EDF3] font-semibold">{row.candidate_r}</td>
                    <td className="py-1.5 px-3">
                      {row.is_period_peak ? (
                        <span className="text-[#10B981] font-semibold">PERIOD LOCK</span>
                      ) : (
                        <span className="text-[#6E7681]">HARMONIC / NOISE</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
