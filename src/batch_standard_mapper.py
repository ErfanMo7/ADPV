"""
Batch standard mapping for contract clauses.

Runs extraction + mapping pipelines for all relevant clauses (or filtered by KPI)
and saves results to a JSON file that the UI can consume.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import json
import math
import time

from src.orchestrator import create_chroma_orchestrator_with_standards_and_templates


# Define paths
BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "contracts" / "processed"

CLAUSES_PATH = PROCESSED_DIR / "clauses_with_kpis.json"
RANKED_PATH = PROCESSED_DIR / "ranked_clauses.json"  # optional
OUTPUT_PATH = PROCESSED_DIR / "standards_mappings.json"


def load_clauses() -> List[Dict[str, Any]]:
    """
    Load enriched clauses (with KPI/frictions/categories) from clauses_with_kpis.json.
    """
    if not CLAUSES_PATH.exists():
        print(f"[batch_mapper] clauses_with_kpis.json not found at {CLAUSES_PATH}")
        return []

    try:
        with CLAUSES_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        clauses = data.get("clauses", [])
        # Keep only dicts with id + text
        return [
            c for c in clauses
            if isinstance(c, dict) and c.get("id") and c.get("text")
        ]
    except Exception as e:
        print(f"[batch_mapper] Error loading clauses: {e}")
        return []


def load_rankings() -> Dict[str, Dict[str, float]]:
    """
    Load KPI ranking scores from ranked_clauses.json, if available.

    Returns:
        dict: { clause_id: { "COI": float, "SDI": float, "DF": float, "CFA": float, ... } }
    """
    if not RANKED_PATH.exists():
        print(f"[batch_mapper] ranked_clauses.json not found at {RANKED_PATH} (optional).")
        return {}

    try:
        with RANKED_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"[batch_mapper] Error loading rankings: {e}")
        return {}

    # Expected structure from previous step:
    # { "COI": [ { "id": "...", "score": 1.23 }, ... ], "SDI": [...] , ... }
    kpi_to_scores = {}
    for kpi, entries in data.items():
        if not isinstance(entries, list):
            continue
        for item in entries:
            cid = item.get("id")
            score = item.get("score")
            if cid is None or score is None:
                continue
            kpi_to_scores.setdefault(cid, {})[kpi] = float(score)

    return kpi_to_scores


def get_clause_type_for_mapping(clause: Dict[str, Any]) -> str:
    """
    Determine the clause type to use for mapping based on primary_category.
    
    Maps primary_category to orchestrator clause_type:
    - "Payment" -> "payment"
    - "Disputes/Claims" -> "dispute" (or "ld" if liquidated damages)
    - "Governance/Approvals" -> "governance" (fallback to "payment" for now)
    - "Information/Reporting" -> "information" (fallback to "payment" for now)
    - "Schedule/Time" -> "schedule" (fallback to "payment" for now)
    - "Other" -> "payment" (generic fallback)
    
    Returns the clause_type string to use with the orchestrator.
    """
    primary = clause.get("primary_category", "").lower()
    
    # Direct mappings
    if "payment" in primary:
        return "payment"
    elif "dispute" in primary or "claim" in primary:
        # Check if it's liquidated damages
        text_lower = (clause.get("text", "") or "").lower()
        if "liquidated" in text_lower or "ld" in text_lower:
            return "ld"
        return "dispute"
    elif "governance" in primary or "approval" in primary:
        return "payment"  # Fallback - no governance schema yet
    elif "information" in primary or "reporting" in primary:
        return "payment"  # Fallback - no information schema yet
    elif "schedule" in primary or "time" in primary:
        return "payment"  # Fallback - no schedule schema yet
    
    # Default fallback
    return "payment"


def should_process_clause(clause: Dict[str, Any], kpi_filter: Optional[str] = None) -> bool:
    """
    Determine if a clause should be processed for mapping.
    
    Args:
        clause: Clause dictionary
        kpi_filter: Optional KPI code to filter by
        
    Returns:
        True if clause should be processed
    """
    # Filter by KPI if specified
    if kpi_filter:
        kpis = clause.get("kpis_impacted", [])
        if kpi_filter not in kpis:
            return False
    
    # Skip clauses with no text
    text = clause.get("text", "").strip()
    if not text or len(text) < 20:  # Skip very short clauses
        return False
    
    return True


def map_clause_to_standard(
    orchestrator,
    clause: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Run extract + map_standard pipelines for a single clause.
    
    Automatically determines clause_type from primary_category and maps accordingly.

    Returns a normalized mapping dict suitable for writing to JSON.
    """
    cid = clause.get("id")
    text = clause.get("text", "")
    contract_id = clause.get("contract_id")
    
    # Determine clause type for mapping
    clause_type = get_clause_type_for_mapping(clause)

    base_meta = {
        "clause_id": cid,
        "contract_id": contract_id,
        "section_path": clause.get("section_path"),
        "primary_category": clause.get("primary_category"),
        "frictions": clause.get("frictions", []),
        "kpis_impacted": clause.get("kpis_impacted", []),
        "mapped_clause_type": clause_type,  # Track what type we used for mapping
    }

    try:
        extract_payload = {
            "raw_text": text,
            "contract_id": contract_id,
            "clause_id": cid,
        }
        
        # Try to extract with the determined clause type
        # If that fails (no schema), fall back to "payment"
        try:
            extracted = orchestrator.run_task("extract", clause_type, extract_payload)
        except ValueError:
            # No pipeline for this clause type, fall back to payment
            print(f"[batch_mapper] No pipeline for '{clause_type}', falling back to 'payment'")
            clause_type = "payment"
            extracted = orchestrator.run_task("extract", clause_type, extract_payload)

        map_payload = {
            "extracted_clause": extracted,
            "raw_text": text,
            "contract_id": contract_id,
            "clause_id": cid,
        }
        
        # Map to standard (will search across all standard sets in ChromaDB)
        mapping = orchestrator.run_task("map_standard", clause_type, map_payload) or {}
    except Exception as e:
        # Return a stub with error info
        return {
            **base_meta,
            "matched": False,
            "error": f"Pipeline error: {e}",
        }

    # Normalize expected fields from mapping (be robust to missing keys)
    matched_standard_id = mapping.get("matched_standard_id")
    
    # Process all matches if available
    all_matches = mapping.get("all_matches", [])
    if not all_matches and matched_standard_id:
        # If no all_matches but we have a single match, create a single-item array
        all_matches = [{
            "standard_id": matched_standard_id,
            "confidence": mapping.get("confidence", 0.0),
            "remedy_type": mapping.get("remedy_type"),
            "differences": mapping.get("differences") or mapping.get("differences_list") or []
        }]
    
    # Process and enrich all matches with standard details
    enriched_matches = []
    for match in all_matches:
        std_id = match.get("standard_id")
        if not std_id:
            continue
        
        # Infer standard_set from standard_id
        std_set = None
        if std_id.startswith("FIDIC_"):
            std_set = "FIDIC"
        elif std_id.startswith("AIA_"):
            std_set = "AIA"
        elif std_id.startswith("Consensus_"):
            std_set = "Consensus"
        elif std_id.startswith("Bespoke_"):
            std_set = "Bespoke"
        
        enriched_matches.append({
            "standard_id": std_id,
            "standard_set": std_set,
            "confidence": float(match.get("confidence", 0.0)),
            "remedy_type": match.get("remedy_type"),
            "differences": match.get("differences", [])
        })
    
    # Sort by confidence (highest first)
    enriched_matches.sort(key=lambda x: x.get("confidence", 0.0), reverse=True)
    
    # Get best match details
    best_match = enriched_matches[0] if enriched_matches else None
    standard_set = best_match.get("standard_set") if best_match else None
    clause_ref = mapping.get("standard_clause_ref") or mapping.get("standard_ref")
    standard_title = mapping.get("standard_title")
    confidence = best_match.get("confidence") if best_match else mapping.get("confidence")
    remedy_type = best_match.get("remedy_type") if best_match else mapping.get("remedy_type")
    differences = best_match.get("differences", []) if best_match else (mapping.get("differences") or mapping.get("differences_list") or [])

    result = {
        **base_meta,
        "matched": bool(matched_standard_id),
        "matched_standard_id": matched_standard_id,
        "matched_standard_set": standard_set,
        "matched_standard_clause_ref": clause_ref,
        "matched_standard_title": standard_title,
        "confidence": float(confidence) if confidence is not None else None,
        "remedy_type": remedy_type,
        "differences": differences,
        "all_matches": enriched_matches,  # All matches ranked by confidence
        "raw_mapping": mapping,  # keep raw for debugging
    }
    return result


def create_mock_mapping(clause: Dict[str, Any], rankings: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
    """
    Create a mock mapping without calling the LLM (for testing/demo purposes).
    """
    cid = clause.get("id")
    per_kpi_scores = rankings.get(cid, {})
    
    # Simple heuristic: if clause mentions "payment" or "pay", map to FIDIC_Payment_1
    text_lower = (clause.get("text", "") or "").lower()
    has_payment = "payment" in text_lower or "pay" in text_lower
    
    if has_payment:
        matched_id = "FIDIC_Payment_1"
        confidence = 0.75
        differences = [
            "Project clause may lack explicit 56-day payment timeline",
            "Payment terms may differ from standard FIDIC clause"
        ]
        remedy_type = "MilestonePayment"
    else:
        matched_id = None
        confidence = None
        differences = []
        remedy_type = None
    
    return {
        "clause_id": cid,
        "contract_id": clause.get("contract_id"),
        "section_path": clause.get("section_path"),
        "primary_category": clause.get("primary_category"),
        "frictions": clause.get("frictions", []),
        "kpis_impacted": clause.get("kpis_impacted", []),
        "matched": bool(matched_id),
        "matched_standard_id": matched_id,
        "matched_standard_set": "FIDIC" if matched_id else None,
        "matched_standard_clause_ref": "14.7" if matched_id else None,
        "matched_standard_title": "Time for Payment" if matched_id else None,
        "confidence": confidence,
        "remedy_type": remedy_type,
        "differences": differences,
        "kpi_scores": per_kpi_scores,
        "coi_score": per_kpi_scores.get("COI"),
        "raw_mapping": {"demo": True, "note": "This is a mock mapping generated without LLM calls"},
    }


def run_batch_mapping(
    limit: Optional[int] = None,
    kpi_filter: Optional[str] = None,
    demo_mode: bool = False,
) -> Dict[str, Any]:
    """
    Run standard mapping for all (or filtered) clauses and return aggregate result.

    Args:
        limit: optional max number of clauses to process (for quick tests).
        kpi_filter: if set, only clauses with this KPI code in kpis_impacted are processed.

    Returns:
        {
          "mappings": { clause_id: mapping_dict, ... },
          "stats": {...}
        }
    """
    clauses = load_clauses()
    rankings = load_rankings()
    print(f"[batch_mapper] Loaded {len(clauses)} clauses.")

    # Filter by KPI (if provided) - process ALL clause types now
    filtered: List[Dict[str, Any]] = []
    for c in clauses:
        if should_process_clause(c, kpi_filter):
            filtered.append(c)

    if limit is not None:
        filtered = filtered[:limit]

    # Count by category for reporting
    category_counts = {}
    for c in filtered:
        cat = c.get("primary_category", "Other")
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    print(f"[batch_mapper] {len(filtered)} clauses selected for mapping.")
    print(f"[batch_mapper] Categories: {dict(category_counts)}")

    if not filtered:
        return {"mappings": {}, "stats": {"total": len(clauses), "processed": 0}}

    mappings: Dict[str, Any] = {}
    mapped_count = 0
    matched_count = 0
    confidences: List[float] = []

    # In demo mode, skip orchestrator creation
    orchestrator = None
    if not demo_mode:
        orchestrator = create_chroma_orchestrator_with_standards_and_templates()

    for idx, clause in enumerate(filtered, start=1):
        cid = clause.get("id")
        print(f"[batch_mapper] [{idx}/{len(filtered)}] Mapping clause {cid}...")

        # Attach ranking info if available
        per_kpi_scores = rankings.get(cid, {})
        clause["_ranking_scores"] = per_kpi_scores  # for reference

        if demo_mode:
            mapping = create_mock_mapping(clause, rankings)
        else:
            mapping = map_clause_to_standard(orchestrator, clause)

        # attach ranking scores + maybe the main COI score if present
        mapping["kpi_scores"] = per_kpi_scores
        mapping["coi_score"] = per_kpi_scores.get("COI")

        mappings[cid] = mapping

        mapped_count += 1
        if mapping.get("matched") and mapping.get("confidence") is not None:
            matched_count += 1
            confidences.append(float(mapping["confidence"]))

    avg_conf = sum(confidences) / len(confidences) if confidences else None

    stats = {
        "total_clauses": len(clauses),
        "eligible_for_mapping": len(filtered),
        "processed": mapped_count,
        "matched": matched_count,
        "avg_confidence": avg_conf,
        "kpi_filter": kpi_filter,
    }

    return {"mappings": mappings, "stats": stats}


def save_results(result: Dict[str, Any]) -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"[batch_mapper] Saved standard mappings to {OUTPUT_PATH}")


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Batch standard mapping for contract clauses.")
    parser.add_argument("--limit", type=int, default=None, help="Optional max number of clauses to process.")
    parser.add_argument("--kpi", type=str, default=None, help="Optional KPI code filter (e.g., COI, SDI, DF, CFA).")
    parser.add_argument("--demo", action="store_true", help="Generate mock mappings without API calls (for testing UI).")
    args = parser.parse_args()

    if args.demo:
        print("[batch_mapper] Running in DEMO mode - generating mock mappings without API calls")
        print("[batch_mapper] These mappings are for UI testing only and may not be accurate")

    start = time.time()
    result = run_batch_mapping(limit=args.limit, kpi_filter=args.kpi, demo_mode=args.demo)
    save_results(result)
    elapsed = time.time() - start

    stats = result.get("stats", {})
    print(f"[batch_mapper] Done in {elapsed:.1f}s")
    print(f"[batch_mapper] Stats: {stats}")
    if args.demo:
        print("[batch_mapper] NOTE: Generated mock mappings. For real mappings, run without --demo flag (requires API key).")


if __name__ == "__main__":
    main()


