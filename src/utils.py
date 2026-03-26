"""
Utility functions for query building, post-processing, and data transformation.
"""

from __future__ import annotations
import json
import re
from typing import Any, Optional, Tuple, Dict


def build_query(task: str, clause_type: str, input_payload: Dict) -> Tuple[str, Dict]:
    """
    Build retrieval query string and metadata filters from task inputs.
    
    If kpi or friction keys are present in input_payload, they are added to the metadata
    filter (for vector store implementations that support metadata filtering, e.g. ChromaVectorStore).
    
    Args:
        task: Task name ("extract", "map_standard", "generate_sc")
        clause_type: Type of clause (e.g., "escalation", "payment", "ld")
        input_payload: Input data for the task (may include optional "kpi" and "friction" keys)
        
    Returns:
        Tuple of (query_string, metadata_dict)
    """
    metadata = {}
    # Only add clause_type if it's not "unknown" (most clauses are "unknown" so this filter is too strict)
    # For now, we'll rely on KPI/friction filters and semantic search
    # TODO: Once clause_type classification improves, re-enable this filter
    # if clause_type != "unknown":
    #     metadata["clause_type"] = clause_type
    
    # Extract optional KPI and friction filters
    kpi = input_payload.get("kpi")
    friction = input_payload.get("friction")
    
    if kpi:
        metadata["kpis_impacted"] = kpi
    
    if friction:
        metadata["frictions"] = friction
    
    if task == "extract":
        # For extraction, query based on raw text and clause type
        raw_text = input_payload.get("raw_text", "")
        query = f"{clause_type} clause {raw_text[:200]}"  # Truncate for query
        # Don't add "task" to metadata - it's not in ChromaDB
        
    elif task == "map_standard":
        # For mapping, query based on extracted clause content
        extracted = input_payload.get("extracted_clause", {})
        # Extract key terms from extracted clause
        query = f"standard {clause_type} clause"
        if isinstance(extracted, dict):
            # Try to extract meaningful terms
            text_parts = [str(v) for v in extracted.values() if isinstance(v, str)]
            if text_parts:
                query += " " + " ".join(text_parts[:3])
        # Don't add "task" or "document_type" to metadata - they're not in ChromaDB
        
    elif task == "generate_sc":
        # For SC generation, query based on contract parameters
        sc_params = input_payload.get("sc_params", {})
        query = f"smart contract {clause_type} template"
        # Don't add "task" or "document_type" to metadata - they're not in ChromaDB
        
    else:
        query = f"{clause_type} {task}"
    
    return query, metadata


def post_process(task: str, clause_type: str, raw_output: str) -> Dict:
    """
    Post-process raw LLM output into structured JSON.
    
    Handles common issues like markdown code blocks, extra text, etc.
    
    Args:
        task: Task name
        clause_type: Clause type
        raw_output: Raw text output from LLM
        
    Returns:
        Parsed dictionary
    """
    # Try to extract JSON from markdown code blocks
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', raw_output, re.DOTALL)
    if json_match:
        raw_output = json_match.group(1)
    
    # Try to find JSON object in the output
    json_match = re.search(r'\{.*\}', raw_output, re.DOTALL)
    if json_match:
        raw_output = json_match.group(0)
    
    try:
        result = json.loads(raw_output)
        return result
    except json.JSONDecodeError as e:
        # If parsing fails, print debug info and return structured error
        print(f"[DEBUG] JSON parsing failed for {task}/{clause_type}:")
        print(f"  Error: {e}")
        print(f"  Raw output (first 300 chars): {raw_output[:300]}...")
        return {
            "error": "Failed to parse LLM output as JSON",
            "raw_output": raw_output[:500],  # Truncate for logging
            "task": task,
            "clause_type": clause_type
        }


def extracted_to_sc_params(extracted_clause: Dict, mapping_record: Optional[Dict] = None) -> Dict:
    """
    Transform extracted clause data and optional mapping into smart contract parameters.
    
    Specialized for payment clauses. Assumes extracted_clause has structure like:
    {
        "clause_type": "payment",
        "payment_terms": "...",
        "payment_schedule": [
            {"milestone": "...", "percentage": 10, "due_days": 30},
            ...
        ],
        "late_payment_penalty": {
            "rate": 0.05,
            "calculation_method": "per_annum"
        }
    }
    
    Args:
        extracted_clause: Extracted clause dictionary
        mapping_record: Optional mapping result from map_standard task
        
    Returns:
        Dictionary of smart contract parameters aligned with schemas/sc_params_payment_v1.json
    """
    clause_type = extracted_clause.get("clause_type", "")
    
    # Base structure for payment clauses
    if clause_type == "payment":
        # Extract payment schedule
        payment_schedule = extracted_clause.get("payment_schedule", [])
        sc_schedule = []
        
        for i, milestone in enumerate(payment_schedule):
            if isinstance(milestone, dict):
                sc_schedule.append({
                    "milestone_id": milestone.get("milestone", f"milestone_{i}"),
                    "amount": None,  # TODO: Compute from percentage and total contract value
                    "due_timestamp": None,  # TODO: Derive from due_days externally (needs contract start date)
                })
        
        # Extract late payment penalty
        late_penalty = extracted_clause.get("late_payment_penalty", {})
        late_fee_rate_bps = None
        if isinstance(late_penalty, dict):
            rate = late_penalty.get("rate")
            if rate is not None:
                # Convert to basis points (e.g., 0.05 = 5% = 500 bps)
                late_fee_rate_bps = int(rate * 10000)
        
        sc_params = {
            "contract_address": extracted_clause.get("contract_address", ""),
            "payment_schedule": sc_schedule,
            "late_fee_rate_bps": late_fee_rate_bps,
            "payment_token_address": extracted_clause.get("payment_token_address", ""),
            # Context for generator
            "original_clause_text": extracted_clause.get("raw_text", ""),
            "standard_clause_id": mapping_record.get("matched_standard_id") if mapping_record else None,
            "mapping_confidence": mapping_record.get("confidence") if mapping_record else None,
        }
        
        return sc_params
    
    # Fallback for other clause types (preserve existing behavior)
    sc_params = {
        "extracted_data": extracted_clause,
        "mapped_standard_id": mapping_record.get("matched_standard_id") if mapping_record else None,
        "mapping_confidence": mapping_record.get("confidence") if mapping_record else None,
    }
    
    # TODO: Add transformations for other clause types (escalation, ld, etc.)
    # TODO: Compute actual amounts and timestamps from payment_schedule
    # TODO: Handle multiple payment schedules
    # TODO: Support other clause types (escalation, liquidated damages, etc.)
    
    return sc_params


def load_schema(schema_path: str) -> Dict:
    """
    Load a JSON schema file.
    
    Args:
        schema_path: Path to schema JSON file
        
    Returns:
        Schema dictionary
    """
    try:
        with open(schema_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        return {}

