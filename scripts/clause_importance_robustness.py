"""
Robustness test for clause importance rankings.

Tests how stable clause rankings are when KPI weights are varied.
This validates that the importance scoring method is robust to reasonable
variations in KPI weight assumptions.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.clause_importance import (
    compute_clause_importance,
    load_contract_clauses,
    CATEGORY_IMPORTANCE,
    CATEGORY_KPIS,
    KPI_WEIGHTS,
)

# Baseline KPI weights (from the literature-based decision)
BASELINE_KPI_WEIGHTS = {
    "COI": 0.35,
    "SDI": 0.30,
    "CFA": 0.20,
    "DF": 0.15,
}

# Different KPI weight scenarios to test
KPI_WEIGHT_SCENARIOS = {
    "baseline": BASELINE_KPI_WEIGHTS,
    "more_schedule": {
        "COI": 0.30,
        "SDI": 0.35,
        "CFA": 0.20,
        "DF": 0.15,
    },
    "more_cashflow": {
        "COI": 0.30,
        "SDI": 0.25,
        "CFA": 0.30,
        "DF": 0.15,
    },
    "more_disputes": {
        "COI": 0.30,
        "SDI": 0.25,
        "CFA": 0.20,
        "DF": 0.25,
    },
    "equal_weights": {
        "COI": 0.25,
        "SDI": 0.25,
        "CFA": 0.25,
        "DF": 0.25,
    },
}

# Contract IDs to test (matching the evaluation script)
CONTRACT_IDS = [
    "UF-638_SHCC_CM",
    "UF-642_GC_Executed-1",
    "UF-638_SHCC_AE",
    "UF-638_SHCC_Cx",
    "UF-373_Collection_DB_Services-2",  # Actual contract ID from filename
]


def top_k_ids(clauses: List[Dict], k: int = 10) -> List[str]:
    """Extract top K clause IDs from ranked clauses."""
    ids = []
    for i, clause in enumerate(clauses[:k]):
        # Try multiple ID fields
        clause_id = (
            clause.get("id") or 
            clause.get("clause_id") or
            clause.get("local_id") or
            f"clause_{i}"
        )
        # If we have contract_id and local_id, combine them for uniqueness
        if clause.get("contract_id") and clause.get("local_id") and not clause.get("id"):
            clause_id = f"{clause.get('contract_id')}__{clause.get('local_id')}__{i}"
        ids.append(str(clause_id))
    return ids


def jaccard(a: List[str], b: List[str]) -> float:
    """Compute Jaccard similarity between two lists."""
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 1.0
    intersection = len(sa & sb)
    union = len(sa | sb)
    return intersection / union if union > 0 else 0.0


def spearman_rank_correlation(ids1: List[str], ids2: List[str]) -> float:
    """
    Compute Spearman rank correlation between two rankings.
    
    Returns correlation coefficient (-1 to 1), where 1 = perfect agreement.
    """
    # Create rank dictionaries
    rank1 = {id: i for i, id in enumerate(ids1)}
    rank2 = {id: i for i, id in enumerate(ids2)}
    
    # Get common items
    common = set(ids1) & set(ids2)
    if len(common) < 2:
        return 0.0
    
    # Compute ranks for common items
    ranks1 = [rank1[id] for id in common]
    ranks2 = [rank2[id] for id in common]
    
    # Compute Spearman correlation
    n = len(common)
    mean1 = sum(ranks1) / n
    mean2 = sum(ranks2) / n
    
    numerator = sum((r1 - mean1) * (r2 - mean2) for r1, r2 in zip(ranks1, ranks2))
    sum_sq1 = sum((r1 - mean1) ** 2 for r1 in ranks1)
    sum_sq2 = sum((r2 - mean2) ** 2 for r2 in ranks2)
    
    if sum_sq1 == 0 or sum_sq2 == 0:
        return 0.0
    
    correlation = numerator / ((sum_sq1 * sum_sq2) ** 0.5)
    return correlation


def run_robustness_for_contract(
    contract_id: str, 
    data_dir: Path,
    k: int = 10
) -> Dict[str, any]:
    """
    Run robustness test for a single contract.
    
    Args:
        contract_id: Contract identifier
        data_dir: Directory containing clause JSON files
        k: Number of top clauses to compare
        
    Returns:
        Dictionary with test results
    """
    print(f"\n{'='*80}")
    print(f"Robustness test for contract: {contract_id}")
    print(f"{'='*80}")
    
    try:
        # Load clauses
        clauses = load_contract_clauses(contract_id, data_dir)
        print(f"Loaded {len(clauses)} clauses")
    except FileNotFoundError as e:
        print(f"[WARN] File not found for {contract_id}: {e}")
        return {}
    
    if len(clauses) < k:
        print(f"[WARN] Contract has only {len(clauses)} clauses, less than k={k}")
        k = len(clauses)
    
    rankings: Dict[str, List[Dict]] = {}
    topk_ids: Dict[str, List[str]] = {}
    
    # Compute rankings for each scenario
    for scenario_name, kpi_weights in KPI_WEIGHT_SCENARIOS.items():
        # Make a fresh copy so we don't mutate original list across scenarios
        clauses_copy = [dict(c) for c in clauses]
        
        # Compute importance with custom weights
        ranked = compute_clause_importance(clauses_copy, kpi_weights=kpi_weights)
        rankings[scenario_name] = ranked
        topk_ids[scenario_name] = top_k_ids(ranked, k=k)
    
    # Compare each scenario to baseline
    baseline_top = topk_ids["baseline"]
    print(f"\nBaseline top-{k} clause IDs:")
    for i, clause_id in enumerate(baseline_top[:5], 1):
        print(f"  {i}. {clause_id}")
    if len(baseline_top) > 5:
        print(f"  ... ({len(baseline_top) - 5} more)")
    
    results = {
        "contract_id": contract_id,
        "total_clauses": len(clauses),
        "k": k,
        "scenarios": {}
    }
    
    print(f"\n{'Scenario':<20} {'Overlap':<15} {'Jaccard':<12} {'Spearman':<12}")
    print("-" * 80)
    
    for scenario_name, ids in topk_ids.items():
        if scenario_name == "baseline":
            continue
        
        overlap_count = len(set(baseline_top) & set(ids))
        jac = jaccard(baseline_top, ids)
        
        # Compute Spearman correlation for full ranking (all clauses)
        baseline_all_ids = top_k_ids(rankings["baseline"], k=len(clauses))
        variant_all_ids = top_k_ids(rankings[scenario_name], k=len(clauses))
        spearman = spearman_rank_correlation(baseline_all_ids, variant_all_ids)
        
        print(
            f"{scenario_name:<20} {overlap_count}/{k:<14} {jac:.3f}        {spearman:.3f}"
        )
        
        results["scenarios"][scenario_name] = {
            "overlap_count": overlap_count,
            "overlap_fraction": overlap_count / k,
            "jaccard": jac,
            "spearman": spearman,
        }
    
    return results


def main():
    """Run robustness tests for all contracts."""
    data_dir = Path(__file__).resolve().parent.parent / "data" / "contracts" / "processed"
    
    print("=" * 80)
    print("Clause Importance Robustness Test")
    print("=" * 80)
    print(f"\nTesting {len(CONTRACT_IDS)} contracts with {len(KPI_WEIGHT_SCENARIOS)} KPI weight scenarios")
    print(f"\nScenarios:")
    for name, weights in KPI_WEIGHT_SCENARIOS.items():
        print(f"  {name}: {weights}")
    
    all_results = {}
    
    for contract_id in CONTRACT_IDS:
        results = run_robustness_for_contract(contract_id, data_dir, k=10)
        if results:
            all_results[contract_id] = results
    
    # Summary statistics
    print(f"\n{'='*80}")
    print("Summary Statistics")
    print(f"{'='*80}")
    
    if not all_results:
        print("No results to summarize.")
        return
    
    # Aggregate across contracts
    scenario_stats = {}
    for scenario_name in KPI_WEIGHT_SCENARIOS.keys():
        if scenario_name == "baseline":
            continue
        scenario_stats[scenario_name] = {
            "jaccard_scores": [],
            "spearman_scores": [],
            "overlap_fractions": [],
        }
    
    for contract_id, results in all_results.items():
        for scenario_name, stats in results.get("scenarios", {}).items():
            scenario_stats[scenario_name]["jaccard_scores"].append(stats["jaccard"])
            scenario_stats[scenario_name]["spearman_scores"].append(stats["spearman"])
            scenario_stats[scenario_name]["overlap_fractions"].append(stats["overlap_fraction"])
    
    print(f"\n{'Scenario':<20} {'Avg Jaccard':<15} {'Avg Spearman':<15} {'Avg Overlap':<15}")
    print("-" * 80)
    
    for scenario_name, stats in scenario_stats.items():
        avg_jaccard = sum(stats["jaccard_scores"]) / len(stats["jaccard_scores"]) if stats["jaccard_scores"] else 0.0
        avg_spearman = sum(stats["spearman_scores"]) / len(stats["spearman_scores"]) if stats["spearman_scores"] else 0.0
        avg_overlap = sum(stats["overlap_fractions"]) / len(stats["overlap_fractions"]) if stats["overlap_fractions"] else 0.0
        
        print(
            f"{scenario_name:<20} {avg_jaccard:.3f}          {avg_spearman:.3f}          {avg_overlap:.1%}"
        )
    
    # Save results to JSON
    output_file = Path(__file__).resolve().parent.parent / "results" / "clause_importance_robustness.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with output_file.open("w", encoding="utf-8") as f:
        json.dump({
            "scenarios": KPI_WEIGHT_SCENARIOS,
            "results": all_results,
            "summary": {
                scenario_name: {
                    "avg_jaccard": sum(stats["jaccard_scores"]) / len(stats["jaccard_scores"]) if stats["jaccard_scores"] else 0.0,
                    "avg_spearman": sum(stats["spearman_scores"]) / len(stats["spearman_scores"]) if stats["spearman_scores"] else 0.0,
                    "avg_overlap": sum(stats["overlap_fractions"]) / len(stats["overlap_fractions"]) if stats["overlap_fractions"] else 0.0,
                }
                for scenario_name, stats in scenario_stats.items()
            }
        }, f, indent=2)
    
    print(f"\n✓ Results saved to {output_file}")


if __name__ == "__main__":
    main()

