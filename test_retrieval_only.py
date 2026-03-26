#!/usr/bin/env python3
"""
Test retrieval only (no LLM calls) to verify ChromaDB indexing and filtering.

Tests different filter combinations to see what's actually in the index.
"""

from src.retrievers import ChromaVectorStore, Retriever
from src.utils import build_query


def test_retrieval():
    """Test retrieval with various filter combinations."""
    print("="*70)
    print("Retrieval Test (No LLM Calls)")
    print("="*70)
    print()
    
    # Create retriever
    print("Initializing ChromaDB retriever...")
    try:
        store = ChromaVectorStore(collection_name="contract_clauses")
        retriever = Retriever(store, default_k=5)
        print("✓ Retriever created\n")
    except Exception as e:
        print(f"✗ Error: {e}")
        return
    
    # Test 1: No filters
    print("="*70)
    print("Test 1: No filters (retrieve any clauses)")
    print("="*70)
    results = retriever.retrieve("payment escalation clause", metadata=None, k=5)
    print(f"Retrieved {len(results)} documents")
    if results:
        for i, doc in enumerate(results[:3], 1):
            print(f"\n  Doc {i}:")
            print(f"    ID: {doc.get('id', 'N/A')}")
            print(f"    Text: {doc.get('text', '')[:100]}...")
            print(f"    Metadata: {doc.get('metadata', {})}")
            print(f"    Score: {doc.get('score', 0):.3f}")
    print()
    
    # Test 2: Only clause_type filter
    print("="*70)
    print("Test 2: Filter by clause_type='escalation'")
    print("="*70)
    results = retriever.retrieve("payment escalation", metadata={"clause_type": "escalation"}, k=5)
    print(f"Retrieved {len(results)} documents")
    if results:
        for i, doc in enumerate(results[:2], 1):
            print(f"\n  Doc {i}:")
            print(f"    ID: {doc.get('id', 'N/A')}")
            print(f"    Frictions: {doc.get('metadata', {}).get('frictions', [])}")
            print(f"    KPIs: {doc.get('metadata', {}).get('kpis_impacted', [])}")
    print()
    
    # Test 3: Only friction filter
    print("="*70)
    print("Test 3: Filter by friction='Payment Friction'")
    print("="*70)
    results = retriever.retrieve("payment", metadata={"frictions": "Payment Friction"}, k=5)
    print(f"Retrieved {len(results)} documents")
    if results:
        for i, doc in enumerate(results[:2], 1):
            print(f"\n  Doc {i}:")
            print(f"    ID: {doc.get('id', 'N/A')}")
            print(f"    Frictions: {doc.get('metadata', {}).get('frictions', [])}")
            print(f"    KPIs: {doc.get('metadata', {}).get('kpis_impacted', [])}")
    print()
    
    # Test 4: Only KPI filter
    print("="*70)
    print("Test 4: Filter by kpi='COI'")
    print("="*70)
    results = retriever.retrieve("cost overrun", metadata={"kpis_impacted": "COI"}, k=5)
    print(f"Retrieved {len(results)} documents")
    if results:
        for i, doc in enumerate(results[:2], 1):
            print(f"\n  Doc {i}:")
            print(f"    ID: {doc.get('id', 'N/A')}")
            print(f"    Frictions: {doc.get('metadata', {}).get('frictions', [])}")
            print(f"    KPIs: {doc.get('metadata', {}).get('kpis_impacted', [])}")
    print()
    
    # Test 5: Combined filters (KPI + friction, without clause_type since it's mostly "unknown")
    print("="*70)
    print("Test 5: Combined filters (KPI + friction)")
    print("="*70)
    query, metadata = build_query(
        "extract",
        "escalation",
        {
            "raw_text": "payment adjustment",
            "kpi": "COI",
            "friction": "Payment Friction"
        }
    )
    # Remove clause_type filter since most clauses have "unknown"
    metadata.pop("clause_type", None)
    metadata.pop("task", None)  # Also remove task as it's not in metadata
    print(f"Query: {query[:80]}...")
    print(f"Metadata filters: {metadata}")
    results = retriever.retrieve(query, metadata=metadata, k=5)
    print(f"\nRetrieved {len(results)} documents")
    if results:
        for i, doc in enumerate(results[:2], 1):
            print(f"\n  Doc {i}:")
            print(f"    ID: {doc.get('id', 'N/A')}")
            print(f"    Frictions: {doc.get('metadata', {}).get('frictions', [])}")
            print(f"    KPIs: {doc.get('metadata', {}).get('kpis_impacted', [])}")
            print(f"    Score: {doc.get('score', 0):.3f}")
    else:
        print("\n⚠️ No results with combined filters. Try looser filters above.")
    print()
    
    print("="*70)
    print("Retrieval test complete!")
    print("="*70)


if __name__ == "__main__":
    test_retrieval()

