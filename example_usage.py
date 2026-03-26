#!/usr/bin/env python3
"""
Example usage of the Static RAG backend.

This script demonstrates how to use the orchestrator to run different tasks.
"""

from src.orchestrator import create_example_orchestrator


def main():
    """Run example tasks."""
    # Create orchestrator with default pipelines
    print("Creating orchestrator...")
    orchestrator = create_example_orchestrator()
    
    # List all registered pipelines
    print("\nRegistered pipelines:")
    for key, pipeline_ids in orchestrator.list_pipelines().items():
        print(f"  {key}: {pipeline_ids}")
    
    # Example 1: Extract clause
    print("\n" + "="*60)
    print("Example 1: Extract clause")
    print("="*60)
    extract_result = orchestrator.run_task(
        "extract",
        "escalation",
        {
            "raw_text": "The contract price shall be adjusted quarterly based on the Consumer Price Index (CPI) with a base rate of 2.5% per annum."
        }
    )
    print(f"Pipeline used: {extract_result.get('__pipeline_id')}")
    print(f"Retrieved docs: {extract_result.get('__retrieved_ids')}")
    print(f"Result keys: {list(extract_result.keys())}")
    
    # Example 2: Map to standard
    print("\n" + "="*60)
    print("Example 2: Map to standard clause")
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
    print(f"Pipeline used: {map_result.get('__pipeline_id')}")
    print(f"Retrieved docs: {map_result.get('__retrieved_ids')}")
    print(f"Result keys: {list(map_result.keys())}")
    
    # Example 3: Generate smart contract
    print("\n" + "="*60)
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
    print(f"Pipeline used: {sc_result.get('__pipeline_id')}")
    print(f"Retrieved docs: {sc_result.get('__retrieved_ids')}")
    print(f"Result keys: {list(sc_result.keys())}")
    
    print("\n" + "="*60)
    print("All examples completed!")
    print("="*60)
    print("\nNote: Current implementation uses stubbed LLM responses.")
    print("Replace LLMClient.generate() with actual API calls for production use.")


if __name__ == "__main__":
    main()










