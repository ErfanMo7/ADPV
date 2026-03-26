"""
KPI and friction classifier for contract clauses.

Classifies clauses by detecting frictions (Payment Friction, Governance Rigidity, etc.)
and inferring impacted KPIs based on friction-to-KPI mappings.
"""

from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Any, Optional
import json
import re

from .clause_classifier import classify_clause

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "contracts" / "processed"
KPI_DEF_PATH = BASE_DIR / "data" / "kpi_definitions.json"
OUTPUT_PATH = PROCESSED_DIR / "clauses_with_kpis.json"

# Friction keyword heuristics for rule-based classification
FRICTION_KEYWORDS: Dict[str, List[str]] = {
    "Payment Friction": [
        "payment", "invoice", "pay application", "pay app", "retention", "withhold",
        "cash flow", "remit", "milestone payment", "late payment", "interest",
        "finance charge", "progress payment"
    ],
    "Governance Rigidity": [
        "approval", "governance", "authority", "board", "committee",
        "change order", "variation", "amendment", "approval process",
        "procedure", "escalation procedure", "delegation"
    ],
    "Dispute Latency": [
        "dispute", "claim", "arbitration", "mediation", "litigation",
        "adjudication", "dispute resolution", "notice of dispute",
        "conciliation", "amicable settlement"
    ],
    "Information Opacity": [
        "reporting", "progress report", "record", "documentation",
        "document submission", "data", "information", "transparency",
        "audit", "access to information", "notice", "communication"
    ]
}


def load_clauses() -> List[Dict[str, Any]]:
    """
    Load clauses from data/contracts/processed/all_clauses.json.
    
    Expected format:
    {
        "clauses": [
            {
                "id": "...",
                "contract_id": "...",
                "local_id": "...",
                "clause_type": "...",
                "text": "..."
            },
            ...
        ]
    }
    
    Returns:
        List of clause dictionaries, or empty list if file missing/malformed
    """
    clauses_file = PROCESSED_DIR / "all_clauses.json"
    
    if not clauses_file.exists():
        print(f"Clauses file not found: {clauses_file}")
        print("Did you run src/data_loader.py first?")
        return []
    
    try:
        with clauses_file.open("r", encoding="utf-8") as f:
            data = json.load(f)
        
        clauses = data.get("clauses", [])
        
        # Validate clauses have required fields
        valid_clauses = []
        for clause in clauses:
            if not isinstance(clause, dict):
                continue
            if not clause.get("text") or not clause.get("id"):
                continue  # Skip clauses without text or ID
            valid_clauses.append(clause)
        
        return valid_clauses
    except json.JSONDecodeError as e:
        print(f"Error parsing clauses file: {e}")
        return []
    except Exception as e:
        print(f"Error loading clauses: {e}")
        return []


def load_kpi_definitions() -> List[Dict[str, Any]]:
    """
    Load KPI definitions and friction mappings from data/kpi_definitions.json.
    
    Returns:
        List of KPI definition dictionaries, or empty list if file missing
    """
    if not KPI_DEF_PATH.exists():
        print(f"KPI definitions file not found: {KPI_DEF_PATH}")
        return []
    
    try:
        with KPI_DEF_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error parsing KPI definitions file: {e}")
        return []
    except Exception as e:
        print(f"Error loading KPI definitions: {e}")
        return []


def build_friction_to_kpi_map(kpi_defs: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    """
    Build a mapping: friction name -> list of KPI codes (or names).
    
    Example:
    {
        "Payment Friction": ["COI", "SDI", "CFA"],
        ...
    }
    
    Args:
        kpi_defs: List of KPI definition dictionaries
        
    Returns:
        Dictionary mapping friction names to lists of KPI codes
    """
    friction_to_kpi: Dict[str, List[str]] = {}
    
    for kpi_def in kpi_defs:
        kpi_code = kpi_def.get("code") or kpi_def.get("kpi", "")
        frictions = kpi_def.get("frictions", [])
        
        for friction in frictions:
            if friction not in friction_to_kpi:
                friction_to_kpi[friction] = []
            friction_to_kpi[friction].append(kpi_code)
    
    return friction_to_kpi


def detect_frictions(
    text: str,
    section_path: Optional[List[str]] = None,
    clause_category: Optional[str] = None
) -> List[str]:
    """
    Detect which friction categories are relevant to a clause based on keyword search,
    section context, and clause category.
    
    Args:
        text: Clause text
        section_path: Optional list of section headings
        clause_category: Optional primary clause category (from LLM classification)
        
    Returns:
        List of friction names (e.g., ["Payment Friction", "Governance Rigidity"])
        
    TODO: Replace with LLM-based semantic classification for better accuracy.
    TODO: Add confidence scores instead of simple presence/absence.
    TODO: Calibrate categories and prompts based on manual gold labels.
    """
    if not text:
        return []
    
    text_lower = text.lower()
    section_lower = " ".join(section_path).lower() if section_path else ""
    combined_context = f"{text_lower} {section_lower}"
    
    detected_frictions = []
    
    # Payment Friction: Conservative assignment
    # Only if: clause_category == "Payment" OR (section mentions PAYMENT/PRICE AND keyword match AND not pure schedule)
    if clause_category == "Payment":
        detected_frictions.append("Payment Friction")
    elif ("payment" in section_lower or "price" in section_lower) and not ("time for completion" in section_lower or "schedule" in section_lower.lower()):
        # Check keywords
        payment_keywords = ["payment", "invoice", "pay application", "retention", "withhold",
                          "cash flow", "remit", "milestone payment", "late payment", "interest",
                          "finance charge", "progress payment"]
        if any(kw in combined_context for kw in payment_keywords):
            detected_frictions.append("Payment Friction")
    else:
        # Fallback: keyword match only (for backward compatibility)
        payment_keywords = ["payment", "invoice", "pay application", "retention", "withhold",
                          "cash flow", "remit", "milestone payment", "late payment", "interest",
                          "finance charge", "progress payment"]
        if any(kw in combined_context for kw in payment_keywords):
            detected_frictions.append("Payment Friction")
    
    # Dispute Latency: Boost if clause_category == "Disputes/Claims"
    if clause_category == "Disputes/Claims":
        detected_frictions.append("Dispute Latency")
    else:
        dispute_keywords = ["dispute", "claim", "arbitration", "mediation", "litigation",
                           "adjudication", "dispute resolution", "notice of dispute",
                           "conciliation", "amicable settlement"]
        if any(kw in combined_context for kw in dispute_keywords):
            detected_frictions.append("Dispute Latency")
    
    # Governance Rigidity: Boost if clause_category == "Governance/Approvals"
    if clause_category == "Governance/Approvals":
        detected_frictions.append("Governance Rigidity")
    else:
        governance_keywords = ["approval", "governance", "authority", "board", "committee",
                              "change order", "variation", "amendment", "approval process",
                              "procedure", "escalation procedure", "delegation"]
        if any(kw in combined_context for kw in governance_keywords):
            detected_frictions.append("Governance Rigidity")
    
    # Information Opacity: Boost if clause_category == "Information/Reporting"
    if clause_category == "Information/Reporting":
        detected_frictions.append("Information Opacity")
    else:
        info_keywords = ["reporting", "progress report", "record", "documentation",
                        "document submission", "data", "information", "transparency",
                        "audit", "access to information", "notice", "communication"]
        if any(kw in combined_context for kw in info_keywords):
            detected_frictions.append("Information Opacity")
    
    return list(set(detected_frictions))  # Remove duplicates


def infer_kpis_from_frictions(
    frictions: List[str],
    friction_to_kpi: Dict[str, List[str]]
) -> List[str]:
    """
    Infer impacted KPIs based on detected frictions and the friction->KPI mapping.
    
    Args:
        frictions: List of detected friction names
        friction_to_kpi: Mapping from friction names to KPI codes
        
    Returns:
        List of unique KPI codes impacted by the frictions
    """
    kpi_set = set()
    
    for friction in frictions:
        kpis = friction_to_kpi.get(friction, [])
        kpi_set.update(kpis)
    
    return sorted(list(kpi_set))  # Return sorted list for consistency


def classify_clauses() -> Dict[str, Any]:
    """
    Load clauses and KPI definitions, classify each clause by frictions and KPIs,
    and return a dict ready to be saved as JSON.
    
    Returns:
        Dictionary with "clauses" (enriched) and "stats" keys
    """
    # Load data
    clauses = load_clauses()
    if not clauses:
        return {"clauses": [], "stats": {"total_clauses": 0, "with_frictions": 0, "with_kpis": 0}}
    
    kpi_defs = load_kpi_definitions()
    if not kpi_defs:
        print("Warning: No KPI definitions loaded. KPIs will be empty.")
        friction_to_kpi = {}
    else:
        friction_to_kpi = build_friction_to_kpi_map(kpi_defs)
    
    # Classify each clause
    enriched_clauses = []
    with_frictions_count = 0
    with_kpis_count = 0
    
    for clause in clauses:
        text = clause.get("text", "")
        section_path = clause.get("section_path", [])
        
        if not text:
            # Preserve clause but mark as unclassified
            enriched_clause = {
                **clause,  # Preserve all original keys including section_path
                "frictions": [],
                "kpis_impacted": [],
                "primary_category": "Other",
                "secondary_categories": []
            }
            enriched_clauses.append(enriched_clause)
            continue
        
        # Classify clause using LLM (with fallback)
        classification = classify_clause(
            text=text,
            section_path=section_path if section_path else None,
            use_llm=True  # Will fallback automatically if LLM unavailable
        )
        primary_category = classification.get("primary_category", "Other")
        secondary_categories = classification.get("secondary_categories", [])
        
        # Detect frictions using text, section_path, and clause category
        frictions = detect_frictions(
            text=text,
            section_path=section_path if section_path else None,
            clause_category=primary_category
        )
        
        # Infer KPIs from frictions
        kpis = infer_kpis_from_frictions(frictions, friction_to_kpi)
        
        # Create enriched clause
        enriched_clause = {
            **clause,  # Preserve all original keys including section_path
            "primary_category": primary_category,
            "secondary_categories": secondary_categories,
            "frictions": frictions,
            "kpis_impacted": kpis
        }
        enriched_clauses.append(enriched_clause)
        
        # Update stats
        if frictions:
            with_frictions_count += 1
        if kpis:
            with_kpis_count += 1
    
    stats = {
        "total_clauses": len(clauses),
        "with_frictions": with_frictions_count,
        "with_kpis": with_kpis_count
    }
    
    return {
        "clauses": enriched_clauses,
        "stats": stats
    }


def save_classification(result: Dict[str, Any]) -> None:
    """
    Save classification result to OUTPUT_PATH (clauses_with_kpis.json).
    
    Args:
        result: Dictionary with "clauses" and "stats" keys
    """
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)


def main() -> None:
    """
    Main entrypoint: classify clauses and save results.
    """
    print(f"Loading clauses from {PROCESSED_DIR / 'all_clauses.json'}")
    print(f"Loading KPI definitions from {KPI_DEF_PATH}")
    print()
    
    result = classify_clauses()
    clauses = result.get("clauses", [])
    stats = result.get("stats", {})
    
    print(f"Classified {len(clauses)} clauses.")
    print(f"Stats: {stats}")
    print()
    
    # Print some additional breakdown
    if clauses:
        friction_counts: Dict[str, int] = {}
        kpi_counts: Dict[str, int] = {}
        
        for clause in clauses:
            for friction in clause.get("frictions", []):
                friction_counts[friction] = friction_counts.get(friction, 0) + 1
            for kpi in clause.get("kpis_impacted", []):
                kpi_counts[kpi] = kpi_counts.get(kpi, 0) + 1
        
        if friction_counts:
            print("Friction distribution:")
            for friction, count in sorted(friction_counts.items(), key=lambda x: -x[1]):
                print(f"  {friction}: {count}")
            print()
        
        if kpi_counts:
            print("KPI distribution:")
            for kpi, count in sorted(kpi_counts.items(), key=lambda x: -x[1]):
                print(f"  {kpi}: {count}")
            print()
    
    save_classification(result)
    print(f"Saved enriched clauses with KPI/friction tags to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

