import React, { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8002";

type Discrepancy = {
  type: string;
  description: string;
  referenced_standard_sources: string[];
  affected_kpis: string[];
  severity_score_0_1: number;
};

type SuggestedRemedy = {
  remedy_text: string;
  linked_discrepancy_indices: number[];
  rationale: string;
};

type SmartContractPattern = {
  pattern_type: string;
  plain_english_logic: string;
  example_pseudo_code: string;
};

type AlignmentAssessment = {
  status: "aligned" | "partial" | "missing" | "conflicting";
  explanation: string;
};

type StandardSnippet = {
  source: string;
  text: string;
};

type AlignClauseResponse = {
  summary_project_clause: string;
  summary_standard_requirements: string;
  alignment_assessment: AlignmentAssessment;
  discrepancies: Discrepancy[];
  suggested_remedies: SuggestedRemedy[];
  smart_contract_pattern: SmartContractPattern;
  analysis_basis: "retrieved_standards" | "general_standards_practice";
  standard_snippets?: StandardSnippet[];
};

type SelectedClause = {
  id: string;
  contractId: string;
  contractType: string;
  category: string;
  kpis: string[];
  text: string;
  kpiContributions?: Record<string, number>; // Optional: actual KPI contributions from clause importance (in percentage form, e.g., 0.6 = 0.6%)
};

interface ClauseStandardsPanelProps {
  selectedClause: SelectedClause | null;
  onClose: () => void;
  onAddToSmartContractPlan?: (clauseData: {
    contractId: string;
    clauseId: string;
    category: string;
    kpiImpactShare: Record<string, number>;
    severity: number;
    remedies: SuggestedRemedy[];
    alignmentStatus: string;
    alignmentData?: {
      summary_project_clause: string;
      standard_snippets: StandardSnippet[];
      discrepancies: Discrepancy[];
    };
  }) => void;
}

// Map contract IDs to contract types
const getContractType = (contractId: string): string => {
  if (contractId.includes("GC_Executed")) return "GC";
  if (contractId.includes("CM")) return "CM";
  if (contractId.includes("AE")) return "AE";
  if (contractId.includes("Cx")) return "Cx";
  if (contractId.includes("DB")) return "DB";
  return "GC"; // default
};

const ClauseStandardsPanel: React.FC<ClauseStandardsPanelProps> = ({
  selectedClause,
  onClose,
  onAddToSmartContractPlan,
}) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<AlignClauseResponse | null>(null);

  useEffect(() => {
    if (!selectedClause) {
      setData(null);
      return;
    }

    const fetchAlignment = async () => {
      setLoading(true);
      setError(null);
      setData(null);

      try {
        const contractType = getContractType(selectedClause.contractId);
        
        const response = await fetch(`${API_BASE}/api/alignClause`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contract_id: selectedClause.contractId,
            contract_type: contractType,
            clause_id: selectedClause.id,
            clause_category: selectedClause.category,
            kpis: selectedClause.kpis,
          }),
        });

        if (!response.ok) {
          const errorText = await response.text();
          throw new Error(`Failed to fetch: ${response.status} ${errorText}`);
        }

        const json = await response.json();
        setData(json);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Unknown error");
      } finally {
        setLoading(false);
      }
    };

    fetchAlignment();
  }, [selectedClause]);

  if (!selectedClause) {
    return null;
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "aligned":
        return "bg-green-100 text-green-800";
      case "partial":
        return "bg-yellow-100 text-yellow-800";
      case "missing":
        return "bg-orange-100 text-orange-800";
      case "conflicting":
        return "bg-red-100 text-red-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getKpiColor = (kpi: string) => {
    const colors: Record<string, string> = {
      COI: "bg-red-100 text-red-800",
      SDI: "bg-blue-100 text-blue-800",
      CFA: "bg-green-100 text-green-800",
      DF: "bg-purple-100 text-purple-800",
    };
    return colors[kpi] || "bg-gray-100 text-gray-800";
  };

  return (
    <div className="fixed inset-y-0 right-0 w-full md:w-2/3 lg:w-1/2 bg-white shadow-xl z-50 overflow-y-auto">
      {/* Header */}
      <div className="sticky top-0 bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
        <h2 className="text-xl font-semibold text-gray-900">
          Standards & Remedies
        </h2>
        <button
          onClick={onClose}
          className="text-gray-400 hover:text-gray-600 transition-colors"
        >
          <svg
            className="w-6 h-6"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M6 18L18 6M6 6l12 12"
            />
          </svg>
        </button>
      </div>

      {/* Content */}
      <div className="p-6">
        {loading && (
          <div className="flex items-center justify-center py-12">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            <span className="ml-3 text-gray-700">Analyzing against standards...</span>
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">
            Error: {error}
          </div>
        )}

        {data && !loading && (
          <div className="space-y-6">
            {/* Alignment Assessment */}
            <div className="bg-white border border-gray-200 rounded-lg p-4">
              <div className="flex items-center gap-3 mb-3">
                <span className="text-sm font-medium text-gray-700">
                  Alignment Status:
                </span>
                <span
                  className={`px-3 py-1 rounded-full text-sm font-semibold ${getStatusColor(
                    data.alignment_assessment.status
                  )}`}
                >
                  {data.alignment_assessment.status.charAt(0).toUpperCase() +
                    data.alignment_assessment.status.slice(1)}
                </span>
                {data.analysis_basis && (
                  <span className="text-xs text-gray-500 italic">
                    ({data.analysis_basis === "retrieved_standards" 
                      ? "Based on retrieved standards" 
                      : "Based on general standards practice"})
                  </span>
                )}
              </div>
              <p className="text-sm text-gray-600">
                {data.alignment_assessment.explanation}
              </p>
            </div>

            {/* Three Column Layout */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Left: Project Clause */}
              <div className="lg:col-span-1">
                <h3 className="text-sm font-semibold text-gray-900 mb-2">
                  Project Clause
                </h3>
                <div className="bg-gray-50 border border-gray-200 rounded-lg p-4 text-sm text-gray-700 whitespace-pre-wrap">
                  {selectedClause.text}
                </div>
                {data.summary_project_clause && (
                  <div className="mt-3 text-xs text-gray-600">
                    <strong>Summary:</strong> {data.summary_project_clause}
                  </div>
                )}
              </div>

              {/* Middle: Standard Sections */}
              <div className="lg:col-span-1">
                <h3 className="text-sm font-semibold text-gray-900 mb-2">
                  Relevant Standard Sections
                </h3>
                <div className="space-y-3">
                  {data.standard_snippets && data.standard_snippets.length > 0 ? (
                    data.standard_snippets.map((snippet, idx) => (
                      <div
                        key={idx}
                        className="bg-blue-50 border border-blue-200 rounded-lg p-3"
                      >
                        <div className="text-xs font-semibold text-blue-900 mb-2">
                          {snippet.source}
                        </div>
                        <div className="text-xs text-blue-800 whitespace-pre-wrap">
                          {snippet.text}
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
                      <div className="text-sm text-yellow-800 font-medium mb-1">
                        ⚠ No standard snippets retrieved
                      </div>
                      <div className="text-xs text-yellow-700">
                        Showing analysis based on general standard practice.
                        Standard files may be missing for this contract type and category.
                      </div>
                    </div>
                  )}
                </div>
                {data.summary_standard_requirements && (
                  <div className="mt-3 text-xs text-gray-600">
                    <strong>Standard Requirements Summary:</strong>{" "}
                    {data.summary_standard_requirements}
                  </div>
                )}
              </div>

              {/* Right: Analysis & Remedies */}
              <div className="lg:col-span-1">
                <h3 className="text-sm font-semibold text-gray-900 mb-2">
                  Analysis & Remedies
                </h3>

                {/* Discrepancies */}
                {data.discrepancies.length > 0 && (
                  <div className="mb-4">
                    <h4 className="text-xs font-semibold text-gray-700 mb-2">
                      Discrepancies ({data.discrepancies.length})
                    </h4>
                    <div className="space-y-2">
                      {data.discrepancies.map((disc, idx) => (
                        <div
                          key={idx}
                          className="bg-orange-50 border border-orange-200 rounded p-2"
                        >
                          <div className="flex items-center justify-between mb-1">
                            <span className="text-xs font-medium text-orange-900">
                              {disc.type.replace(/_/g, " ")}
                            </span>
                            <span className="text-xs text-orange-700">
                              Severity: {(disc.severity_score_0_1 * 100).toFixed(0)}%
                            </span>
                          </div>
                          <p className="text-xs text-orange-800 mb-1">
                            {disc.description}
                          </p>
                          <div className="flex flex-wrap gap-1 mb-1">
                            {disc.affected_kpis.map((kpi) => (
                              <span
                                key={kpi}
                                className={`px-1.5 py-0.5 rounded text-xs font-medium ${getKpiColor(
                                  kpi
                                )}`}
                              >
                                {kpi}
                              </span>
                            ))}
                          </div>
                          {disc.referenced_standard_sources.length > 0 && (
                            <div className="text-xs text-orange-600">
                              Sources: {disc.referenced_standard_sources.join(", ")}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Suggested Remedies */}
                {data.suggested_remedies.length > 0 && (
                  <div className="mb-4">
                    <h4 className="text-xs font-semibold text-gray-700 mb-2">
                      Suggested Remedies ({data.suggested_remedies.length})
                    </h4>
                    <div className="space-y-2">
                      {data.suggested_remedies.map((remedy, idx) => (
                        <div
                          key={idx}
                          className="bg-green-50 border border-green-200 rounded p-2"
                        >
                          <p className="text-xs text-green-900 mb-1">
                            {remedy.remedy_text}
                          </p>
                          <p className="text-xs text-green-700 italic">
                            {remedy.rationale}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

              </div>
            </div>

            {/* Add to controlled logic queue */}
            {data && data.discrepancies.length > 0 && onAddToSmartContractPlan && (
              <div className="mt-6 pt-6 border-t border-gray-200">
                <button
                  onClick={async () => {
                    if (!onAddToSmartContractPlan || !selectedClause || !data) return;
                    
                    // Use actual KPI contributions from clause importance if available
                    // Otherwise, estimate from discrepancies
                    let kpiImpactShare: Record<string, number> = {};
                    
                    if (selectedClause.kpiContributions) {
                      // Use actual KPI contributions from clause importance (already in percentage form)
                      // e.g., {COI: 0.6, SDI: 0.5} means 0.6% and 0.5%
                      kpiImpactShare = { ...selectedClause.kpiContributions };
                      console.log("[DEBUG_FRONTEND] Using actual KPI contributions:", kpiImpactShare);
                    } else {
                      // Fallback: Estimate from discrepancies and affected KPIs
                      console.log("[DEBUG_FRONTEND] Estimating KPI impact from discrepancies");
                      
                      // Distribute impact based on affected KPIs and severity
                      data.discrepancies.forEach((disc) => {
                        disc.affected_kpis.forEach((kpi) => {
                          if (!kpiImpactShare[kpi]) {
                            kpiImpactShare[kpi] = 0;
                          }
                          // Each discrepancy contributes its severity proportionally to affected KPIs
                          kpiImpactShare[kpi] += disc.severity_score_0_1 / disc.affected_kpis.length;
                        });
                      });

                      // Normalize to percentage form (0.6 means 0.6%)
                      // The backend expects percentages, not fractions
                      const sum = Object.values(kpiImpactShare).reduce((a, b) => a + b, 0);
                      if (sum > 0) {
                        Object.keys(kpiImpactShare).forEach(kpi => {
                          // Normalize proportionally, then scale to percentage (0.6 = 0.6%)
                          // This gives reasonable values like 0.1-1.0% per KPI
                          // We scale to 1.0% total so each KPI gets a reasonable percentage
                          kpiImpactShare[kpi] = (kpiImpactShare[kpi] / sum) * 1.0; // Scale to ~1% total
                        });
                      }
                    }
                    
                    // Use max severity as overall severity
                    const maxSeverity = data.discrepancies.length > 0
                      ? Math.max(...data.discrepancies.map(d => d.severity_score_0_1))
                      : 0.5;
                    
                    // DEBUG: Log what we're sending
                    console.log("[DEBUG_FRONTEND] Adding clause to smart contract plan:", {
                      clauseId: selectedClause.id,
                      kpiImpactShare,
                      severity: maxSeverity,
                      note: "kpiImpactShare values are in percentage form (0.6 = 0.6%)",
                    });
                    
                    // Store alignment data to avoid re-fetching later
                    onAddToSmartContractPlan({
                      contractId: selectedClause.contractId,
                      clauseId: selectedClause.id,
                      category: selectedClause.category,
                      kpiImpactShare,
                      severity: maxSeverity,
                      remedies: data.suggested_remedies,
                      alignmentStatus: data.alignment_assessment.status,
                      alignmentData: {
                        summary_project_clause: data.summary_project_clause,
                        standard_snippets: data.standard_snippets || [],
                        discrepancies: data.discrepancies || [],
                      },
                    });
                  }}
                  className="flex w-full items-center justify-center gap-2 rounded-lg bg-slate-900 px-6 py-3 font-semibold text-white transition-colors hover:bg-slate-800"
                >
                  <svg
                    className="w-5 h-5"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M12 4v16m8-8H4"
                    />
                  </svg>
                  Add to controlled logic queue
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default ClauseStandardsPanel;

