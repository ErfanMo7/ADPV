"""
LLM-based clause type classifier.

Classifies clauses into semantic categories (Payment, Schedule/Time, Disputes/Claims, etc.)
using LLM-based classification with rule-based fallback.
"""

from __future__ import annotations
from typing import List, Dict, Any, Optional
from pathlib import Path
import json
import re

from .llm_client import LLMClient

# Allowed clause categories
CLAUSE_CATEGORIES = [
    "Payment",
    "Schedule/Time",
    "Disputes/Claims",
    "Governance/Approvals",
    "Information/Reporting",
    "Other"
]


def classify_clause_with_llm(
    text: str,
    section_path: Optional[List[str]] = None,
    model_name: str = "gpt-4o-mini"
) -> Dict[str, Any]:
    """
    Use LLM to classify a clause into primary and secondary categories.
    
    Args:
        text: Clause text
        section_path: Optional list of section headings (e.g., ["PART II", "ARTICLE 14"])
        model_name: LLM model name to use
        
    Returns:
        Dictionary with "primary_category", "secondary_categories", and optionally "raw_response"
        
    TODO: Replace with more efficient multi-class model for production use.
    TODO: Add confidence score outputs from the LLM classifier.
    """
    if not text or not text.strip():
        return {
            "primary_category": "Other",
            "secondary_categories": []
        }
    
    # Build context from section path
    context_str = ""
    if section_path:
        context_str = f"\n\nSection context: {' > '.join(section_path)}"
    
    # Build prompt
    categories_desc = "\n".join([
        f"- {cat}: " + {
            "Payment": "Clauses related to payment terms, invoices, retention, progress payments, cash flow",
            "Schedule/Time": "Clauses related to time for completion, delays, extensions, milestones, deadlines",
            "Disputes/Claims": "Clauses related to disputes, claims, arbitration, mediation, adjudication",
            "Governance/Approvals": "Clauses related to approvals, governance, change orders, variations, committees",
            "Information/Reporting": "Clauses related to reporting, documentation, records, information sharing, audits",
            "Other": "Any other type of clause not fitting the above categories"
        }.get(cat, cat)
        for cat in CLAUSE_CATEGORIES
    ])
    
    prompt = f"""You are an expert contract analyst classifying construction contract clauses.

Clause text:
{text}{context_str}

Available categories:
{categories_desc}

Task: Classify this clause into ONE primary category and optionally list secondary categories that also apply.

Output STRICT JSON only:
{{
  "primary_category": "<one of: Payment, Schedule/Time, Disputes/Claims, Governance/Approvals, Information/Reporting, Other>",
  "secondary_categories": ["<category>", "<category>"]
}}

Do not include any explanatory text outside the JSON."""
    
    try:
        client = LLMClient(model_name=model_name)
        raw_response = client.generate(prompt, temperature=0.0)
        
        # Try to extract JSON from response
        json_match = re.search(r'\{.*\}', raw_response, re.DOTALL)
        if json_match:
            raw_response = json_match.group(0)
        
        result = json.loads(raw_response)
        
        # Validate categories
        primary = result.get("primary_category", "Other")
        if primary not in CLAUSE_CATEGORIES:
            primary = "Other"
        
        secondary = result.get("secondary_categories", [])
        secondary = [cat for cat in secondary if cat in CLAUSE_CATEGORIES]
        
        return {
            "primary_category": primary,
            "secondary_categories": secondary,
            "raw_response": raw_response  # For debugging
        }
    except Exception as e:
        # If LLM fails, return Other and log
        print(f"[WARNING] LLM classification failed: {e}")
        return {
            "primary_category": "Other",
            "secondary_categories": [],
            "error": str(e)
        }


def classify_clause_rule_based(
    text: str,
    section_path: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Simple heuristic classifier used as fallback if LLM is unavailable.
    
    Args:
        text: Clause text
        section_path: Optional list of section headings
        
    Returns:
        Dictionary with "primary_category" and "secondary_categories"
    """
    if not text:
        return {
            "primary_category": "Other",
            "secondary_categories": []
        }
    
    text_lower = text.lower()
    section_lower = " ".join(section_path).lower() if section_path else ""
    combined_context = f"{text_lower} {section_lower}"
    
    # Category detection rules with scores
    category_scores: Dict[str, int] = {
        "Payment": 0,
        "Schedule/Time": 0,
        "Disputes/Claims": 0,
        "Governance/Approvals": 0,
        "Information/Reporting": 0,
    }
    
    # Payment keywords
    payment_keywords = ["payment", "invoice", "retention", "progress payment", "pay application", 
                       "cash flow", "remit", "milestone payment", "late payment", "interest",
                       "finance charge", "price", "cost"]
    if any(kw in combined_context for kw in payment_keywords):
        category_scores["Payment"] += 2
    if "payment" in section_lower or "price" in section_lower:
        category_scores["Payment"] += 1
    
    # Schedule/Time keywords
    schedule_keywords = ["time for completion", "delay", "extension of time", "deadline",
                        "milestone", "completion date", "schedule", "time period"]
    if any(kw in combined_context for kw in schedule_keywords):
        category_scores["Schedule/Time"] += 2
    if "time" in section_lower or "completion" in section_lower or "schedule" in section_lower:
        category_scores["Schedule/Time"] += 1
    
    # Disputes/Claims keywords
    dispute_keywords = ["dispute", "claim", "arbitration", "mediation", "litigation",
                       "adjudication", "dispute resolution", "notice of dispute",
                       "conciliation", "amicable settlement"]
    if any(kw in combined_context for kw in dispute_keywords):
        category_scores["Disputes/Claims"] += 2
    
    # Governance/Approvals keywords
    governance_keywords = ["approval", "governance", "committee", "change order", "variation",
                          "amendment", "approval process", "procedure", "escalation procedure",
                          "delegation", "authority"]
    if any(kw in combined_context for kw in governance_keywords):
        category_scores["Governance/Approvals"] += 2
    
    # Information/Reporting keywords
    info_keywords = ["reporting", "documentation", "record", "information", "data",
                    "transparency", "audit", "access to information", "notice",
                    "communication", "progress report", "document submission"]
    if any(kw in combined_context for kw in info_keywords):
        category_scores["Information/Reporting"] += 2
    
    # Find primary (highest score) and secondary categories
    sorted_categories = sorted(category_scores.items(), key=lambda x: -x[1])
    
    if sorted_categories[0][1] > 0:
        primary = sorted_categories[0][0]
        secondary = [cat for cat, score in sorted_categories[1:] if score > 0]
    else:
        primary = "Other"
        secondary = []
    
    return {
        "primary_category": primary,
        "secondary_categories": secondary
    }


def classify_clause(
    text: str,
    section_path: Optional[List[str]] = None,
    use_llm: bool = True,
    model_name: str = "gpt-4o-mini"
) -> Dict[str, Any]:
    """
    Classify a clause using LLM if available, otherwise fallback to rule-based.
    
    If OPENAI_API_KEY is missing or an error occurs, automatically fallback.
    
    Args:
        text: Clause text
        section_path: Optional list of section headings
        use_llm: Whether to attempt LLM classification
        model_name: LLM model name (if using LLM)
        
    Returns:
        Dictionary with "primary_category" and "secondary_categories"
    """
    if use_llm:
        try:
            result = classify_clause_with_llm(text, section_path, model_name)
            # If LLM returned an error, fallback
            if "error" not in result:
                return result
        except Exception as e:
            print(f"[WARNING] LLM classification failed, using rule-based fallback: {e}")
    
    # Fallback to rule-based
    return classify_clause_rule_based(text, section_path)








