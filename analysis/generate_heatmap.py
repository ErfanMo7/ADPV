"""
Generate 2D heat map: Importance × Messiness for clause categories.

Messiness = 1 - F1 (higher messiness = lower performance)
Importance = custom scale based on KPI framework
"""

import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    import matplotlib.pyplot as plt
    import seaborn as sns
    import numpy as np
except ImportError:
    print("ERROR: matplotlib and seaborn required. Install with: pip install matplotlib seaborn")
    sys.exit(1)


def load_metrics(json_path: str) -> dict:
    """Load metrics from JSON file."""
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def generate_heatmap(metrics_path: str = "results/clause_extraction_metrics.json", 
                     output_path: str = "results/clause_importance_messiness_heatmap.png"):
    """
    Generate 2D heat map showing Importance vs Messiness for each clause category.
    
    Args:
        metrics_path: Path to clause_extraction_metrics.json
        output_path: Path to save the heat map image
    """
    # Load metrics
    metrics = load_metrics(metrics_path)
    
    # Get aggregated per-category metrics
    # The JSON structure has per-contract metrics, we need to aggregate
    category_stats = {}
    
    # Aggregate across all contracts
    for contract_id, contract_metrics in metrics.items():
        if "per_category" in contract_metrics:
            for category, cat_metrics in contract_metrics["per_category"].items():
                if category not in category_stats:
                    category_stats[category] = {
                        "tp": 0.0,
                        "fp": 0.0,
                        "fn": 0.0,
                    }
                category_stats[category]["tp"] += cat_metrics.get("tp", 0.0)
                category_stats[category]["fp"] += cat_metrics.get("fp", 0.0)
                category_stats[category]["fn"] += cat_metrics.get("fn", 0.0)
    
    # Compute F1 for each category
    categories = []
    f1_scores = []
    
    for category in sorted(category_stats.keys()):
        stats = category_stats[category]
        tp = stats["tp"]
        fp = stats["fp"]
        fn = stats["fn"]
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        
        # Only include categories with support (tp + fn > 0)
        if tp + fn > 0:
            categories.append(category)
            f1_scores.append(f1)
    
    # Messiness = 1 - F1 (higher messiness = lower performance)
    messiness = [1 - f for f in f1_scores]
    
    # Importance scale (custom based on KPI framework)
    importance_map = {
        "payment": 5,
        "notices": 4,
        "schedule": 4,
        "change_orders": 4,
        "submittals_approvals": 3,
        "risk_allocation": 3,
        "disputes_claims": 3,
        "termination": 2,
        "general_conditions": 2,
        "other": 1,
    }
    
    importance = [importance_map.get(cat, 1) for cat in categories]
    
    # Create heat map matrix
    # Rows: [Importance, Messiness]
    # Columns: Categories
    heat_matrix = np.array([importance, messiness])
    
    # Set up the plot
    plt.figure(figsize=(14, 6))
    
    # Create heat map
    sns.heatmap(
        heat_matrix,
        annot=True,
        fmt=".2f",
        cmap="RdYlGn_r",  # Red-Yellow-Green reversed (red = high messiness/importance)
        xticklabels=categories,
        yticklabels=["Importance", "Messiness"],
        cbar=True,
        cbar_kws={"label": "Value"},
        linewidths=0.5,
        linecolor="gray",
    )
    
    plt.title("Clause Category Heat Map: Importance vs Messiness", fontsize=16, fontweight="bold", pad=20)
    plt.xlabel("Clause Category", fontsize=12, fontweight="bold")
    plt.ylabel("Metric", fontsize=12, fontweight="bold")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    
    # Save figure
    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    print(f"✓ Heat map saved to {output_path}")
    
    # Also print summary
    print("\n" + "=" * 80)
    print("Category Summary: Importance × Messiness")
    print("=" * 80)
    print(f"{'Category':<25} {'Importance':<12} {'F1':<8} {'Messiness':<12}")
    print("-" * 80)
    for cat, imp, f1, mess in zip(categories, importance, f1_scores, messiness):
        print(f"{cat:<25} {imp:<12} {f1:<8.3f} {mess:<12.3f}")
    
    # Close figure to avoid display issues
    plt.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate Importance × Messiness heat map")
    parser.add_argument(
        "--metrics",
        type=str,
        default="results/clause_extraction_metrics.json",
        help="Path to clause_extraction_metrics.json"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="results/clause_importance_messiness_heatmap.png",
        help="Path to save heat map image"
    )
    args = parser.parse_args()
    
    generate_heatmap(args.metrics, args.output)

