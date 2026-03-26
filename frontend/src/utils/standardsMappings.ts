/**
 * Helper utilities for loading and accessing standard clause mappings.
 * 
 * The mappings JSON file should be copied from:
 *   data/contracts/processed/standards_mappings.json
 * to:
 *   frontend/src/data/standardsMappings.json
 * 
 * Or configured in the build process to copy it automatically.
 */

export type StandardMapping = {
  clause_id: string;
  contract_id?: string;
  section_path?: string[];
  primary_category?: string;
  frictions?: string[];
  kpis_impacted?: string[];
  matched: boolean;
  matched_standard_id?: string | null;
  matched_standard_set?: string;
  matched_standard_clause_ref?: string;
  matched_standard_title?: string;
  confidence?: number | null;
  remedy_type?: string;
  differences?: string[];
  kpi_scores?: Record<string, number>;
  coi_score?: number;
  error?: string;
};

type MappingFile = {
  mappings: Record<string, StandardMapping>;
  stats?: {
    total_clauses?: number;
    eligible_for_mapping?: number;
    processed?: number;
    matched?: number;
    avg_confidence?: number | null;
    kpi_filter?: string | null;
  };
};

// Lazy load the mappings file
let mappingsCache: MappingFile | null = null;

/**
 * Load the standards mappings JSON file.
 * Uses dynamic import to allow for code splitting and lazy loading.
 * 
 * The JSON file should be placed in one of these locations:
 * 1. frontend/public/data/standardsMappings.json (for Vite dev server)
 * 2. frontend/src/data/standardsMappings.json (for direct import, requires build config)
 * 
 * Or copy from: data/contracts/processed/standards_mappings.json
 */
export async function loadStandardsMappings(): Promise<MappingFile> {
  if (mappingsCache) {
    return mappingsCache;
  }

  try {
    // Try to fetch from public directory first (Vite serves /public at root)
    const response = await fetch('/data/standardsMappings.json');
    if (!response.ok) {
      throw new Error(`Failed to load mappings: ${response.statusText}`);
    }
    const data = (await response.json()) as MappingFile;
    mappingsCache = data;
    return data;
  } catch (error) {
    console.warn('Could not load standards mappings from /data/standardsMappings.json', error);
    console.warn('Please copy data/contracts/processed/standards_mappings.json to frontend/public/data/standardsMappings.json');
    // Fallback: return empty structure
    mappingsCache = { mappings: {} };
    return mappingsCache;
  }
}

/**
 * Get the standard mapping for a specific clause ID.
 * 
 * @param clauseId - The clause ID to look up
 * @returns The mapping object or null if not found
 */
export async function getStandardMappingForClause(
  clauseId: string
): Promise<StandardMapping | null> {
  const file = await loadStandardsMappings();
  return file.mappings?.[clauseId] ?? null;
}

/**
 * Get all mappings as an array.
 * 
 * @returns Array of all mappings
 */
export async function getAllStandardMappings(): Promise<StandardMapping[]> {
  const file = await loadStandardsMappings();
  return Object.values(file.mappings || {});
}

/**
 * Get mappings filtered by a specific KPI.
 * 
 * @param kpi - The KPI code to filter by (e.g., "COI", "SDI", "CFA", "DF")
 * @returns Array of mappings that impact the specified KPI
 */
export async function getMappingsByKPI(kpi: string): Promise<StandardMapping[]> {
  const all = await getAllStandardMappings();
  return all.filter(
    (m) => m.kpis_impacted?.includes(kpi) || m.kpi_scores?.[kpi] !== undefined
  );
}

/**
 * Get statistics about the mappings.
 * 
 * @returns Statistics object or null if not available
 */
export async function getMappingStats(): Promise<MappingFile['stats'] | null> {
  const file = await loadStandardsMappings();
  return file.stats || null;
}

/**
 * Synchronous version that requires the mappings to be pre-loaded.
 * Use this if you've already called loadStandardsMappings().
 */
export function getStandardMappingForClauseSync(
  clauseId: string,
  mappings: MappingFile
): StandardMapping | null {
  return mappings.mappings?.[clauseId] ?? null;
}

