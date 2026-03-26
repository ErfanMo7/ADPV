"""
Clause Importance Engine - Computes principled importance scores for clauses.

Based on:
- Category importance (1-5 scale)
- Category → KPI mapping (COI, SDI, CFA, DF)
- Normalized impact on project success
"""

from typing import List, Dict, Any, Optional
from pathlib import Path
import json

# Category importance (1-5 scale)
CATEGORY_IMPORTANCE = {
    "payment": 5,
    "schedule": 4,
    "change_orders": 4,
    "notices": 4,
    "submittals_approvals": 3,
    "risk_allocation": 3,
    "disputes_claims": 3,
    "termination": 2,
    "general_conditions": 2,
    "other": 1,
}

# KPI weights in overall project success
KPI_WEIGHTS = {
    "COI": 0.35,  # Cost Overrun Index
    "SDI": 0.30,  # Schedule Delay Index
    "CFA": 0.20,  # Cash Flow Adequacy
    "DF": 0.15,   # Dispute Frequency
}

# Mapping from category to KPIs
CATEGORY_KPIS = {
    "payment": ["COI", "SDI", "CFA"],
    "schedule": ["SDI", "COI"],
    "change_orders": ["COI", "SDI", "DF"],
    "notices": ["SDI", "DF"],
    "submittals_approvals": ["SDI"],
    "risk_allocation": ["COI", "DF"],
    "disputes_claims": ["DF"],
    "termination": ["COI", "DF"],
    "general_conditions": ["COI"],
    "other": [],
}


def get_clause_kpis(clause: Dict[str, Any]) -> List[str]:
    """
    Get KPIs for a clause.
    
    Priority:
    1. Use clause['kpis'] if present
    2. Use clause['kpis_impacted'] if present
    3. Infer from category using CATEGORY_KPIS mapping
    
    Args:
        clause: Clause dictionary
        
    Returns:
        List of KPI codes (COI, SDI, CFA, DF)
    """
    # Try explicit kpis field
    if "kpis" in clause and clause["kpis"]:
        return clause["kpis"]
    
    # Try kpis_impacted field (from existing enriched clauses)
    if "kpis_impacted" in clause and clause["kpis_impacted"]:
        return clause["kpis_impacted"]
    
    # Infer from category
    category = clause.get("category") or clause.get("primary_category", "other")
    return CATEGORY_KPIS.get(category, [])


def get_clause_category(clause: Dict[str, Any]) -> str:
    """
    Get category for a clause.
    
    Tries multiple field names to find category.
    Normalizes category names to match our standard categories.
    
    Args:
        clause: Clause dictionary
        
    Returns:
        Category string (defaults to "other")
    """
    category = (
        clause.get("category") or
        clause.get("primary_category") or
        clause.get("clause_type") or
        "other"
    )
    
    # Normalize category names
    category_lower = category.lower()
    
    # Map common variations to standard categories
    category_mapping = {
        "payment": "payment",
        "schedule": "schedule",
        "schedule/time": "schedule",
        "schedule time": "schedule",
        "change_orders": "change_orders",
        "change order": "change_orders",
        "change orders": "change_orders",
        "notices": "notices",
        "notice": "notices",
        "submittals_approvals": "submittals_approvals",
        "submittals": "submittals_approvals",
        "approvals": "submittals_approvals",
        "risk_allocation": "risk_allocation",
        "risk": "risk_allocation",
        "disputes_claims": "disputes_claims",
        "disputes/claims": "disputes_claims",
        "disputes": "disputes_claims",
        "claims": "disputes_claims",
        "termination": "termination",
        "general_conditions": "general_conditions",
        "governance/approvals": "general_conditions",
        "governance": "general_conditions",
        "information/reporting": "submittals_approvals",  # Information/Reporting maps to submittals/approvals
        "information reporting": "submittals_approvals",
        "information": "submittals_approvals",
        "reporting": "submittals_approvals",
    }
    
    # Try exact match first
    if category in CATEGORY_IMPORTANCE:
        return category
    
    # Try normalized match
    normalized = category_mapping.get(category_lower)
    if normalized:
        return normalized
    
    # If it's "unknown" or empty, try to infer from text/context
    if category_lower in ("unknown", "other", ""):
        # Could add text-based inference here if needed
        return "other"
    
    return "other"


def compute_clause_importance(
    clauses: List[Dict[str, Any]], 
    kpi_weights: Optional[Dict[str, float]] = None
) -> List[Dict[str, Any]]:
    """
    Compute importance scores for all clauses.
    
    For each clause:
      1) Get its category importance (1–5)
      2) Get its KPI list (from clause['kpis'] if available, else inferred from category)
      3) Compute a raw score:
           raw_j = category_importance * sum(kpi_weights[k] for k in clause_kpis)
      4) Normalize raw scores across clauses to derive fractional contributions.
    
    Args:
        clauses: List of clause dictionaries
        kpi_weights: Optional custom KPI weights dict. If None, uses default KPI_WEIGHTS.
        
    Returns:
        List of clauses with added importance fields:
        - raw_importance: Raw importance score
        - importance_score: Same as raw_importance (for consistency)
        - importance_fraction: Normalized fraction (0-1)
        - importance_percent: Percentage contribution (0-100)
    """
    # Use provided weights or default
    if kpi_weights is None:
        kpi_weights = KPI_WEIGHTS
    
    raw_scores = []
    
    for clause in clauses:
        category = get_clause_category(clause)
        cat_imp = CATEGORY_IMPORTANCE.get(category, 1)
        
        clause_kpis = get_clause_kpis(clause)
        
        # Sum of KPI weights for this clause
        kpi_weight_sum = sum(kpi_weights.get(k, 0.0) for k in clause_kpis)
        
        # Raw importance = category importance * KPI weight sum
        raw = cat_imp * kpi_weight_sum
        
        # Compute confidence score
        # Priority: 1) explicit confidence field, 2) classification confidence, 3) extraction confidence
        # 4) default based on data quality (more nuanced)
        confidence = clause.get("confidence")
        if confidence is None:
            confidence = clause.get("classification_confidence")
        if confidence is None:
            confidence = clause.get("extraction_confidence")
        if confidence is None:
            # Default confidence based on data quality:
            # - Has explicit KPIs AND category: 0.85
            # - Has explicit KPIs only: 0.75
            # - Has category (not "other"): 0.65
            # - Has inferred KPIs from category: 0.60
            # - Otherwise: 0.50
            has_explicit_kpis = bool(clause.get("kpis") or clause.get("kpis_impacted"))
            has_good_category = category and category != "other" and category != "unknown"
            has_inferred_kpis = bool(clause_kpis)
            
            if has_explicit_kpis and has_good_category:
                confidence = 0.85
            elif has_explicit_kpis:
                confidence = 0.75
            elif has_good_category:
                confidence = 0.65
            elif has_inferred_kpis:
                confidence = 0.60
            else:
                confidence = 0.50
        
        raw_scores.append(raw)
        clause["raw_importance"] = raw
        clause["_computed_category"] = category
        clause["_computed_kpis"] = clause_kpis
        clause["_computed_confidence"] = float(confidence)
        clause["_computed_kpi_weight_sum"] = kpi_weight_sum  # Store for debugging
    
    # Normalize scores
    total_raw = sum(raw_scores) or 1.0  # Avoid division by zero
    
    for clause, raw in zip(clauses, raw_scores):
        clause["importance_score"] = raw
        clause["importance_fraction"] = raw / total_raw
        clause["importance_percent"] = clause["importance_fraction"] * 100.0
        
        # Store per-KPI contribution for this clause
        clause_kpis = clause.get("_computed_kpis", [])
        clause_category = clause.get("_computed_category", "other")
        clause_cat_imp = CATEGORY_IMPORTANCE.get(clause_category, 1)
        kpi_contributions = {}
        for kpi in clause_kpis:
            kpi_weight = kpi_weights.get(kpi, 0.0)
            # Contribution of this KPI to this clause's total importance
            kpi_contribution = (clause_cat_imp * kpi_weight) / total_raw if total_raw > 0 else 0.0
            kpi_contributions[kpi] = {
                "weight": kpi_weight,
                "contribution": kpi_contribution,
                "contribution_percent": kpi_contribution * 100.0
            }
        clause["_kpi_contributions"] = kpi_contributions
    
    # Sort clauses by importance descending
    clauses.sort(key=lambda c: c.get("importance_score", 0.0), reverse=True)
    
    return clauses


def load_contract_clauses(contract_id: str, data_dir: Path) -> List[Dict[str, Any]]:
    """
    Load clauses for a specific contract.
    
    Priority:
    1. Try clauses_with_kpis.json (enriched data with KPIs, categories, confidence)
    2. Try individual contract files
    
    Args:
        contract_id: Contract identifier (e.g., "UF-638_SHCC_CM")
        data_dir: Directory containing clause JSON files
        
    Returns:
        List of clause dictionaries
        
    Raises:
        FileNotFoundError: If no matching file found
    """
    # First, try to load from enriched clauses_with_kpis.json
    enriched_file = data_dir / "clauses_with_kpis.json"
    if enriched_file.exists():
        try:
            with enriched_file.open("r", encoding="utf-8") as f:
                enriched_data = json.load(f)
            
            enriched_clauses = enriched_data.get("clauses", [])
            # Filter clauses for this contract
            contract_clauses = [
                c for c in enriched_clauses 
                if c.get("contract_id") == contract_id
            ]
            
            if contract_clauses:
                # Also try to load confidence from standards_mappings.json
                mappings_file = data_dir / "standards_mappings.json"
                if mappings_file.exists():
                    try:
                        with mappings_file.open("r", encoding="utf-8") as f:
                            mappings_data = json.load(f)
                        
                        mappings = mappings_data.get("mappings", {})
                        # Add confidence from mappings to clauses
                        for clause in contract_clauses:
                            clause_id = clause.get("id")
                            if clause_id in mappings:
                                mapping = mappings[clause_id]
                                # Use confidence from mapping if available
                                if "confidence" in mapping and clause.get("confidence") is None:
                                    clause["confidence"] = mapping["confidence"]
                    except Exception:
                        pass  # Ignore mapping errors
                
                return contract_clauses
        except Exception:
            pass  # Fall back to individual files
    
    # Fallback: Try individual contract files
    possible_files = [
        data_dir / f"{contract_id}_clauses.json",
        data_dir / f"{contract_id}_signed_contract_clauses.json",
        data_dir / f"{contract_id}_signed_contract-1_clauses.json",
    ]
    
    # Also try with different contract ID formats
    if "_" in contract_id:
        base_id = contract_id.replace("_", "-")
        possible_files.extend([
            data_dir / f"{base_id}_clauses.json",
            data_dir / f"{base_id}_signed_contract_clauses.json",
        ])
    
    for file_path in possible_files:
        if file_path.exists():
            with file_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Handle different JSON structures
            if "clauses" in data:
                return data["clauses"]
            elif isinstance(data, list):
                return data
            else:
                return []
    
    raise FileNotFoundError(
        f"Clause file not found for contract {contract_id}. "
        f"Tried: enriched clauses_with_kpis.json and {[str(f) for f in possible_files]}"
    )


def compute_contract_importance_summary(
    clauses: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Compute summary statistics for a contract's clause importance.
    
    Args:
        clauses: List of clauses with importance scores
        
    Returns:
        Dictionary with summary statistics
    """
    if not clauses:
        return {
            "total_clauses": 0,
            "top_5_share": 0.0,
            "top_10_share": 0.0,
            "top_category": "N/A",
        }
    
    # Top N shares
    top_5_share = sum(c.get("importance_fraction", 0.0) for c in clauses[:5])
    top_10_share = sum(c.get("importance_fraction", 0.0) for c in clauses[:10])
    
    # Most common category
    category_counts = {}
    for clause in clauses:
        cat = get_clause_category(clause)
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    top_category = max(category_counts.items(), key=lambda x: x[1])[0] if category_counts else "N/A"
    
    return {
        "total_clauses": len(clauses),
        "top_5_share": top_5_share,
        "top_10_share": top_10_share,
        "top_category": top_category,
    }

