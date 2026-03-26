"""
Generate scatter plot: Importance vs Messiness for clause categories.

Messiness = 1 - F1 (higher messiness = lower performance)
Importance = custom scale based on KPI framework
"""

import json
import sys
from pathlib import Path

try:
    import matplotlib.pyplot as plt
except ImportError:
    print("ERROR: matplotlib required. Install with: pip install matplotlib")
    sys.exit(1)


def load_metrics_from_json(json_path: str) -> dict:
    """Load metrics from JSON and compute aggregated F1 scores."""
    with open(json_path, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    
    # Aggregate across all contracts
    category_stats = {}
    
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
    f1_by_cat = {}
    
    for category in sorted(category_stats.keys()):
        stats = category_stats[category]
        tp = stats["tp"]
        fp = stats["fp"]
        fn = stats["fn"]
        
        # Only include categories with support (tp + fn > 0)
        if tp + fn > 0:
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
            f1_by_cat[category] = f1
    
    return f1_by_cat


def generate_scatter_plot(
    metrics_path: str = "results/clause_extraction_metrics.json",
    output_path: str = "results/importance_vs_messiness_scatter.png"
):
    """
    Generate scatter plot showing Importance vs Messiness for each clause category.
    
    Args:
        metrics_path: Path to clause_extraction_metrics.json
        output_path: Path to save the scatter plot image
    """
    # Load F1 scores from JSON
    f1_by_cat = load_metrics_from_json(metrics_path)
    
    # Importance scale (custom based on KPI framework)
    importance_map = {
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
    
    # Get categories, messiness, and importance
    cats = list(f1_by_cat.keys())
    messiness = [1 - f1_by_cat[c] for c in cats]
    importance = [importance_map.get(c, 1) for c in cats]
    
    # Create scatter plot
    plt.figure(figsize=(12, 8))
    
    # Scatter plot
    plt.scatter(messiness, importance, s=150, alpha=0.7, edgecolors='black', linewidth=1.5, zorder=3)
    
    # Smart label positioning to avoid overlap
    # Use different offsets based on position to spread labels out
    offsets = {
        'payment': (0.02, 0.15),
        'schedule': (0.02, -0.15),
        'change_orders': (-0.02, 0.15),
        'notices': (0.02, 0.15),
        'submittals_approvals': (-0.02, -0.15),
        'risk_allocation': (-0.02, 0.15),
        'disputes_claims': (0.02, -0.15),
        'termination': (-0.02, -0.15),
        'general_conditions': (-0.02, 0.15),
        'other': (0.02, -0.15),
    }
    
    # Label each point with smart positioning
    for x, y, label in zip(messiness, importance, cats):
        # Get offset for this label, or use default
        offset_x, offset_y = offsets.get(label, (0.02, 0.08))
        
        # Adjust offset based on position to avoid boundaries
        if x + offset_x < 0:
            offset_x = 0.02
        if x + offset_x > max(messiness) + 0.1:
            offset_x = -0.02
        if y + offset_y < 0.5:
            offset_y = 0.15
        if y + offset_y > 5.5:
            offset_y = -0.15
        
        plt.text(
            x + offset_x, 
            y + offset_y, 
            label, 
            fontsize=10, 
            ha='left' if offset_x > 0 else 'right',
            va='bottom' if offset_y > 0 else 'top',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8, edgecolor='gray', linewidth=0.5),
            zorder=4
        )
    
    # Optional quadrant lines
    plt.axvline(x=0.4, linestyle="--", linewidth=1, color='gray', alpha=0.5, label='Messiness threshold (0.4)')
    plt.axhline(y=3.5, linestyle="--", linewidth=1, color='gray', alpha=0.5, label='Importance threshold (3.5)')
    
    plt.xlabel("Messiness (1 − F1)", fontsize=12, fontweight="bold")
    plt.ylabel("Importance (1–5)", fontsize=12, fontweight="bold")
    plt.title("Clause Categories by Importance and Messiness", fontsize=14, fontweight="bold", pad=15)
    
    # Add grid for better readability
    plt.grid(True, alpha=0.3, linestyle=':', linewidth=0.5)
    
    # Set axis limits with more padding for labels
    plt.xlim(-0.05, max(messiness) + 0.25)
    plt.ylim(0.3, 5.7)
    
    # Add legend for threshold lines
    plt.legend(loc='upper right', fontsize=9)
    
    plt.tight_layout()
    
    # Save figure
    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    print(f"✓ Scatter plot saved to {output_path}")
    
    # Print summary
    print("\n" + "=" * 80)
    print("Category Summary: Importance × Messiness (Scatter Plot)")
    print("=" * 80)
    print(f"{'Category':<25} {'Importance':<12} {'F1':<8} {'Messiness':<12}")
    print("-" * 80)
    for cat, imp, f1, mess in zip(cats, importance, [f1_by_cat[c] for c in cats], messiness):
        print(f"{cat:<25} {imp:<12} {f1:<8.3f} {mess:<12.3f}")
    
    plt.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate Importance vs Messiness scatter plot")
    parser.add_argument(
        "--metrics",
        type=str,
        default="results/clause_extraction_metrics.json",
        help="Path to clause_extraction_metrics.json"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="results/importance_vs_messiness_scatter.png",
        help="Path to save scatter plot image"
    )
    args = parser.parse_args()
    
    generate_scatter_plot(args.metrics, args.output)

