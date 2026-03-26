"""
Standards loader for parsing and chunking standard contract documents.

Reuses the clause extraction logic from data_loader.py to process
standard documents into structured clause JSON files.
"""

from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Any
import json
import re

# Import clause extraction logic from data_loader
from src.data_loader import (
    extract_text_from_pdf,
    split_into_clauses,
    HIGH_LEVEL_HEADING_PATTERN,
    ARTICLE_HEADING_PATTERN,
)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_STANDARDS_DIR = BASE_DIR / "data" / "standards" / "raw"
PROCESSED_STANDARDS_DIR = BASE_DIR / "data" / "standards" / "processed"
PROCESSED_STANDARDS_DIR.mkdir(parents=True, exist_ok=True)


def infer_standard_family(file_path: Path) -> str:
    """
    Infer standard family name from file path or filename.
    
    Examples:
        data/standards/raw/UF/contract.pdf -> "UF_GC"
        data/standards/raw/DOT/highway.pdf -> "DOT_Highway"
    """
    # Get source directory name
    source_dir = file_path.parent.name
    
    # Try to infer from filename
    filename_lower = file_path.stem.lower()
    
    # Common patterns
    if "gc" in filename_lower or "general" in filename_lower:
        return f"{source_dir}_GC"
    elif "design" in filename_lower or "ae" in filename_lower:
        return f"{source_dir}_Design"
    elif "cm" in filename_lower or "construction" in filename_lower:
        return f"{source_dir}_CM"
    else:
        return f"{source_dir}_Standard"


def extract_clause_ref(text: str) -> str:
    """
    Extract clause reference number from clause text.
    
    Looks for patterns like "14.7", "1.1", "3.2.1" at the start.
    """
    # Match numbering patterns at the start of text
    match = re.match(r"^\s*(\d+(\.\d+)*)", text.strip())
    if match:
        return match.group(1)
    return ""


def extract_title(text: str) -> str:
    """
    Extract clause title (first line after numbering).
    """
    lines = text.strip().split("\n")
    if len(lines) > 0:
        # Remove numbering from first line
        first_line = re.sub(r"^\s*\d+(\.\d+)*\s+", "", lines[0]).strip()
        if first_line:
            return first_line[:100]  # Limit length
    return ""


def infer_clause_type(text: str, section_path: List[str]) -> str:
    """
    Infer clause type from text and section path.
    
    Uses simple keyword matching as a fallback.
    """
    text_lower = text.lower()
    section_lower = " ".join(section_path).lower()
    combined = f"{text_lower} {section_lower}"
    
    if any(kw in combined for kw in ["payment", "pay", "invoice", "milestone", "retention"]):
        return "payment"
    elif any(kw in combined for kw in ["schedule", "time", "completion", "delay", "extension"]):
        return "schedule/time"
    elif any(kw in combined for kw in ["approval", "governance", "authority", "change order"]):
        return "governance/approvals"
    elif any(kw in combined for kw in ["dispute", "claim", "arbitration", "mediation"]):
        return "disputes/claims"
    elif any(kw in combined for kw in ["report", "record", "documentation", "information"]):
        return "information/reporting"
    else:
        return "unknown"


def process_standard_file(pdf_path: Path) -> List[Dict[str, Any]]:
    """
    Process a single standard PDF file into clause JSON structures.
    
    Returns:
        List of clause dictionaries
    """
    print(f"Processing: {pdf_path.name}")
    
    # Extract text
    try:
        raw_text = extract_text_from_pdf(pdf_path)
    except Exception as e:
        print(f"  Error extracting text: {e}")
        return []
    
    # Split into clauses
    clauses = split_into_clauses(raw_text)
    
    # Infer standard family
    standard_family = infer_standard_family(pdf_path)
    
    # Enrich clauses with standard-specific metadata
    enriched_clauses = []
    for clause in clauses:
        clause_ref = extract_clause_ref(clause.get("text", ""))
        title = extract_title(clause.get("text", ""))
        clause_type = infer_clause_type(clause.get("text", ""), clause.get("section_path", []))
        
        # Generate unique ID
        clause_id = f"{standard_family}_{clause_ref}" if clause_ref else f"{standard_family}_{clause.get('local_id', 'unknown')}"
        
        enriched_clause = {
            "id": clause_id,
            "standard_family": standard_family,
            "clause_ref": clause_ref,
            "clause_type": clause_type,
            "title": title,
            "text": clause.get("text", ""),
            "section_path": clause.get("section_path", []),
            "local_id": clause.get("local_id", ""),
            "metadata": {
                "frictions": [],
                "kpis_impacted": [],
                "remedy_tags": []
            }
        }
        
        enriched_clauses.append(enriched_clause)
    
    return enriched_clauses


def save_clauses_to_json(clauses: List[Dict[str, Any]], standard_family: str, source_file: str) -> Path:
    """
    Save clauses to JSON file in processed directory.
    
    Structure: data/standards/processed/<standard_family>/<filename>_clauses.json
    """
    output_dir = PROCESSED_STANDARDS_DIR / standard_family
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create filename from source
    source_name = Path(source_file).stem
    output_file = output_dir / f"{source_name}_clauses.json"
    
    data = {
        "standard_family": standard_family,
        "source_file": source_file,
        "clauses": clauses
    }
    
    with output_file.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    return output_file


def load_all_standards() -> None:
    """
    Main function to process all standard PDFs in raw directory.
    """
    if not RAW_STANDARDS_DIR.exists():
        print(f"Raw standards directory not found: {RAW_STANDARDS_DIR}")
        print("Run standards_spider.py first to download standard documents.")
        return
    
    all_clauses = []
    
    # Process each source directory
    for source_dir in RAW_STANDARDS_DIR.iterdir():
        if not source_dir.is_dir():
            continue
        
        print(f"\nProcessing source: {source_dir.name}")
        
        # Process each PDF in the source directory
        for pdf_file in source_dir.glob("*.pdf"):
            clauses = process_standard_file(pdf_file)
            
            if clauses:
                standard_family = clauses[0]["standard_family"]
                output_path = save_clauses_to_json(clauses, standard_family, str(pdf_file))
                print(f"  ✓ Saved {len(clauses)} clauses to {output_path}")
                all_clauses.extend(clauses)
    
    # Save aggregate file
    if all_clauses:
        aggregate_file = PROCESSED_STANDARDS_DIR / "all_standard_clauses.json"
        with aggregate_file.open("w", encoding="utf-8") as f:
            json.dump({"clauses": all_clauses}, f, indent=2, ensure_ascii=False)
        print(f"\n✓ Saved {len(all_clauses)} total clauses to {aggregate_file}")


def main() -> None:
    """Main entry point."""
    load_all_standards()


if __name__ == "__main__":
    main()






