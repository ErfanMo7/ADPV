"""
Generate Table X: Clause Importance Ranking

This script creates a publication-ready table reporting the top-ranked contract clauses
per contract, based on clause importance analysis.

Outputs:
- LaTeX table: results/table_x_clause_importance.tex
- JSON summary: results/table_x_clause_importance.json
"""

from pathlib import Path
from typing import Dict, List, Any, Optional
import json
import sys

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.clause_importance import (
    compute_clause_importance,
    load_contract_clauses,
    get_clause_category,
)
from pathlib import Path as PathLib
CLAUSE_DATA_DIR = PathLib(__file__).resolve().parent.parent / "data" / "contracts" / "processed"

RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def find_clause_input_file() -> Path:
    """Find clause input file with priority order."""
    candidates = [
        RESULTS_DIR / "ranked_clauses.json",
        BASE_DIR / "data" / "contracts" / "processed" / "clauses_with_kpis.json",
        BASE_DIR / "data" / "contracts" / "processed" / "ranked_clauses.json",
    ]
    
    for candidate in candidates:
        if candidate.exists():
            return candidate
    
    raise FileNotFoundError(
        f"Could not find clause input file. Tried:\n" +
        "\n".join(f"  - {c}" for c in candidates)
    )


def load_all_clauses() -> List[Dict[str, Any]]:
    """Load all clauses from available sources."""
    input_file = find_clause_input_file()
    print(f"✓ Loading clauses from {input_file}")
    
    with open(input_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    clauses = []
    
    # Handle different file structures
    if isinstance(data, dict):
        # Check if organized by KPI (ranked_clauses.json format)
        if "COI" in data and isinstance(data["COI"], dict) and "ranked" in data["COI"]:
            all_clauses = {}
            for kpi in ["COI", "SDI", "CFA", "DF"]:
                if kpi in data and "ranked" in data[kpi]:
                    for clause in data[kpi]["ranked"]:
                        clause_id = clause.get("id") or clause.get("clauseId")
                        if clause_id and clause_id not in all_clauses:
                            all_clauses[clause_id] = clause.copy()
            clauses = list(all_clauses.values())
        elif "clauses" in data:
            clauses = data["clauses"]
        else:
            clauses = [v for v in data.values() if isinstance(v, dict)]
    elif isinstance(data, list):
        clauses = data
    
    print(f"✓ Loaded {len(clauses)} clauses")
    return clauses


def normalize_importance_score(clause: Dict[str, Any]) -> float:
    """Normalize importance score to [0,1] range."""
    # Try importance_fraction first (already normalized)
    importance = clause.get("importance_fraction")
    if importance is not None:
        return float(importance)
    
    # Try importance_percent (convert from percentage)
    importance = clause.get("importance_percent")
    if importance is not None:
        return float(importance) / 100.0
    
    # Try importance_score (may need normalization)
    importance = clause.get("importance_score")
    if importance is not None:
        # If it's very large, it's likely a raw score that needs normalization
        # For now, return as-is and we'll normalize across all clauses
        return float(importance)
    
    return 0.0


def get_dominant_kpi(clause: Dict[str, Any]) -> str:
    """Get dominant KPI (KPI with highest impact share)."""
    # Try kpi_links first
    kpi_links = clause.get("kpi_links", {})
    if kpi_links and isinstance(kpi_links, dict):
        max_kpi = max(kpi_links.items(), key=lambda x: x[1])[0]
        if kpi_links[max_kpi] > 0.0:
            return max_kpi
    
    # Try kpi_contributions
    kpi_contributions = clause.get("_kpi_contributions", {})
    if kpi_contributions:
        max_contrib = 0.0
        max_kpi = "N/A"
        for kpi in ["COI", "SDI", "CFA", "DF"]:
            contrib = kpi_contributions.get(kpi, {})
            if isinstance(contrib, dict):
                contrib_value = contrib.get("contribution", 0.0) or contrib.get("contribution_percent", 0.0)
                if contrib_value > max_contrib:
                    max_contrib = contrib_value
                    max_kpi = kpi
        if max_kpi != "N/A":
            return max_kpi
    
    # Try kpis_impacted list - default to first one
    kpis_impacted = clause.get("kpis_impacted") or clause.get("kpis", [])
    if kpis_impacted:
        for kpi in ["COI", "SDI", "CFA", "DF"]:
            if kpi in kpis_impacted:
                return kpi
    
    return "N/A"


def compute_table_x_data() -> Dict[str, List[Dict[str, Any]]]:
    """
    Compute Table X data: top 5 clauses per contract by importance.
    
    Returns:
        Dict mapping contract_id to list of top clauses
    """
    # Load all clauses
    all_clauses = load_all_clauses()
    
    # Group clauses by contract
    clauses_by_contract: Dict[str, List[Dict[str, Any]]] = {}
    for clause in all_clauses:
        contract_id = clause.get("contract_id") or clause.get("contractId", "")
        if not contract_id:
            continue
        
        if contract_id not in clauses_by_contract:
            clauses_by_contract[contract_id] = []
        clauses_by_contract[contract_id].append(clause)
    
    print(f"✓ Found {len(clauses_by_contract)} contracts")
    
    # Compute importance for each contract and select top 5
    table_data = {}
    
    for contract_id, clauses in clauses_by_contract.items():
        # Compute importance scores
        try:
            clauses_with_importance = compute_clause_importance(clauses)
        except Exception as e:
            print(f"⚠ Error computing importance for {contract_id}: {e}")
            continue
        
        # Filter out "other" category and sort by importance
        filtered_clauses = [
            c for c in clauses_with_importance
            if get_clause_category(c).lower() != "other"
        ]
        
        # Sort by importance_fraction (normalized 0-1)
        filtered_clauses.sort(
            key=lambda c: c.get("importance_fraction", 0.0),
            reverse=True
        )
        
        # Select top 5
        top_clauses = filtered_clauses[:5]
        
        # Format for table
        table_rows = []
        for clause in top_clauses:
            clause_id = clause.get("id") or clause.get("clauseId", "")
            category = get_clause_category(clause)
            importance = normalize_importance_score(clause)
            dominant_kpi = get_dominant_kpi(clause)
            
            # Validate
            if not (0.0 <= importance <= 1.0):
                print(f"⚠ Warning: Invalid importance score {importance} for {clause_id}")
                importance = max(0.0, min(1.0, importance))
            
            if dominant_kpi not in ["COI", "SDI", "CFA", "DF", "N/A"]:
                print(f"⚠ Warning: Invalid dominant KPI {dominant_kpi} for {clause_id}")
                dominant_kpi = "N/A"
            
            table_rows.append({
                "clause_id": clause_id,
                "category": category,
                "importance": round(importance, 3),
                "dominant_kpi": dominant_kpi,
            })
        
        if table_rows:
            table_data[contract_id] = table_rows
    
    return table_data


def export_json(table_data: Dict[str, List[Dict[str, Any]]], output_path: Path):
    """Export table data to JSON file."""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(table_data, f, indent=2, ensure_ascii=False)


def export_latex(table_data: Dict[str, List[Dict[str, Any]]], output_path: Path):
    """Export table to LaTeX file."""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\\begin{table}[h]\n")
        f.write("\\centering\n")
        f.write("\\caption{Clause importance ranking across contract types (Table X)}\n")
        f.write("\\label{tab:table-x-clause-importance}\n")
        f.write("\\begin{tabular}{lcccc}\n")
        f.write("\\toprule\n")
        f.write("Contract ID & Clause ID & Category & Importance score & Dominant KPI \\\\\n")
        f.write("\\midrule\n")
        
        # Sort contracts for consistent output
        sorted_contracts = sorted(table_data.keys())
        
        for contract_id in sorted_contracts:
            rows = table_data[contract_id]
            for i, row in enumerate(rows):
                contract_display = contract_id if i == 0 else ""  # Only show contract ID on first row
                clause_id = row["clause_id"]
                # Extract just the clause identifier part (after last __)
                if "__" in clause_id:
                    clause_display = clause_id.split("__")[-1]
                else:
                    clause_display = clause_id
                category = row["category"].replace("_", " ").title()
                importance = row["importance"]
                dominant_kpi = row["dominant_kpi"]
                
                f.write(
                    f"{contract_display} & "
                    f"{clause_display} & "
                    f"{category} & "
                    f"{importance:.3f} & "
                    f"{dominant_kpi} \\\\\n"
                )
            
            # Add spacing between contracts (if not last)
            if contract_id != sorted_contracts[-1]:
                f.write("\\midrule\n")
        
        f.write("\\bottomrule\n")
        f.write("\\end{tabular}\n")
        f.write("\\end{table}\n")


def validate_table_data(table_data: Dict[str, List[Dict[str, Any]]]):
    """Validate table data meets requirements."""
    errors = []
    
    for contract_id, rows in table_data.items():
        # Check each contract has <= 5 rows
        if len(rows) > 5:
            errors.append(f"Contract {contract_id} has {len(rows)} rows (max 5)")
        
        for row in rows:
            # Check importance score in [0,1]
            importance = row.get("importance", 0.0)
            if not (0.0 <= importance <= 1.0):
                errors.append(
                    f"Invalid importance score {importance} for {row['clause_id']}"
                )
            
            # Check dominant KPI is valid
            dominant_kpi = row.get("dominant_kpi", "")
            if dominant_kpi not in ["COI", "SDI", "CFA", "DF", "N/A"]:
                errors.append(
                    f"Invalid dominant KPI {dominant_kpi} for {row['clause_id']}"
                )
    
    if errors:
        raise ValueError(f"Validation failed:\n" + "\n".join(f"  - {e}" for e in errors))


def main():
    """Main execution function."""
    print("=" * 80)
    print("Generate Table X: Clause Importance Ranking")
    print("=" * 80)
    
    # Compute table data
    print("\nComputing clause importance rankings...")
    table_data = compute_table_x_data()
    
    if not table_data:
        print("\n⚠ No data computed. Check input files and clause structure.")
        return
    
    # Validate
    print("\nValidating table data...")
    try:
        validate_table_data(table_data)
        print("✓ Validation passed")
    except ValueError as e:
        print(f"\n✗ Validation failed:")
        print(str(e))
        sys.exit(1)
    
    # Export JSON
    json_path = RESULTS_DIR / "table_x_clause_importance.json"
    print(f"\nExporting JSON to {json_path}...")
    export_json(table_data, json_path)
    print("✓ JSON exported")
    
    # Export LaTeX
    tex_path = RESULTS_DIR / "table_x_clause_importance.tex"
    print(f"Exporting LaTeX to {tex_path}...")
    export_latex(table_data, tex_path)
    print("✓ LaTeX exported")
    
    # Summary
    print("\n" + "=" * 80)
    print("Table X generated successfully.")
    print(f"Number of contracts processed: {len(table_data)}")
    total_clauses = sum(len(rows) for rows in table_data.values())
    print(f"Total clauses included: {total_clauses}")
    print(f"\nGenerated files:")
    print(f"  - {json_path}")
    print(f"  - {tex_path}")
    print("=" * 80)


if __name__ == "__main__":
    main()

