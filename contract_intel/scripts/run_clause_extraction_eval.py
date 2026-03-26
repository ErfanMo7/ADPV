"""
Evaluation script for clause extraction and classification.

Loads ground truth contracts, runs platform extractor (simulated),
and computes evaluation metrics with detailed reporting.
"""

import sys
from pathlib import Path
import json
from typing import Dict

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from contract_intel.clause_extraction import (
    load_predicted_contract_from_json,
    CLAUSE_CATEGORIES,
)
from contract_intel.gt_builder import load_gt_contract_from_file
from contract_intel.clause_rules import assign_categories_to_contract
from contract_intel.evaluation import (
    evaluate_clause_extraction,
    ClauseExtractionMetrics,
)


def format_metrics_table(metrics_by_contract: Dict[str, ClauseExtractionMetrics]) -> str:
    """
    Format metrics as a Markdown table.
    
    Args:
        metrics_by_contract: Dictionary mapping contract_id to metrics
        
    Returns:
        Markdown-formatted table string
    """
    lines = [
        "| Contract | Precision | Recall | F1 | Coverage | Macro-F1 |",
        "|----------|-----------|--------|----|----------|----------|"
    ]
    
    for contract_id, metrics in metrics_by_contract.items():
        lines.append(
            f"| {contract_id} | {metrics.precision:.3f} | {metrics.recall:.3f} | "
            f"{metrics.f1:.3f} | {metrics.clause_coverage:.3f} | {metrics.macro_f1:.3f} |"
        )
    
    return "\n".join(lines)


def format_category_table(metrics_by_contract: Dict[str, ClauseExtractionMetrics]) -> str:
    """
    Format per-category metrics as a Markdown table.
    
    Only includes categories with support (tp + fn > 0) across all contracts.
    
    Args:
        metrics_by_contract: Dictionary mapping contract_id to metrics
        
    Returns:
        Markdown-formatted table string
    """
    # Aggregate per-category metrics across all contracts
    category_totals: Dict[str, Dict[str, float]] = {}
    
    for category in CLAUSE_CATEGORIES:
        category_totals[category] = {
            "tp": 0.0,
            "fp": 0.0,
            "fn": 0.0,
        }
    
    for metrics in metrics_by_contract.values():
        for category in CLAUSE_CATEGORIES:
            if category in metrics.per_category:
                cat_metrics = metrics.per_category[category]
                category_totals[category]["tp"] += cat_metrics["tp"]
                category_totals[category]["fp"] += cat_metrics["fp"]
                category_totals[category]["fn"] += cat_metrics["fn"]
    
    # Compute aggregated metrics - only for categories with support
    lines = [
        "| Category | Precision | Recall | F1 |",
        "|----------|-----------|--------|----|"
    ]
    
    # Only include categories with support (tp + fn > 0)
    supported_categories = [
        cat for cat in CLAUSE_CATEGORIES
        if category_totals[cat]["tp"] + category_totals[cat]["fn"] > 0
    ]
    
    for category in supported_categories:
        totals = category_totals[category]
        tp = totals["tp"]
        fp = totals["fp"]
        fn = totals["fn"]
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        
        lines.append(
            f"| {category} | {precision:.3f} | {recall:.3f} | {f1:.3f} |"
        )
    
    return "\n".join(lines)


def save_results(
    metrics_by_contract: Dict[str, ClauseExtractionMetrics],
    output_dir: str = "results"
) -> None:
    """
    Save evaluation results to JSON and Markdown files.
    
    Args:
        metrics_by_contract: Dictionary mapping contract_id to metrics
        output_dir: Directory to save results
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Save JSON
    json_data = {}
    for contract_id, metrics in metrics_by_contract.items():
        json_data[contract_id] = {
            "precision": metrics.precision,
            "recall": metrics.recall,
            "f1": metrics.f1,
            "clause_coverage": metrics.clause_coverage,
            "macro_f1": metrics.macro_f1,
            "per_category": metrics.per_category,
        }
    
    json_path = output_path / "clause_extraction_metrics.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(json_data, f, indent=2)
    print(f"\n[Saved] JSON results to {json_path}")
    
    # Save Markdown report
    md_lines = [
        "# Clause Extraction & Classification Evaluation Results",
        "",
        "## Overall Metrics by Contract",
        "",
        format_metrics_table(metrics_by_contract),
        "",
        "## Per-Category Metrics (Aggregated)",
        "",
        format_category_table(metrics_by_contract),
        "",
        "## Detailed Per-Contract Category Metrics",
        "",
    ]
    
    for contract_id, metrics in metrics_by_contract.items():
        md_lines.append(f"### {contract_id}")
        md_lines.append("")
        md_lines.append("| Category | Precision | Recall | F1 |")
        md_lines.append("|----------|-----------|--------|----|")
        
        # Only show categories with support (tp + fn > 0)
        for category in CLAUSE_CATEGORIES:
            if category in metrics.per_category:
                cat_metrics = metrics.per_category[category]
                # Only include if category has support
                if cat_metrics["tp"] + cat_metrics["fn"] > 0:
                    md_lines.append(
                        f"| {category} | {cat_metrics['precision']:.3f} | "
                        f"{cat_metrics['recall']:.3f} | {cat_metrics['f1']:.3f} |"
                    )
        
        md_lines.append("")
    
    # Add note about macro-F1
    md_lines.extend([
        "",
        "---",
        "",
        "**Note:** Macro-F1 is computed over categories with non-zero support (tp + fn > 0) ",
        "to avoid penalizing categories that do not occur in a given contract.",
    ])
    
    md_path = output_path / "clause_extraction_metrics.md"
    with md_path.open("w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"[Saved] Markdown report to {md_path}")


def main():
    """Main evaluation script."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Evaluate clause extraction and classification"
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default="data/contracts/processed",
        help="Directory containing predicted clause JSON files"
    )
    parser.add_argument(
        "--raw-dir",
        type=str,
        default="data/contracts/raw",
        help="Directory containing raw text files for GT"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="results",
        help="Directory to save results"
    )
    args = parser.parse_args()
    
    print("=" * 80)
    print("Clause Extraction & Classification Evaluation")
    print("=" * 80)
    print()
    
    # Define contracts to evaluate (all 5 contracts)
    contracts_to_evaluate = [
        {
            "id": "UF-638_SHCC_CM",
            "name": "UF-638 SHCC CM",
            "gt_file": "UF-638_SHCC_CM_signed_contract.txt",
            "pred_file": "UF-638_SHCC_CM_signed_contract_clauses.json",
        },
        {
            "id": "UF-642_GC_Executed-1",
            "name": "UF-642 GC",
            "gt_file": "UF-642_GC_Executed-1.txt",
            "pred_file": "UF-642_GC_Executed-1_clauses.json",
        },
        {
            "id": "UF-638_SHCC_AE",
            "name": "UF-638 AE",
            "gt_file": "UF-638_SHCC_AE_signed_contract-1.txt",
            "pred_file": "UF-638_SHCC_AE_signed_contract-1_clauses.json",
        },
        {
            "id": "UF-638_SHCC_Cx",
            "name": "UF-638 Cx",
            "gt_file": "UF-638_SHCC_Cx_signed_contract-1.txt",
            "pred_file": "UF-638_SHCC_Cx_signed_contract-1_clauses.json",
        },
        {
            "id": "UF-373_DB",
            "name": "UF-373 DB",
            "gt_file": "UF-373_Collection_DB_Services-2.txt",
            "pred_file": "UF-373_Collection_DB_Services-2_clauses.json",
        }
    ]
    
    metrics_by_contract: Dict[str, ClauseExtractionMetrics] = {}
    
    # Load GT and predictions for each contract
    for contract_info in contracts_to_evaluate:
        contract_id = contract_info["id"]
        print(f"Processing {contract_id}...")
        
        # Load Ground Truth from raw text
        gt_path = Path(args.raw_dir) / contract_info["gt_file"]
        print(f"  Loading GT from: {gt_path}")
        try:
            gt_contract = load_gt_contract_from_file(
                str(gt_path),
                contract_id,
                contract_info["name"]
            )
            print(f"    Loaded {len(gt_contract.clauses)} GT clauses")
        except FileNotFoundError as e:
            print(f"    WARNING: {e}")
            print(f"    TODO: Extract raw text from PDF or create {gt_path}")
            print(f"    Skipping {contract_id}...")
            continue
        
        # Load System Predictions from JSON
        pred_path = Path(args.data_dir) / contract_info["pred_file"]
        print(f"  Loading predictions from: {pred_path}")
        try:
            pred_contract = load_predicted_contract_from_json(
                str(pred_path),
                contract_id,
                contract_info["name"]
            )
            print(f"    Loaded {len(pred_contract.clauses)} predicted clauses")
        except FileNotFoundError as e:
            print(f"    ERROR: {e}")
            print(f"    Skipping {contract_id}...")
            continue
        
        # Assign categories to both GT and predictions
        print("  Assigning categories...")
        gt_contract = assign_categories_to_contract(gt_contract)
        pred_contract = assign_categories_to_contract(pred_contract)
        
        # Evaluate
        print("  Computing metrics...")
        metrics = evaluate_clause_extraction(gt_contract, pred_contract)
        metrics_by_contract[contract_id] = metrics
        
        # Print per-contract summary
        print(f"    Precision: {metrics.precision:.3f}")
        print(f"    Recall: {metrics.recall:.3f}")
        print(f"    F1: {metrics.f1:.3f}")
        print(f"    Coverage: {metrics.clause_coverage:.3f}")
        print(f"    Macro-F1: {metrics.macro_f1:.3f}")
        print()
    
    # Print summary tables
    print("=" * 80)
    print("Overall Metrics by Contract")
    print("=" * 80)
    print()
    print(format_metrics_table(metrics_by_contract))
    print()
    
    print("=" * 80)
    print("Per-Category Metrics (Aggregated Across Contracts)")
    print("=" * 80)
    print()
    print(format_category_table(metrics_by_contract))
    print()
    
    # Save results
    save_results(metrics_by_contract, args.output_dir)
    
    print("=" * 80)
    print("Evaluation complete!")
    print("=" * 80)


if __name__ == "__main__":
    main()

