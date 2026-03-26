"""
Retriever abstraction for vector store operations.

Supports in-memory and ChromaDB-based retrieval with easy swapping.
"""

from __future__ import annotations
from typing import Any, Optional, List, Dict
from abc import ABC, abstractmethod
from pathlib import Path


class VectorStore(ABC):
    """Abstract base class for vector stores."""
    
    @abstractmethod
    def query(self, query_text: str, k: int = 5, metadata_filter: Optional[Dict] = None) -> List[Dict]:
        """
        Query the vector store.
        
        Args:
            query_text: The query string
            k: Number of results to return
            metadata_filter: Optional metadata filters
            
        Returns:
            List of documents with 'text', 'metadata', and optionally 'score' keys
        """
        pass


class InMemoryVectorStore(VectorStore):
    """
    Simple in-memory vector store for development/testing.
    
    TODO: Replace with real vector store (ChromaDB, Pinecone, etc.) and embeddings.
    """
    
    def __init__(self, documents: Optional[List[Dict]] = None):
        """
        Initialize in-memory store.
        
        Args:
            documents: Optional list of documents with 'text' and 'metadata' keys
        """
        self.documents = documents or []
    
    def query(self, query_text: str, k: int = 5, metadata_filter: Optional[Dict] = None) -> List[Dict]:
        """
        Simple keyword-based search (placeholder for real semantic search).
        
        TODO: Implement proper embeddings and similarity search.
        """
        results = []
        query_lower = query_text.lower()
        
        for doc in self.documents:
            # Simple keyword matching (replace with embedding similarity)
            if query_lower in doc.get('text', '').lower():
                results.append({
                    'text': doc.get('text', ''),
                    'metadata': doc.get('metadata', {}),
                    'id': doc.get('id', ''),
                    'score': 0.8  # Placeholder score
                })
        
        # Apply metadata filter if provided
        if metadata_filter:
            filtered = []
            for result in results:
                match = True
                for key, value in metadata_filter.items():
                    if result.get('metadata', {}).get(key) != value:
                        match = False
                        break
                if match:
                    filtered.append(result)
            results = filtered
        
        return results[:k]


class ChromaVectorStore(VectorStore):
    """
    ChromaDB-based vector store implementation.
    
    Uses a persistent ChromaDB collection for semantic search over contract clauses.
    """
    
    def __init__(self, collection_name: str, chroma_dir: Optional[Path] = None, embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """
        Initialize ChromaDB vector store.
        
        Args:
            collection_name: Name of the ChromaDB collection
            chroma_dir: Directory for ChromaDB persistence (defaults to BASE_DIR/chroma/contract_clauses)
            embedding_model_name: Model name for query embeddings
        """
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
        except ImportError as e:
            raise ImportError(
                f"ChromaDB dependencies not installed. Run: pip install chromadb sentence-transformers\n"
                f"Original error: {e}"
            )
        
        self.collection_name = collection_name
        self.embedding_model_name = embedding_model_name
        
        # Set default chroma_dir if not provided
        if chroma_dir is None:
            # Assume we're in src/, so go up to project root
            base_dir = Path(__file__).resolve().parent.parent
            chroma_dir = base_dir / "chroma" / "contract_clauses"
        
        self.chroma_dir = chroma_dir
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Chroma client
        self.client = chromadb.PersistentClient(path=str(self.chroma_dir))
        self.collection = self.client.get_or_create_collection(name=collection_name)
        
        # Initialize embedding model for queries
        self.embedding_model = SentenceTransformer(embedding_model_name)
    
    def query(self, query_text: str, k: int = 5, metadata_filter: Optional[Dict] = None) -> List[Dict]:
        """
        Query the ChromaDB collection using semantic search.
        
        Args:
            query_text: Query string for semantic search
            k: Number of results to return
            metadata_filter: Optional metadata filters (ChromaDB where clause format)
            
        Returns:
            List of documents with 'text', 'metadata', 'id', and 'score' keys
        """
        # Compute query embedding
        query_embedding = self.embedding_model.encode(query_text, convert_to_numpy=True).tolist()
        
        # Build where clause from metadata filter
        # Note: For comma-separated string fields, we'll filter in Python after retrieval
        # because ChromaDB doesn't support substring matching on metadata
        where_clause = None
        scalar_filters = {}
        list_field_filters = {}
        
        if metadata_filter:
            for key, value in metadata_filter.items():
                # Separate scalar fields (can use ChromaDB where) from list fields (filter in Python)
                if key in ["kpis_impacted", "frictions", "secondary_categories", "section_path"]:
                    list_field_filters[key] = value
                else:
                    scalar_filters[key] = value
            
            # Build where clause only for scalar fields
            if scalar_filters:
                conditions = []
                for key, value in scalar_filters.items():
                    conditions.append({key: {"$eq": value}})
                
                if len(conditions) == 1:
                    where_clause = conditions[0]
                else:
                    where_clause = {"$and": conditions}
        
        # Query ChromaDB (retrieve more if we need to filter list fields)
        retrieve_k = k * 3 if list_field_filters else k  # Retrieve more to account for filtering
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=retrieve_k,
            where=where_clause if where_clause else None,
        )
        
        # Transform results to match expected format
        formatted_results = []
        if results.get("ids") and len(results["ids"]) > 0:
            ids = results["ids"][0]
            documents = results["documents"][0]
            metadatas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(ids)
            distances = results["distances"][0] if results.get("distances") else [0.0] * len(ids)
            
            for i, doc_id in enumerate(ids):
                metadata = metadatas[i] if i < len(metadatas) else {}
                
                # Apply list field filters in Python (for comma-separated strings)
                matches_list_filters = True
                for filter_key, filter_value in list_field_filters.items():
                    field_value = metadata.get(filter_key, "")
                    # Check if filter_value is in the comma-separated string
                    if filter_value not in field_value:
                        matches_list_filters = False
                        break
                
                if not matches_list_filters:
                    continue  # Skip this result
                
                # Convert distance to similarity score (lower distance = higher similarity)
                # ChromaDB returns cosine distance, so similarity = 1 - distance
                score = 1.0 - distances[i] if distances[i] <= 1.0 else 0.0
                
                formatted_results.append({
                    "id": doc_id,
                    "text": documents[i] if i < len(documents) else "",
                    "metadata": metadata,
                    "score": score,
                })
                
                # Stop once we have enough results
                if len(formatted_results) >= k:
                    break
        
        return formatted_results


class Retriever:
    """
    Retriever abstraction that wraps a vector store.
    
    Provides a consistent interface for retrieval operations across different
    vector store implementations.
    """
    
    def __init__(self, vector_store: VectorStore, default_k: int = 5):
        """
        Initialize retriever.
        
        Args:
            vector_store: Vector store instance (InMemoryVectorStore, ChromaDB, etc.)
            default_k: Default number of results to retrieve
        """
        self.vector_store = vector_store
        self.default_k = default_k
    
    def retrieve(self, query: str, metadata: Optional[Dict] = None, k: Optional[int] = None) -> List[Dict]:
        """
        Retrieve relevant documents from the vector store.
        
        Args:
            query: Query string for retrieval
            metadata: Optional metadata filters
            k: Number of results (defaults to self.default_k)
            
        Returns:
            List of retrieved documents with 'text', 'metadata', 'id', and 'score' keys
        """
        k = k or self.default_k
        results = self.vector_store.query(query, k=k, metadata_filter=metadata)
        return results

