"""
Standards classifier for enriching standard clauses with:
- Clause type classification
- Friction detection
- KPI impact inference
- Remedy tag extraction
"""

from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Any, Optional
import json

from src.kpi_classifier import (
    detect_frictions,
    infer_kpis_from_frictions,
    load_kpi_definitions,
    FRICTION_KEYWORDS,
)
from src.clause_classifier import classify_clause
from src.llm_client import LLMClient

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_STANDARDS_DIR = BASE_DIR / "data" / "standards" / "processed"
ENRICHED_STANDARDS_DIR = BASE_DIR / "data" / "standards" / "enriched"
ENRICHED_STANDARDS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH = ENRICHED_STANDARDS_DIR / "standard_clauses.json"

# Remedy keywords for rule-based extraction
REMEDY_KEYWORDS: Dict[str, List[str]] = {
    "escrow": ["escrow", "escrow account", "escrow payment", "held in trust"],
    "late_fee": ["late fee", "late payment", "interest", "penalty", "finance charge"],
    "certified_payment": ["certified", "certification", "certificate", "certify"],
    "dispute_board": ["dispute board", "dispute resolution board", "adjudication board"],
    "change_order_process": ["change order", "variation order", "modification procedure"],
    "transparency_reporting": ["report", "reporting", "transparency", "disclosure", "audit"],
    "fixed_window": ["days", "within", "timeframe", "deadline", "period"],
    "milestone_payment": ["milestone", "progress payment", "stage payment"],
    "retention_release": ["retention", "withhold", "release of retention"],
}


def extract_remedy_tags_rule_based(text: str, section_path: Optional[List[str]] = None) -> List[str]:
    """
    Extract remedy tags using rule-based keyword matching.
    
    Returns:
        List of remedy tag strings
    """
    text_lower = text.lower()
    section_lower = " ".join(section_path).lower() if section_path else ""
    combined = f"{text_lower} {section_lower}"
    
    remedies = []
    for remedy_tag, keywords in REMEDY_KEYWORDS.items():
        if any(kw in combined for kw in keywords):
            remedies.append(remedy_tag)
    
    return remedies


def extract_remedy_tags_llm(text: str, clause_type: str, llm: Optional[LLMClient] = None) -> List[str]:
    """
    Extract remedy tags using LLM.
    
    Returns:
        List of remedy tag strings
    """
    if llm is None:
        llm = LLMClient()
    
    prompt = f"""Analyze the following contract clause and identify any remedies, mechanisms, or processes that could mitigate project risks or improve contract performance.

Clause Type: {clause_type}
Clause Text:
{text[:1000]}

Identify remedy tags from this list (select all that apply):
- escrow: Payment held in escrow/trust
- late_fee: Late payment penalties or interest
- certified_payment: Payment certification requirements
- dispute_board: Dispute resolution board or panel
- change_order_process: Structured change order procedures
- transparency_reporting: Reporting or transparency requirements
- fixed_window: Fixed time windows or deadlines
- milestone_payment: Milestone-based payment structure
- retention_release: Retention or withholding mechanisms

Return ONLY a JSON array of remedy tag strings, e.g. ["escrow", "late_fee"].
If no remedies are found, return [].
"""
    
    try:
        response = llm.generate(prompt, max_tokens=200)
        
        # Try to extract JSON array
        import re
        json_match = re.search(r'\[.*?\]', response, re.DOTALL)
        if json_match:
            remedies = json.loads(json_match.group(0))
            if isinstance(remedies, list):
                return [str(r) for r in remedies if r in REMEDY_KEYWORDS.keys()]
    except Exception as e:
        print(f"Error extracting remedy tags with LLM: {e}")
    
    return []


def classify_standard_clause(
    clause: Dict[str, Any],
    use_llm: bool = True,
    llm: Optional[LLMClient] = None
) -> Dict[str, Any]:
    """
    Classify a standard clause with type, frictions, KPIs, and remedies.
    
    Args:
        clause: Clause dictionary with 'text', 'section_path', etc.
        use_llm: Whether to use LLM for classification
        llm: Optional LLM client instance
        
    Returns:
        Enriched clause dictionary
    """
    text = clause.get("text", "")
    section_path = clause.get("section_path", [])
    
    if not text:
        return clause
    
    # 1. Classify clause type (reuse existing classifier)
    classification = classify_clause(
        text=text,
        section_path=section_path if section_path else None,
        use_llm=use_llm
    )
    primary_category = classification.get("primary_category", clause.get("clause_type", "Other"))
    
    # 2. Detect frictions (reuse existing logic)
    frictions = detect_frictions(
        text=text,
        section_path=section_path if section_path else None,
        clause_category=primary_category
    )
    
    # 3. Infer KPIs from frictions
    kpi_definitions = load_kpi_definitions()
    friction_to_kpi = {}
    for kpi_def in kpi_definitions:
        friction_mapping = kpi_def.get("friction_mapping", {})
        for friction, weight in friction_mapping.items():
            if friction not in friction_to_kpi:
                friction_to_kpi[friction] = []
            friction_to_kpi[friction].append(kpi_def["code"])
    
    kpis_impacted = infer_kpis_from_frictions(frictions, friction_to_kpi)
    
    # 4. Extract remedy tags
    # Try LLM first, fallback to rule-based
    remedy_tags = []
    if use_llm and llm:
        remedy_tags = extract_remedy_tags_llm(text, primary_category, llm)
    
    if not remedy_tags:
        remedy_tags = extract_remedy_tags_rule_based(text, section_path)
    
    # Build enriched clause
    enriched = {
        **clause,  # Preserve all original fields
        "primary_category": primary_category,
        "secondary_categories": classification.get("secondary_categories", []),
        "metadata": {
            "frictions": frictions,
            "kpis_impacted": kpis_impacted,
            "remedy_tags": remedy_tags
        }
    }
    
    return enriched


def classify_all_standards(use_llm: bool = True) -> None:
    """
    Classify all standard clauses and save enriched version.
    """
    # Load all standard clauses
    aggregate_file = PROCESSED_STANDARDS_DIR / "all_standard_clauses.json"
    
    if not aggregate_file.exists():
        print(f"Standard clauses file not found: {aggregate_file}")
        print("Run standards_loader.py first to process standard documents.")
        return
    
    with aggregate_file.open("r", encoding="utf-8") as f:
        data = json.load(f)
    
    clauses = data.get("clauses", [])
    if not clauses:
        print("No clauses found in standard clauses file.")
        return
    
    print(f"Classifying {len(clauses)} standard clauses...")
    
    # Initialize LLM client if needed
    llm = None
    if use_llm:
        try:
            llm = LLMClient()
        except Exception as e:
            print(f"Warning: LLM not available, using rule-based only: {e}")
            use_llm = False
    
    enriched_clauses = []
    for i, clause in enumerate(clauses):
        if (i + 1) % 10 == 0:
            print(f"  Processed {i + 1}/{len(clauses)}...")
        
        enriched = classify_standard_clause(clause, use_llm=use_llm, llm=llm)
        enriched_clauses.append(enriched)
    
    # Save enriched clauses
    output_data = {
        "total_clauses": len(enriched_clauses),
        "clauses": enriched_clauses
    }
    
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Saved {len(enriched_clauses)} enriched clauses to {OUTPUT_PATH}")
    
    # Print statistics
    remedy_counts = {}
    for clause in enriched_clauses:
        remedies = clause.get("metadata", {}).get("remedy_tags", [])
        for remedy in remedies:
            remedy_counts[remedy] = remedy_counts.get(remedy, 0) + 1
    
    if remedy_counts:
        print("\nRemedy tag distribution:")
        for remedy, count in sorted(remedy_counts.items(), key=lambda x: -x[1]):
            print(f"  {remedy}: {count}")


def main() -> None:
    """Main entry point."""
    classify_all_standards(use_llm=True)


if __name__ == "__main__":
    main()






