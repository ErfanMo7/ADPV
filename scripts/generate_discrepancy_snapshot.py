"""
Generate Discrepancy Snapshot for All Clauses

This script calls the standards-alignment pipeline for every clause and writes
the results to a JSON file that Table S can consume.

Output: results/clauses_with_discrepancies.json
"""

from pathlib import Path
from typing import Dict, List, Any, Optional
import json
import time
import hashlib
import sys
import os

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.api.server import (
    AlignClauseRequest,
    align_clause,
    _ensure_clauses_loaded,
    ENRICHED_CLAUSES_CACHE,
)
from fastapi import HTTPException
from src.clause_importance import get_clause_category, get_clause_kpis

RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)

# Configuration
RATE_LIMIT_DELAY = 0.35  # ~3 requests per second
CHECKPOINT_INTERVAL = 200
PROGRESS_LOG_INTERVAL = 50

# Output files
OUTPUT_FILE = RESULTS_DIR / "clauses_with_discrepancies.json"
CHECKPOINT_FILE = RESULTS_DIR / "clauses_with_discrepancies.partial.json"
CACHE_FILE = RESULTS_DIR / "discrepancy_cache.json"
ERROR_LOG_FILE = RESULTS_DIR / "discrepancy_snapshot_errors.log"


def get_contract_type(contract_id: str) -> str:
    """Infer contract type from contract ID."""
    contract_id_upper = contract_id.upper()
    if "GC" in contract_id_upper:
        return "GC"
    elif "CM" in contract_id_upper:
        return "CM"
    elif "AE" in contract_id_upper:
        return "AE"
    elif "CX" in contract_id_upper or "Cx" in contract_id_upper:
        return "Cx"
    elif "DB" in contract_id_upper:
        return "DB"
    else:
        return "GC"  # Default


def normalize_text(text: str) -> str:
    """Normalize clause text for consistent hashing."""
    return text.strip().replace("\r\n", "\n").replace("\r", "\n")


def get_cache_key(clause_text: str, contract_type: str, category: str) -> str:
    """Generate cache key using SHA1."""
    normalized = normalize_text(clause_text)
    key_string = f"{normalized}|{contract_type}|{category}"
    return hashlib.sha1(key_string.encode("utf-8")).hexdigest()


def normalize_discrepancy_type(disc_type: str) -> str:
    """Normalize discrepancy type to table format."""
    disc_lower = disc_type.lower().strip()
    
    if disc_lower in ["missing", "missing_obligation"]:
        return "missing"
    elif disc_lower in ["weaker", "weaker_protection"]:
        return "weaker"
    elif disc_lower in ["conflicting", "stronger_than_standard"]:
        return "conflicting"
    elif disc_lower == "ambiguous":
        return "ambiguous"
    else:
        return "other"


def normalize_alignment_status(status: str) -> str:
    """Normalize alignment status."""
    status_lower = status.lower().strip()
    if status_lower in ["aligned", "full"]:
        return "aligned"
    elif status_lower in ["partial"]:
        return "partial"
    elif status_lower in ["missing", "conflicting", "misaligned"]:
        return "misaligned"
    else:
        return "unknown"


def normalize_clause(clause: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize clause into canonical record."""
    clause_id = clause.get("id") or clause.get("clauseId", "")
    contract_id = clause.get("contract_id") or clause.get("contractId", "")
    contract_type = get_contract_type(contract_id)
    category = get_clause_category(clause)
    clause_text = clause.get("text", "")
    
    # Get KPI links - default to zeros if missing
    kpi_links = clause.get("kpi_links", {})
    if not kpi_links or not isinstance(kpi_links, dict):
        kpi_links = {"COI": 0.0, "SDI": 0.0, "CFA": 0.0, "DF": 0.0}
    
    # Ensure all KPIs are present
    for kpi in ["COI", "SDI", "CFA", "DF"]:
        if kpi not in kpi_links:
            kpi_links[kpi] = 0.0
    
    return {
        "clause_id": clause_id,
        "contract_id": contract_id,
        "contract_type": contract_type,
        "category": category,
        "clause_text": clause_text,
        "kpi_links": kpi_links,
    }


def format_clause_result(
    normalized_clause: Dict[str, Any],
    alignment_response: Any
) -> Dict[str, Any]:
    """Format alignment response into required output format."""
    # Get alignment status
    alignment_status = normalize_alignment_status(
        alignment_response.alignment_assessment.status
    )
    
    # Extract discrepancies
    discrepancies = []
    max_severity = 0.0
    
    for disc in alignment_response.discrepancies:
        disc_type = normalize_discrepancy_type(disc.type)
        severity = float(disc.severity_score_0_1)
        max_severity = max(max_severity, severity)
        
        # Get standard source (first one if available, or fallback)
        standard_source = (
            disc.referenced_standard_sources[0] 
            if disc.referenced_standard_sources 
            else "General standards practice"
        )
        
        discrepancies.append({
            "discrepancy_type": disc_type,
            "severity": round(severity, 2),
            "kpis": disc.affected_kpis,
            "standard_source": standard_source,
        })
    
    # If no discrepancies, set severity to 0
    if not discrepancies:
        severity = 0.0
    else:
        severity = round(max_severity, 2)
    
    return {
        "clause_id": normalized_clause["clause_id"],
        "contract_id": normalized_clause["contract_id"],
        "contract_type": normalized_clause["contract_type"],
        "category": normalized_clause["category"],
        "kpi_links": normalized_clause["kpi_links"],
        "analysis_basis": alignment_response.analysis_basis or "general_standards_practice",
        "alignment_status": alignment_status,
        "severity": severity,
        "discrepancies": discrepancies,
    }


def find_clause_input_file() -> Path:
    """Find clause input file with priority order."""
    candidates = [
        RESULTS_DIR / "ranked_clauses.json",
        RESULTS_DIR / "clauses_with_kpis.json",
        RESULTS_DIR / "all_clauses.json",
        BASE_DIR / "data" / "contracts" / "processed" / "ranked_clauses.json",
    ]
    
    for candidate in candidates:
        if candidate.exists():
            return candidate
    
    raise FileNotFoundError(
        f"Could not find clause input file. Tried:\n" +
        "\n".join(f"  - {c}" for c in candidates)
    )


def load_clauses() -> List[Dict[str, Any]]:
    """Load clauses from available sources."""
    input_file = find_clause_input_file()
    print(f"✓ Loading clauses from {input_file}")
    
    with open(input_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    clauses = []
    
    # Handle different file structures
    if isinstance(data, dict):
        # Check if organized by KPI (ranked_clauses.json format)
        if "COI" in data and isinstance(data["COI"], dict) and "ranked" in data["COI"]:
            all_clauses = {}
            for kpi in ["COI", "SDI", "CFA", "DF"]:
                if kpi in data and "ranked" in data[kpi]:
                    for clause in data[kpi]["ranked"]:
                        clause_id = clause.get("id") or clause.get("clauseId")
                        if clause_id and clause_id not in all_clauses:
                            all_clauses[clause_id] = clause.copy()
            clauses = list(all_clauses.values())
        elif "clauses" in data:
            clauses = data["clauses"]
        else:
            clauses = [v for v in data.values() if isinstance(v, dict)]
    elif isinstance(data, list):
        clauses = data
    
    print(f"✓ Loaded {len(clauses)} clauses")
    return clauses


def load_checkpoint() -> Dict[str, Dict[str, Any]]:
    """Load existing checkpoint if available."""
    if CHECKPOINT_FILE.exists():
        try:
            with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                # Convert list to dict keyed by clause_id
                return {item["clause_id"]: item for item in data}
            elif isinstance(data, dict):
                return data
        except Exception as e:
            print(f"⚠ Could not load checkpoint: {e}")
    
    return {}


def load_cache() -> Dict[str, Dict[str, Any]]:
    """Load cache from disk if available."""
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠ Could not load cache: {e}")
    
    return {}


def save_cache(cache: Dict[str, Dict[str, Any]]):
    """Save cache to disk."""
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)


def save_checkpoint(results: Dict[str, Dict[str, Any]]):
    """Save checkpoint file."""
    output_list = list(results.values())
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(output_list, f, indent=2, ensure_ascii=False)


def save_final(results: Dict[str, Dict[str, Any]]):
    """Save final output file."""
    output_list = list(results.values())
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output_list, f, indent=2, ensure_ascii=False)


def log_error(clause_id: str, error: Exception):
    """Log error to file."""
    with open(ERROR_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {clause_id}: {str(error)}\n")


def print_sanity_checks(results: Dict[str, Dict[str, Any]]):
    """Print sanity checks summary."""
    total_clauses = len(results)
    clauses_with_discrepancies = sum(
        1 for r in results.values() if r.get("discrepancies")
    )
    
    # Distribution of discrepancy types
    disc_type_counts = {"missing": 0, "weaker": 0, "conflicting": 0, "ambiguous": 0, "other": 0}
    for r in results.values():
        for disc in r.get("discrepancies", []):
            disc_type = disc.get("discrepancy_type", "other")
            if disc_type in disc_type_counts:
                disc_type_counts[disc_type] += 1
    
    # Distribution of analysis_basis
    analysis_basis_counts = {"retrieved_standards": 0, "general_standards_practice": 0}
    for r in results.values():
        basis = r.get("analysis_basis", "general_standards_practice")
        if basis in analysis_basis_counts:
            analysis_basis_counts[basis] += 1
    
    print("\n" + "=" * 80)
    print("Sanity Checks")
    print("=" * 80)
    print(f"Total clauses processed: {total_clauses}")
    print(f"Clauses with at least one discrepancy: {clauses_with_discrepancies}")
    print(f"\nDiscrepancy type distribution:")
    for disc_type, count in disc_type_counts.items():
        if count > 0:
            print(f"  {disc_type}: {count}")
    
    print(f"\nAnalysis basis distribution:")
    for basis, count in analysis_basis_counts.items():
        print(f"  {basis}: {count}")
    
    # Warning if >80% are general_standards_practice
    total_analyses = sum(analysis_basis_counts.values())
    if total_analyses > 0:
        general_pct = (analysis_basis_counts["general_standards_practice"] / total_analyses) * 100
        if general_pct > 80:
            print(f"\n⚠ WARNING: {general_pct:.1f}% of analyses use 'general_standards_practice'.")
            print("   Standards coverage is limited; consider adding standards files for more categories.")
    
    print("=" * 80)


def main():
    """Main execution function."""
    print("=" * 80)
    print("Generate Discrepancy Snapshot for All Clauses")
    print("=" * 80)
    
    # Check for API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("\n⚠ WARNING: OPENAI_API_KEY not set.")
        print("   The script will use mock responses. Set OPENAI_API_KEY for real analysis.")
        print("   See SET_API_KEY.md for instructions.\n")
    
    # Load clauses
    print("\n[1/5] Loading clauses...")
    clauses = load_clauses()
    
    # Load checkpoint and cache
    print("\n[2/5] Loading checkpoint and cache...")
    results = load_checkpoint()
    cache = load_cache()
    
    processed_cache_keys = set(cache.keys())
    processed_clause_ids = set(results.keys())
    
    print(f"  Already processed: {len(results)} clauses")
    print(f"  Cached entries: {len(cache)}")
    
    # Ensure clauses cache is loaded
    print("\n[3/5] Loading clause cache...")
    _ensure_clauses_loaded()
    
    # Process clauses
    print("\n[4/5] Processing clauses...")
    print("=" * 80)
    
    processed_count = 0
    cached_count = 0
    skipped_count = 0
    error_count = 0
    
    for idx, clause in enumerate(clauses, 1):
        # Normalize clause
        normalized = normalize_clause(clause)
        clause_id = normalized["clause_id"]
        clause_text = normalized["clause_text"]
        
        if not clause_text:
            skipped_count += 1
            continue
        
        # Check if already processed
        if clause_id in processed_clause_ids:
            skipped_count += 1
            if idx % PROGRESS_LOG_INTERVAL == 0:
                print(f"[{idx}/{len(clauses)}] Skipped {clause_id} (already processed)")
            continue
        
        # Get metadata
        contract_id = normalized["contract_id"]
        contract_type = normalized["contract_type"]
        category = normalized["category"]
        kpis = get_clause_kpis(clause)
        
        if not kpis:
            skipped_count += 1
            continue
        
        # Check cache
        cache_key = get_cache_key(clause_text, contract_type, category)
        if cache_key in processed_cache_keys:
            # Use cached result
            cached_result = cache[cache_key].copy()
            cached_result["clause_id"] = clause_id
            cached_result["contract_id"] = contract_id
            results[clause_id] = cached_result
            processed_clause_ids.add(clause_id)
            cached_count += 1
            
            if idx % PROGRESS_LOG_INTERVAL == 0:
                print(f"[{idx}/{len(clauses)}] Cached {clause_id}")
            continue
        
        # Process clause
        try:
            req = AlignClauseRequest(
                contract_id=contract_id,
                contract_type=contract_type,
                clause_id=clause_id,
                clause_category=category,
                kpis=kpis,
            )
            
            # Call alignment (may raise HTTPException, convert to regular Exception)
            try:
                alignment_response = align_clause(req)
            except HTTPException as e:
                raise Exception(f"Alignment failed: {e.detail}")
            
            # Format result
            result = format_clause_result(normalized, alignment_response)
            results[clause_id] = result
            processed_clause_ids.add(clause_id)
            
            # Cache result
            cache[cache_key] = result.copy()
            processed_cache_keys.add(cache_key)
            processed_count += 1
            
            # Log progress
            if idx % PROGRESS_LOG_INTERVAL == 0:
                print(
                    f"[{idx}/{len(clauses)}] Processed {clause_id} "
                    f"(cached {cached_count}, errors {error_count})"
                )
            
            # Save checkpoint
            if processed_count % CHECKPOINT_INTERVAL == 0:
                save_checkpoint(results)
                save_cache(cache)
                print(f"  → Checkpoint saved ({processed_count} processed)")
            
            # Rate limiting
            time.sleep(RATE_LIMIT_DELAY)
            
        except Exception as e:
            error_count += 1
            log_error(clause_id, e)
            
            # Store error result with empty discrepancies
            result = {
                "clause_id": clause_id,
                "contract_id": contract_id,
                "contract_type": contract_type,
                "category": category,
                "kpi_links": normalized["kpi_links"],
                "analysis_basis": "error",
                "alignment_status": "unknown",
                "severity": 0.0,
                "discrepancies": [],
            }
            results[clause_id] = result
            processed_clause_ids.add(clause_id)
            
            if idx % PROGRESS_LOG_INTERVAL == 0:
                print(f"[{idx}/{len(clauses)}] Error on {clause_id}: {e}")
            continue
    
    # Save final results
    print("\n[5/5] Saving final results...")
    print("=" * 80)
    save_final(results)
    save_cache(cache)
    
    # Clean up checkpoint
    if CHECKPOINT_FILE.exists():
        CHECKPOINT_FILE.unlink()
        print(f"✓ Removed checkpoint file")
    
    # Summary
    print("\n" + "=" * 80)
    print("Summary")
    print("=" * 80)
    print(f"Total clauses: {len(clauses)}")
    print(f"Processed (new): {processed_count}")
    print(f"Cached (reused): {cached_count}")
    print(f"Skipped: {skipped_count}")
    print(f"Errors: {error_count}")
    print(f"Final results: {len(results)} clauses")
    print("=" * 80)
    
    # Count discrepancies
    total_discrepancies = sum(len(r.get("discrepancies", [])) for r in results.values())
    print(f"\nTotal discrepancies found: {total_discrepancies}")
    
    if total_discrepancies == 0:
        print("\n⚠ No discrepancies found.")
        if not api_key:
            print("   This may be because OPENAI_API_KEY is not set (using mock responses).")
        else:
            print("   All clauses appear to be aligned, or alignment returned no discrepancies.")
        print("   Check results/discrepancy_snapshot_errors.log for any errors.")
    else:
        print("\n✓ Discrepancy snapshot complete. Table S can now be generated.")
    
    # Sanity checks
    print_sanity_checks(results)


if __name__ == "__main__":
    main()
