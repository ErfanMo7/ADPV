import { useState, useEffect, useMemo } from "react";
import type { StandardMapping } from "../types";
import {
  getStandardMappingForClause,
  getStandardClauseById,
  hasAnyMappings,
  getAllMappedClauseIds,
  type StandardMatch,
} from "../utils/standards";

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

interface StandardsComparisonStepProps {
  mappings?: StandardMapping[]; // Legacy prop, optional now
  clauses: Array<{ id: string; sectionPath: string; text?: string; primaryCategory?: string }>;
  onRemedySelection?: (clauseId: string, standardId: string, remedyType: string) => void;
}

export default function StandardsComparisonStep({
  mappings: legacyMappings = [],
  clauses,
  onRemedySelection,
}: StandardsComparisonStepProps) {
  const [selectedClauseId, setSelectedClauseId] = useState<string>("");
  const [selectedRemedies, setSelectedRemedies] = useState<Record<string, string>>({}); // standard_id -> remedy_type

  // Check if we have any mappings available
  const hasMappings = hasAnyMappings();
  const mappedClauseIds = getAllMappedClauseIds();

  // Group clauses by category
  const clausesByCategory = useMemo(() => {
    const grouped: Record<string, typeof clauses> = {};
    clauses.forEach((clause) => {
      const category = clause.primaryCategory || "Other";
      if (!grouped[category]) {
        grouped[category] = [];
      }
      grouped[category].push(clause);
    });
    return grouped;
  }, [clauses]);

  // Initialize selected clause ID
  useEffect(() => {
    if (!selectedClauseId) {
      const firstMappedId = mappedClauseIds.length > 0 ? mappedClauseIds[0] : null;
      const firstClauseId = clauses.length > 0 ? clauses[0].id : null;
      setSelectedClauseId(firstMappedId || firstClauseId || "");
    }
  }, [mappedClauseIds, clauses]);

  // Get mapping for selected clause
  const mapping = selectedClauseId ? getStandardMappingForClause(selectedClauseId) : null;
  
  // Get all matches ranked by confidence
  const allMatches: StandardMatch[] = mapping?.all_matches || [];
  
  // Find the selected clause from props for displaying project clause text
  const selectedClause = clauses.find((c) => c.id === selectedClauseId);
  
  // If using legacy mappings, find the selected one
  const legacySelectedMapping = legacyMappings.find((m) => m.clauseId === selectedClauseId);
  
  // Determine which mapping to use (prefer loaded, fall back to legacy)
  const displayMapping = mapping || (legacySelectedMapping ? {
    clause_id: legacySelectedMapping.clauseId,
    matched: !!legacySelectedMapping.matchedStandardId,
    matched_standard_id: legacySelectedMapping.matchedStandardId,
    matched_standard_title: null,
    confidence: legacySelectedMapping.confidence,
    differences: legacySelectedMapping.differences || [],
  } : null);

  // Handle remedy selection
  const handleRemedyToggle = (standardId: string, remedyType: string) => {
    const key = `${selectedClauseId}:${standardId}`;
    setSelectedRemedies((prev) => {
      if (prev[key] === remedyType) {
        // Deselect
        const newState = { ...prev };
        delete newState[key];
        return newState;
      } else {
        // Select
        return { ...prev, [key]: remedyType };
      }
    });
    
    // Notify parent component
    if (onRemedySelection) {
      onRemedySelection(selectedClauseId, standardId, remedyType);
    }
  };

  // Empty state: no mappings file or no mappings in file
  if (!hasMappings) {
    return (
      <div className="bg-white rounded-xl shadow-lg p-6">
        <div>
          <h2 className="text-2xl font-semibold text-gray-900 mb-2">
            Standards Comparison
          </h2>
          <p className="text-gray-600">
            No standard mappings available. Please run the batch mapper to generate mappings:
            <code className="block mt-2 p-2 bg-gray-100 rounded text-sm">
              python3 src/batch_standard_mapper.py --kpi COI
            </code>
            <code className="block mt-2 p-2 bg-gray-100 rounded text-sm">
              python3 scripts/sync_standards_to_web.py
            </code>
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-gray-900 mb-2">
          Compare with Standards
        </h2>
        <p className="text-gray-600">
          Select a clause to compare with all relevant standards. Select remedies for constrained logic generation.
        </p>
      </div>

      {/* Clauses grouped by category */}
      <div>
        <h3 className="text-lg font-semibold text-gray-900 mb-3">
          Clauses by Category
        </h3>
        <div className="space-y-4">
          {Object.entries(clausesByCategory).map(([category, categoryClauses]) => (
            <div key={category} className="border rounded-lg p-4">
              <h4 className="font-medium text-gray-800 mb-2">{category}</h4>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2">
                {categoryClauses.map((clause) => {
                  const hasMapping = mappedClauseIds.includes(clause.id);
                  const isSelected = clause.id === selectedClauseId;
                  return (
                    <button
                      key={clause.id}
                      onClick={() => setSelectedClauseId(clause.id)}
                      className={`text-left p-3 rounded border transition-colors ${
                        isSelected
                          ? "bg-blue-50 border-blue-500 ring-2 ring-blue-200"
                          : hasMapping
                          ? "bg-gray-50 border-gray-300 hover:bg-gray-100"
                          : "bg-gray-50 border-gray-200 opacity-60"
                      }`}
                    >
                      <div className="text-sm font-medium text-gray-900 truncate">
                        {clause.id}
                      </div>
                      <div className="text-xs text-gray-600 truncate">
                        {clause.sectionPath || "N/A"}
                      </div>
                      {hasMapping && (
                        <div className="text-xs text-green-600 mt-1">✓ Mapped</div>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Selected clause details and standard comparisons */}
      {selectedClauseId && selectedClause && (
        <div className="border-t pt-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Clause: {selectedClauseId}
          </h3>

          {/* Project Clause Text */}
          <div className="mb-6">
            <h4 className="text-md font-semibold text-gray-800 mb-2">Project Clause Text</h4>
            <div className="bg-gray-50 rounded-lg border p-4 max-h-64 overflow-y-auto">
              {selectedClause.text ? (
                <pre className="text-sm text-gray-700 whitespace-pre-wrap font-mono">
                  {selectedClause.text}
                </pre>
              ) : (
                <p className="text-sm text-gray-500 italic">
                  Clause text not available.
                </p>
              )}
            </div>
          </div>

          {/* All Standard Matches Ranked by Confidence */}
          {allMatches.length > 0 ? (
            <div>
              <h4 className="text-md font-semibold text-gray-800 mb-3">
                Standard Matches (Ranked by Confidence)
              </h4>
              <div className="space-y-4">
                {allMatches.map((match, idx) => {
                  const stdClause = getStandardClauseById(match.standard_id);
                  const confidence = match.confidence || 0;
                  const { label, colorClass } = getConfidenceLabel(confidence);
                  
                  const remedyKey = `${selectedClauseId}:${match.standard_id}`;
                  const isRemedySelected = selectedRemedies[remedyKey] === match.remedy_type;

                  return (
                    <div
                      key={match.standard_id}
                      className="border rounded-lg p-4 bg-gray-50"
                    >
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex-1">
                          <div className="flex items-center space-x-2 mb-1">
                            <span className="text-xs font-semibold text-gray-500">
                              #{idx + 1}
                            </span>
                            <span className="text-sm font-semibold text-gray-900">
                              {match.standard_set || "Unknown"} - {match.standard_id}
                            </span>
                            {stdClause?.clause_ref && (
                              <span className="text-xs text-gray-600">
                                ({stdClause.clause_ref})
                              </span>
                            )}
                          </div>
                          {stdClause?.title && (
                            <div className="text-sm text-gray-700">{stdClause.title}</div>
                          )}
                        </div>
                        <div className="flex items-center space-x-2">
                          <span className="text-xs font-medium text-gray-700">Confidence:</span>
                          <span
                            className={`px-2 py-1 rounded-full text-xs font-semibold ${colorClass}`}
                            title={`Confidence: ${Math.round(confidence * 100)}% (${label})`}
                          >
                            {label}
                          </span>
                        </div>
                      </div>

                      {/* Standard Clause Text */}
                      {stdClause?.text && (
                        <div className="mb-3">
                          <div className="text-xs font-medium text-gray-600 mb-1">
                            Standard Clause Text:
                          </div>
                          <div className="bg-white rounded border p-3 max-h-32 overflow-y-auto">
                            <pre className="text-xs text-gray-700 whitespace-pre-wrap font-mono">
                              {stdClause.text}
                            </pre>
                          </div>
                        </div>
                      )}

                      {/* Differences */}
                      {match.differences && match.differences.length > 0 && (
                        <div className="mb-3">
                          <div className="text-xs font-medium text-gray-600 mb-1">
                            Differences:
                          </div>
                          <ul className="bg-yellow-50 rounded border border-yellow-200 p-2 space-y-1">
                            {match.differences.map((diff, diffIdx) => (
                              <li key={diffIdx} className="text-xs text-gray-700 flex items-start">
                                <span className="text-yellow-600 mr-1">•</span>
                                <span>{diff}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Remedy Selection */}
                      {match.remedy_type && (
                        <div className="flex items-center justify-between pt-2 border-t">
                          <div>
                            <span className="text-xs font-medium text-gray-700">Remedy:</span>
                            <span className="ml-2 text-xs text-gray-900 font-semibold">
                              {match.remedy_type}
                            </span>
                          </div>
                          <button
                            onClick={() => handleRemedyToggle(match.standard_id, match.remedy_type!)}
                            className={`px-3 py-1 rounded text-xs font-medium transition-colors ${
                              isRemedySelected
                                ? "bg-blue-600 text-white"
                                : "bg-gray-200 text-gray-700 hover:bg-gray-300"
                            }`}
                          >
                            {isRemedySelected ? "✓ Selected" : "Select for SC"}
                          </button>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          ) : displayMapping?.matched ? (
            <div className="bg-blue-50 rounded-lg border border-blue-200 p-4">
              <p className="text-sm text-gray-700">
                Single match found: {displayMapping.matched_standard_id} (Confidence:{" "}
                {displayMapping.confidence
                  ? (() => {
                      const { label } = getConfidenceLabel(displayMapping.confidence);
                      return `${label} (${Math.round(displayMapping.confidence * 100)}%)`;
                    })()
                  : "N/A"}
                )
              </p>
            </div>
          ) : (
            <div className="bg-gray-50 rounded-lg border p-4">
              <p className="text-sm text-gray-600">
                No standard matches found for this clause.
              </p>
            </div>
          )}

          {/* Selected Remedies Summary */}
          {Object.keys(selectedRemedies).length > 0 && (
            <div className="mt-6 bg-green-50 rounded-lg border border-green-200 p-4">
              <h4 className="text-sm font-semibold text-gray-900 mb-2">
                Selected remedies (controlled logic queue):
              </h4>
              <ul className="space-y-1">
                {Object.entries(selectedRemedies).map(([key, remedy]) => {
                  const [, standardId] = key.split(":");
                  return (
                    <li key={key} className="text-sm text-gray-700">
                      • {standardId}: <span className="font-semibold">{remedy}</span>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
