#!/usr/bin/env python3
"""
Example end-to-end RAG call using ChromaDB with real UF contract clauses.

Prerequisites:
1. Run src/data_loader.py to extract clauses from PDFs
2. Run src/index_clauses.py to embed and index clauses into ChromaDB
3. Have your LLM API key ready (or update LLMClient.generate() with real API calls)
"""

from src.orchestrator import create_chroma_orchestrator


def main():
    """Run example RAG queries using ChromaDB."""
    print("="*60)
    print("ChromaDB RAG Example")
    print("="*60)
    print()
    
    # Create orchestrator with ChromaDB
    print("Initializing ChromaDB orchestrator...")
    try:
        orchestrator = create_chroma_orchestrator(
            model_name="gpt-4",
            api_key=None  # TODO: Add your API key or update LLMClient
        )
        print("✓ Orchestrator created")
    except Exception as e:
        print(f"✗ Error creating orchestrator: {e}")
        print("\nMake sure you've:")
        print("  1. Run: python3 src/data_loader.py")
        print("  2. Run: python3 src/index_clauses.py")
        print("  3. Installed: pip install chromadb sentence-transformers")
        return
    
    print()
    print("Registered pipelines:")
    for key, pipeline_ids in orchestrator.list_pipelines().items():
        print(f"  {key}: {pipeline_ids}")
    print()
    
    # Example 1: Extract clause
    print("="*60)
    print("Example 1: Extract clause from raw text")
    print("="*60)
    extract_result = orchestrator.run_task(
        "extract",
        "escalation",
        {
            "raw_text": "The contract price shall be adjusted quarterly based on the Consumer Price Index (CPI) with a base rate of 2.5% per annum."
        }
    )
    print(f"Pipeline: {extract_result.get('__pipeline_id')}")
    print(f"Retrieved {len(extract_result.get('__retrieved_ids', []))} clauses from ChromaDB")
    print(f"Retrieved IDs: {extract_result.get('__retrieved_ids', [])[:3]}...")  # Show first 3
    print()
    
    # Example 2: Map to standard
    print("="*60)
    print("Example 2: Map extracted clause to standard")
    print("="*60)
    map_result = orchestrator.run_task(
        "map_standard",
        "escalation",
        {
            "extracted_clause": {
                "clause_type": "escalation",
                "adjustment_frequency": "quarterly",
                "index": "CPI",
                "base_rate": 0.025
            }
        }
    )
    print(f"Pipeline: {map_result.get('__pipeline_id')}")
    print(f"Retrieved {len(map_result.get('__retrieved_ids', []))} standard clauses")
    print()
    
    # Example 3: Generate smart contract
    print("="*60)
    print("Example 3: Generate smart contract")
    print("="*60)
    sc_result = orchestrator.run_task(
        "generate_sc",
        "escalation",
        {
            "sc_params": {
                "extracted_data": {"base_rate": 0.025, "frequency": "quarterly"},
                "mapped_standard_id": "standard_escalation_1"
            }
        }
    )
    print(f"Pipeline: {sc_result.get('__pipeline_id')}")
    print(f"Retrieved {len(sc_result.get('__retrieved_ids', []))} template snippets")
    print()
    
    print("="*60)
    print("Done!")
    print("="*60)
    print("\nNote: LLM responses are currently stubbed.")
    print("Update LLMClient.generate() with real API calls to see actual results.")


if __name__ == "__main__":
    main()








