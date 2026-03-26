"""
Export sample of classified clauses to CSV for human review and gold label creation.

Creates a CSV file with a sample of clauses (first N or random) for manual inspection
and correction to build a gold standard dataset.
"""

from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Any
import json
import csv
import random

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "contracts" / "processed"
INPUT_FILE = PROCESSED_DIR / "clauses_with_kpis.json"
OUTPUT_FILE = PROCESSED_DIR / "kpi_sample.csv"

# Sample size
SAMPLE_SIZE = 200


def load_classified_clauses() -> List[Dict[str, Any]]:
    """
    Load classified clauses from clauses_with_kpis.json.
    
    Returns:
        List of clause dictionaries with all classification fields
    """
    if not INPUT_FILE.exists():
        print(f"Input file not found: {INPUT_FILE}")
        print("Did you run src/kpi_classifier.py first?")
        return []
    
    try:
        with INPUT_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        
        clauses = data.get("clauses", [])
        print(f"Loaded {len(clauses)} classified clauses")
        return clauses
    except json.JSONDecodeError as e:
        print(f"Error parsing input file: {e}")
        return []
    except Exception as e:
        print(f"Error loading clauses: {e}")
        return []


def select_sample(clauses: List[Dict[str, Any]], sample_size: int, random_sample: bool = False) -> List[Dict[str, Any]]:
    """
    Select a sample of clauses for review.
    
    Args:
        clauses: Full list of clauses
        sample_size: Number of clauses to select
        random_sample: If True, use random sampling; otherwise take first N
        
    Returns:
        List of sampled clauses
    """
    if len(clauses) <= sample_size:
        return clauses
    
    if random_sample:
        return random.sample(clauses, sample_size)
    else:
        return clauses[:sample_size]


def export_to_csv(clauses: List[Dict[str, Any]], output_path: Path) -> None:
    """
    Export clauses to CSV format for manual review.
    
    Args:
        clauses: List of clause dictionaries
        output_path: Path to output CSV file
    """
    if not clauses:
        print("No clauses to export")
        return
    
    # Define CSV columns
    fieldnames = [
        "id",
        "contract_id",
        "local_id",
        "section_path",
        "text",
        "primary_category",
        "secondary_categories",
        "frictions",
        "kpis_impacted"
    ]
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for clause in clauses:
            # Format list fields as strings
            section_path = " > ".join(clause.get("section_path", []))
            secondary_categories = ", ".join(clause.get("secondary_categories", []))
            frictions = ", ".join(clause.get("frictions", []))
            kpis_impacted = ", ".join(clause.get("kpis_impacted", []))
            
            # Truncate text if too long (for CSV readability)
            text = clause.get("text", "")
            if len(text) > 1000:
                text = text[:1000] + "... [truncated]"
            
            writer.writerow({
                "id": clause.get("id", ""),
                "contract_id": clause.get("contract_id", ""),
                "local_id": clause.get("local_id", ""),
                "section_path": section_path,
                "text": text,
                "primary_category": clause.get("primary_category", "Other"),
                "secondary_categories": secondary_categories,
                "frictions": frictions,
                "kpis_impacted": kpis_impacted
            })


def main() -> None:
    """
    Main entrypoint: load classified clauses, select sample, and export to CSV.
    """
    print(f"Loading classified clauses from {INPUT_FILE}")
    clauses = load_classified_clauses()
    
    if not clauses:
        print("No clauses to export.")
        return
    
    # Select sample
    sample_size = min(SAMPLE_SIZE, len(clauses))
    print(f"\nSelecting sample of {sample_size} clauses...")
    sample = select_sample(clauses, sample_size, random_sample=False)
    
    # Export to CSV
    print(f"Exporting to {OUTPUT_FILE}...")
    export_to_csv(sample, OUTPUT_FILE)
    
    print(f"\n✓ Exported {len(sample)} clauses to {OUTPUT_FILE}")
    print("\nYou can now:")
    print("  1. Open the CSV in Excel/Google Sheets")
    print("  2. Review and correct classifications")
    print("  3. Use the corrected data to build a gold standard dataset")


if __name__ == "__main__":
    main()








