"""
Clause ranking module based on friction → KPI impact weights.

Ranks clauses by their predicted impact on KPIs using friction tags
and friction-to-KPI weight mappings.
"""

from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Any, Optional
import json

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "contracts" / "processed"
KPI_DEF_PATH = BASE_DIR / "data" / "kpi_definitions.json"
FRICTION_WEIGHT_PATH = BASE_DIR / "data" / "friction_kpi_weights.json"
CLAUSES_PATH = PROCESSED_DIR / "clauses_with_kpis.json"
OUTPUT_PATH = PROCESSED_DIR / "ranked_clauses.json"


def load_enriched_clauses() -> List[Dict[str, Any]]:
    """
    Load enriched clauses from clauses_with_kpis.json.
    Expected keys per clause:
      - id, contract_id, local_id, text
      - frictions: List[str]
      - kpis_impacted: List[str]
      - section_path (optional)
    """
    if not CLAUSES_PATH.exists():
        print(f"Clauses file not found: {CLAUSES_PATH}")
        print("Did you run src/kpi_classifier.py first?")
        return []
    
    try:
        with CLAUSES_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        
        clauses = data.get("clauses", [])
        return clauses
    except json.JSONDecodeError as e:
        print(f"Error parsing clauses file: {e}")
        return []
    except Exception as e:
        print(f"Error loading clauses: {e}")
        return []


def load_friction_weights() -> Dict[str, Dict[str, float]]:
    """
    Load friction → KPI weights from friction_kpi_weights.json.
    """
    if not FRICTION_WEIGHT_PATH.exists():
        print(f"Friction weights file not found: {FRICTION_WEIGHT_PATH}")
        return {}
    
    try:
        with FRICTION_WEIGHT_PATH.open("r", encoding="utf-8") as f:
            weights = json.load(f)
        return weights
    except json.JSONDecodeError as e:
        print(f"Error parsing friction weights file: {e}")
        return {}
    except Exception as e:
        print(f"Error loading friction weights: {e}")
        return {}


def compute_clause_kpi_score(
    clause: Dict[str, Any],
    friction_weights: Dict[str, Dict[str, float]],
    target_kpi: str
) -> float:
    """
    Compute a KPI impact score for a clause.

    Logic:
      - Take clause["frictions"] list.
      - For each friction f, read friction_weights[f].get(target_kpi, 0.0).
      - Sum all weights.
      - If no frictions, score = 0.0.
    
    Args:
        clause: Clause dictionary with 'frictions' field
        friction_weights: Dictionary mapping friction names to KPI weights
        target_kpi: Target KPI code (e.g., "COI", "SDI", "CFA", "DF")
        
    Returns:
        Total KPI impact score (sum of weights from all frictions)
    """
    frictions = clause.get("frictions", [])
    
    if not frictions:
        return 0.0
    
    # Sum weights from all frictions
    score = 0.0
    for friction in frictions:
        if friction in friction_weights:
            kpi_weights = friction_weights[friction]
            score += kpi_weights.get(target_kpi, 0.0)
    
    return score


def rank_clauses(target_kpi: str) -> Dict[str, Any]:
    """
    Rank all clauses by their predicted impact on a given KPI.

    Args:
        target_kpi: One of "COI", "SDI", "CFA", "DF".

    Returns:
        {
          "kpi": target_kpi,
          "ranked": [
            {
              "id": ...,
              "contract_id": ...,
              "local_id": ...,
              "section_path": ...,
              "text": ...,
              "frictions": [...],
              "kpis_impacted": [...],
              "score": <float>
            },
            ...
          ]
        }
    """
    clauses = load_enriched_clauses()
    if not clauses:
        return {"kpi": target_kpi, "ranked": []}
    
    friction_weights = load_friction_weights()
    if not friction_weights:
        return {"kpi": target_kpi, "ranked": []}
    
    # Compute scores for all clauses
    scored_clauses = []
    for clause in clauses:
        score = compute_clause_kpi_score(clause, friction_weights, target_kpi)
        
        # Create ranked entry preserving original keys
        ranked_entry = {
            "id": clause.get("id", ""),
            "contract_id": clause.get("contract_id", ""),
            "local_id": clause.get("local_id", ""),
            "section_path": clause.get("section_path", []),
            "text": clause.get("text", ""),
            "frictions": clause.get("frictions", []),
            "kpis_impacted": clause.get("kpis_impacted", []),
            "score": score
        }
        scored_clauses.append(ranked_entry)
    
    # Sorting rule:
    # For COI, SDI, DF: sort descending (higher score = more risk).
    # For CFA: sort ascending (more negative = better stabilizing effect; higher = worse).
    if target_kpi == "CFA":
        reverse = False  # Ascending: negative scores (good) first
    else:
        reverse = True  # Descending: positive scores (bad) first
    
    scored_clauses.sort(key=lambda x: x["score"], reverse=reverse)
    
    return {
        "kpi": target_kpi,
        "ranked": scored_clauses
    }


def save_all_rankings(kpis: List[str] | None = None) -> Dict[str, Any]:
    """
    Rank clauses for all KPIs and save to OUTPUT_PATH.

    Args:
        kpis: Optional list of KPI codes; defaults to ["COI", "SDI", "CFA", "DF"].

    Returns:
        Dictionary mapping KPI -> ranking result.
    """
    if kpis is None:
        kpis = ["COI", "SDI", "CFA", "DF"]
    
    results = {}
    for kpi in kpis:
        results[kpi] = rank_clauses(kpi)
    
    # Save as:
    # {
    #   "COI": {...},
    #   "SDI": {...},
    #   "CFA": {...},
    #   "DF": {...}
    # }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    return results


def main() -> None:
    print(f"Loading enriched clauses from {CLAUSES_PATH}")
    print(f"Loading friction weights from {FRICTION_WEIGHT_PATH}")
    results = save_all_rankings()
    for kpi, res in results.items():
        ranked = res.get("ranked", [])
        print(f"\nTop 5 clauses impacting {kpi}:")
        for row in ranked[:5]:
            cid = row.get("id")
            score = row.get("score")
            frictions = row.get("frictions", [])
            print(f"  {cid}  score={score:.3f}  frictions={frictions}")
    print(f"\nSaved full rankings to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

