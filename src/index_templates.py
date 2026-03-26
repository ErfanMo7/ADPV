"""
Index smart contract templates into ChromaDB vector store.

Reads SC templates from payment_sc_templates.json, computes embeddings,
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
TEMPLATES_DIR = BASE_DIR / "data" / "templates"
TEMPLATES_FILE = TEMPLATES_DIR / "payment_sc_templates.json"
CHROMA_DIR = BASE_DIR / "chroma" / "payment_sc_templates"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

COLLECTION_NAME = "payment_sc_templates"


def load_sc_templates() -> List[Dict[str, Any]]:
    """
    Load smart contract templates from payment_sc_templates.json.
    
    Expected format:
    {
        "templates": [
            {
                "id": "...",
                "clause_type": "...",
                "title": "...",
                "text": "...",
                "metadata": {
                    "description": "...",
                    "kpis_impacted": [...],
                    "frictions": [...]
                }
            },
            ...
        ]
    }
    
    Returns:
        List of template dictionaries
        Returns empty list if file is missing or has no templates
    """
    if not TEMPLATES_FILE.exists():
        print(f"Templates file not found: {TEMPLATES_FILE}")
        print("Please create data/templates/payment_sc_templates.json first.")
        return []
    
    try:
        with TEMPLATES_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        
        templates = data.get("templates", [])
        
        # Validate and filter templates
        valid_templates = []
        for tpl in templates:
            if not isinstance(tpl, dict):
                continue
            if not tpl.get("text") or not tpl.get("id"):
                continue  # Skip templates without text or ID
            valid_templates.append(tpl)
        
        print(f"Loaded {len(valid_templates)} valid SC templates from {TEMPLATES_FILE.name}")
        return valid_templates
    except json.JSONDecodeError as e:
        print(f"Error parsing templates file: {e}")
        return []
    except Exception as e:
        print(f"Error loading templates: {e}")
        return []


def build_embeddings(templates: List[Dict[str, Any]]) -> Tuple[List[str], List[str], List[Dict[str, Any]], List[List[float]]]:
    """
    Build embeddings for SC templates using sentence-transformers.
    
    Uses combined text: f"{title}\n\n{text}" for better semantic representation.
    
    Args:
        templates: List of template dictionaries
        
    Returns:
        Tuple of (ids, documents, metadatas, embeddings)
    """
    print("Initializing embedding model...")
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    
    # Extract data from templates
    ids = [t["id"] for t in templates]
    
    # Combine title and text for embeddings
    documents = []
    for t in templates:
        title = t.get("title", "")
        text = t.get("text", "")
        combined = f"{title}\n\n{text}" if title else text
        documents.append(combined)
    
    # Build metadatas - ChromaDB doesn't accept empty lists, convert to strings
    metadatas = []
    for t in templates:
        metadata = t.get("metadata", {})
        frictions = metadata.get("frictions", [])
        kpis_impacted = metadata.get("kpis_impacted", [])
        
        metadata_dict = {
            "id": t.get("id", ""),
            "clause_type": t.get("clause_type", ""),
            "title": t.get("title", ""),
            "description": metadata.get("description", ""),
            "frictions": ", ".join(frictions) if frictions else "",
            "kpis_impacted": ", ".join(kpis_impacted) if kpis_impacted else "",
        }
        metadatas.append(metadata_dict)
    
    # Compute embeddings
    print(f"Computing embeddings for {len(documents)} SC templates...")
    embeddings = model.encode(documents, convert_to_numpy=True).tolist()
    
    print(f"Generated {len(embeddings)} embeddings (dimension: {len(embeddings[0]) if embeddings else 0})")
    
    return ids, documents, metadatas, embeddings


def index_templates() -> None:
    """
    Index SC templates into ChromaDB collection.
    
    Loads templates, computes embeddings, and stores them in a persistent Chroma collection.
    """
    # Initialize persistent Chroma client
    print(f"Initializing ChromaDB client at {CHROMA_DIR}...")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(name=COLLECTION_NAME)
    
    # Load templates
    templates = load_sc_templates()
    if not templates:
        print("No SC templates to index.")
        return
    
    # Build embeddings
    ids, documents, metadatas, embeddings = build_embeddings(templates)
    
    # Add to collection
    print(f"Adding {len(ids)} SC templates to Chroma collection '{COLLECTION_NAME}'...")
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )
    
    # Verify
    count = collection.count()
    print(f"✓ Indexed {count} SC templates into collection '{COLLECTION_NAME}' at '{CHROMA_DIR}'")
    
    # Print example metadata for debugging
    if metadatas:
        print(f"\nExample metadata (first template):")
        example_meta = metadatas[0]
        for key, value in example_meta.items():
            print(f"  {key}: {value}")


def main() -> None:
    """
    Main entrypoint: load SC templates and index into ChromaDB.
    """
    print(f"Loading SC templates from {TEMPLATES_FILE}")
    templates = load_sc_templates()
    if not templates:
        print("No SC templates to index.")
        return
    
    index_templates()
    print("Done.")


if __name__ == "__main__":
    main()








