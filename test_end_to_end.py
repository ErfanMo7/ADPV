#!/usr/bin/env python3
"""
End-to-end test of the escalation clause pipeline.

Tests the full flow:
1. Extract clause from raw text
2. Map to standard clause
3. Generate smart contract

Prerequisites:
- Set OPENAI_API_KEY environment variable
- Run src/data_loader.py to extract clauses
- Run src/index_clauses.py to index into ChromaDB
"""

from src.orchestrator import create_chroma_orchestrator
from src.utils import extracted_to_sc_params


def main():
    """Run end-to-end escalation pipeline test."""
    print("="*70)
    print("End-to-End Escalation Clause Pipeline Test")
    print("="*70)
    print()
    
    # Create orchestrator with ChromaDB
    print("Initializing ChromaDB orchestrator...")
    try:
        orchestrator = create_chroma_orchestrator(model_name="gpt-4o-mini")
        print("✓ Orchestrator created\n")
    except Exception as e:
        print(f"✗ Error creating orchestrator: {e}")
        print("\nMake sure you've:")
        print("  1. Set OPENAI_API_KEY environment variable")
        print("  2. Run: python3 src/data_loader.py")
        print("  3. Run: python3 src/index_clauses.py")
        print("  4. Installed: pip install openai chromadb sentence-transformers")
        return
    
    # Test clause text
    raw_clause_text = (
        "The contract price shall be adjusted quarterly based on the "
        "Consumer Price Index (CPI) with a base rate of 2.5% per annum."
    )
    
    # ============================================================
    # Step 1: Extraction
    # ============================================================
    print("="*70)
    print("STEP 1: Extract clause from raw text")
    print("="*70)
    print(f"Input text: {raw_clause_text}\n")
    
    try:
        extract_res = orchestrator.run_task(
            "extract",
            "escalation",
            {"raw_text": raw_clause_text}
        )
        
        print("\nExtraction Result:")
        if "error" in extract_res:
            print(f"  ⚠ Error: {extract_res.get('error')}")
            print(f"  Raw output preview: {extract_res.get('raw_output', '')[:200]}...")
            # Use fallback data for next steps
            extracted_clause = {
                "clause_type": "escalation",
                "adjustment_frequency": "quarterly",
                "index_type": "CPI",
                "base_rate": 0.025,
            }
        else:
            print(f"  ✓ Successfully extracted clause data")
            extracted_clause = extract_res
            # Pretty print the extracted data
            import json
            print(f"  Extracted data:\n{json.dumps(extracted_clause, indent=2)}")
    except Exception as e:
        print(f"  ✗ Exception during extraction: {e}")
        extracted_clause = {
            "clause_type": "escalation",
            "adjustment_frequency": "quarterly",
            "index_type": "CPI",
            "base_rate": 0.025,
        }
    
    print()
    
    # ============================================================
    # Step 2: Map to standard
    # ============================================================
    print("="*70)
    print("STEP 2: Map extracted clause to standard clause")
    print("="*70)
    print(f"Using extracted clause data\n")
    
    try:
        map_res = orchestrator.run_task(
            "map_standard",
            "escalation",
            {"extracted_clause": extracted_clause}
        )
        
        print("\nMapping Result:")
        if "error" in map_res:
            print(f"  ⚠ Error: {map_res.get('error')}")
            print(f"  Raw output preview: {map_res.get('raw_output', '')[:200]}...")
            mapping_record = None
        else:
            print(f"  ✓ Successfully mapped to standard")
            mapping_record = map_res
            # Pretty print the mapping result
            import json
            print(f"  Mapping result:\n{json.dumps(mapping_record, indent=2)}")
    except Exception as e:
        print(f"  ✗ Exception during mapping: {e}")
        mapping_record = None
    
    print()
    
    # ============================================================
    # Step 3: Generate smart contract
    # ============================================================
    print("="*70)
    print("STEP 3: Generate smart contract from parameters")
    print("="*70)
    
    # Build SC parameters
    sc_params = extracted_to_sc_params(
        extracted_clause=extracted_clause,
        mapping_record=mapping_record
    )
    
    print(f"SC Parameters:\n{json.dumps(sc_params, indent=2)}\n")
    
    try:
        sc_res = orchestrator.run_task(
            "generate_sc",
            "escalation",
            {"sc_params": sc_params}
        )
        
        print("\nSmart Contract Generation Result:")
        if "error" in sc_res:
            print(f"  ⚠ Error: {sc_res.get('error')}")
            print(f"  Raw output preview: {sc_res.get('raw_output', '')[:200]}...")
        else:
            print(f"  ✓ Successfully generated smart contract")
            # Pretty print the SC result
            import json
            print(f"  Result:\n{json.dumps(sc_res, indent=2)}")
    except Exception as e:
        print(f"  ✗ Exception during SC generation: {e}")
    
    print()
    print("="*70)
    print("End-to-end test complete!")
    print("="*70)
    print("\nNote: Review the debug output above to tune prompts and schemas.")


if __name__ == "__main__":
    import json  # Import at module level for pretty printing
    main()








