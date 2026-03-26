"""
Comprehensive validator for all clause-level KPI improvement calculations.

This script validates that all clause improvement numbers are:
- Mathematically correct
- Internally consistent
- Within expected ranges
- Satisfy zero-case invariants

Run with: python scripts/validate_all_scores.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add src to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.kpi_scoring import compute_kpi_improvements, compute_overall_improvement
from src.clause_importance import load_contract_clauses, compute_clause_importance
from src.api.server import _get_available_contracts

# Constants
KPI_WEIGHTS = {"COI": 0.35, "SDI": 0.30, "CFA": 0.20, "DF": 0.15}
KPIS = ["COI", "SDI", "CFA", "DF"]
EPS = 1e-6
MAX_CAP = 0.05  # 5% in decimal form
REMEDY_EFFECTIVENESS = 1.0

# Paths
DATA_DIR = BASE_DIR / "data" / "contracts" / "processed"
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def nearly_equal(a: float, b: float, eps: float = EPS) -> bool:
    """Check if two floats are nearly equal within tolerance."""
    return abs(a - b) <= eps


def load_all_clauses_with_importance() -> List[Dict[str, Any]]:
    """
    Load all clauses from all contracts and compute their importance scores.
    
    Returns a list of clause records with:
    - clauseId, contractId
    - kpi_contributions (from importance calculation)
    - category, kpis
    """
    all_clauses = []
    contract_ids = _get_available_contracts()
    
    print(f"Loading clauses from {len(contract_ids)} contracts...")
    
    for contract_id in contract_ids:
        try:
            clauses = load_contract_clauses(contract_id, DATA_DIR)
            if not clauses:
                continue
            
            # Compute importance scores (this also computes kpi_contributions)
            clauses_with_importance = compute_clause_importance(clauses)
            
            for clause in clauses_with_importance:
                # Extract KPI contributions in percentage form
                kpi_contributions = clause.get("_kpi_contributions", {})
                kpi_impact_percent = {}
                for kpi in KPIS:
                    if kpi in kpi_contributions:
                        # contribution_percent is already in percentage form (0.6 = 0.6%)
                        kpi_impact_percent[kpi] = kpi_contributions[kpi].get("contribution_percent", 0.0)
                    else:
                        kpi_impact_percent[kpi] = 0.0
                
                all_clauses.append({
                    "clauseId": clause.get("id") or clause.get("clause_id", ""),
                    "contractId": contract_id,
                    "category": clause.get("_computed_category") or clause.get("category", "other"),
                    "kpis": clause.get("_computed_kpis", []),
                    "kpiImpactPercent": kpi_impact_percent,
                    "importance_percent": clause.get("importance_percent", 0.0),
                    "kpi_contributions": kpi_contributions,
                })
        except Exception as e:
            print(f"Error loading contract {contract_id}: {e}")
            continue
    
    return all_clauses


def validate_clause(
    clause: Dict[str, Any],
    severity: float = 0.5  # Default severity for testing
) -> List[str]:
    """
    Validate a single clause's improvement calculations.
    
    Args:
        clause: Clause record with kpiImpactPercent
        severity: Severity score (0-1) to use for validation
        
    Returns:
        List of error messages (empty if validation passes)
    """
    errors = []
    clause_id = f"{clause['contractId']}/{clause['clauseId']}"
    
    kpi_impact_percent = clause["kpiImpactPercent"]
    
    # Convert percentages to fractions for validation
    shares_fraction: Dict[str, float] = {
        kpi: kpi_impact_percent.get(kpi, 0.0) / 100.0
        for kpi in KPIS
    }
    
    # Range checks: severity
    if severity < -EPS or severity > 1.0 + EPS:
        errors.append(f"{clause_id}: severity out of range: {severity}")
    
    # Range checks: shares
    for kpi in KPIS:
        share = shares_fraction[kpi]
        if share < -EPS or share > 1.0 + EPS:
            errors.append(f"{clause_id}: share({kpi}) out of range: {share}")
    
    # Compute improvements using the actual scoring function
    # Pass empty clause_id to suppress debug logging
    computed_impr = compute_kpi_improvements(
        kpi_impact_percent,
        severity,
        clause_id=""  # Suppress debug logging for batch validation
    )
    
    # Range checks: improvements (non-negativity and cap)
    for kpi in KPIS:
        v = computed_impr.get(kpi, 0.0)
        if v < -EPS:
            errors.append(f"{clause_id}: improvement({kpi}) negative: {v}")
        if v > MAX_CAP + EPS:
            errors.append(f"{clause_id}: improvement({kpi}) over cap ({MAX_CAP}): {v}")
    
    # Formula check: improvement ≈ share * severity * remedy_effectiveness
    for kpi in KPIS:
        share = shares_fraction[kpi]
        expected_fraction = share * severity * REMEDY_EFFECTIVENESS
        
        # Convert expected to decimal form (matching what compute_kpi_improvements returns)
        expected_percent = expected_fraction * 100.0
        expected_percent = min(expected_percent, 5.0)  # Apply cap
        expected_decimal = expected_percent / 100.0
        
        actual = computed_impr.get(kpi, 0.0)
        
        if not nearly_equal(actual, expected_decimal):
            errors.append(
                f"{clause_id}: formula mismatch for {kpi}. "
                f"expected={expected_decimal:.6f}, got={actual:.6f}, "
                f"diff={abs(actual - expected_decimal):.6f}"
            )
    
    # Overall consistency check
    computed_overall = compute_overall_improvement(computed_impr)
    
    expected_overall_raw = (
        computed_impr.get("COI", 0.0) * KPI_WEIGHTS["COI"] +
        computed_impr.get("SDI", 0.0) * KPI_WEIGHTS["SDI"] +
        computed_impr.get("CFA", 0.0) * KPI_WEIGHTS["CFA"] +
        computed_impr.get("DF", 0.0) * KPI_WEIGHTS["DF"]
    )
    
    # Round expected to match compute_overall_improvement (rounds to 4 decimal places)
    expected_overall = round(expected_overall_raw, 4)
    
    if not nearly_equal(computed_overall, expected_overall):
        errors.append(
            f"{clause_id}: overall mismatch. "
            f"expected={expected_overall:.6f}, got={computed_overall:.6f}, "
            f"diff={abs(computed_overall - expected_overall):.6f}"
        )
    
    # Zero-case invariants
    all_shares_zero = all(shares_fraction[kpi] == 0.0 for kpi in KPIS)
    all_impr_zero = all(nearly_equal(computed_impr.get(kpi, 0.0), 0.0) for kpi in KPIS)
    some_share_positive = any(shares_fraction[kpi] > 0.0 for kpi in KPIS)
    
    if (all_shares_zero or severity == 0.0) and not all_impr_zero:
        errors.append(
            f"{clause_id}: should have zero improvements (shares or severity zero) "
            f"but got: {computed_impr}"
        )
    
    if severity > 0.0 and some_share_positive and all_impr_zero:
        errors.append(
            f"{clause_id}: severity>0 and some share>0 but all improvements are zero. "
            f"severity={severity}, shares={shares_fraction}"
        )
    
    return errors


def validate_all_clauses(severity: float = 0.5) -> tuple[int, List[str]]:
    """
    Validate all clauses with a given severity.
    
    Args:
        severity: Severity score to use for all clauses (default 0.5)
        
    Returns:
        Tuple of (total_clauses, list_of_errors)
    """
    clauses = load_all_clauses_with_importance()
    total = len(clauses)
    all_errors = []
    
    print(f"\nValidating {total} clauses with severity={severity}...")
    
    for clause in clauses:
        errors = validate_clause(clause, severity)
        all_errors.extend(errors)
    
    return total, all_errors


def main():
    """Main validation function."""
    print("=" * 80)
    print("KPI Improvement Calculation Validator")
    print("=" * 80)
    
    # Validate with default severity (0.5)
    total, errors = validate_all_clauses(severity=0.5)
    
    # Also validate with severity=0 and severity=1 to check edge cases
    print("\nValidating edge cases (severity=0)...")
    _, errors_zero = validate_all_clauses(severity=0.0)
    errors.extend(errors_zero)
    
    print("Validating edge cases (severity=1)...")
    _, errors_one = validate_all_clauses(severity=1.0)
    errors.extend(errors_one)
    
    # Print summary
    print("\n" + "=" * 80)
    if len(errors) == 0:
        print(f"✅ Validation PASSED for {total} clauses")
        print("All clause improvement calculations are mathematically correct and internally consistent.")
    else:
        print(f"❌ Validation FAILED with {len(errors)} issues out of {total} clauses")
        print("\nFirst 50 errors:")
        for i, error in enumerate(errors[:50], 1):
            print(f"  {i}. {error}")
        if len(errors) > 50:
            print(f"\n... and {len(errors) - 50} more errors")
    
    # Save full error log
    error_log_path = RESULTS_DIR / "validation_errors.log"
    if errors:
        with error_log_path.open("w", encoding="utf-8") as f:
            f.write(f"Validation Errors ({len(errors)} total)\n")
            f.write("=" * 80 + "\n\n")
            for error in errors:
                f.write(error + "\n")
        print(f"\nFull error log saved to: {error_log_path}")
    else:
        # Create empty success file
        with error_log_path.open("w", encoding="utf-8") as f:
            f.write("Validation passed - no errors found.\n")
    
    # Generate summary statistics
    summary_path = RESULTS_DIR / "validation_summary.json"
    summary = {
        "total_clauses": total,
        "total_errors": len(errors),
        "validation_passed": len(errors) == 0,
        "error_count_by_type": {}
    }
    
    # Categorize errors
    for error in errors:
        if "out of range" in error:
            error_type = "range_violation"
        elif "formula mismatch" in error:
            error_type = "formula_error"
        elif "overall mismatch" in error:
            error_type = "overall_consistency_error"
        elif "zero" in error.lower():
            error_type = "zero_case_violation"
        else:
            error_type = "other"
        
        summary["error_count_by_type"][error_type] = \
            summary["error_count_by_type"].get(error_type, 0) + 1
    
    with summary_path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    
    print(f"Summary saved to: {summary_path}")
    print("=" * 80)
    
    # Exit with error code if validation failed
    sys.exit(0 if len(errors) == 0 else 1)


if __name__ == "__main__":
    main()

