#!/usr/bin/env python3
"""
Example KPI-aware RAG usage.

Demonstrates how to use the orchestrator with KPI and friction metadata filters
to retrieve clauses that are relevant to specific KPIs.

Prerequisites:
- Clauses have been extracted (run: python3 src/data_loader.py)
- Clauses have been indexed into ChromaDB (run: python3 src/index_clauses.py)
- Clauses have been enriched with KPIs/frictions (run: python3 src/kpi_classifier.py)
"""

from src.orchestrator import create_chroma_orchestrator
import json


def main():
    """Run KPI-aware RAG extraction example."""
    print("="*70)
    print("KPI-Aware RAG Example")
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
        print("  3. Run: python3 src/kpi_classifier.py")
        print("  4. Run: python3 src/index_clauses.py")
        return
    
    # Set target KPI
    target_kpi = "COI"  # Cost Overrun Index
    target_friction = "Payment Friction"
    
    print(f"Target KPI: {target_kpi}")
    print(f"Target Friction: {target_friction}")
    print()
    
    # Example clause text
    raw_clause_text = (
        "The contract price shall be adjusted based on changes in material costs. "
        "Any increase in material prices exceeding 5% shall be subject to payment adjustment "
        "upon submission of supporting documentation."
    )
    
    print("="*70)
    print("Running KPI-aware extraction")
    print("="*70)
    print(f"Input text: {raw_clause_text}\n")
    
    try:
        # Run extraction with KPI and friction filters
        # Note: clause_type is set to "escalation" but most clauses have "unknown" as clause_type
        # The KPI and friction filters are the main filters that matter
        result = orchestrator.run_task(
            "extract",
            "escalation",  # This is used for query building, but clause_type filter may be too strict
            {
                "raw_text": raw_clause_text,
                "kpi": target_kpi,
                "friction": target_friction
            }
        )
        
        print("Results:")
        print(f"  Pipeline used: {result.get('__pipeline_id')}")
        print(f"  Retrieved {len(result.get('__retrieved_ids', []))} documents")
        print(f"  Retrieved IDs: {result.get('__retrieved_ids', [])[:5]}")
        if len(result.get('__retrieved_ids', [])) > 5:
            print(f"    ... and {len(result.get('__retrieved_ids', [])) - 5} more")
        print()
        
        # Print parsed result (truncated if large)
        if "error" in result:
            print("  ⚠ Error in result:")
            print(f"    {result.get('error')}")
            if result.get('raw_output'):
                print(f"    Raw output preview: {result.get('raw_output', '')[:200]}...")
        else:
            print("  ✓ Extraction successful")
            result_copy = {k: v for k, v in result.items() if not k.startswith("__")}
            result_str = json.dumps(result_copy, indent=2)
            if len(result_str) > 500:
                print(f"  Result (first 500 chars):\n{result_str[:500]}...")
            else:
                print(f"  Result:\n{result_str}")
        
    except Exception as e:
        print(f"  ✗ Exception during extraction: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    print("="*70)
    print("Done!")
    print("="*70)
    print("\nNote: The retrieval used metadata filters to find clauses with:")
    print(f"  - KPI: {target_kpi}")
    print(f"  - Friction: {target_friction}")
    print("\nThis ensures only relevant clauses are retrieved for the extraction task.")


if __name__ == "__main__":
    main()

