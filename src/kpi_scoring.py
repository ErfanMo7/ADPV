"""
KPI Improvement Calculation Module.

Provides functions for computing per-KPI and overall project improvements
using normalized formulas with proper capping and weighting.
"""

from typing import Dict


def compute_kpi_improvements(
    kpi_impact_shares: Dict[str, float],
    severity: float,
    clause_id: str = ""
) -> Dict[str, float]:
    """
    Compute per-KPI improvements using the normalized formula:
    
    improvement_k = (kpi_impact_share_k / 100) * normalized_severity * remedy_effectiveness
    
    Returns improvements as percentages, capped at 5% per KPI.
    
    Args:
        kpi_impact_shares: Dict mapping KPI codes to their impact percentages (e.g., {"COI": 0.6} means 0.6%)
        severity: Raw severity score (will be normalized to [0,1])
        clause_id: Optional clause ID for logging
        
    Returns:
        Dict mapping KPI codes to improvement percentages (e.g., {"COI": 0.3} means 0.3%)
    """
    remedy_effectiveness = 1.0
    
    # DEBUG: Log raw inputs (only if clause_id is provided)
    if clause_id:
        print(f"[DEBUG_KPI_IMPROVEMENTS] Clause {clause_id}:")
        print(f"  rawKpiImpactShares: {kpi_impact_shares}")
        print(f"  severityRaw: {severity}")
    
    # Normalize severity to [0,1]
    # severity_score_0_1 from frontend is already in [0,1], so don't divide by 100
    # If severity > 1, assume it's a percentage (0-100) and normalize
    if severity > 1.0:
        normalized_severity = min(severity / 100.0, 1.0)
    else:
        # severity is already in [0,1] range from frontend
        normalized_severity = max(0.0, min(severity, 1.0))
    
    if clause_id:
        print(f"  normalizedSeverity: {normalized_severity}")
    
    improvements: Dict[str, float] = {}
    
    for kpi in ["COI", "SDI", "CFA", "DF"]:
        raw_impact = kpi_impact_shares.get(kpi, 0.0)
        
        # Handle edge cases: if severity is 0 or share is 0, improvement is 0
        if normalized_severity == 0.0 or raw_impact == 0.0:
            improvements[kpi] = 0.0
            continue
        
        # Determine if raw_impact is already a fraction or a percentage
        # Frontend sends kpiImpactShare in percentage form (0.6 = 0.6%)
        # If values are very small (< 0.01), they might be fractions already
        # If values are >= 0.01, treat as percentages
        if raw_impact < 0.01:
            # Very small values are likely already fractions (e.g., 0.006 = 0.6%)
            share_fraction = raw_impact
        else:
            # Larger values are percentages (e.g., 0.6 = 0.6%), convert to fraction
            share_fraction = raw_impact / 100.0
        
        # Calculate improvement as fraction
        improvement_fraction = share_fraction * normalized_severity * remedy_effectiveness
        
        # DEBUG: Log calculation steps (only if clause_id is provided)
        if clause_id:
            print(f"[DEBUG_KPI_IMPROVEMENTS_STEP] {kpi}:")
            print(f"  raw_impact: {raw_impact}")
            print(f"  share_fraction: {share_fraction}")
            print(f"  normalized_severity: {normalized_severity}")
            print(f"  improvement_fraction: {improvement_fraction}")
        
        # Convert to percentage for capping
        improvement_percent = improvement_fraction * 100.0
        
        # Cap at 5% per KPI
        improvement_percent = min(improvement_percent, 5.0)
        
        # Convert to decimal form for frontend (frontend multiplies by 100 for display)
        # e.g., 0.38% → 0.0038 (so frontend can do 0.0038 * 100 = 0.38%)
        improvement_decimal = improvement_percent / 100.0
        
        improvements[kpi] = improvement_decimal
    
    # DEBUG: Log final results (only if clause_id is provided)
    if clause_id:
        print(f"[DEBUG_KPI_IMPROVEMENTS_RESULT] Clause {clause_id}:")
        print(f"  perKpiImprovementFinal: {improvements}")
        print(f"  perKpiImprovementPercentages: {[(k, v*100) for k, v in improvements.items()]}")
    
    return improvements


def compute_overall_improvement(per_kpi_improvements: Dict[str, float]) -> float:
    """
    Compute weighted overall project improvement.
    
    Args:
        per_kpi_improvements: Dict mapping KPI codes to improvement decimals (e.g., {"COI": 0.0038} means 0.38% when *100)
        
    Returns:
        Overall project improvement as a decimal (e.g., 0.0019 means 0.19% when multiplied by 100)
        This matches frontend expectation where values are multiplied by 100 for display.
    """
    kpi_weights = {"COI": 0.35, "SDI": 0.30, "CFA": 0.20, "DF": 0.15}
    
    # Calculate weighted sum (per_kpi_improvements are in decimal form, e.g., 0.0038 = 0.38%)
    # We calculate directly with decimals, result will also be in decimal form
    overall_decimal = (
        (per_kpi_improvements.get("COI", 0.0) or 0.0) * kpi_weights["COI"] +
        (per_kpi_improvements.get("SDI", 0.0) or 0.0) * kpi_weights["SDI"] +
        (per_kpi_improvements.get("CFA", 0.0) or 0.0) * kpi_weights["CFA"] +
        (per_kpi_improvements.get("DF", 0.0) or 0.0) * kpi_weights["DF"]
    )
    
    # Round to 4 decimal places to preserve precision
    return round(overall_decimal, 4)

