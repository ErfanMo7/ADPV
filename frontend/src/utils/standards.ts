/**
 * Helper utilities for loading and accessing standard clause mappings and standard clauses.
 * 
 * These files are synced from the backend using scripts/sync_standards_to_web.py:
 * - standardsMappings.json (from data/contracts/processed/standards_mappings.json)
 * - standardClauses.json (from data/standards/standard_clauses.json)
 */

// Direct imports - these will be bundled by Vite
// Note: These files must exist in src/data/ after running sync_standards_to_web.py
import stdMappingsRaw from "../data/standardsMappings.json";
import stdClausesRaw from "../data/standardClauses.json";

export type StandardMatch = {
  standard_id: string;
  standard_set?: string;
  confidence: number;
  remedy_type?: string;
  differences?: string[];
};

export type StandardMapping = {
  clause_id: string;
  contract_id?: string;
  primary_category?: string;
  section_path?: string[];
  matched: boolean;
  matched_standard_id?: string;
  matched_standard_set?: string;
  matched_standard_clause_ref?: string | null;
  matched_standard_title?: string;
  confidence?: number;
  remedy_type?: string;
  differences?: string[];
  all_matches?: StandardMatch[]; // All matches ranked by confidence
  kpi_scores?: Record<string, number>;
  coi_score?: number | null;
};

export type StandardClause = {
  id: string;
  standard_set: string;
  clause_ref: string;
  clause_type?: string;
  title?: string;
  text: string;
  metadata?: Record<string, any>;
};

type MappingsFile = {
  mappings: Record<string, StandardMapping>;
  stats?: Record<string, any>;
};

type StandardsFile = {
  standards?: StandardClause[];
};

const mappingsFile = stdMappingsRaw as unknown as MappingsFile;
const standardsFile = stdClausesRaw as StandardsFile;

/**
 * Get the standard mapping for a specific clause ID.
 * 
 * @param clauseId - The clause ID to look up
 * @returns The mapping object or null if not found
 */
export function getStandardMappingForClause(
  clauseId: string
): StandardMapping | null {
  if (!mappingsFile?.mappings) return null;
  return mappingsFile.mappings[clauseId] ?? null;
}

/**
 * Get the standard clause by its ID.
 * 
 * @param standardId - The standard clause ID (e.g., "FIDIC_Payment_1")
 * @returns The standard clause object or null if not found
 */
export function getStandardClauseById(
  standardId?: string
): StandardClause | null {
  if (!standardId || !standardsFile?.standards) return null;
  return (
    standardsFile.standards.find((s) => s.id === standardId) ?? null
  );
}

/**
 * Check if there are any mappings available.
 * 
 * @returns true if mappings file exists and has at least one mapping
 */
export function hasAnyMappings(): boolean {
  return !!mappingsFile?.mappings && Object.keys(mappingsFile.mappings).length > 0;
}

/**
 * Get all clause IDs that have mappings.
 * 
 * @returns Array of clause IDs
 */
export function getAllMappedClauseIds(): string[] {
  if (!mappingsFile?.mappings) return [];
  return Object.keys(mappingsFile.mappings);
}

