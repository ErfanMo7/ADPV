"""
Index standard clauses into ChromaDB vector store.

Reads standard clauses from standard_clauses.json, computes embeddings,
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
STANDARDS_DIR = BASE_DIR / "data" / "standards"
STANDARDS_FILE = STANDARDS_DIR / "standard_clauses.json"  # Legacy file
ENRICHED_STANDARDS_FILE = STANDARDS_DIR / "enriched" / "standard_clauses.json"  # New enriched file
CHROMA_DIR = BASE_DIR / "chroma" / "standard_clauses"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)
KG_DIR = BASE_DIR / "data" / "graph"
KG_DIR.mkdir(parents=True, exist_ok=True)
KG_FILE = KG_DIR / "standards_kg.json"

COLLECTION_NAME = "standard_clauses"


def load_standard_clauses() -> List[Dict[str, Any]]:
    """
    Load standard clauses from enriched standard_clauses.json (preferred) or legacy file.
    
    Tries enriched file first, falls back to legacy format.
    
    Returns:
        List of standard clause dictionaries
        Returns empty list if file is missing or has no standards
    """
    # Try enriched file first
    if ENRICHED_STANDARDS_FILE.exists():
        try:
            with ENRICHED_STANDARDS_FILE.open("r", encoding="utf-8") as f:
                data = json.load(f)
            
            clauses = data.get("clauses", [])
            
            # Validate and filter
            valid_clauses = []
            for clause in clauses:
                if not isinstance(clause, dict):
                    continue
                if not clause.get("text") or not clause.get("id"):
                    continue
                valid_clauses.append(clause)
            
            print(f"Loaded {len(valid_clauses)} enriched standard clauses from {ENRICHED_STANDARDS_FILE.name}")
            return valid_clauses
        except Exception as e:
            print(f"Error loading enriched standards: {e}, trying legacy file...")
    
    # Fallback to legacy file
    if STANDARDS_FILE.exists():
        try:
            with STANDARDS_FILE.open("r", encoding="utf-8") as f:
                data = json.load(f)
            
            standards = data.get("standards", [])
            
            # Validate and filter standards
            valid_standards = []
            for std in standards:
                if not isinstance(std, dict):
                    continue
                if not std.get("text") or not std.get("id"):
                    continue
                valid_standards.append(std)
            
            print(f"Loaded {len(valid_standards)} standard clauses from legacy file {STANDARDS_FILE.name}")
            return valid_standards
        except json.JSONDecodeError as e:
            print(f"Error parsing standards file: {e}")
            return []
        except Exception as e:
            print(f"Error loading standards: {e}")
            return []
    
    print(f"No standards file found. Please run standards_classifier.py first.")
    return []


def build_embeddings(standards: List[Dict[str, Any]]) -> Tuple[List[str], List[str], List[Dict[str, Any]], List[List[float]]]:
    """
    Build embeddings for standard clauses using sentence-transformers.
    
    Uses combined text: f"{title}\n\n{text}" for better semantic representation.
    
    Args:
        standards: List of standard clause dictionaries
        
    Returns:
        Tuple of (ids, documents, metadatas, embeddings)
    """
    print("Initializing embedding model...")
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    
    # Extract data from standards
    ids = [s["id"] for s in standards]
    
    # Combine title and text for embeddings
    documents = []
    for s in standards:
        title = s.get("title", "")
        text = s.get("text", "")
        combined = f"{title}\n\n{text}" if title else text
        documents.append(combined)
    
    # Build metadatas - ChromaDB doesn't accept empty lists, convert to strings
    metadatas = []
    for s in standards:
        metadata = s.get("metadata", {})
        frictions = metadata.get("frictions", [])
        kpis_impacted = metadata.get("kpis_impacted", [])
        remedy_tags = metadata.get("remedy_tags", [])
        
        # Support both enriched format (standard_family) and legacy (standard_set)
        standard_family = s.get("standard_family") or s.get("standard_set", "")
        
        metadata_dict = {
            "id": s.get("id", ""),
            "standard_family": standard_family,
            "standard_set": standard_family,  # For backward compatibility
            "clause_ref": s.get("clause_ref", ""),
            "clause_type": s.get("clause_type", "") or s.get("primary_category", ""),
            "title": s.get("title", ""),
            "frictions": ", ".join(frictions) if frictions else "",
            "kpis_impacted": ", ".join(kpis_impacted) if kpis_impacted else "",
            "remedy_tags": ", ".join(remedy_tags) if remedy_tags else "",
        }
        metadatas.append(metadata_dict)
    
    # Compute embeddings
    print(f"Computing embeddings for {len(documents)} standard clauses...")
    embeddings = model.encode(documents, convert_to_numpy=True).tolist()
    
    print(f"Generated {len(embeddings)} embeddings (dimension: {len(embeddings[0]) if embeddings else 0})")
    
    return ids, documents, metadatas, embeddings


def index_standards() -> None:
    """
    Index standard clauses into ChromaDB collection.
    
    Loads standards, computes embeddings, and stores them in a persistent Chroma collection.
    """
    # Initialize persistent Chroma client
    print(f"Initializing ChromaDB client at {CHROMA_DIR}...")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(name=COLLECTION_NAME)
    
    # Load standards
    standards = load_standard_clauses()
    if not standards:
        print("No standard clauses to index.")
        return
    
    # Build embeddings
    ids, documents, metadatas, embeddings = build_embeddings(standards)
    
    # Add to collection
    print(f"Adding {len(ids)} standard clauses to Chroma collection '{COLLECTION_NAME}'...")
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )
    
    # Verify
    count = collection.count()
    print(f"✓ Indexed {count} standard clauses into collection '{COLLECTION_NAME}' at '{CHROMA_DIR}'")
    
    # Print example metadata for debugging
    if metadatas:
        print(f"\nExample metadata (first standard clause):")
        example_meta = metadatas[0]
        for key, value in example_meta.items():
            print(f"  {key}: {value}")


def build_knowledge_graph(standards: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Build a Knowledge Graph from standard clauses.
    
    Creates nodes for: Clause, Standard Family, Remedy, Friction, KPI
    Creates edges for relationships between them.
    
    Returns:
        Dictionary with 'nodes' and 'edges' lists
    """
    nodes = []
    edges = []
    node_ids = set()
    
    for clause in standards:
        clause_id = clause.get("id", "")
        standard_family = clause.get("standard_family") or clause.get("standard_set", "")
        metadata = clause.get("metadata", {})
        frictions = metadata.get("frictions", [])
        kpis_impacted = metadata.get("kpis_impacted", [])
        remedy_tags = metadata.get("remedy_tags", [])
        
        # Add clause node
        if clause_id and clause_id not in node_ids:
            nodes.append({
                "id": clause_id,
                "type": "Clause",
                "label": clause.get("title", clause_id),
                "properties": {
                    "clause_type": clause.get("clause_type", ""),
                    "clause_ref": clause.get("clause_ref", ""),
                }
            })
            node_ids.add(clause_id)
        
        # Add standard family node
        if standard_family and f"standard_{standard_family}" not in node_ids:
            nodes.append({
                "id": f"standard_{standard_family}",
                "type": "Standard Family",
                "label": standard_family,
                "properties": {}
            })
            node_ids.add(f"standard_{standard_family}")
            # Edge: clause → standard_family
            edges.append({
                "source": clause_id,
                "target": f"standard_{standard_family}",
                "type": "belongs_to"
            })
        
        # Add remedy nodes and edges
        for remedy in remedy_tags:
            remedy_id = f"remedy_{remedy}"
            if remedy_id not in node_ids:
                nodes.append({
                    "id": remedy_id,
                    "type": "Remedy",
                    "label": remedy,
                    "properties": {}
                })
                node_ids.add(remedy_id)
            # Edge: clause → remedy
            edges.append({
                "source": clause_id,
                "target": remedy_id,
                "type": "has_remedy"
            })
        
        # Add friction nodes and edges
        for friction in frictions:
            friction_id = f"friction_{friction}"
            if friction_id not in node_ids:
                nodes.append({
                    "id": friction_id,
                    "type": "Friction",
                    "label": friction,
                    "properties": {}
                })
                node_ids.add(friction_id)
            # Edge: clause → friction
            edges.append({
                "source": clause_id,
                "target": friction_id,
                "type": "has_friction"
            })
        
        # Add KPI nodes and edges
        for kpi in kpis_impacted:
            kpi_id = f"kpi_{kpi}"
            if kpi_id not in node_ids:
                nodes.append({
                    "id": kpi_id,
                    "type": "KPI",
                    "label": kpi,
                    "properties": {}
                })
                node_ids.add(kpi_id)
            # Edge: friction → KPI (through clause)
            # We'll create direct friction->KPI edges based on clause relationships
            for friction in frictions:
                friction_id = f"friction_{friction}"
                edges.append({
                    "source": friction_id,
                    "target": kpi_id,
                    "type": "impacts"
                })
    
    return {
        "nodes": nodes,
        "edges": edges,
        "metadata": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "node_types": list(set(n["type"] for n in nodes)),
            "edge_types": list(set(e["type"] for e in edges))
        }
    }


def save_knowledge_graph(kg: Dict[str, Any]) -> None:
    """Save knowledge graph to JSON file."""
    with KG_FILE.open("w", encoding="utf-8") as f:
        json.dump(kg, f, indent=2, ensure_ascii=False)
    print(f"✓ Saved knowledge graph to {KG_FILE}")
    print(f"  Nodes: {kg['metadata']['total_nodes']}, Edges: {kg['metadata']['total_edges']}")


def index_standards() -> None:
    """
    Index standard clauses into ChromaDB collection and build Knowledge Graph.
    
    Loads standards, computes embeddings, stores them in ChromaDB, and builds KG.
    """
    # Initialize persistent Chroma client
    print(f"Initializing ChromaDB client at {CHROMA_DIR}...")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(name=COLLECTION_NAME)
    
    # Load standards
    standards = load_standard_clauses()
    if not standards:
        print("No standard clauses to index.")
        return
    
    # Build embeddings
    ids, documents, metadatas, embeddings = build_embeddings(standards)
    
    # Add to collection
    print(f"Adding {len(ids)} standard clauses to Chroma collection '{COLLECTION_NAME}'...")
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings,
    )
    
    # Verify
    count = collection.count()
    print(f"✓ Indexed {count} standard clauses into collection '{COLLECTION_NAME}' at '{CHROMA_DIR}'")
    
    # Build and save Knowledge Graph
    print("\nBuilding Knowledge Graph...")
    kg = build_knowledge_graph(standards)
    save_knowledge_graph(kg)
    
    # Print example metadata for debugging
    if metadatas:
        print(f"\nExample metadata (first standard clause):")
        example_meta = metadatas[0]
        for key, value in example_meta.items():
            print(f"  {key}: {value}")


def main() -> None:
    """
    Main entrypoint: load standard clauses, index into ChromaDB, and build KG.
    """
    standards = load_standard_clauses()
    if not standards:
        print("No standard clauses to index.")
        return
    
    index_standards()
    print("Done.")


if __name__ == "__main__":
    main()



