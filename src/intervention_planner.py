"""
Intervention Planner - The "brain" that connects all layers.

Given KPI deviations and a contract ID, this module:
1. Identifies target KPIs
2. Ranks clauses by KPI impact
3. Maps clauses to standards
4. Determines recommended interventions
5. Prepares instructions for Smart Contract generation
"""

from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Any, Optional
import json

from src.clause_ranker import load_enriched_clauses, rank_clauses, compute_clause_kpi_score, load_friction_weights
from src.orchestrator import create_chroma_orchestrator_with_standards_and_templates

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "contracts" / "processed"
OUTPUT_PATH = PROCESSED_DIR / "intervention_plan.json"


def get_top_clauses_for_kpi(
    contract_id: str,
    kpi_code: str,
    top_n: int = 3
) -> List[Dict[str, Any]]:
    """
    Get top N clauses for a specific KPI and contract.
    
    Args:
        contract_id: Contract ID to filter by
        kpi_code: KPI code (COI, SDI, CFA, DF)
        top_n: Number of top clauses to return
        
    Returns:
        List of clause dictionaries with scores
    """
    all_clauses = load_enriched_clauses()
    clauses_for_contract = [
        c for c in all_clauses if c.get("contract_id") == contract_id
    ]
    
    if not clauses_for_contract:
        return []
    
    friction_weights = load_friction_weights()
    if not friction_weights:
        return []
    
    # Score and rank clauses
    scored_clauses = []
    for clause in clauses_for_contract:
        score = compute_clause_kpi_score(clause, friction_weights, kpi_code)
        scored_clauses.append({
            **clause,
            "kpi_score": score,
            "target_kpi": kpi_code
        })
    
    # Sort by score (descending for COI/SDI/DF, ascending for CFA)
    reverse = kpi_code != "CFA"
    scored_clauses.sort(key=lambda x: x["kpi_score"], reverse=reverse)
    
    return scored_clauses[:top_n]


def map_clause_to_standards(
    clause: Dict[str, Any],
    orchestrator: Any
) -> Dict[str, Any]:
    """
    Map a project clause to matching standard clauses.
    
    Uses the orchestrator's map_standard pipeline.
    
    Returns:
        Mapping result with matched_standard_id, confidence, differences, etc.
    """
    clause_text = clause.get("text", "")
    clause_type = clause.get("clause_type") or clause.get("primary_category", "payment")
    
    if not clause_text:
        return {
            "matched_standard_id": None,
            "standard_family": None,
            "confidence": 0.0,
            "differences": [],
            "remedy_tags": []
        }
    
    try:
        # First extract the clause structure
        extract_result = orchestrator.run_task(
            "extract",
            clause_type,
            {"raw_text": clause_text}
        )
        
        # Then map to standards
        map_result = orchestrator.run_task(
            "map_standard",
            clause_type,
            {"extracted_clause": extract_result}
        )
        
        return map_result
    except Exception as e:
        print(f"Error mapping clause to standards: {e}")
        return {
            "matched_standard_id": None,
            "standard_family": None,
            "confidence": 0.0,
            "differences": [],
            "remedy_tags": []
        }


def determine_interventions(
    clause: Dict[str, Any],
    mapping_result: Dict[str, Any]
) -> List[str]:
    """
    Determine recommended interventions based on remedy tags and clause analysis.
    
    Returns:
        List of intervention/remedy tag strings
    """
    interventions = []
    
    # Get remedy tags from mapping
    remedy_tags = mapping_result.get("remedy_tags", [])
    if isinstance(remedy_tags, str):
        remedy_tags = [r.strip() for r in remedy_tags.split(",") if r.strip()]
    
    interventions.extend(remedy_tags)
    
    # Infer additional interventions from frictions
    frictions = clause.get("frictions", [])
    if "Payment Friction" in frictions:
        if "escrow" not in interventions:
            interventions.append("escrow")
        if "certified_payment" not in interventions:
            interventions.append("certified_payment")
    
    if "Dispute Latency" in frictions:
        if "dispute_board" not in interventions:
            interventions.append("dispute_board")
    
    if "Governance Rigidity" in frictions:
        if "change_order_process" not in interventions:
            interventions.append("change_order_process")
    
    return list(set(interventions))  # Remove duplicates


def create_intervention_plan(
    contract_id: str,
    kpi_deviations: Dict[str, float],
    top_n_per_kpi: int = 3
) -> Dict[str, Any]:
    """
    Create a complete intervention plan.
    
    Args:
        contract_id: Contract ID to analyze
        kpi_deviations: Dictionary mapping KPI codes to deviation values
                       e.g., {"COI": 0.20, "SDI": 0.10, "CFA": -0.15}
        top_n_per_kpi: Number of top clauses to include per KPI
        
    Returns:
        Complete intervention plan dictionary
    """
    # Step 1: Filter to only KPIs with non-zero deviation
    target_kpis = {k: v for k, v in kpi_deviations.items() if v != 0}
    
    if not target_kpis:
        return {
            "contract_id": contract_id,
            "kpi_deviations": kpi_deviations,
            "interventions": []
        }
    
    # Step 2: Get top clauses for each KPI
    print(f"Analyzing contract {contract_id} for KPIs: {list(target_kpis.keys())}")
    
    kpi_clauses: Dict[str, List[Dict[str, Any]]] = {}
    for kpi_code, deviation in target_kpis.items():
        top_clauses = get_top_clauses_for_kpi(contract_id, kpi_code, top_n_per_kpi)
        kpi_clauses[kpi_code] = top_clauses
        print(f"  Found {len(top_clauses)} top clauses for {kpi_code}")
    
    # Step 3: Create orchestrator for standard mapping
    orchestrator = create_chroma_orchestrator_with_standards_and_templates()
    
    # Step 4: Map clauses to standards and determine interventions
    interventions = []
    
    for kpi_code, clauses in kpi_clauses.items():
        for clause in clauses:
            # Map to standards
            mapping_result = map_clause_to_standards(clause, orchestrator)
            
            # Determine interventions
            remedy_tags = determine_interventions(clause, mapping_result)
            
            # Prepare for SC generation
            intervention = {
                "clause_id": clause.get("id", ""),
                "contract_id": contract_id,
                "target_kpi": kpi_code,
                "kpi_score": clause.get("kpi_score", 0.0),
                "clause_text": clause.get("text", ""),
                "clause_type": clause.get("clause_type") or clause.get("primary_category", "payment"),
                "section_path": clause.get("section_path", []),
                "frictions": clause.get("frictions", []),
                "kpis_impacted": clause.get("kpis_impacted", []),
                "standard_mapping": {
                    "matched_standard_id": mapping_result.get("matched_standard_id"),
                    "standard_family": mapping_result.get("standard_family"),
                    "confidence": mapping_result.get("confidence", 0.0),
                    "differences": mapping_result.get("differences", []),
                },
                "remedy_tags": remedy_tags,
                "sc_generation_params": {
                    "clause_id": clause.get("id", ""),
                    "clause_type": clause.get("clause_type") or clause.get("primary_category", "payment"),
                    "standard_family": mapping_result.get("standard_family"),
                    "remedy_tags": remedy_tags,
                    "extracted_data": {}  # Will be populated during SC generation
                }
            }
            
            interventions.append(intervention)
    
    plan = {
        "contract_id": contract_id,
        "kpi_deviations": kpi_deviations,
        "target_kpis": list(target_kpis.keys()),
        "interventions": interventions,
        "summary": {
            "total_interventions": len(interventions),
            "kpis_addressed": list(target_kpis.keys()),
            "unique_remedies": list(set(
                remedy for i in interventions for remedy in i.get("remedy_tags", [])
            ))
        }
    }
    
    return plan


def save_intervention_plan(plan: Dict[str, Any]) -> Path:
    """Save intervention plan to JSON file."""
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    return OUTPUT_PATH


def load_intervention_plan() -> Optional[Dict[str, Any]]:
    """Load the most recent intervention plan."""
    if not OUTPUT_PATH.exists():
        return None
    
    with OUTPUT_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    """Example usage."""
    # Example: Analyze contract for COI and CFA deviations
    plan = create_intervention_plan(
        contract_id="UF-642_GC_Executed-1",
        kpi_deviations={
            "COI": 0.20,
            "CFA": -0.15
        },
        top_n_per_kpi=3
    )
    
    output_path = save_intervention_plan(plan)
    print(f"\n✓ Saved intervention plan to {output_path}")
    print(f"  Total interventions: {plan['summary']['total_interventions']}")
    print(f"  KPIs addressed: {plan['summary']['kpis_addressed']}")
    print(f"  Unique remedies: {plan['summary']['unique_remedies']}")


if __name__ == "__main__":
    main()






