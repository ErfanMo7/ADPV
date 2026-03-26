import React, { useEffect, useState, useRef } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8002";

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
  // Optional: store alignment data to avoid re-fetching
  alignmentData?: {
    summary_project_clause: string;
    standard_snippets: Array<{ source: string; text: string }>;
    discrepancies: Array<any>;
  };
};

type SmartContractResponse = {
  baseline_logic: string;
  smart_contract_logic: string;
  per_kpi_improvement: Record<string, number>;
  overall_project_improvement: number;
};

type ClauseWithSmartContract = SelectedClause & {
  smartContract?: SmartContractResponse;
  loading?: boolean;
  error?: string;
};

interface SmartContractsTabProps {
  selectedClauses: SelectedClause[];
  onRemoveClause?: (contractId: string, clauseId: string) => void;
  onSmartContractGenerated?: (
    contractId: string,
    clauseId: string,
    smartContract: SmartContractResponse
  ) => void;
}

const SmartContractsTab: React.FC<SmartContractsTabProps> = ({
  selectedClauses,
  onRemoveClause,
  onSmartContractGenerated,
}) => {
  const [clauses, setClauses] = useState<ClauseWithSmartContract[]>([]);
  const processedRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    // Prevent infinite loops - only run when selectedClauses actually changes
    if (selectedClauses.length === 0) {
      setClauses([]);
      processedRef.current.clear();
      return;
    }

    // Initialize clauses with loading state (only for new ones)
    setClauses((prev) => {
      const newClauses = selectedClauses.map((sc) => {
        const key = `${sc.contractId}:${sc.clauseId}`;
        const existing = prev.find(
          (c) => c.contractId === sc.contractId && c.clauseId === sc.clauseId
        );
        if (existing && (existing.smartContract || existing.error)) {
          // Keep existing data, mark as processed
          processedRef.current.add(key);
          return existing;
        }
        // New clause, mark for processing
        if (!processedRef.current.has(key)) {
          return {
            ...sc,
            loading: true,
          };
        }
        return existing || { ...sc, loading: false };
      });
      return newClauses;
    });

    // Generate smart contracts for each clause (only if not already processed)
    selectedClauses.forEach(async (clause) => {
      const key = `${clause.contractId}:${clause.clauseId}`;
      
      // Skip if already processed
      if (processedRef.current.has(key)) {
        return;
      }
      
      // Mark as processing
      processedRef.current.add(key);
      try {
        // Use cached alignment data if available, otherwise fetch it
        let alignData = clause.alignmentData;
        
        if (!alignData) {
          // First, we need to get the full clause text and standard snippets
          // This calls the LLM once (slow - ~10-15 seconds)
          console.log(`[${clause.clauseId}] Fetching alignment data...`);
          const alignResponse = await fetch(`${API_BASE}/api/alignClause`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              contract_id: clause.contractId,
              contract_type: clause.contractId.includes("GC") ? "GC" : 
                            clause.contractId.includes("CM") ? "CM" :
                            clause.contractId.includes("AE") ? "AE" :
                            clause.contractId.includes("Cx") ? "Cx" : "DB",
              clause_id: clause.clauseId,
              clause_category: clause.category,
              kpis: Object.keys(clause.kpiImpactShare),
            }),
          });

          if (!alignResponse.ok) {
            const errorText = await alignResponse.text();
            throw new Error(`Failed to fetch clause data: ${alignResponse.status} ${alignResponse.statusText}. ${errorText.substring(0, 200)}`);
          }

          alignData = await alignResponse.json();
          console.log(`[${clause.clauseId}] Alignment data fetched`);
        } else {
          console.log(`[${clause.clauseId}] Using cached alignment data`);
        }

        if (!alignData) {
          throw new Error("Alignment data unavailable for controlled logic generation");
        }

        // Now generate smart contract (this calls the LLM again - ~10-15 seconds)
        console.log(`[${clause.clauseId}] Generating smart contract...`);
        const scResponse = await fetch(`${API_BASE}/api/generateSmartContract`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contract_id: clause.contractId,
            clause_id: clause.clauseId,
            category: clause.category,
            project_clause:
              alignData.summary_project_clause ||
              (alignData.discrepancies && alignData.discrepancies.length > 0
                ? alignData.discrepancies[0].description
                : "") ||
              "Clause text not available. Please check the clause importance tab for full text.",
            standard_snippets: alignData.standard_snippets || [],
            discrepancies: alignData.discrepancies || [],
            remedies: clause.remedies,
            kpi_impact_share: clause.kpiImpactShare,
            severity: clause.severity,
          }),
        });

        if (!scResponse.ok) {
          const errorText = await scResponse.text();
          throw new Error(`Failed to generate smart contract: ${scResponse.status} ${scResponse.statusText}. ${errorText.substring(0, 200)}`);
        }

        const scData = await scResponse.json();
        console.log(`[${clause.clauseId}] Smart contract generated successfully`);
        console.log(`[${clause.clauseId}] Response data:`, {
          per_kpi_improvement: scData.per_kpi_improvement,
          overall_project_improvement: scData.overall_project_improvement,
        });

        setClauses((prev) =>
          prev.map((c) =>
            c.contractId === clause.contractId && c.clauseId === clause.clauseId
              ? { ...c, smartContract: scData, loading: false, error: undefined }
              : c
          )
        );

        // Notify parent of generated smart contract
        if (onSmartContractGenerated) {
          onSmartContractGenerated(clause.contractId, clause.clauseId, scData);
        }
      } catch (err) {
        const errorMessage = err instanceof Error 
          ? err.message 
          : typeof err === 'string' 
          ? err 
          : "Unknown error";
        
        console.error(`Error generating smart contract for ${clause.clauseId}:`, err);
        
        setClauses((prev) =>
          prev.map((c) =>
            c.contractId === clause.contractId && c.clauseId === clause.clauseId
              ? {
                  ...c,
                  loading: false,
                  error: errorMessage,
                }
              : c
          )
        );
      }
    });
  }, [selectedClauses]); // Only depend on selectedClauses, not onSmartContractGenerated to prevent loops

  if (selectedClauses.length === 0) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm">
        <p className="text-lg text-slate-600">No clauses queued for controlled logic generation.</p>
        <p className="mt-2 text-sm text-slate-500">
          In the standards panel, add clauses to the review queue to run constrained remediation logic (model output is
          for evaluation, not production).
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="font-serif text-xl font-semibold tracking-tight text-slate-900 sm:text-2xl">
          Controlled logic generation
        </h2>
        <p className="mt-1 text-slate-600">
          {selectedClauses.length} clause{selectedClauses.length !== 1 ? "s" : ""} in queue — draft logic for review
        </p>
      </div>

      {clauses.map((clause) => (
        <div
          key={`${clause.contractId}-${clause.clauseId}`}
          className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          {/* Header */}
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-lg font-semibold text-gray-900">
                Clause {clause.clauseId} - {clause.category}
              </h3>
              <p className="text-sm text-gray-500">
                Contract: {clause.contractId}
              </p>
            </div>
            {onRemoveClause && (
              <button
                onClick={() => onRemoveClause(clause.contractId, clause.clauseId)}
                className="text-red-600 hover:text-red-800 text-sm font-medium"
              >
                Remove
              </button>
            )}
          </div>

          {/* Loading State */}
          {clause.loading && (
            <div className="flex flex-col items-center justify-center py-8">
              <div className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-slate-900 border-t-transparent"></div>
              <span className="mt-3 text-slate-700">Generating constrained logic…</span>
              <span className="mt-1 text-xs text-gray-500">
                This may take 15-30 seconds (LLM processing)
              </span>
            </div>
          )}

          {/* Error State */}
          {clause.error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">
              Error: {clause.error}
            </div>
          )}

          {/* Smart Contract Content */}
          {clause.smartContract && !clause.loading && (
            <div className="space-y-4">
              {/* Baseline Logic */}
              <div>
                <h4 className="text-sm font-semibold text-gray-900 mb-2">
                  Baseline Behavior
                </h4>
                <div className="bg-gray-50 border border-gray-200 rounded-lg p-4 text-sm text-gray-700">
                  {clause.smartContract.baseline_logic}
                </div>
              </div>

              {/* Smart Contract Code */}
              <div>
                <h4 className="mb-2 text-sm font-semibold text-slate-900">Structured logic output</h4>
                <div className="overflow-x-auto rounded-lg bg-slate-950 p-4 font-mono text-sm text-emerald-100">
                  <pre className="whitespace-pre-wrap">{clause.smartContract.smart_contract_logic}</pre>
                </div>
              </div>

              {/* Improvement Metrics */}
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                <h4 className="mb-3 text-sm font-semibold text-slate-900">Modeled KPI deltas (illustrative)</h4>
                <div className="mb-3 grid grid-cols-2 gap-4 md:grid-cols-4">
                  {Object.entries(clause.smartContract.per_kpi_improvement).map(
                    ([kpi, improvement]) => (
                      <div key={kpi} className="text-center">
                        <div className="text-xs font-medium text-slate-600">{kpi}</div>
                        <div className="text-lg font-semibold text-slate-900">
                          {(improvement * 100).toFixed(2)}%
                        </div>
                      </div>
                    )
                  )}
                </div>
                <div className="flex items-center justify-between border-t border-slate-200 pt-3">
                  <span className="text-sm font-semibold text-slate-800">Blended project estimate:</span>
                  <span className="text-xl font-semibold text-slate-900">
                    {(clause.smartContract.overall_project_improvement * 100).toFixed(2)}%
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

export default SmartContractsTab;

