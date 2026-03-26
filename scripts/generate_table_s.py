"""
Generate Table S: Discrepancy and Severity Analysis

This script computes a paper-ready discrepancy analysis table based on
clause-level discrepancy data from the snapshot file.

Outputs:
- JSON file: results/table_s_discrepancy_analysis.json
- LaTeX table: results/table_s_discrepancy_analysis.tex
"""

from pathlib import Path
from typing import Dict, List, Any, Optional
import json
from collections import defaultdict
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)

# Primary input file
SNAPSHOT_FILE = RESULTS_DIR / "clauses_with_discrepancies.json"


def load_snapshot() -> List[Dict[str, Any]]:
    """Load discrepancy snapshot file."""
    if not SNAPSHOT_FILE.exists():
        print(f"ERROR: Missing discrepancy snapshot file: {SNAPSHOT_FILE}")
        print("\nTo generate it, run:")
        print("  python scripts/generate_discrepancy_snapshot.py")
        sys.exit(1)
    
    with open(SNAPSHOT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    if isinstance(data, list):
        return data
    elif isinstance(data, dict) and "clauses" in data:
        return data["clauses"]
    else:
        raise ValueError(f"Unexpected data structure in {SNAPSHOT_FILE}")


def compute_table_s_data(clauses: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    Compute Table S statistics by discrepancy type.
    
    For each discrepancy type:
    - Clauses: number of unique clause_id that contain at least one discrepancy of that type
    - Avg severity: mean severity across all discrepancy instances of that type (2 decimals)
    - Dominant KPI: KPI with highest mean kpi_links among clauses contributing to that type
    - High-severity share (%): percent of discrepancy instances of that type with severity >= 0.6 (1 decimal)
    """
    # Group clauses by discrepancy type
    type_to_clause_ids: Dict[str, set] = defaultdict(set)  # unique clause_ids per type
    type_to_discrepancies: Dict[str, List[Dict[str, Any]]] = defaultdict(list)  # all discrepancy instances
    type_to_kpi_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: {"COI": 0, "SDI": 0, "CFA": 0, "DF": 0})  # count KPIs per type
    
    for clause in clauses:
        clause_id = clause.get("clause_id", "")
        discrepancies = clause.get("discrepancies", [])
        
        for disc in discrepancies:
            disc_type = disc.get("discrepancy_type", "other")
            type_to_clause_ids[disc_type].add(clause_id)
            type_to_discrepancies[disc_type].append(disc)
            
            # Count KPIs from discrepancy's kpis field
            kpis = disc.get("kpis", [])
            for kpi in kpis:
                if kpi in ["COI", "SDI", "CFA", "DF"]:
                    type_to_kpi_counts[disc_type][kpi] += 1
    
    # Compute statistics for each type
    table_data = {}
    
    for disc_type in ["missing", "weaker", "conflicting", "ambiguous"]:
        if disc_type not in type_to_clause_ids:
            continue
        
        clause_ids = type_to_clause_ids[disc_type]
        discrepancies = type_to_discrepancies[disc_type]
        kpi_counts = type_to_kpi_counts[disc_type]
        
        # Clauses: number of unique clause_ids
        num_clauses = len(clause_ids)
        
        # Avg severity: mean severity across all discrepancy instances
        severities = [disc.get("severity", 0.0) for disc in discrepancies]
        avg_severity = sum(severities) / len(severities) if severities else 0.0
        
        # Dominant KPI: KPI with highest count from discrepancy kpis fields
        total_discrepancies = len(discrepancies)
        kpi_percentages = {}
        for kpi in ["COI", "SDI", "CFA", "DF"]:
            count = kpi_counts.get(kpi, 0)
            kpi_percentages[kpi] = (count / total_discrepancies * 100) if total_discrepancies > 0 else 0.0
        
        # Find dominant KPI (highest percentage)
        if total_discrepancies > 0:
            dominant_kpi = max(kpi_percentages.items(), key=lambda x: x[1])[0]
            if kpi_percentages[dominant_kpi] == 0.0:
                dominant_kpi = "N/A"
        else:
            dominant_kpi = "N/A"
        
        # High-severity share: percent of discrepancy instances with severity >= 0.6
        high_severity_count = sum(1 for s in severities if s >= 0.6)
        high_severity_share = (high_severity_count / len(severities) * 100) if severities else 0.0
        
        table_data[disc_type] = {
            "num_clauses": num_clauses,
            "avg_severity": round(avg_severity, 2),
            "dominant_kpi": dominant_kpi,
            "high_severity_share": round(high_severity_share, 1),
            "kpi_percentages": {k: round(v, 1) for k, v in kpi_percentages.items()},
        }
    
    return table_data


def export_json(table_data: Dict[str, Dict[str, Any]], output_path: Path):
    """Export table data to JSON file."""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(table_data, f, indent=2, ensure_ascii=False)


def export_latex(table_data: Dict[str, Dict[str, Any]], output_path: Path):
    """Export table to LaTeX file."""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\\begin{table}[h]\n")
        f.write("\\centering\n")
        f.write("\\caption{Discrepancy patterns identified via standards alignment (Table S)}\n")
        f.write("\\label{tab:table-s-discrepancies}\n")
        f.write("\\begin{tabular}{lcccc}\n")
        f.write("\\toprule\n")
        f.write("Discrepancy type & Clauses & Avg severity & Dominant KPI & High-severity share (\\%) \\\\\n")
        f.write("\\midrule\n")
        
        # Output rows in order: missing, weaker, conflicting, ambiguous
        has_data = False
        for disc_type in ["missing", "weaker", "conflicting", "ambiguous"]:
            if disc_type in table_data:
                has_data = True
                data = table_data[disc_type]
                disc_type_display = disc_type.capitalize()
                f.write(
                    f"{disc_type_display} & "
                    f"{data['num_clauses']} & "
                    f"{data['avg_severity']:.2f} & "
                    f"{data['dominant_kpi']} & "
                    f"{data['high_severity_share']:.1f} \\\\\n"
                )
        
        if not has_data:
            f.write("\\textit{No discrepancy data available} & -- & -- & -- & -- \\\\\n")
        
        f.write("\\bottomrule\n")
        f.write("\\end{tabular}\n")
        f.write("\\end{table}\n")


def main():
    """Main execution function."""
    print("=" * 80)
    print("Generate Table S: Discrepancy and Severity Analysis")
    print("=" * 80)
    
    # Load snapshot
    print("\nLoading discrepancy snapshot...")
    clauses = load_snapshot()
    print(f"✓ Loaded {len(clauses)} clauses with discrepancy data")
    
    # Extract all discrepancies
    all_discrepancies = []
    for clause in clauses:
        discrepancies = clause.get("discrepancies", [])
        all_discrepancies.extend(discrepancies)
    
    if not all_discrepancies:
        print("\n⚠ No discrepancies found in snapshot data.")
        print("   Table S will be empty.")
        print("   This may indicate:")
        print("   - All clauses are aligned")
        print("   - OPENAI_API_KEY was not set (mock responses)")
        print("   - Check results/discrepancy_snapshot_errors.log for errors")
        table_data = {}
    else:
        print(f"✓ Found {len(all_discrepancies)} total discrepancies")
        
        # Compute table data
        print("\nComputing statistics...")
        table_data = compute_table_s_data(clauses)
        print(f"✓ Computed statistics for {len(table_data)} discrepancy types")
    
    # Export JSON
    json_path = RESULTS_DIR / "table_s_discrepancy_analysis.json"
    print(f"\nExporting JSON to {json_path}...")
    export_json(table_data, json_path)
    print("✓ JSON exported")
    
    # Export LaTeX
    tex_path = RESULTS_DIR / "table_s_discrepancy_analysis.tex"
    print(f"Exporting LaTeX to {tex_path}...")
    export_latex(table_data, tex_path)
    print("✓ LaTeX exported")
    
    # Summary
    print("\n" + "=" * 80)
    print("Table S generated successfully.")
    print(f"Discrepancy types analyzed: {len(table_data)}")
    total_discrepant_clauses = sum(data["num_clauses"] for data in table_data.values())
    print(f"Total discrepant clauses: {total_discrepant_clauses}")
    print("=" * 80)
    
    # Print summary table
    if table_data:
        print("\nSummary:")
        print(f"{'Type':<15} {'Clauses':<10} {'Avg Severity':<15} {'Dominant KPI':<15} {'High-Severity %':<15}")
        print("-" * 80)
        for disc_type in ["missing", "weaker", "conflicting", "ambiguous"]:
            if disc_type in table_data:
                data = table_data[disc_type]
                print(
                    f"{disc_type.capitalize():<15} "
                    f"{data['num_clauses']:<10} "
                    f"{data['avg_severity']:<15.2f} "
                    f"{data['dominant_kpi']:<15} "
                    f"{data['high_severity_share']:<15.1f}"
                )


if __name__ == "__main__":
    main()
