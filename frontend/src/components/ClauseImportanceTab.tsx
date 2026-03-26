import React, { useEffect, useState } from "react";
import ClauseStandardsPanel from "./ClauseStandardsPanel";
import SmartContractsTab from "./SmartContractsTab";
import ImpactSummaryTab from "./ImpactSummaryTab";
import contractImportanceSnapshot from "../data/contractImportanceSnapshot.json";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8002";

type Clause = {
  id: string;
  text: string;
  category: string;
  kpis?: string[];
  importance_score: number;
  importance_fraction: number;
  importance_percent: number;
  confidence: number;
  kpi_contributions?: Record<string, {
    weight: number;
    contribution: number;
    contribution_percent: number;
  }>;
};

type ClauseImportanceResponse = {
  contract_id: string;
  summary: {
    total_clauses: number;
    top_5_share: number;
    top_10_share: number;
    top_category: string;
  };
  clauses: Clause[];
};

type SnapshotMap = Record<string, ClauseImportanceResponse>;
const SNAPSHOT_DATA = contractImportanceSnapshot as SnapshotMap;

const CONTRACT_OPTIONS = [
  { id: "UF-638_SHCC_CM_signed_contract", label: "UF-638 SHCC CM (Construction Manager)" },
  { id: "UF-642_GC_Executed-1", label: "UF-642 GC Executed (General Contractor)" },
  { id: "UF-638_SHCC_AE_signed_contract-1", label: "UF-638 SHCC AE (Architect/Engineer)" },
  { id: "UF-638_SHCC_Cx_signed_contract-1", label: "UF-638 SHCC Cx (Commissioning)" },
  { id: "UF-373_Collection_DB_Services-2", label: "UF-373 DB (Design-Build)" },
];

const CATEGORIES = [
  "payment",
  "schedule",
  "change_orders",
  "notices",
  "submittals_approvals",
  "risk_allocation",
  "disputes_claims",
  "termination",
  "general_conditions",
  "other",
];

const KPIS = ["COI", "SDI", "CFA", "DF"];

// Convert numeric confidence to categorical label
const getConfidenceLabel = (confidence: number): { label: string; colorClass: string } => {
  if (confidence >= 0.75) {
    return { label: "High", colorClass: "bg-green-100 text-green-800" };
  } else if (confidence >= 0.5) {
    return { label: "Medium", colorClass: "bg-yellow-100 text-yellow-800" };
  } else {
    return { label: "Low", colorClass: "bg-red-100 text-red-800" };
  }
};

// Map contract IDs to contract types
const getContractType = (contractId: string): string => {
  if (contractId.includes("GC_Executed")) return "GC";
  if (contractId.includes("CM")) return "CM";
  if (contractId.includes("AE")) return "AE";
  if (contractId.includes("Cx")) return "Cx";
  if (contractId.includes("DB")) return "DB";
  return "GC"; // default
};

const ClauseImportanceTab: React.FC = () => {
  const [contractId, setContractId] = useState(CONTRACT_OPTIONS[0].id);
  const [data, setData] = useState<ClauseImportanceResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [categoryFilter, setCategoryFilter] = useState<string>("all");
  const [kpiFilter, setKpiFilter] = useState<string[]>([]);
  const [expandedClause, setExpandedClause] = useState<string | null>(null);
  const [selectedClause, setSelectedClause] = useState<{
    id: string;
    contractId: string;
    contractType: string;
    category: string;
    kpis: string[];
    text: string;
    kpiContributions?: Record<string, number>;
  } | null>(null);
  const [selectedClausesForAutomation, setSelectedClausesForAutomation] = useState<
    Array<{
      contractId: string;
      clauseId: string;
      category: string;
      kpiImpactShare: Record<string, number>;
      severity: number;
      remedies: Array<{ remedy_text: string; linked_discrepancy_indices: number[]; rationale: string }>;
      alignmentStatus: string;
      alignmentData?: {
        summary_project_clause: string;
        standard_snippets: Array<{ source: string; text: string }>;
        discrepancies: Array<unknown>;
      };
      smartContract?: {
        baseline_logic: string;
        smart_contract_logic: string;
        per_kpi_improvement: Record<string, number>;
        overall_project_improvement: number;
      };
    }>
  >([]);
  const [activeSubTab, setActiveSubTab] = useState<"importance" | "controlled-logic" | "impact">("importance");

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await fetch(`${API_BASE}/api/contracts/${contractId}/clause-importance`, {
          method: "GET",
          headers: { "Content-Type": "application/json" },
        });
        
        // Read response as text first to handle both JSON and HTML errors
        const text = await res.text();
        
        // Check if response is HTML (error page)
        if (text.trim().startsWith("<!") || text.trim().startsWith("<html")) {
          throw new Error(
            `Server returned HTML instead of JSON. Status: ${res.status}. ` +
            `Make sure the backend server is running at ${API_BASE}. ` +
            `Response preview: ${text.substring(0, 200)}`
          );
        }
        
        if (!res.ok) {
          throw new Error(`Failed to fetch: ${res.status} ${res.statusText}. ${text.substring(0, 200)}`);
        }
        
        // Parse as JSON
        const json = JSON.parse(text);
        setData(json);
      } catch (err) {
        const snapshot = SNAPSHOT_DATA[contractId];
        if (snapshot) {
          setData(snapshot);
          setError(
            "Live backend unavailable. Showing bundled snapshot data for online/demo mode."
          );
        } else {
          setError(err instanceof Error ? err.message : "Unknown error");
          setData(null);
        }
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [contractId]);

  const filteredClauses = (data?.clauses || []).filter((c) => {
    if (categoryFilter !== "all" && c.category !== categoryFilter) return false;
    if (kpiFilter.length > 0) {
      const clauseKpis = c.kpis || [];
      const intersects = clauseKpis.some((k) => kpiFilter.includes(k));
      if (!intersects) return false;
    }
    return true;
  });

  const toggleKpiFilter = (kpi: string) => {
    setKpiFilter((prev) =>
      prev.includes(kpi) ? prev.filter((k) => k !== kpi) : [...prev, kpi]
    );
  };

  return (
    <div className="space-y-6">
      {/* Sub-tab Navigation */}
      <div className="rounded-xl border border-slate-200 bg-white p-1.5 shadow-sm">
        <div className="flex flex-col gap-1.5 sm:flex-row sm:space-x-0">
          {[
            { id: "importance", label: "Clause importance" },
            { id: "controlled-logic", label: "Controlled logic", badge: selectedClausesForAutomation.length },
            { id: "impact", label: "KPI impact", badge: selectedClausesForAutomation.length },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveSubTab(tab.id as typeof activeSubTab)}
              className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-3 text-sm font-medium transition-colors ${
                activeSubTab === tab.id
                  ? "bg-slate-900 text-white"
                  : "bg-slate-50 text-slate-700 hover:bg-slate-100"
              }`}
            >
              {tab.label}
              {tab.badge !== undefined && tab.badge > 0 && (
                <span
                  className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                    activeSubTab === tab.id ? "bg-white/20 text-white" : "bg-slate-900 text-white"
                  }`}
                >
                  {tab.badge}
                </span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Sub-tab Content */}
      {activeSubTab === "controlled-logic" && (
        <SmartContractsTab
          selectedClauses={selectedClausesForAutomation}
          onRemoveClause={(contractId, clauseId) => {
            setSelectedClausesForAutomation(
              selectedClausesForAutomation.filter(
                (c) => !(c.contractId === contractId && c.clauseId === clauseId)
              )
            );
          }}
          onSmartContractGenerated={(contractId, clauseId, smartContract) => {
            setSelectedClausesForAutomation(
              selectedClausesForAutomation.map((c) =>
                c.contractId === contractId && c.clauseId === clauseId
                  ? { ...c, smartContract }
                  : c
              )
            );
          }}
        />
      )}

      {activeSubTab === "impact" && (
        <ImpactSummaryTab
          clauses={selectedClausesForAutomation}
        />
      )}

      {activeSubTab === "importance" && (
        <>
          <div>
            <h2 className="font-serif text-2xl font-semibold tracking-tight text-slate-900">
              Clause impact vs. project KPIs
            </h2>
            <p className="mt-2 text-slate-600">
              Ranked contributions to COI (cost overrun), SDI (schedule delay), CFA (cash flow adequacy), and DF
              (dispute frequency)—grounded in the controlled mapping layer, not raw LLM opinion.
            </p>
          </div>

      {/* Contract selector */}
      <div className="flex items-center gap-3">
        <label className="font-medium text-slate-700">Contract:</label>
        <select
          value={contractId}
          onChange={(e) => setContractId(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 focus:outline-none focus:ring-2 focus:ring-slate-400"
        >
          {CONTRACT_OPTIONS.map((opt) => (
            <option key={opt.id} value={opt.id}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {/* Loading / Error */}
      {loading && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-center text-slate-700">
          <div className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-slate-900 border-t-transparent"></div>
          <span className="ml-3">Loading clause importance…</span>
        </div>
      )}

      {error && (
        <div className={`${data ? "bg-amber-50 border-amber-200 text-amber-800" : "bg-red-50 border-red-200 text-red-700"} border rounded-lg p-4 space-y-2`}>
          <p>
            <strong>{data ? "Running in snapshot mode." : "Could not load contract data."}</strong>{" "}
            {error}
          </p>
          {!data && (
            <p className="text-sm mt-2">
              Make sure the backend is running: from the project root run{" "}
              <code className="bg-red-100 px-1 rounded">./start_server_with_key.sh</code> or{" "}
              <code className="bg-red-100 px-1 rounded">python main.py</code> (with{" "}
              <code className="bg-red-100 px-1 rounded">.env</code> or{" "}
              <code className="bg-red-100 px-1 rounded">OPENAI_API_KEY</code> set).
            </p>
          )}
          {data && (
            <p className="text-sm mt-2">
              For live API analysis, set <code className="bg-amber-100 px-1 rounded">VITE_API_BASE</code> to a reachable backend URL.
            </p>
          )}
        </div>
      )}

      {/* Summary */}
      {data && !loading && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-white border border-gray-200 rounded-lg p-4">
            <div className="text-sm text-gray-500 mb-1">Total clauses</div>
            <div className="text-2xl font-semibold text-gray-900">
              {data.summary.total_clauses}
            </div>
          </div>
          <div className="bg-white border border-gray-200 rounded-lg p-4">
            <div className="text-sm text-gray-500 mb-1">Top 5 share</div>
            <div className="text-2xl font-semibold text-gray-900">
              {(data.summary.top_5_share * 100).toFixed(1)}%
            </div>
          </div>
          <div className="bg-white border border-gray-200 rounded-lg p-4">
            <div className="text-sm text-gray-500 mb-1">Top 10 share</div>
            <div className="text-2xl font-semibold text-gray-900">
              {(data.summary.top_10_share * 100).toFixed(1)}%
            </div>
          </div>
          <div className="bg-white border border-gray-200 rounded-lg p-4">
            <div className="text-sm text-gray-500 mb-1">Top category</div>
            <div className="text-2xl font-semibold text-gray-900 capitalize">
              {data.summary.top_category}
            </div>
          </div>
        </div>
      )}

      {/* Filters */}
      {data && !loading && (
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Category filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Category Filter
              </label>
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="all">All Categories</option>
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat.replace("_", " ").replace(/\b\w/g, (l) => l.toUpperCase())}
                  </option>
                ))}
              </select>
            </div>

            {/* KPI filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                KPI Filter
              </label>
              <div className="flex flex-wrap gap-2">
                {KPIS.map((kpi) => (
                  <button
                    key={kpi}
                    onClick={() => toggleKpiFilter(kpi)}
                    className={`rounded-lg px-3 py-1 text-sm font-medium transition-colors ${
                      kpiFilter.includes(kpi)
                        ? "bg-slate-900 text-white"
                        : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                    }`}
                  >
                    {kpi}
                  </button>
                ))}
                {kpiFilter.length > 0 && (
                  <button
                    onClick={() => setKpiFilter([])}
                    className="px-3 py-1 rounded-lg text-sm font-medium bg-gray-200 text-gray-700 hover:bg-gray-300"
                  >
                    Clear
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Table of clauses */}
      {data && !loading && (
        <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700">#</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700">Category</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700">KPIs</th>
                  <th className="px-4 py-3 text-right font-semibold text-gray-700">Impact (%)</th>
                  <th className="px-4 py-3 text-right font-semibold text-gray-700">Confidence</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700">Clause Text</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {filteredClauses.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                      No clauses match the selected filters.
                    </td>
                  </tr>
                ) : (
                  filteredClauses.map((c, idx) => (
                    <tr
                      key={c.id}
                      className="hover:bg-gray-50 transition-colors cursor-pointer"
                      onClick={() => {
                        setSelectedClause({
                          id: c.id,
                          contractId: contractId,
                          contractType: getContractType(contractId),
                          category: c.category,
                          kpis: c.kpis || [],
                          text: c.text,
                          // Include KPI contributions if available (convert to percentage form)
                          kpiContributions: c.kpi_contributions
                            ? Object.fromEntries(
                                Object.entries(c.kpi_contributions).map(([kpi, contrib]: [string, any]) => [
                                  kpi,
                                  contrib.contribution_percent, // Already in percentage form (0.6 = 0.6%)
                                ])
                              )
                            : undefined,
                        });
                      }}
                    >
                      <td className="px-4 py-3 text-gray-900 font-medium">{idx + 1}</td>
                      <td className="px-4 py-3">
                        <span className="inline-block rounded bg-slate-200 px-2 py-1 text-xs font-medium capitalize text-slate-800">
                          {c.category.replace("_", " ")}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {(c.kpis || []).map((k) => {
                            const contribution = c.kpi_contributions?.[k];
                            const tooltip = contribution 
                              ? `${k}: ${contribution.contribution_percent.toFixed(2)}% of total impact`
                              : k;
                            return (
                              <span
                                key={k}
                                title={tooltip}
                                className="inline-block px-2 py-0.5 bg-gray-100 text-gray-700 rounded text-xs border border-gray-300 hover:bg-gray-200 cursor-help"
                              >
                                {k}
                              </span>
                            );
                          })}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-right font-semibold text-gray-900">
                        {c.importance_percent.toFixed(2)}%
                        {c.kpi_contributions && Object.keys(c.kpi_contributions).length > 0 && (
                          <div className="text-xs text-gray-500 font-normal mt-1">
                            {Object.entries(c.kpi_contributions)
                              .map(([kpi, contrib]) => `${kpi}: ${contrib.contribution_percent.toFixed(1)}%`)
                              .join(", ")}
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3 text-right">
                        {(() => {
                          const { label, colorClass } = getConfidenceLabel(c.confidence);
                          return (
                            <span 
                              className={`inline-block px-2 py-1 rounded text-xs font-medium ${colorClass}`}
                              title={`Confidence: ${(c.confidence * 100).toFixed(0)}% (${label})`}
                            >
                              {label}
                            </span>
                          );
                        })()}
                      </td>
                      <td className="px-4 py-3">
                        <div>
                          <div className="text-gray-700">
                            {expandedClause === c.id
                              ? c.text
                              : c.text.length > 160
                              ? c.text.slice(0, 160) + "…"
                              : c.text}
                          </div>
                          {c.text.length > 160 && (
                            <button
                              onClick={() =>
                                setExpandedClause(
                                  expandedClause === c.id ? null : c.id
                                )
                              }
                              className="mt-1 text-sm font-medium text-slate-700 underline-offset-2 hover:text-slate-900 hover:underline"
                            >
                              {expandedClause === c.id ? "Show less" : "View full clause"}
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

          {/* Standards Panel - only show when on importance tab */}
          <ClauseStandardsPanel
            selectedClause={selectedClause ? {
              ...selectedClause,
              // Add KPI contributions from the clause data if available
              kpiContributions: data?.clauses.find(c => c.id === selectedClause.id)?.kpi_contributions 
                ? Object.fromEntries(
                    Object.entries(data.clauses.find(c => c.id === selectedClause.id)!.kpi_contributions!)
                      .map(([kpi, contrib]: [string, any]) => [kpi, contrib.contribution_percent])
                  )
                : undefined
            } : null}
            onClose={() => setSelectedClause(null)}
            onAddToSmartContractPlan={(clauseData) => {
              // Check if already added
              const exists = selectedClausesForAutomation.some(
                (c) => c.contractId === clauseData.contractId && c.clauseId === clauseData.clauseId
              );
              if (!exists) {
                setSelectedClausesForAutomation([...selectedClausesForAutomation, clauseData]);
                setActiveSubTab("controlled-logic");
              }
            }}
          />
        </>
      )}
    </div>
  );
};

export default ClauseImportanceTab;

