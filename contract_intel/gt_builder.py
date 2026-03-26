"""
Ground Truth (GT) Builder - Deterministic clause extraction from raw text.

Parses raw contract text into clauses based on structural markers
(Article, Section, Clause numbers) to serve as ground truth.
"""

import re
from typing import List, Optional
from pathlib import Path

from .models import Clause, Contract


# Patterns for detecting clause boundaries
CLAUSE_BOUNDARY_PATTERNS = [
    # ARTICLE patterns
    r'^ARTICLE\s+([0-9IVX]+)',
    r'^Article\s+([0-9IVX]+)',
    r'^ARTICLE\s+([A-Z]+)',
    
    # Section patterns
    r'^Section\s+([0-9]+(?:\.[0-9]+)*)',
    r'^SECTION\s+([0-9]+(?:\.[0-9]+)*)',
    r'^§\s*([0-9]+(?:\.[0-9]+)*)',
    r'^§§\s*([0-9]+(?:\.[0-9]+)*)',
    
    # Sub-Clause patterns
    r'^Sub-Clause\s+([0-9]+(?:\.[0-9]+)*)',
    r'^Subclause\s+([0-9]+(?:\.[0-9]+)*)',
    
    # Numbered patterns (e.g., "1.1", "2.3.4")
    r'^([0-9]+(?:\.[0-9]+)+)\s+[A-Z]',  # Numbered clause at start of line
    r'^([0-9]+(?:\.[0-9]+)+)\s+[^0-9]',  # Numbered clause followed by text
]


def find_clause_boundaries(text: str) -> List[tuple[int, int, Optional[str]]]:
    """
    Find clause boundaries in raw text based on structural markers.
    
    Uses a simple line-by-line approach: detects patterns at the start of lines
    and treats each match as the start of a new clause.
    
    Args:
        text: Raw contract text
        
    Returns:
        List of tuples: (start_index, end_index, section_label)
        where section_label is the detected marker (e.g., "ARTICLE 1", "Section 2.1")
    """
    lines = text.split('\n')
    boundaries: List[tuple[int, int, Optional[str]]] = []
    
    # Track character positions
    char_positions: List[int] = [0]  # Start position of each line
    for i, line in enumerate(lines):
        char_positions.append(char_positions[-1] + len(line) + 1)  # +1 for newline
    
    clause_starts: List[tuple[int, Optional[str]]] = []
    
    # Find all clause start positions
    for i, line in enumerate(lines):
        line_stripped = line.strip()
        if not line_stripped:
            continue
        
        # Check if this line matches a clause boundary pattern
        matched = False
        for pattern in CLAUSE_BOUNDARY_PATTERNS:
            match = re.match(pattern, line_stripped, re.IGNORECASE)
            if match:
                clause_starts.append((char_positions[i], line_stripped[:100]))
                matched = True
                break
        
        # If no pattern matched but line looks like a heading (all caps, short)
        if not matched and len(line_stripped) < 100 and line_stripped.isupper() and len(line_stripped) > 5:
            # Potential heading - treat as clause start
            clause_starts.append((char_positions[i], line_stripped[:100]))
    
    # If no clause starts found, treat entire text as one clause
    if not clause_starts:
        return [(0, len(text), None)]
    
    # Build boundaries from clause starts
    for idx, (start_pos, label) in enumerate(clause_starts):
        # End position is start of next clause, or end of text
        if idx + 1 < len(clause_starts):
            end_pos = clause_starts[idx + 1][0]
        else:
            end_pos = len(text)
        
        boundaries.append((start_pos, end_pos, label))
    
    return boundaries


def build_gt_clauses_from_raw_text(
    text: str,
    contract_id: str,
    contract_name: str
) -> Contract:
    """
    Deterministically parse raw contract text into clauses based on
    structural markers (Article, Section, Clause numbers, etc.)
    to serve as ground truth (GT).
    
    Args:
        text: Raw contract text
        contract_id: Contract identifier
        contract_name: Human-readable contract name
        
    Returns:
        Contract object with extracted clauses
    """
    # Find clause boundaries
    boundaries = find_clause_boundaries(text)
    
    clauses: List[Clause] = []
    
    for idx, (start, end, label) in enumerate(boundaries):
        clause_text = text[start:end].strip()
        
        # Skip very short clauses (likely false positives)
        if len(clause_text) < 20:
            continue
        
        # Extract section_id and heading from label
        section_id = None
        heading = None
        
        if label:
            heading = label.strip()
            # Try to extract section number from label
            section_match = re.search(r'([0-9]+(?:\.[0-9]+)*)', label)
            if section_match:
                section_id = section_match.group(1)
        
        # Generate clause ID
        clause_id = f"{contract_id}_gt_clause_{idx}"
        if section_id:
            clause_id = f"{contract_id}_gt_{section_id}_{idx}"
        
        clause = Clause(
            id=clause_id,
            text=clause_text,
            contract_id=contract_id,
            section_id=section_id,
            heading=heading,
            local_id=section_id or str(idx),
        )
        clauses.append(clause)
    
    return Contract(
        id=contract_id,
        name=contract_name,
        clauses=clauses
    )


def load_gt_contract_from_file(
    path: str,
    contract_id: str,
    contract_name: str
) -> Contract:
    """
    Convenience function: read raw text from a file, call build_gt_clauses_from_raw_text,
    and return a Contract object.
    
    Args:
        path: Path to raw text file
        contract_id: Contract identifier
        contract_name: Human-readable contract name
        
    Returns:
        Contract object with GT clauses
    """
    file_path = Path(path)
    
    # TODO: If file doesn't exist, we could try to extract from PDF
    # For now, check if it exists
    if not file_path.exists():
        # Try alternative locations
        alt_paths = [
            Path("data/contracts/raw") / file_path.name,
            Path("raw") / file_path.name,
            file_path.parent / file_path.name,
        ]
        
        found = False
        for alt_path in alt_paths:
            if alt_path.exists():
                file_path = alt_path
                found = True
                break
        
        if not found:
            raise FileNotFoundError(
                f"GT text file not found: {path}\n"
                f"TODO: Add raw text files at {path} or extract from PDF"
            )
    
    with file_path.open("r", encoding="utf-8") as f:
        text = f.read()
    
    return build_gt_clauses_from_raw_text(text, contract_id, contract_name)

