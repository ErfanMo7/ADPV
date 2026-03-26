"""
Data models for clause extraction and classification.

Defines core dataclasses for Clause and Contract structures.
"""

from dataclasses import dataclass
from typing import Optional, List, Dict


@dataclass
class Clause:
    """Represents a single clause extracted from a contract."""
    id: str
    text: str
    contract_id: str
    section_id: Optional[str] = None
    heading: Optional[str] = None
    category: Optional[str] = None  # one of the standard categories
    local_id: Optional[str] = None  # original local identifier from JSON


@dataclass
class Contract:
    """Represents a contract with its clauses."""
    id: str
    name: str
    clauses: List[Clause]


