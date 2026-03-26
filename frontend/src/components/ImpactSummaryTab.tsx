import React, { useState } from "react";

const API_BASE = (import.meta as unknown as { env?: { VITE_API_BASE?: string } }).env?.VITE_API_BASE || "http://localhost:8002";

// Heatmap Component for KPI Impact Shares
interface KpiImpactHeatmapProps {
  clauses: ClauseWithSmartContract[];
  kpis: string[];
}

const KpiImpactHeatmap: React.FC<KpiImpactHeatmapProps> = ({ clauses, kpis }) => {
  // Filter clauses with smart contracts and get their KPI improvements
  const clausesWithData = clauses.filter((c) => c.smartContract?.per_kpi_improvement);
  
  // Calculate normalized impact shares (0-1 scale) for each clause-KPI pair
  const impactData: Array<{ clauseId: string; clauseIndex: number; kpiValues: Record<string, number> }> = [];
  
  clausesWithData.forEach((clause, idx) => {
    const kpiValues: Record<string, number> = {};
    kpis.forEach((kpi) => {
      const value = clause.smartContract!.per_kpi_improvement[kpi] || 0;
      kpiValues[kpi] = value;
    });
    
    // Get short clause ID
    const clauseIdShort = clause.clauseId.split('__').pop() || clause.clauseId;
    
    impactData.push({
      clauseId: clauseIdShort,
      clauseIndex: idx,
      kpiValues,
    });
  });

  // Find max value per KPI for normalization (normalize within each KPI row)
  const maxValuesPerKpi: Record<string, number> = {};
  kpis.forEach((kpi) => {
    const maxForKpi = Math.max(
      ...impactData.map(d => d.kpiValues[kpi] || 0),
      0.01
    );
    maxValuesPerKpi[kpi] = maxForKpi;
  });

  // Color interpolation function: yellow (0) to red (1)
  const getColor = (normalized: number): string => {
    // Clamp to 0-1
    const clamped = Math.max(0, Math.min(1, normalized));
    // Interpolate from yellow (#FFEB3B / rgb(255, 235, 59)) to red (#D32F2F / rgb(211, 47, 47))
    const r = Math.round(255 - (255 - 211) * clamped);
    const g = Math.round(235 - (235 - 47) * clamped);
    const b = Math.round(59 - (59 - 47) * clamped);
    return `rgb(${r}, ${g}, ${b})`;
  };

  if (clausesWithData.length === 0) {
    return (
      <div className="text-center text-gray-500 py-8">
        <p className="text-sm">No clause data available for heatmap.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Heatmap */}
      <div className="overflow-x-auto -mx-6 px-6">
        <div className="inline-block min-w-full">
          <table className="min-w-full border-collapse">
            <thead>
              <tr>
                <th className="sticky left-0 bg-white z-10 border border-gray-300 px-3 py-2 text-xs font-semibold text-gray-700 text-left">
                  KPI
                </th>
                {impactData.map((d) => (
                  <th
                    key={d.clauseIndex}
                    className="border border-gray-300 px-1 py-1 text-xs text-gray-600 text-center min-w-[35px]"
                    title={d.clauseId}
                  >
                    C{d.clauseIndex}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {kpis.map((kpi) => (
                <tr key={kpi}>
                  <td className="sticky left-0 bg-white z-10 border border-gray-300 px-3 py-2 text-xs font-semibold text-gray-900 whitespace-nowrap">
                    {kpi}
                  </td>
                  {impactData.map((d) => {
                    const value = d.kpiValues[kpi] || 0;
                    const normalized = value / maxValuesPerKpi[kpi];
                    const color = getColor(normalized);
                    
                    return (
                      <td
                        key={`${kpi}-${d.clauseIndex}`}
                        className="border border-gray-200 px-0 py-0 text-center relative"
                        style={{ 
                          backgroundColor: color,
                          minWidth: '35px',
                          height: '40px',
                        }}
                        title={`Clause ${d.clauseId}\nKPI: ${kpi}\nImpact: ${(value * 100).toFixed(2)}%\nNormalized: ${normalized.toFixed(2)}`}
                      >
                        {normalized > 0.4 && (
                          <span className="text-[10px] font-semibold text-white drop-shadow-[0_1px_2px_rgba(0,0,0,0.5)]">
                            {(value * 100).toFixed(1)}%
                          </span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Color Legend */}
      <div className="flex items-center justify-between pt-4 border-t border-gray-200">
        <div className="text-xs font-medium text-gray-700">
          Normalized impact share
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1">
            <div className="w-4 h-4 rounded border border-gray-300" style={{ backgroundColor: 'rgb(255, 235, 59)' }}></div>
            <span className="text-xs text-gray-600">0.0</span>
          </div>
          <div className="w-40 h-4 rounded overflow-hidden flex border border-gray-300">
            {Array.from({ length: 30 }, (_, i) => {
              const normalized = i / 29;
              return (
                <div
                  key={i}
                  className="flex-1"
                  style={{ backgroundColor: getColor(normalized) }}
                />
              );
            })}
          </div>
          <div className="flex items-center gap-1">
            <div className="w-4 h-4 rounded border border-gray-300" style={{ backgroundColor: 'rgb(211, 47, 47)' }}></div>
            <span className="text-xs text-gray-600">1.0</span>
          </div>
        </div>
      </div>

      {/* X-axis label */}
      <div className="text-center text-xs text-gray-600 pt-2">
        Clauses in contractual order
      </div>
    </div>
  );
};

type SelectedClause = {
  contractId: string;
  clauseId: string;
  category: string;
  kpiImpactShare: Record<string, number>;
  severity: number;
  remedies: Array<{
    remedy_text: string;
    linked_discrepancy_indices: number[];
    rationale: string;
  }>;
  alignmentStatus: string;
};

type SmartContractResponse = {
  baseline_logic: string;
  smart_contract_logic: string;
  per_kpi_improvement: Record<string, number>;
  overall_project_improvement: number;
};

type ClauseWithSmartContract = SelectedClause & {
  smartContract?: SmartContractResponse;
};

interface ImpactSummaryTabProps {
  clauses: ClauseWithSmartContract[];
}

const ImpactSummaryTab: React.FC<ImpactSummaryTabProps> = ({ clauses }) => {
  // Aggregate improvements across all clauses
  const kpiWeights = { COI: 0.35, SDI: 0.30, CFA: 0.20, DF: 0.15 };
  const kpis = ["COI", "SDI", "CFA", "DF"];

  // Compilable Solidity: one contract + test script from aggregated logic
  const [aggregatedSolidity, setAggregatedSolidity] = useState<{ solidityCode: string; testScript: string } | null>(null);
  const [loadingAggregated, setLoadingAggregated] = useState(false);
  const [errorAggregated, setErrorAggregated] = useState<string | null>(null);
  const [aggregatedTab, setAggregatedTab] = useState<"solidity" | "test">("solidity");

  // Debug: Log all clauses
  console.log("[ImpactSummaryTab] Total clauses received:", clauses.length);
  console.log("[ImpactSummaryTab] Clauses with smart contracts:", 
    clauses.filter((c) => c.smartContract).length);

  // Calculate total improvements per KPI
  const totalKpiImprovements: Record<string, number> = {
    COI: 0,
    SDI: 0,
    CFA: 0,
    DF: 0,
  };

  clauses.forEach((clause, idx) => {
    if (clause.smartContract && clause.smartContract.per_kpi_improvement) {
      console.log(`[ImpactSummaryTab] Processing clause ${idx + 1}: ${clause.clauseId}`, {
        hasSmartContract: !!clause.smartContract,
        hasLogic: !!clause.smartContract.smart_contract_logic,
        improvements: clause.smartContract.per_kpi_improvement,
      });
      Object.entries(clause.smartContract.per_kpi_improvement).forEach(
        ([kpi, improvement]) => {
          if (kpi in totalKpiImprovements && typeof improvement === 'number' && !isNaN(improvement)) {
            totalKpiImprovements[kpi] += improvement;
          }
        }
      );
    } else {
      console.log(`[ImpactSummaryTab] Clause ${idx + 1}: ${clause.clauseId} - No smart contract or missing improvements`, {
        hasSmartContract: !!clause.smartContract,
        hasImprovements: !!clause.smartContract?.per_kpi_improvement,
        loading: (clause as any).loading,
        error: (clause as any).error,
      });
    }
  });

  // Calculate overall project improvement
  const overallProjectImprovement = Object.entries(totalKpiImprovements).reduce(
    (sum, [kpi, improvement]) => {
      return sum + (kpiWeights[kpi as keyof typeof kpiWeights] || 0) * improvement;
    },
    0
  );

  const clausesWithCode = clauses.filter((c) => c.smartContract?.smart_contract_logic);

  const handleGenerateCompilableSolidity = async () => {
    if (clausesWithCode.length === 0) return;
    setLoadingAggregated(true);
    setErrorAggregated(null);
    try {
      const res = await fetch(`${API_BASE}/api/generateAggregatedSmartContract`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_name: "Construction Agreement",
          clauses: clausesWithCode.map((c) => ({
            clause_id: c.clauseId,
            category: c.category,
            baseline_logic: c.smartContract?.baseline_logic ?? "",
            smart_contract_logic: c.smartContract?.smart_contract_logic ?? "",
            remedies: c.remedies ?? [],
          })),
        }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `${res.status} ${res.statusText}`);
      }
      const data = await res.json();
      setAggregatedSolidity({
        solidityCode: data.solidity_code || "",
        testScript: data.test_script || "",
      });
    } catch (e) {
      setErrorAggregated(e instanceof Error ? e.message : "Failed to generate");
    } finally {
      setLoadingAggregated(false);
    }
  };

  if (clauses.length === 0) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm">
        <p className="text-lg text-slate-600">No clauses selected for KPI impact analysis.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="font-serif text-xl font-semibold tracking-tight text-slate-900 sm:text-2xl">
          KPI impact summary
        </h2>
        <p className="mt-1 text-slate-600">
          Aggregated modeled deltas across {clauses.length} clause{clauses.length !== 1 ? "s" : ""} (review-only
          estimates)
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-slate-900 p-8 text-white shadow-sm">
        <div className="text-center">
          <div className="mb-2 text-sm font-medium text-slate-400">Blended KPI delta (weighted)</div>
          <div className="mb-2 text-5xl font-semibold tracking-tight">
            {(overallProjectImprovement * 100).toFixed(2)}%
          </div>
          <div className="text-sm text-slate-400">Illustrative consolidation from constrained logic outputs</div>
        </div>
      </div>

      {/* Compilable Solidity Contract - full width, prominent */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm ring-1 ring-slate-100">
        <h3 className="mb-1 text-xl font-semibold text-slate-900">Executable bundle (Solidity prototype)</h3>
        <p className="mb-4 text-sm text-slate-600">
          Optional engineering artifact: merge per-clause draft logic into one Solidity module plus a test harness—for
          experimentation under review, not as a production deployment claim.
        </p>
        {clausesWithCode.length === 0 ? (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
            Run <strong>Controlled logic</strong> first (add clauses from the standards panel, generate drafts). Then
            return here to bundle into a single compilable Solidity file and test script.
          </div>
        ) : (
          <>
            {!aggregatedSolidity && !loadingAggregated && (
              <button
                onClick={handleGenerateCompilableSolidity}
                className="rounded-lg bg-slate-900 px-5 py-3 text-sm font-medium text-white transition-colors hover:bg-slate-800"
              >
                Generate compilable Solidity + test script
              </button>
            )}
            {loadingAggregated && (
              <div className="flex items-center gap-2 text-gray-600">
                <div className="animate-spin rounded-full h-5 w-5 border-2 border-emerald-500 border-t-transparent" />
                <span className="text-sm">Generating Solidity contract and test script…</span>
              </div>
            )}
            {errorAggregated && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-red-700 text-sm">
                {errorAggregated}
              </div>
            )}
            {aggregatedSolidity && (
              <div className="space-y-3 mt-4">
                <div className="flex gap-2">
                  <button
                    onClick={() => setAggregatedTab("solidity")}
                    className={`px-3 py-1.5 rounded text-sm font-medium ${aggregatedTab === "solidity" ? "bg-gray-800 text-white" : "bg-gray-200 text-gray-700"}`}
                  >
                    Solidity
                  </button>
                  <button
                    onClick={() => setAggregatedTab("test")}
                    className={`px-3 py-1.5 rounded text-sm font-medium ${aggregatedTab === "test" ? "bg-gray-800 text-white" : "bg-gray-200 text-gray-700"}`}
                  >
                    Test script
                  </button>
                </div>
                <div className="bg-gray-900 rounded-lg p-4 overflow-auto min-h-[320px] max-h-[480px]">
                  <pre className="text-sm text-gray-100 font-mono whitespace-pre-wrap">
                    <code>
                      {aggregatedTab === "solidity" ? aggregatedSolidity.solidityCode : aggregatedSolidity.testScript}
                    </code>
                  </pre>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => {
                      navigator.clipboard.writeText(aggregatedSolidity.solidityCode);
                      alert("Solidity contract copied to clipboard.");
                    }}
                    className="px-3 py-1.5 bg-gray-600 text-white rounded text-sm hover:bg-gray-700"
                  >
                    Copy Solidity
                  </button>
                  <button
                    onClick={() => {
                      navigator.clipboard.writeText(aggregatedSolidity.testScript);
                      alert("Test script copied to clipboard.");
                    }}
                    className="px-3 py-1.5 bg-gray-600 text-white rounded text-sm hover:bg-gray-700"
                  >
                    Copy test script
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left Column: Metrics */}
        <div className="space-y-6">
          {/* Per-KPI Improvements Heatmap */}
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Per-KPI Risk Reduction (by Clause)
            </h3>
            <KpiImpactHeatmap clauses={clauses} kpis={kpis} />
          </div>

          {/* Overall Project Improvement Histogram */}
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Overall Project Improvement
            </h3>
            <div className="space-y-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-base font-semibold text-gray-900">Project Risk Reduction</span>
                  <span className="text-xl font-bold text-green-600">
                    {(overallProjectImprovement * 100).toFixed(2)}%
                  </span>
                </div>
                <div className="relative w-full h-16 rounded-lg overflow-hidden border-2 border-gray-300 shadow-inner">
                  {/* Baseline (gray full bar) */}
                  <div className="absolute inset-0 bg-gray-300 flex items-center justify-center">
                    <span className="text-sm font-medium text-gray-600">Baseline (0%)</span>
                  </div>
                  {/* Improvement (green bar on top) */}
                  <div
                    className="absolute left-0 top-0 h-full bg-green-500 transition-all duration-500 flex items-center justify-end pr-4"
                    style={{ width: `${Math.min((overallProjectImprovement * 100), 100)}%` }}
                  >
                    {(overallProjectImprovement * 100) > 5 && (
                      <span className="text-base font-bold text-white">
                        {(overallProjectImprovement * 100).toFixed(2)}%
                      </span>
                    )}
                  </div>
                  {(overallProjectImprovement * 100) <= 5 && (
                    <span className="absolute left-4 top-1/2 transform -translate-y-1/2 text-base font-bold text-gray-700 z-10">
                      {(overallProjectImprovement * 100).toFixed(2)}%
                    </span>
                  )}
                </div>
                <div className="text-center text-sm text-gray-600 pt-2">
                  Weighted improvement across all KPIs
                </div>
              </div>
            </div>
            <div className="mt-6 flex items-center justify-center gap-4 text-xs text-gray-500">
              <div className="flex items-center gap-2">
                <div className="w-4 h-4 bg-green-500 rounded"></div>
                <span>Improvement</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-4 h-4 bg-gray-300 rounded"></div>
                <span>Baseline</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Aggregated Smart Contract Code */}
        <div className="space-y-6">
          {(() => {
            const clausesWithCode = clauses.filter((c) => c.smartContract?.smart_contract_logic);
            const clausesWithoutCode = clauses.filter((c) => !c.smartContract?.smart_contract_logic);
            
            if (clausesWithCode.length === 0) {
              return (
                <div className="bg-white rounded-xl shadow-lg p-6 h-full flex items-center justify-center">
                  <div className="text-center text-gray-500">
                    <p className="text-sm">No draft logic generated yet.</p>
                    <p className="mt-2 text-xs text-slate-500">Use the Controlled logic tab after queueing clauses.</p>
                  </div>
                </div>
              );
            }
            
            return (
              <div className="bg-white rounded-xl shadow-lg p-6 h-full flex flex-col">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  Draft logic (per-clause)
                </h3>
                <p className="text-sm text-gray-600 mb-4">
                  Combined logic for {clausesWithCode.length} of {clauses.length} automated clause{clauses.length !== 1 ? "s" : ""}
                  {clausesWithoutCode.length > 0 && (
                    <span className="text-orange-600 ml-2">
                      ({clausesWithoutCode.length} still generating or failed)
                    </span>
                  )}
                </p>
                <div className="bg-gray-900 rounded-lg p-4 overflow-auto flex-1 min-h-0">
                  <pre className="text-xs text-gray-100 font-mono whitespace-pre-wrap">
                    <code>
                      {clausesWithCode
                        .map((clause, idx) => {
                          const sc = clause.smartContract!;
                          return `// ============================================\n` +
                                 `// Clause ${idx + 1}: ${clause.clauseId}\n` +
                                 `// Category: ${clause.category}\n` +
                                 `// ============================================\n\n` +
                                 `${sc.smart_contract_logic || '// No code generated'}\n\n`;
                        })
                        .join("")}
                    </code>
                  </pre>
                </div>
                {clausesWithoutCode.length > 0 && (
                  <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3 mb-4">
                    <p className="text-xs text-yellow-800">
                      <strong>Note:</strong> {clausesWithoutCode.length} clause{clausesWithoutCode.length !== 1 ? 's' : ''} {clausesWithoutCode.length === 1 ? 'is' : 'are'} still generating or failed to generate:
                    </p>
                    <ul className="text-xs text-yellow-700 mt-1 list-disc list-inside">
                      {clausesWithoutCode.map((c) => (
                        <li key={`${c.contractId}-${c.clauseId}`}>
                          {c.clauseId} {(c as any).loading ? '(generating...)' : (c as any).error ? `(error: ${(c as any).error.substring(0, 50)})` : '(no code)'}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                <div className="mt-4 flex items-center justify-between pt-4 border-t border-gray-200">
                  <button
                    onClick={() => {
                      const aggregatedCode = clausesWithCode
                        .map((clause, idx) => {
                          const sc = clause.smartContract!;
                          return `// ============================================\n` +
                                 `// Clause ${idx + 1}: ${clause.clauseId}\n` +
                                 `// Category: ${clause.category}\n` +
                                 `// ============================================\n\n` +
                                 `${sc.smart_contract_logic || '// No code generated'}\n\n`;
                        })
                        .join("");
                      navigator.clipboard.writeText(aggregatedCode);
                      alert("Draft logic copied to clipboard!");
                    }}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium"
                  >
                    Copy draft logic
                  </button>
                  <span className="text-xs text-gray-500">
                    {clausesWithCode.length} of {clauses.length} clauses
                  </span>
                </div>
              </div>
            );
          })()}
        </div>
      </div>

      {/* Summary Table - Full Width */}
      <div className="bg-white rounded-xl shadow-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Clause-Level Contributions
        </h3>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                  Clause
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                  Category
                </th>
                {kpis.map((kpi) => (
                  <th
                    key={kpi}
                    className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase"
                  >
                    {kpi}
                  </th>
                ))}
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">
                  Overall
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {clauses.map((clause, idx) => {
                const sc = clause.smartContract;
                console.log(`[ImpactSummaryTab] Rendering table row ${idx + 1}: ${clause.clauseId}`, {
                  hasSmartContract: !!sc,
                  hasImprovements: !!sc?.per_kpi_improvement,
                });
                return (
                  <tr key={`${clause.contractId}-${clause.clauseId}`}>
                    <td className="px-4 py-3 text-sm font-medium text-gray-900">
                      {clause.clauseId}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-500 capitalize">
                      {clause.category.replace("_", " ")}
                    </td>
                    {kpis.map((kpi) => (
                      <td
                        key={kpi}
                        className="px-4 py-3 text-sm text-right text-gray-700"
                      >
                        {sc && sc.per_kpi_improvement && typeof sc.per_kpi_improvement[kpi] === 'number'
                          ? `${(sc.per_kpi_improvement[kpi] * 100).toFixed(2)}%`
                          : "-"}
                      </td>
                    ))}
                    <td className="px-4 py-3 text-sm text-right font-semibold text-gray-900">
                      {sc && typeof sc.overall_project_improvement === 'number'
                        ? `${(sc.overall_project_improvement * 100).toFixed(2)}%`
                        : "-"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default ImpactSummaryTab;





