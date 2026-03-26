"""
Index contract clauses into ChromaDB vector store.

Reads processed clauses from all_clauses.json, computes embeddings,
and stores them in a persistent Chroma collection for retrieval.
"""

from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Any, Tuple
import json
import chromadb
from sentence_transformers import SentenceTransformer

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "contracts" / "processed"
CHROMA_DIR = BASE_DIR / "chroma" / "contract_clauses"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

COLLECTION_NAME = "contract_clauses"


def load_all_clauses() -> List[Dict[str, Any]]:
    """
    Load all clauses from the processed clauses_with_kpis.json file.
    
    Expected format:
    {
        "clauses": [
            {
                "id": "...",
                "contract_id": "...",
                "local_id": "...",
                "clause_type": "...",
                "section_path": [...],
                "text": "...",
                "primary_category": "...",
                "secondary_categories": [...],
                "frictions": [...],
                "kpis_impacted": [...]
            },
            ...
        ]
    }
    
    Returns:
        List of clause dictionaries with enriched metadata
        Returns empty list if file is missing or has no clauses
    """
    clauses_file = PROCESSED_DIR / "clauses_with_kpis.json"
    
    if not clauses_file.exists():
        print(f"Clauses file not found: {clauses_file}")
        print("Did you run src/kpi_classifier.py first?")
        return []
    
    with clauses_file.open("r", encoding="utf-8") as f:
        data = json.load(f)
    
    clauses = data.get("clauses", [])
    
    # Validate and filter clauses
    valid_clauses = []
    for clause in clauses:
        if not isinstance(clause, dict):
            continue
        if not clause.get("text") or not clause.get("id"):
            continue  # Skip clauses without text or ID
        valid_clauses.append(clause)
    
    print(f"Loaded {len(valid_clauses)} valid clauses from {clauses_file.name}")
    return valid_clauses


def build_embeddings(clauses: List[Dict[str, Any]]) -> Tuple[List[str], List[str], List[Dict[str, Any]], List[List[float]]]:
    """
    Build embeddings for clauses using sentence-transformers.
    
    Args:
        clauses: List of clause dictionaries
        
    Returns:
        Tuple of (ids, documents, metadatas, embeddings)
    """
    print("Initializing embedding model...")
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    
    # Extract data from clauses
    ids = [c["id"] for c in clauses]
    documents = [c["text"] for c in clauses]
    
    # Build metadatas - ChromaDB doesn't accept empty lists, convert to strings or None
    metadatas = []
    for c in clauses:
        # Convert list fields to comma-separated strings for ChromaDB compatibility
        section_path = c.get("section_path", [])
        secondary_categories = c.get("secondary_categories", [])
        frictions = c.get("frictions", [])
        kpis_impacted = c.get("kpis_impacted", [])
        
        metadata = {
            "contract_id": c.get("contract_id", ""),
            "local_id": c.get("local_id", ""),
            "clause_type": c.get("clause_type", "unknown"),
            "section_path": ", ".join(section_path) if section_path else "",
            "primary_category": c.get("primary_category", "Other"),
            "secondary_categories": ", ".join(secondary_categories) if secondary_categories else "",
            "frictions": ", ".join(frictions) if frictions else "",
            "kpis_impacted": ", ".join(kpis_impacted) if kpis_impacted else "",
        }
        metadatas.append(metadata)
    
    # Compute embeddings
    print(f"Computing embeddings for {len(documents)} clauses...")
    embeddings = model.encode(documents, convert_to_numpy=True).tolist()
    
    print(f"Generated {len(embeddings)} embeddings (dimension: {len(embeddings[0]) if embeddings else 0})")
    
    return ids, documents, metadatas, embeddings


def index_clauses() -> None:
    """
    Index clauses into ChromaDB collection.
    
    Loads clauses, computes embeddings, and stores them in a persistent Chroma collection.
    """
    # Initialize persistent Chroma client
    print(f"Initializing ChromaDB client at {CHROMA_DIR}...")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(name=COLLECTION_NAME)
    
    # Load clauses
    clauses = load_all_clauses()
    if not clauses:
        print("No clauses to index.")
        return
    
    # Build embeddings
    ids, documents, metadatas, embeddings = build_embeddings(clauses)
    
    # Add to collection
    print(f"Adding {len(ids)} clauses to Chroma collection '{COLLECTION_NAME}'...")
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )
    
    # Verify
    count = collection.count()
    print(f"✓ Indexed {count} clauses into collection '{COLLECTION_NAME}' at '{CHROMA_DIR}'")
    
    # Print example metadata for debugging
    if metadatas:
        print(f"\nExample metadata (first clause):")
        example_meta = metadatas[0]
        for key, value in example_meta.items():
            if isinstance(value, list) and len(value) > 3:
                print(f"  {key}: {value[:3]}... (truncated, {len(value)} items)")
            else:
                print(f"  {key}: {value}")


def main() -> None:
    """
    Main entrypoint: load clauses and index into ChromaDB.
    """
    print(f"Loading clauses from {PROCESSED_DIR / 'clauses_with_kpis.json'}")
    clauses = load_all_clauses()
    if not clauses:
        print("No clauses to index. Did you run src/kpi_classifier.py?")
        return
    
    index_clauses()
    print("Done.")


if __name__ == "__main__":
    main()

