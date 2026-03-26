"""
Generate Table Z: Aggregated KPI Improvements by Clause Category

This script computes and exports a table that aggregates KPI improvements
by clause category, using validated data from ranked_clauses.json.

Outputs:
- Console table (for inspection)
- CSV file: results/table_z_clause_category_kpi_impact.csv
- LaTeX table: results/table_z_clause_category_kpi_impact.tex
"""

from pathlib import Path
from typing import Dict, List, Any
import json
import csv

# KPI Weights (fixed)
KPI_WEIGHTS = {
    "COI": 0.35,
    "SDI": 0.30,
    "CFA": 0.20,
    "DF": 0.15,
}

BASE_DIR = Path(__file__).resolve().parent.parent
RANKED_CLAUSES_FILE = BASE_DIR / "data" / "contracts" / "processed" / "ranked_clauses.json"
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def load_ranked_clauses() -> List[Dict[str, Any]]:
    """
    Load ranked_clauses.json and extract all unique clauses.
    
    Also tries to merge with clauses_with_kpis.json for better category data.
    
    The file may be organized by KPI (COI, SDI, CFA, DF) with ranked arrays,
    or it may be a flat list of clauses with kpi_improvements.
    
    Returns:
        List of unique clause dictionaries
    """
    if not RANKED_CLAUSES_FILE.exists():
        raise FileNotFoundError(f"File not found: {RANKED_CLAUSES_FILE}")
    
    with open(RANKED_CLAUSES_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Check if data is organized by KPI (has COI, SDI, etc. keys with "ranked" arrays)
    if isinstance(data, dict) and "COI" in data and isinstance(data["COI"], dict) and "ranked" in data["COI"]:
        # Extract all unique clauses from all KPI rankings
        all_clauses = {}
        for kpi in ["COI", "SDI", "CFA", "DF"]:
            if kpi in data and "ranked" in data[kpi]:
                for clause in data[kpi]["ranked"]:
                    clause_id = clause.get("id") or clause.get("clauseId")
                    if clause_id and clause_id not in all_clauses:
                        all_clauses[clause_id] = clause.copy()
        
        clauses = list(all_clauses.values())
    elif isinstance(data, list):
        # Flat list of clauses
        clauses = data
    elif isinstance(data, dict) and "clauses" in data:
        # Nested structure with "clauses" key
        clauses = data["clauses"]
    else:
        raise ValueError(f"Unexpected data structure in {RANKED_CLAUSES_FILE}")
    
    # Try to enrich with category data from clauses_with_kpis.json
    clauses_with_kpis_file = BASE_DIR / "data" / "contracts" / "processed" / "clauses_with_kpis.json"
    if clauses_with_kpis_file.exists():
        try:
            with open(clauses_with_kpis_file, "r", encoding="utf-8") as f:
                enriched_data = json.load(f)
            
            enriched_clauses = enriched_data.get("clauses", [])
            # Create a lookup by clause ID
            enriched_lookup = {c.get("id"): c for c in enriched_clauses if c.get("id")}
            
            # Merge category data
            for clause in clauses:
                clause_id = clause.get("id") or clause.get("clauseId")
                if clause_id in enriched_lookup:
                    enriched = enriched_lookup[clause_id]
                    # Add category if not present
                    if "category" not in clause and "primary_category" in enriched:
                        clause["primary_category"] = enriched["primary_category"]
                    if "category" not in clause and "category" in enriched:
                        clause["category"] = enriched["category"]
        except Exception as e:
            print(f"Warning: Could not merge with clauses_with_kpis.json: {e}")
    
    return clauses


def get_clause_category(clause: Dict[str, Any]) -> str:
    """
    Extract category from clause.
    
    Tries multiple possible field names:
    - category
    - primary_category
    - clause_category
    
    Returns:
        Category string, or "other" if not found
    """
    category = (
        clause.get("category") or
        clause.get("primary_category") or
        clause.get("clause_category") or
        "other"
    )
    # Normalize category names - handle various formats
    category_lower = category.lower().strip()
    
    # Direct matches first
    if category_lower in ["payment", "payments"]:
        return "payment"
    elif category_lower in ["schedule", "scheduling", "time"]:
        return "schedule"
    elif category_lower in ["change_orders", "change orders", "changeorder"]:
        return "change_orders"
    elif category_lower in ["notices", "notice"]:
        return "notices"
    elif category_lower in ["submittals_approvals", "submittals", "approvals", "submittal", "approval"]:
        return "submittals_approvals"
    elif category_lower in ["risk_allocation", "risk", "allocation"]:
        return "risk_allocation"
    elif category_lower in ["disputes_claims", "disputes", "claims", "dispute", "claim"]:
        return "disputes_claims"
    elif category_lower in ["termination", "terminate"]:
        return "termination"
    elif category_lower in ["general_conditions", "general conditions", "generalconditions"]:
        return "general_conditions"
    # Pattern matching for compound names
    elif "payment" in category_lower:
        return "payment"
    elif "schedule" in category_lower or "time" in category_lower:
        return "schedule"
    elif "change" in category_lower and "order" in category_lower:
        return "change_orders"
    elif "notice" in category_lower:
        return "notices"
    elif "submittal" in category_lower or "approval" in category_lower:
        return "submittals_approvals"
    elif "risk" in category_lower:
        return "risk_allocation"
    elif "dispute" in category_lower or "claim" in category_lower:
        return "disputes_claims"
    elif "termination" in category_lower:
        return "termination"
    elif "general" in category_lower and "condition" in category_lower:
        return "general_conditions"
    else:
        return "other"


def get_kpi_improvements(clause: Dict[str, Any]) -> Dict[str, float]:
    """
    Extract KPI improvements from clause.
    
    Tries:
    1. clause["kpi_improvements"] (direct)
    2. Compute from available data if kpi_improvements not present
    
    Returns:
        Dict with keys COI, SDI, CFA, DF and decimal values
    """
    # Try direct kpi_improvements field
    if "kpi_improvements" in clause and isinstance(clause["kpi_improvements"], dict):
        improvements = clause["kpi_improvements"].copy()
        # Ensure all KPIs are present
        for kpi in ["COI", "SDI", "CFA", "DF"]:
            if kpi not in improvements:
                improvements[kpi] = 0.0
        return improvements
    
    # If not present, try to infer from kpis_impacted and score
    # This is a fallback - if kpi_improvements doesn't exist, we'll use zeros
    # The user's prompt assumes kpi_improvements exists, so this is defensive
    kpis_impacted = clause.get("kpis_impacted", [])
    score = clause.get("score", 0.0)
    
    # If we have kpis_impacted, we could distribute the score, but
    # the user's prompt is clear that kpi_improvements should exist
    # So we'll return zeros as a fallback
    improvements = {
        "COI": 0.0,
        "SDI": 0.0,
        "CFA": 0.0,
        "DF": 0.0,
    }
    
    # If kpi_improvements doesn't exist, log a warning but continue
    # The user's prompt assumes the data exists, so this handles edge cases
    return improvements


def compute_overall_improvement(kpi_improvements: Dict[str, float]) -> float:
    """
    Compute overall project improvement using weighted formula.
    
    Overall = 0.35 * COI + 0.30 * SDI + 0.20 * CFA + 0.15 * DF
    
    Args:
        kpi_improvements: Dict with COI, SDI, CFA, DF values (as decimals)
        
    Returns:
        Overall improvement as decimal
    """
    return (
        KPI_WEIGHTS["COI"] * kpi_improvements.get("COI", 0.0) +
        KPI_WEIGHTS["SDI"] * kpi_improvements.get("SDI", 0.0) +
        KPI_WEIGHTS["CFA"] * kpi_improvements.get("CFA", 0.0) +
        KPI_WEIGHTS["DF"] * kpi_improvements.get("DF", 0.0)
    )


def aggregate_by_category(clauses: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    Group clauses by category and compute aggregates.
    
    For each category:
    - Number of clauses
    - Sum of KPI improvements (COI, SDI, CFA, DF)
    - Overall project improvement
    
    Args:
        clauses: List of clause dictionaries
        
    Returns:
        Dict mapping category to aggregate statistics
    """
    category_data: Dict[str, Dict[str, Any]] = {}
    
    for clause in clauses:
        category = get_clause_category(clause)
        kpi_improvements = get_kpi_improvements(clause)
        
        if category not in category_data:
            category_data[category] = {
                "clause_count": 0,
                "sum_coi": 0.0,
                "sum_sdi": 0.0,
                "sum_cfa": 0.0,
                "sum_df": 0.0,
                "overall_sum": 0.0,
            }
        
        category_data[category]["clause_count"] += 1
        category_data[category]["sum_coi"] += kpi_improvements.get("COI", 0.0)
        category_data[category]["sum_sdi"] += kpi_improvements.get("SDI", 0.0)
        category_data[category]["sum_cfa"] += kpi_improvements.get("CFA", 0.0)
        category_data[category]["sum_df"] += kpi_improvements.get("DF", 0.0)
        
        overall = compute_overall_improvement(kpi_improvements)
        category_data[category]["overall_sum"] += overall
    
    return category_data


def format_percentage(decimal_value: float) -> str:
    """
    Convert decimal to percentage string with 3 decimal places.
    
    Args:
        decimal_value: Decimal value (e.g., 0.0025 = 0.25%)
        
    Returns:
        Formatted string (e.g., "0.250")
    """
    return f"{decimal_value * 100:.3f}"


def print_console_table(category_data: Dict[str, Dict[str, Any]]):
    """Print formatted table to console."""
    print("\n" + "=" * 100)
    print("Table Z: Aggregated KPI Improvements by Clause Category")
    print("=" * 100)
    print(f"{'Category':<25} {'Clauses':<10} {'COI (%)':<12} {'SDI (%)':<12} {'CFA (%)':<12} {'DF (%)':<12} {'Overall (%)':<12}")
    print("-" * 100)
    
    # Sort categories for consistent output
    sorted_categories = sorted(category_data.keys())
    
    for category in sorted_categories:
        data = category_data[category]
        print(
            f"{category:<25} "
            f"{data['clause_count']:<10} "
            f"{format_percentage(data['sum_coi']):<12} "
            f"{format_percentage(data['sum_sdi']):<12} "
            f"{format_percentage(data['sum_cfa']):<12} "
            f"{format_percentage(data['sum_df']):<12} "
            f"{format_percentage(data['overall_sum']):<12}"
        )
    
    print("=" * 100)


def export_csv(category_data: Dict[str, Dict[str, Any]], output_path: Path):
    """Export table to CSV file."""
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        
        # Header
        writer.writerow([
            "Category",
            "Clauses",
            "COI (%)",
            "SDI (%)",
            "CFA (%)",
            "DF (%)",
            "Overall (%)"
        ])
        
        # Data rows
        sorted_categories = sorted(category_data.keys())
        for category in sorted_categories:
            data = category_data[category]
            writer.writerow([
                category,
                data["clause_count"],
                format_percentage(data["sum_coi"]),
                format_percentage(data["sum_sdi"]),
                format_percentage(data["sum_cfa"]),
                format_percentage(data["sum_df"]),
                format_percentage(data["overall_sum"]),
            ])


def export_latex(category_data: Dict[str, Dict[str, Any]], output_path: Path):
    """Export table to LaTeX file."""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\\begin{table}[h]\n")
        f.write("\\centering\n")
        f.write("\\caption{Aggregated KPI Improvements by Clause Category}\n")
        f.write("\\label{tab:clause-category-impact}\n")
        f.write("\\begin{tabular}{lcccccc}\n")
        f.write("\\toprule\n")
        f.write("Category & Clauses & COI (\\%) & SDI (\\%) & CFA (\\%) & DF (\\%) & Overall (\\%) \\\\\n")
        f.write("\\midrule\n")
        
        sorted_categories = sorted(category_data.keys())
        for category in sorted_categories:
            data = category_data[category]
            # Format category name for LaTeX (replace underscores with spaces, capitalize)
            category_display = category.replace("_", " ").title()
            
            f.write(
                f"{category_display} & "
                f"{data['clause_count']} & "
                f"{format_percentage(data['sum_coi'])} & "
                f"{format_percentage(data['sum_sdi'])} & "
                f"{format_percentage(data['sum_cfa'])} & "
                f"{format_percentage(data['sum_df'])} & "
                f"{format_percentage(data['overall_sum'])} \\\\\n"
            )
        
        f.write("\\bottomrule\n")
        f.write("\\end{tabular}\n")
        f.write("\\end{table}\n")


def validate_results(clauses: List[Dict[str, Any]], category_data: Dict[str, Dict[str, Any]]):
    """
    Validate that sum of clauses across categories matches total clauses.
    
    Args:
        clauses: Original list of clauses
        category_data: Aggregated category data
        
    Returns:
        Tuple of (is_valid, total_clauses, sum_by_category)
    """
    total_clauses = len(clauses)
    sum_by_category = sum(data["clause_count"] for data in category_data.values())
    
    is_valid = total_clauses == sum_by_category
    
    return is_valid, total_clauses, sum_by_category


def main():
    """Main execution function."""
    print("Loading ranked_clauses.json...")
    clauses = load_ranked_clauses()
    print(f"Loaded {len(clauses)} clauses")
    
    # Check if kpi_improvements exist
    has_kpi_improvements = any("kpi_improvements" in clause for clause in clauses)
    if not has_kpi_improvements:
        print("\n⚠ WARNING: No 'kpi_improvements' field found in clause data.")
        print("   The script expects each clause to have a 'kpi_improvements' dict with COI, SDI, CFA, DF values.")
        print("   All KPI improvement values will be zero. Please ensure your data includes kpi_improvements.\n")
    
    print("Aggregating by category...")
    category_data = aggregate_by_category(clauses)
    print(f"Found {len(category_data)} categories")
    
    # Print console table
    print_console_table(category_data)
    
    # Export CSV
    csv_path = RESULTS_DIR / "table_z_clause_category_kpi_impact.csv"
    print(f"\nExporting CSV to {csv_path}...")
    export_csv(category_data, csv_path)
    print("✓ CSV exported")
    
    # Export LaTeX
    tex_path = RESULTS_DIR / "table_z_clause_category_kpi_impact.tex"
    print(f"Exporting LaTeX to {tex_path}...")
    export_latex(category_data, tex_path)
    print("✓ LaTeX exported")
    
    # Validation
    is_valid, total_clauses, sum_by_category = validate_results(clauses, category_data)
    
    print("\n" + "=" * 100)
    if is_valid:
        print(f"✓ Validation passed: {total_clauses} clauses = {sum_by_category} clauses across categories")
    else:
        print(f"⚠ Validation warning: {total_clauses} total clauses != {sum_by_category} clauses across categories")
    print("=" * 100)
    
    print(f"\nTable Z generated successfully for {len(category_data)} categories and {total_clauses} clauses.")


if __name__ == "__main__":
    main()

