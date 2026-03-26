"""
Standard Routing Table

Maps (contract_type, clause_category) to specific standard files.
This ensures the correct AIA/UF standards are loaded for each clause type.
"""

STANDARD_ROUTING = {
    "GC": {
        "payment": ["gc_a201_payment.md"],
        "notices": ["gc_a201_notices.md"],
        "schedule": ["gc_a201_schedule.md"],
        "change_orders": ["gc_a201_change_orders.md"],
        "risk_allocation": ["gc_a201_risk_allocation.md"],
        "disputes_claims": ["gc_a201_disputes.md"],
        "termination": ["gc_a201_termination.md"],
    },
    "CM": {
        "payment": ["cm_a201_payment.md"],
        "notices": ["cm_a201_notices.md"],
        "schedule": ["cm_a201_schedule.md"],
        "change_orders": ["cm_a201_change_orders.md"],
        "risk_allocation": ["cm_a201_risk_allocation.md"],
        "disputes_claims": ["cm_a201_disputes.md"],
    },
    "AE": {
        # AIA B101 §§11, 9, 1.3
        "payment": ["ae_b101_payment.md"],
        "notices": ["ae_b101_notices.md"],
        "termination": ["ae_b101_termination.md"],
        "submittals_approvals": ["ae_b101_submittals.md"],
    },
    "Cx": {
        # AIA C203
        "payment": ["cx_c203_payment.md"],
        "responsibilities": ["cx_c203_responsibilities.md"],
        "notices": ["cx_c203_notices.md"],
    },
    "DB": {
        # AIA A141 + A201
        "payment": ["db_a141_a201_payment.md"],
        "schedule": ["db_a201_schedule.md"],
        "notices": ["db_a201_notices.md"],
        "change_orders": ["db_a201_change_orders.md"],
    }
}


def get_standard_files(contract_type: str, category: str) -> list[str]:
    """
    Get list of standard files for a given contract type and clause category.
    
    Args:
        contract_type: "GC" | "CM" | "AE" | "Cx" | "DB"
        category: Clause category (e.g., "payment", "schedule")
        
    Returns:
        List of filenames to load
    """
    files = STANDARD_ROUTING.get(contract_type, {}).get(category, [])
    
    if not files:
        # Fallback: return all standard files for the contract type
        all_files = STANDARD_ROUTING.get(contract_type, {})
        files = [f for lst in all_files.values() for f in lst]
        # Remove duplicates while preserving order
        seen = set()
        files = [f for f in files if f not in seen and not seen.add(f)]
    
    return files






