"""
Rule-based clause classification.

Implements deterministic heuristics to classify clauses into standard categories.
"""

from typing import Optional
import re

from .models import Clause, Contract
from .clause_extraction import CLAUSE_CATEGORIES


# Category keywords (case-insensitive matching)
CATEGORY_KEYWORDS = {
    "payment": [
        "payment", "pay", "invoice", "retainage", "retention",
        "progress payment", "final payment", "amount due", "certificate",
        "payment certificate", "interim payment", "payment terms"
    ],
    "schedule": [
        "time", "schedule", "substantial completion", "completion date",
        "milestone", "delay", "extension of time", "EOT", "time for completion",
        "schedule delay", "time extension"
    ],
    "change_orders": [
        "change order", "variation", "change in the work", "extra work",
        "additional work", "modification", "change directive", "work change"
    ],
    "notices": [
        "notice", "written notice", "notify", "notification", "days' notice",
        "days notice", "prior notice", "advance notice"
    ],
    "submittals_approvals": [
        "submittal", "submit", "approval", "shop drawings", "RFIs",
        "review", "approve", "submittal schedule", "submittal review"
    ],
    "risk_allocation": [
        "indemnify", "indemnification", "hold harmless", "insurance",
        "risk", "liability", "damages", "warranty", "warrant"
    ],
    "disputes_claims": [
        "dispute", "claim", "mediation", "arbitration", "litigation",
        "dispute resolution", "DRB", "dispute resolution board", "claims procedure"
    ],
    "termination": [
        "termination", "terminate", "default", "suspension", "terminate for cause",
        "terminate for convenience", "suspension of work"
    ],
    "general_conditions": [
        "general conditions", "contract documents", "agreement", "contract for construction"
    ],
}


def classify_clause_text(
    text: str,
    heading: Optional[str] = None,
    section_id: Optional[str] = None
) -> str:
    """
    Return one of the standard categories based on rule-based heuristics.
    
    Priority order:
    1. Check heading for category keywords
    2. Check section_id for category patterns
    3. Check text for category keywords
    
    Args:
        text: Clause text
        heading: Optional heading text
        section_id: Optional section identifier
        
    Returns:
        One of the standard clause categories
    """
    text_lower = text.lower()
    heading_lower = (heading or "").lower()
    section_lower = (section_id or "").lower()
    
    # Combine all text for keyword search
    search_text = f"{heading_lower} {section_lower} {text_lower}"
    
    # Score each category based on keyword matches
    category_scores: dict[str, int] = {}
    
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            # Count occurrences (case-insensitive)
            pattern = re.compile(re.escape(keyword), re.IGNORECASE)
            matches = len(pattern.findall(search_text))
            score += matches
        
        # Weight heading matches more heavily
        if heading_lower:
            for keyword in keywords:
                if keyword in heading_lower:
                    score += 3  # Extra weight for heading matches
        
        if score > 0:
            category_scores[category] = score
    
    # If we have scores, return the highest scoring category
    if category_scores:
        best_category = max(category_scores.items(), key=lambda x: x[1])[0]
        return best_category
    
    # Check for general conditions patterns
    if any(term in search_text for term in ["general conditions", "contract documents", "agreement"]):
        return "general_conditions"
    
    # Default fallback
    return "other"


def assign_categories_to_contract(contract: Contract) -> Contract:
    """
    Applies classify_clause_text to all clauses in the contract and returns updated Contract.
    
    Args:
        contract: Contract with clauses (categories may be None)
        
    Returns:
        Contract with all clauses having assigned categories
    """
    updated_clauses = []
    for clause in contract.clauses:
        category = classify_clause_text(
            clause.text,
            clause.heading,
            clause.section_id
        )
        # Create new clause with category assigned
        updated_clause = Clause(
            id=clause.id,
            text=clause.text,
            contract_id=clause.contract_id,
            section_id=clause.section_id,
            heading=clause.heading,
            category=category,
            local_id=clause.local_id,
        )
        updated_clauses.append(updated_clause)
    
    return Contract(
        id=contract.id,
        name=contract.name,
        clauses=updated_clauses
    )


