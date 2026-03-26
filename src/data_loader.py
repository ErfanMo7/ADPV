"""
Data loader and clause chunker for contract PDFs.

Extracts text from PDFs, splits into clause-level chunks, and saves structured JSON
files ready for embedding and indexing in the RAG system.
"""

from __future__ import annotations
from pathlib import Path
import json
import re
from typing import List, Dict, Any

# Constants and paths
BASE_DIR = Path(__file__).resolve().parent.parent  # project root (assuming src/ is inside)
RAW_DIR = BASE_DIR / "data" / "contracts" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "contracts" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Regex pattern for detecting clause headings (e.g., "1.", "1.1", "14.7", "3.2.1")
CLAUSE_HEADING_PATTERN = re.compile(r"^\s*(\d+(\.\d+)*)\s+", re.MULTILINE)

# Patterns for detecting section headings
# High-level headings: PART, SECTION, CHAPTER, etc.
HIGH_LEVEL_HEADING_PATTERN = re.compile(r"^(PART\s+[IVX]+|SECTION\s+\d+|CHAPTER\s+\d+)[\s–-]+(.+)$", re.IGNORECASE)
# Article-level headings: ARTICLE, SECTION (when used as subsection)
ARTICLE_HEADING_PATTERN = re.compile(r"^(ARTICLE\s+\d+|SECTION\s+\d+\.\d+)[\s–-]+(.+)$", re.IGNORECASE)


def extract_text_from_pdf(path: Path) -> str:
    """
    Extract text from a PDF file using pdfplumber.
    
    Args:
        path: Path to the PDF file
        
    Returns:
        Concatenated text from all pages
        
    Raises:
        ImportError: If pdfplumber is not installed
        FileNotFoundError: If the PDF file doesn't exist
    """
    import pdfplumber
    
    texts: List[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            texts.append(page_text)
    return "\n".join(texts)


def is_heading_line(line: str) -> bool:
    """
    Heuristic to detect if a line is likely a section heading.
    
    Checks for:
    - Lines in ALL CAPS (or mostly uppercase) with length > 10
    - Lines matching ARTICLE/SECTION patterns
    
    TODO: Replace with more robust parsing (e.g., PDF structure extraction)
    """
    stripped = line.strip()
    if len(stripped) < 10:
        return False
    
    # Check for ALL CAPS (at least 80% uppercase letters)
    upper_count = sum(1 for c in stripped if c.isupper())
    if len(stripped.replace(" ", "")) > 0:
        upper_ratio = upper_count / len(stripped.replace(" ", ""))
        if upper_ratio > 0.8:
            return True
    
    # Check for ARTICLE/SECTION patterns
    if HIGH_LEVEL_HEADING_PATTERN.match(stripped) or ARTICLE_HEADING_PATTERN.match(stripped):
        return True
    
    return False


def split_into_clauses(raw_text: str) -> List[Dict[str, Any]]:
    """
    Split raw contract text into clause-level chunks based on numbering patterns.
    
    Detects clause headings like "1.", "1.1", "14.7", "3.2.1" at the start of lines
    and groups subsequent lines until the next heading.
    Also tracks section headings to build section_path for each clause.
    
    Args:
        raw_text: Raw text extracted from PDF
        
    Returns:
        List of clause dictionaries with 'local_id', 'clause_type', 'text', and 'section_path' keys
    """
    lines = raw_text.splitlines()
    clauses: List[Dict[str, Any]] = []
    current_id: str | None = None
    current_lines: List[str] = []
    
    # Track section hierarchy (max 2 levels: [part_or_section, article_or_subsection])
    current_section_stack: List[str] = []
    
    for line in lines:
        # Check for high-level headings (PART, SECTION, CHAPTER)
        high_match = HIGH_LEVEL_HEADING_PATTERN.match(line.strip())
        if high_match:
            # Replace top-level heading
            heading_text = line.strip()
            if len(current_section_stack) > 0:
                current_section_stack[0] = heading_text
            else:
                current_section_stack.append(heading_text)
            # Reset article level if exists
            if len(current_section_stack) > 1:
                current_section_stack = [heading_text]
            continue
        
        # Check for article-level headings (ARTICLE, subsection)
        article_match = ARTICLE_HEADING_PATTERN.match(line.strip())
        if article_match:
            heading_text = line.strip()
            if len(current_section_stack) > 1:
                current_section_stack[1] = heading_text
            elif len(current_section_stack) == 1:
                current_section_stack.append(heading_text)
            else:
                # No top-level yet, add as top-level
                current_section_stack = [heading_text]
            continue
        
        # Check for clause numbering
        m = CLAUSE_HEADING_PATTERN.match(line)
        if m:
            # Save previous clause if exists
            if current_lines:
                clauses.append({
                    "local_id": current_id or f"clause_{len(clauses) + 1}",
                    "clause_type": "unknown",  # TODO: classify later with heuristics or classifier
                    "section_path": current_section_stack.copy(),  # Copy to avoid reference issues
                    "text": "\n".join(current_lines).strip(),
                })
                current_lines = []
            
            current_id = m.group(1)  # e.g., "14.7"
            current_lines.append(line.strip())
        else:
            # Continuation of current clause or preamble
            if current_lines:
                current_lines.append(line)
            else:
                # Preamble before any numbered clause
                # TODO: Handle non-numbered preambles more intelligently
                # For now, ignore preamble text
                continue
    
    # Flush last clause
    if current_lines:
        clauses.append({
            "local_id": current_id or f"clause_{len(clauses) + 1}",
            "clause_type": "unknown",
            "section_path": current_section_stack.copy(),
            "text": "\n".join(current_lines).strip(),
        })
    
    return clauses


def process_contract_pdf(pdf_path: Path) -> Dict[str, Any]:
    """
    Process a single contract PDF: extract text and split into clauses.
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        Dictionary with contract_id, source_file, and clauses list
    """
    contract_id = pdf_path.stem  # e.g. "UF-638_SHCC_CM_signed_contract-1"
    
    # Extract text
    raw_text = extract_text_from_pdf(pdf_path)
    
    # Split into clauses
    clauses = split_into_clauses(raw_text)
    
    return {
        "contract_id": contract_id,
        "source_file": str(pdf_path.relative_to(BASE_DIR)),
        "clauses": clauses,
    }


def save_contract_clauses(data: Dict[str, Any]) -> Path:
    """
    Save processed contract clauses to a JSON file.
    
    Args:
        data: Dictionary with contract_id and clauses
        
    Returns:
        Path to the saved JSON file
    """
    out_path = PROCESSED_DIR / f"{data['contract_id']}_clauses.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return out_path


def build_all_clauses_index() -> None:
    """
    Build an aggregate index of all clauses from all processed contracts.
    
    Reads all *_clauses.json files in PROCESSED_DIR and creates a flat list
    in all_clauses.json for convenient indexing.
    """
    all_clauses: List[Dict[str, Any]] = []
    
    for file in PROCESSED_DIR.glob("*_clauses.json"):
        if file.name == "all_clauses.json":
            continue  # Skip the aggregate file itself
        
        with file.open("r", encoding="utf-8") as f:
            obj = json.load(f)
        
        contract_id = obj["contract_id"]
        for idx, clause in enumerate(obj.get("clauses", [])):
            # Generate unique ID by including index to handle duplicate local_ids
            unique_id = f"{contract_id}__{clause['local_id']}__{idx}"
            all_clauses.append({
                "id": unique_id,
                "contract_id": contract_id,
                "local_id": clause["local_id"],
                "clause_type": clause.get("clause_type", "unknown"),
                "section_path": clause.get("section_path", []),  # Include section_path
                "text": clause["text"],
            })
    
    # Save aggregate file
    out_path = PROCESSED_DIR / "all_clauses.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump({"clauses": all_clauses}, f, indent=2, ensure_ascii=False)
    
    print(f"  → Aggregated {len(all_clauses)} clauses from {len(list(PROCESSED_DIR.glob('*_clauses.json'))) - 1} contracts")


def main() -> None:
    """
    Main entrypoint: process all PDFs in RAW_DIR and build clause JSONs.
    """
    print(f"RAW_DIR: {RAW_DIR}")
    print(f"PROCESSED_DIR: {PROCESSED_DIR}")
    
    pdf_files = sorted(RAW_DIR.glob("*.pdf"))
    
    if not pdf_files:
        print("No PDF files found in RAW_DIR.")
        return
    
    print(f"Found {len(pdf_files)} PDF file(s) to process.\n")
    
    all_results = []
    for pdf in pdf_files:
        print(f"Processing {pdf.name}...")
        try:
            data = process_contract_pdf(pdf)
            out_path = save_contract_clauses(data)
            print(f"  → Saved {len(data['clauses'])} clauses to {out_path.name}")
            all_results.append(data)
        except Exception as e:
            print(f"  → ERROR processing {pdf.name}: {e}")
            continue
    
    # Build aggregate
    if all_results:
        print("\nBuilding aggregate index...")
        build_all_clauses_index()
        print("Done. Built aggregate all_clauses.json.")
    else:
        print("No contracts were successfully processed.")


if __name__ == "__main__":
    main()


