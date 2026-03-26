"""
KPI Improvement Estimator.

Estimates expected KPI impact from remedy tags and interventions
using SD-model SRC weights.
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Any
import json

BASE_DIR = Path(__file__).resolve().parent.parent
FRICTION_WEIGHT_PATH = BASE_DIR / "data" / "friction_kpi_weights.json"

# Remedy to KPI impact mapping (based on SD-model SRC weights)
# These are estimated impacts when a remedy is applied
REMEDY_KPI_IMPACTS: Dict[str, Dict[str, float]] = {
    "escrow": {
        "COI": -0.02,  # Slight reduction in cost overrun risk
        "CFA": +0.05,  # Improved cash flow predictability
        "SDI": -0.01,  # Minor schedule improvement
    },
    "late_fee": {
        "COI": -0.01,
        "CFA": +0.03,  # Incentivizes timely payments
        "DF": -0.02,   # Reduces payment disputes
    },
    "certified_payment": {
        "COI": -0.03,
        "CFA": +0.04,  # More predictable payment flow
        "SDI": -0.02,
    },
    "dispute_board": {
        "SDI": -0.05,  # Faster dispute resolution
        "DF": -0.08,   # Significant reduction in dispute frequency
        "COI": -0.01,
    },
    "change_order_process": {
        "COI": -0.04,  # Better cost control
        "SDI": -0.03,  # Faster change order processing
        "DF": -0.02,
    },
    "transparency_reporting": {
        "COI": -0.02,
        "SDI": -0.01,
        "DF": -0.03,   # Reduces information asymmetry disputes
    },
    "fixed_window": {
        "SDI": -0.02,  # Clear deadlines reduce delays
        "DF": -0.01,
    },
    "milestone_payment": {
        "CFA": +0.06,  # Better cash flow management
        "COI": -0.02,
        "SDI": -0.01,
    },
    "retention_release": {
        "CFA": +0.03,  # Earlier release improves cash flow
        "DF": -0.01,
    },
}


def estimate_kpi_impact(remedy_tags: List[str]) -> Dict[str, float]:
    """
    Estimate KPI impact from a list of remedy tags.
    
    Args:
        remedy_tags: List of remedy tag strings
        
    Returns:
        Dictionary mapping KPI codes to estimated impact values
    """
    impacts: Dict[str, float] = {
        "COI": 0.0,
        "SDI": 0.0,
        "CFA": 0.0,
        "DF": 0.0,
    }
    
    for remedy in remedy_tags:
        if remedy in REMEDY_KPI_IMPACTS:
            remedy_impacts = REMEDY_KPI_IMPACTS[remedy]
            for kpi, impact in remedy_impacts.items():
                impacts[kpi] += impact
    
    return impacts


def estimate_intervention_impact(intervention: Dict[str, Any]) -> Dict[str, float]:
    """
    Estimate KPI impact for a single intervention.
    
    Args:
        intervention: Intervention dictionary with remedy_tags
        
    Returns:
        Dictionary mapping KPI codes to estimated impact
    """
    remedy_tags = intervention.get("remedy_tags", [])
    if isinstance(remedy_tags, str):
        remedy_tags = [r.strip() for r in remedy_tags.split(",") if r.strip()]
    
    return estimate_kpi_impact(remedy_tags)


def estimate_plan_impact(interventions: List[Dict[str, Any]]) -> Dict[str, float]:
    """
    Estimate aggregate KPI impact for a full intervention plan.
    
    Args:
        interventions: List of intervention dictionaries
        
    Returns:
        Dictionary mapping KPI codes to total estimated impact
    """
    total_impacts: Dict[str, float] = {
        "COI": 0.0,
        "SDI": 0.0,
        "CFA": 0.0,
        "DF": 0.0,
    }
    
    for intervention in interventions:
        impacts = estimate_intervention_impact(intervention)
        for kpi, impact in impacts.items():
            total_impacts[kpi] += impact
    
    return total_impacts


def main() -> None:
    """Example usage."""
    # Example: Estimate impact of escrow + certified payment
    remedy_tags = ["escrow", "certified_payment"]
    impacts = estimate_kpi_impact(remedy_tags)
    
    print("Estimated KPI impacts:")
    for kpi, impact in impacts.items():
        print(f"  {kpi}: {impact:+.3f}")


if __name__ == "__main__":
    main()






