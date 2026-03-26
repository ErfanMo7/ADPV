"""
Prompt building utilities for different RAG tasks.

Each function constructs prompts tailored to specific tasks with proper
instructions for structured output.
"""

from __future__ import annotations
import json
from typing import Any, List, Dict


def build_extract_prompt(clause_text: str, clause_type: str, schema_json: Dict, context_docs: List[Dict]) -> str:
    """
    Build prompt for clause extraction task.
    
    Args:
        clause_text: Raw clause text to extract from
        clause_type: Type of clause (e.g., "escalation", "payment", "ld")
        schema_json: JSON schema defining the expected output structure
        context_docs: Retrieved context documents for reference
        
    Returns:
        Formatted prompt string
    """
    context_str = "\n\n".join([
        f"Document {i+1}:\n{doc.get('text', '')}"
        for i, doc in enumerate(context_docs)
    ])
    
    schema_str = json.dumps(schema_json, indent=2)
    
    prompt = f"""You are an expert contract analyst specializing in construction contracts.

Task: Extract structured information from a {clause_type} clause.

Raw Clause Text:
{clause_text}

Relevant Context Documents:
{context_str}

Expected Output Schema:
{schema_str}

Instructions:
1. Analyze the raw clause text carefully.
2. Use the context documents to understand standard practices and terminology.
3. Extract all relevant information according to the schema.
4. Output ONLY valid JSON that strictly conforms to the provided schema.
5. Do not include any explanatory text outside the JSON structure.
6. If a field cannot be determined from the text, use null or an appropriate default value.

Output the extracted data as JSON:"""
    
    return prompt


def build_map_standard_prompt(extracted_clause: Dict, standard_candidates: List[Dict]) -> str:
    """
    Build prompt for mapping extracted clause to a standard clause.
    
    Args:
        extracted_clause: Extracted clause data (from extraction task)
        standard_candidates: List of candidate standard clauses to match against
        
    Returns:
        Formatted prompt string
    """
    extracted_str = json.dumps(extracted_clause, indent=2)
    
    candidates_str = "\n\n".join([
        f"Standard Clause {i+1} (ID: {cand.get('id', 'unknown')}):\n"
        f"Text: {cand.get('text', '')}\n"
        f"Metadata: {json.dumps(cand.get('metadata', {}), indent=2)}"
        for i, cand in enumerate(standard_candidates)
    ])
    
    prompt = f"""You are an expert contract analyst matching clauses to industry standards.

Task: Map an extracted clause to ALL relevant standard clauses, ranked by confidence.

Extracted Clause Data:
{extracted_str}

Candidate Standard Clauses:
{candidates_str}

Instructions:
1. Compare the extracted clause with each candidate standard clause.
2. Consider semantic similarity, key terms, and structural alignment.
3. Rank ALL candidate clauses by confidence (0.0 to 1.0).
4. For each match, identify potential remedies (e.g., "MilestonePayment", "LateFee", "DisputeResolution", "InformationTransparency").
5. Output STRICT JSON with the following structure:
   {{
     "matched_standard_id": "<id of best match>",
     "confidence": <float between 0.0 and 1.0>,
     "mapping_rationale": "<brief explanation of why this match was chosen>",
     "differences": ["<list of key differences between extracted and standard>"],
     "remedy_type": "<primary remedy type>",
     "all_matches": [
       {{
         "standard_id": "<id>",
         "confidence": <float>,
         "remedy_type": "<remedy>",
         "differences": ["<list>"]
       }}
     ]
   }}
6. Include all matches with confidence >= 0.5 in the "all_matches" array, sorted by confidence (highest first).
7. If no good match exists (confidence < 0.5), set matched_standard_id to null and all_matches to [].

Output the mapping result as JSON:"""
    
    return prompt


def build_generate_sc_prompt(sc_params: Dict, template_snippets: List[Dict]) -> str:
    """
    Build prompt for smart contract generation (SC-RAG v1).
    
    Args:
        sc_params: Smart contract parameters (from extraction/mapping)
        template_snippets: Retrieved template code snippets for reference
        
    Returns:
        Formatted prompt string
    """
    params_str = json.dumps(sc_params, indent=2)
    
    templates_str = "\n\n".join([
        f"Template Snippet {i+1}:\n"
        f"```solidity\n{snippet.get('text', '')}\n```\n"
        f"Description: {snippet.get('metadata', {}).get('description', 'N/A')}"
        for i, snippet in enumerate(template_snippets)
    ])
    
    prompt = f"""You are an expert smart contract developer specializing in construction contract automation.

Task: Generate a smart contract implementation based on extracted contract parameters.

Contract Parameters:
{params_str}

Reference Template Snippets:
{templates_str}

Instructions:
1. Generate a complete, production-ready smart contract in Solidity.
2. Use the provided template snippets as reference for structure and patterns.
3. Implement all logic specified in the contract parameters.
4. Include proper error handling, access controls, and gas optimizations.
5. Add comprehensive comments explaining the contract logic.
6. Output your response in the following STRICT JSON format:
   {{
     "contract_code": "<complete Solidity code here>",
     "explanation": "<natural language explanation of the contract logic, key features, and how it implements the contract terms>",
     "key_functions": ["<list of main function names>"],
     "assumptions": ["<list of any assumptions made during generation>"]
   }}

Output the smart contract as JSON:"""
    
    return prompt

