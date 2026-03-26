import { useState } from "react";
import type { ClauseSummary, KPICode } from "../types";

interface ClauseRankingStepProps {
  clauses: ClauseSummary[];
  primaryKpi: KPICode;
}

export default function ClauseRankingStep({
  clauses,
  primaryKpi,
}: ClauseRankingStepProps) {
  const [selectedClause, setSelectedClause] = useState<ClauseSummary | null>(
    clauses[0] || null
  );

  const getMaxScore = () => {
    if (clauses.length === 0) return 1;
    return Math.max(...clauses.map((c) => c.scores[primaryKpi] || 0));
  };

  const maxScore = getMaxScore();

  return (
    <div className="bg-white rounded-xl shadow-lg p-6">
      <div className="mb-4">
        <h2 className="text-2xl font-semibold text-gray-900 mb-2">
          Impactful Clauses
        </h2>
        <p className="text-gray-600">
          Top clauses ranked by impact on {primaryKpi}
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Rank
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Clause ID
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Section
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Category
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Frictions
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Score
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {clauses.map((clause, idx) => {
                  const score = clause.scores[primaryKpi] || 0;
                  const scorePercent = (score / maxScore) * 100;
                  const isSelected = selectedClause?.id === clause.id;

                  return (
                    <tr
                      key={clause.id}
                      onClick={() => setSelectedClause(clause)}
                      className={`cursor-pointer hover:bg-gray-50 ${
                        isSelected ? "bg-blue-50 border-l-4 border-blue-500" : ""
                      }`}
                    >
                      <td className="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900">
                        {idx + 1}
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                        {clause.id}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {clause.sectionPath || "N/A"}
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                        {clause.primaryCategory}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {clause.frictions.slice(0, 2).map((friction) => (
                            <span
                              key={friction}
                              className="inline-flex px-2 py-1 text-xs rounded-full bg-orange-100 text-orange-800"
                            >
                              {friction}
                            </span>
                          ))}
                          {clause.frictions.length > 2 && (
                            <span className="inline-flex px-2 py-1 text-xs rounded-full bg-gray-100 text-gray-600">
                              +{clause.frictions.length - 2}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center space-x-2">
                          <span className="text-sm font-medium text-gray-900">
                            {score.toFixed(2)}
                          </span>
                          <div className="w-16 h-2 bg-gray-200 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-blue-600"
                              style={{ width: `${scorePercent}%` }}
                            />
                          </div>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div className="lg:col-span-1">
          {selectedClause && (
            <div className="bg-gray-50 rounded-lg p-4 h-full">
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                Clause Text
              </h3>
              <div className="mb-3">
                <span className="text-xs text-gray-500">ID: {selectedClause.id}</span>
              </div>
              <div className="mb-3">
                <div className="flex flex-wrap gap-1 mb-2">
                  {selectedClause.kpisImpacted.map((kpi) => (
                    <span
                      key={kpi}
                      className="inline-flex px-2 py-1 text-xs rounded-full bg-blue-100 text-blue-800"
                    >
                      {kpi}
                    </span>
                  ))}
                </div>
                <div className="flex flex-wrap gap-1">
                  {selectedClause.frictions.map((friction) => (
                    <span
                      key={friction}
                      className="inline-flex px-2 py-1 text-xs rounded-full bg-orange-100 text-orange-800"
                    >
                      {friction}
                    </span>
                  ))}
                </div>
              </div>
              <div className="bg-white rounded border p-3 max-h-96 overflow-y-auto">
                <pre className="text-xs text-gray-700 whitespace-pre-wrap font-mono">
                  {selectedClause.text}
                </pre>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}


