import { useState } from "react";
import { generateSmartContract } from "../api/client";
import type { ClauseSummary, KpiSelection } from "../types";

interface SelectedRemedy {
  clauseId: string;
  standardId: string;
  remedyType: string;
}

interface SmartContractStepProps {
  clauses: ClauseSummary[];
  selectedKpis: KpiSelection[];
  selectedRemedies?: SelectedRemedy[];
}

interface GeneratedModule {
  clauseId: string;
  clauseText: string;
  loading: boolean;
  error: string | null;
  data: {
    contract_code?: string;
    explanation?: string;
    key_functions?: string[];
    assumptions?: string[];
    [key: string]: any;
  } | null;
}

export default function SmartContractStep({
  clauses,
  selectedKpis: _selectedKpis,
  selectedRemedies = [],
}: SmartContractStepProps) {
  const [selectedClause, setSelectedClause] = useState<ClauseSummary | null>(
    clauses[0] || null
  );
  const [generatedModules, setGeneratedModules] = useState<
    Map<string, GeneratedModule>
  >(new Map());
  const [expandedModules, setExpandedModules] = useState<Set<string>>(new Set());

  const toggleModule = (clauseId: string) => {
    const newSet = new Set(expandedModules);
    if (newSet.has(clauseId)) {
      newSet.delete(clauseId);
    } else {
      newSet.add(clauseId);
    }
    setExpandedModules(newSet);
  };

  const handleGenerateSc = async (clause: ClauseSummary) => {
    const clauseId = clause.id;
    
    // Check if already generated
    if (generatedModules.has(clauseId)) {
      toggleModule(clauseId);
      return;
    }

    // Set loading state
    setGeneratedModules((prev) => {
      const next = new Map(prev);
      next.set(clauseId, {
        clauseId,
        clauseText: clause.text,
        loading: true,
        error: null,
        data: null,
      });
      return next;
    });

    try {
      const response = await generateSmartContract(clauseId, clause.text);
      
      setGeneratedModules((prev) => {
        const next = new Map(prev);
        next.set(clauseId, {
          clauseId,
          clauseText: clause.text,
          loading: false,
          error: null,
          data: response.sc_result || {},
        });
        return next;
      });
      
      // Auto-expand after generation
      setExpandedModules((prev) => new Set(prev).add(clauseId));
    } catch (error) {
      setGeneratedModules((prev) => {
        const next = new Map(prev);
        next.set(clauseId, {
          clauseId,
          clauseText: clause.text,
          loading: false,
          error: error instanceof Error ? error.message : "Unknown error",
          data: null,
        });
        return next;
      });
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-gray-900 mb-2">
          Smart Contract Generation
        </h2>
        <p className="text-gray-600">
          Generate smart contracts using selected remedies from standards comparison.
        </p>
        {selectedRemedies.length > 0 && (
          <div className="mt-3 bg-blue-50 border border-blue-200 rounded-lg p-3">
            <p className="text-sm font-medium text-blue-900 mb-1">
              {selectedRemedies.length} remedy{selectedRemedies.length !== 1 ? "ies" : ""} selected from Standards Comparison
            </p>
            <ul className="text-xs text-blue-800 space-y-1">
              {selectedRemedies.map((remedy, idx) => (
                <li key={idx}>
                  • {remedy.clauseId.substring(0, 40)}... → {remedy.standardId} ({remedy.remedyType})
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {clauses.length === 0 ? (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 text-center">
          <p className="text-yellow-800">
            No clauses available. Please run an analysis first.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Clause Selection */}
          <div>
            <h3 className="text-lg font-semibold text-gray-900 mb-3">
              Select Clause to Generate Smart Contract
            </h3>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {clauses.map((clause) => {
                const isSelected = selectedClause?.id === clause.id;
                const module = generatedModules.get(clause.id);
                const isGenerated = module && !module.loading && module.data;

                return (
                  <div
                    key={clause.id}
                    className={`p-3 border rounded-lg cursor-pointer transition-colors ${
                      isSelected
                        ? "bg-blue-50 border-blue-500"
                        : "bg-white border-gray-200 hover:bg-gray-50"
                    }`}
                    onClick={() => setSelectedClause(clause)}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex-1">
                        <div className="text-sm font-medium text-gray-900">
                          {clause.sectionPath || clause.id}
                        </div>
                        <div className="text-xs text-gray-500 mt-1">
                          {clause.text.substring(0, 100)}...
                        </div>
                        <div className="flex flex-wrap gap-1 mt-2">
                          {clause.kpisImpacted.slice(0, 3).map((kpi) => (
                            <span
                              key={kpi}
                              className="inline-flex px-2 py-0.5 text-xs rounded-full bg-blue-100 text-blue-800"
                            >
                              {kpi}
                            </span>
                          ))}
                        </div>
                      </div>
                      {isGenerated && (
                        <span className="ml-2 text-xs text-green-600 font-semibold">
                          ✓ Generated
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Generation Panel */}
          <div>
            {selectedClause && (
              <div className="bg-gray-50 rounded-lg p-4">
                <h3 className="text-lg font-semibold text-gray-900 mb-3">
                  Generate Smart Contract
                </h3>
                <div className="mb-4">
                  <div className="text-sm text-gray-700 mb-2">
                    <strong>Clause ID:</strong> {selectedClause.id}
                  </div>
                  <div className="text-sm text-gray-700 mb-2">
                    <strong>Section:</strong> {selectedClause.sectionPath || "N/A"}
                  </div>
                  <div className="bg-white rounded border p-3 max-h-48 overflow-y-auto mb-3">
                    <pre className="text-xs text-gray-700 whitespace-pre-wrap font-mono">
                      {selectedClause.text}
                    </pre>
                  </div>
                </div>
                <button
                  onClick={() => handleGenerateSc(selectedClause)}
                  disabled={
                    generatedModules.get(selectedClause.id)?.loading === true
                  }
                  className="w-full py-2 px-4 bg-blue-600 text-white font-semibold rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                >
                  {generatedModules.get(selectedClause.id)?.loading
                    ? "Generating..."
                    : generatedModules.get(selectedClause.id)?.data
                    ? "Regenerate Smart Contract"
                    : "Generate Smart Contract"}
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Generated Modules */}
      {Array.from(generatedModules.values())
        .filter((m) => m.data)
        .length > 0 && (
        <div className="space-y-4 mt-6">
          <h3 className="text-lg font-semibold text-gray-900">
            Generated Smart Contract Modules
          </h3>
          {Array.from(generatedModules.values())
            .filter((m) => m.data)
            .map((module) => {
              const isExpanded = expandedModules.has(module.clauseId);
              const clause = clauses.find((c) => c.id === module.clauseId);

              return (
                <div
                  key={module.clauseId}
                  className="border rounded-lg overflow-hidden hover:shadow-md transition-shadow"
                >
                  <div
                    className="bg-gray-50 px-4 py-3 cursor-pointer"
                    onClick={() => toggleModule(module.clauseId)}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex-1">
                        <div className="flex items-center space-x-3">
                          <span className="text-sm font-medium text-gray-600">
                            {module.clauseId}
                          </span>
                          {clause && (
                            <>
                              {clause.kpisImpacted.map((kpi) => (
                                <span
                                  key={kpi}
                                  className="inline-flex px-2 py-1 text-xs rounded-full bg-blue-100 text-blue-800"
                                >
                                  {kpi}
                                </span>
                              ))}
                            </>
                          )}
                        </div>
                      </div>
                      <svg
                        className={`w-5 h-5 text-gray-400 transition-transform ${
                          isExpanded ? "transform rotate-180" : ""
                        }`}
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M19 9l-7 7-7-7"
                        />
                      </svg>
                    </div>
                  </div>

                  {isExpanded && module.data && (
                    <div className="p-4 space-y-4 border-t">
                      {module.error && (
                        <div className="bg-red-50 border border-red-200 rounded-lg p-3">
                          <p className="text-sm text-red-800">{module.error}</p>
                        </div>
                      )}
                      {module.data.explanation && (
                        <div>
                          <h4 className="text-sm font-semibold text-gray-900 mb-2">
                            Explanation
                          </h4>
                          <p className="text-sm text-gray-700">
                            {module.data.explanation}
                          </p>
                        </div>
                      )}

                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {module.data.key_functions &&
                          module.data.key_functions.length > 0 && (
                            <div>
                              <h4 className="text-sm font-semibold text-gray-900 mb-2">
                                Key Functions
                              </h4>
                              <ul className="space-y-1">
                                {module.data.key_functions.map((func: string, idx: number) => (
                                  <li
                                    key={idx}
                                    className="text-sm text-gray-700 flex items-start"
                                  >
                                    <span className="text-blue-600 mr-2">•</span>
                                    <code className="text-xs bg-gray-100 px-2 py-1 rounded">
                                      {func}
                                    </code>
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}

                        {module.data.assumptions &&
                          module.data.assumptions.length > 0 && (
                            <div>
                              <h4 className="text-sm font-semibold text-gray-900 mb-2">
                                Assumptions
                              </h4>
                              <ul className="space-y-1">
                                {module.data.assumptions.map(
                                  (assumption: string, idx: number) => (
                                    <li
                                      key={idx}
                                      className="text-sm text-gray-700 flex items-start"
                                    >
                                      <span className="text-orange-600 mr-2">•</span>
                                      <span>{assumption}</span>
                                    </li>
                                  )
                                )}
                              </ul>
                            </div>
                          )}
                      </div>

                      {module.data.contract_code && (
                        <div>
                          <h4 className="text-sm font-semibold text-gray-900 mb-2">
                            Contract Code
                          </h4>
                          <div className="bg-gray-900 rounded-lg p-4 overflow-x-auto max-h-96 overflow-y-auto">
                            <pre className="text-xs text-gray-100 font-mono whitespace-pre">
                              {module.data.contract_code}
                            </pre>
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
        </div>
      )}
    </div>
  );
}


