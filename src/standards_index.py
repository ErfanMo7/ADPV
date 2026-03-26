"""
Standards RAG Index Module

Provides retrieval of standard-form clauses (AIA, UF General Conditions, etc.)
for alignment analysis using semantic search.
"""

from __future__ import annotations

from typing import List, Literal, TypedDict, Dict, Tuple
from pathlib import Path
import json
import re
from collections import defaultdict

try:
    from sentence_transformers import SentenceTransformer
    HAS_EMBEDDINGS = True
except ImportError:
    HAS_EMBEDDINGS = False
    print("Warning: sentence-transformers not installed. Using stub embeddings.")

try:
    from src.standard_mapping import get_standard_files
except ImportError:
    # Fallback for direct script execution
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from src.standard_mapping import get_standard_files

BASE_DIR = Path(__file__).resolve().parent.parent
STANDARDS_DIR = BASE_DIR / "standards"

ContractType = Literal["GC", "CM", "AE", "Cx", "DB"]


class StandardSnippet(TypedDict):
    source: str          # e.g. "AIA A201 – Payment Timing"
    file: str            # source filename
    score: float         # similarity score
    text: str            # snippet body


# Contract type to standard family mapping
CONTRACT_TYPE_TO_STANDARD = {
    "GC": "A201",
    "CM": "A201",
    "AE": "B101",
    "Cx": "C203",
    "DB": "A141_A201",
}

# Category to filename pattern mapping
CATEGORY_TO_FILENAME = {
    "payment": "payment",
    "schedule": "schedule",
    "change_orders": "change_orders",
    "notices": "notice",
    "risk_allocation": "risk_allocation",
    "disputes_claims": "disputes",
    "termination": "termination",
    "submittals_approvals": "submittals",
}


class StandardsIndex:
    """In-memory vector index for standard clauses."""
    
    def __init__(self):
        self.embedding_model = None
        self.file_cache: Dict[str, List[str]] = {}  # filename -> chunks
        self.embeddings_cache: Dict[str, List[List[float]]] = {}  # filename -> embeddings
        self.metadata_cache: Dict[str, List[Dict]] = {}  # filename -> metadata per chunk
        self._initialize_embeddings()
    
    def _initialize_embeddings(self):
        """Initialize embedding model if available."""
        if HAS_EMBEDDINGS:
            try:
                self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                print("✓ Loaded sentence-transformers model for standards retrieval")
            except Exception as e:
                print(f"Warning: Could not load embedding model: {e}")
                self.embedding_model = None
        else:
            print("Warning: Using stub embeddings (sentence-transformers not installed)")
    
    def _get_filename(self, contract_type: ContractType, clause_category: str) -> str:
        """Map (contract_type, clause_category) to filename."""
        standard = CONTRACT_TYPE_TO_STANDARD.get(contract_type, "A201")
        category_key = CATEGORY_TO_FILENAME.get(clause_category, clause_category.lower())
        
        # Build filename pattern: {contract_type}_{standard}_{category}.md
        filename = f"{contract_type.lower()}_{standard.lower()}_{category_key}.md"
        return filename
    
    def _get_candidate_files(self, contract_type: ContractType, clause_category: str) -> List[str]:
        """Get list of candidate files for this contract type and category using routing table."""
        # Use the routing table to get exact files
        files = get_standard_files(contract_type, clause_category)
        
        # Filter to only existing files
        existing_files = [f for f in files if (STANDARDS_DIR / f).exists()]
        
        # If no files found, try fallback pattern matching
        if not existing_files:
            standard = CONTRACT_TYPE_TO_STANDARD.get(contract_type, "A201")
            pattern = f"{contract_type.lower()}_{standard.lower().replace('_', '*')}_*.md"
            for file in STANDARDS_DIR.glob(pattern):
                if file.name not in existing_files:
                    existing_files.append(file.name)
        
        return existing_files
    
    def _load_file(self, filename: str) -> List[str]:
        """Load and chunk a standards file."""
        if filename in self.file_cache:
            return self.file_cache[filename]
        
        filepath = STANDARDS_DIR / filename
        if not filepath.exists():
            return []
        
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Split by double newline (paragraphs) or by markdown headers
        chunks = []
        
        # First, try splitting by markdown headers
        parts = re.split(r'\n#{1,3}\s+', content)
        if len(parts) > 1:
            for part in parts[1:]:  # Skip first empty part
                # Clean up and split into smaller chunks if needed
                part = part.strip()
                if part:
                    # Further split by double newlines
                    subchunks = re.split(r'\n\n+', part)
                    for subchunk in subchunks:
                        subchunk = subchunk.strip()
                        if len(subchunk) > 50:  # Only keep substantial chunks
                            chunks.append(subchunk)
        else:
            # Fallback: split by double newlines
            chunks = [c.strip() for c in re.split(r'\n\n+', content) if len(c.strip()) > 50]
        
        self.file_cache[filename] = chunks
        
        # Extract metadata (first line as source label)
        metadata = []
        for chunk in chunks:
            first_line = chunk.split('\n')[0].strip()
            # Try to extract tag from [TAG] pattern
            tag_match = re.search(r'\[([^\]]+)\]', chunk)
            tag = tag_match.group(1) if tag_match else None
            
            # Build source label
            if tag:
                source = f"{filename.replace('.md', '').replace('_', ' ').title()} [{tag}]"
            else:
                source = f"{filename.replace('.md', '').replace('_', ' ').title()}"
            
            metadata.append({
                "source": source,
                "tag": tag,
                "first_line": first_line[:100]
            })
        
        self.metadata_cache[filename] = metadata
        
        return chunks
    
    def _get_embeddings(self, filename: str, chunks: List[str]) -> List[List[float]]:
        """Get embeddings for chunks, using cache if available."""
        if filename in self.embeddings_cache:
            return self.embeddings_cache[filename]
        
        if not self.embedding_model:
            # Stub: return zero vectors (will use keyword matching fallback)
            return [[0.0] * 384 for _ in chunks]
        
        embeddings = self.embedding_model.encode(chunks, convert_to_numpy=True).tolist()
        self.embeddings_cache[filename] = embeddings
        return embeddings
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Compute cosine similarity between two vectors."""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(a * a for a in vec1) ** 0.5
        norm2 = sum(b * b for b in vec2) ** 0.5
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def _keyword_match_score(self, query: str, text: str) -> float:
        """Fallback keyword matching score when embeddings unavailable."""
        query_lower = query.lower()
        text_lower = text.lower()
        
        query_words = set(query_lower.split())
        text_words = set(text_lower.split())
        
        if not query_words:
            return 0.0
        
        intersection = query_words & text_words
        return len(intersection) / len(query_words)
    
    def retrieve_standards(
        self,
        contract_type: ContractType,
        clause_category: str,
        query: str,
        k: int = 5
    ) -> List[StandardSnippet]:
        """
        Retrieve relevant standard clauses for a given contract type and category.
        
        Uses the routing table to find the correct standard files, then performs
        semantic search to find the most relevant snippets.
        
        Args:
            contract_type: "GC" | "CM" | "AE" | "Cx" | "DB"
            clause_category: Category of the clause (e.g., "payment", "schedule")
            query: Query text (typically the project clause text)
            k: Number of results to return
            
        Returns:
            List of StandardSnippet objects (empty if no standards found)
        """
        # Get candidate files using routing table
        candidate_files = self._get_candidate_files(contract_type, clause_category)
        
        if not candidate_files:
            print(f"Warning: No standard files found for {contract_type} + {clause_category}")
            return []
        
        all_snippets: List[Tuple[StandardSnippet, float]] = []
        
        # Get query embedding
        query_embedding = None
        if self.embedding_model:
            try:
                query_embedding = self.embedding_model.encode([query], convert_to_numpy=True).tolist()[0]
            except Exception as e:
                print(f"Warning: Could not encode query: {e}")
        
        # Process each candidate file
        for filename in candidate_files:
            chunks = self._load_file(filename)
            if not chunks:
                continue
            
            embeddings = self._get_embeddings(filename, chunks)
            metadata = self.metadata_cache.get(filename, [{}] * len(chunks))
            
            for i, chunk in enumerate(chunks):
                # Compute similarity
                if query_embedding and embeddings and i < len(embeddings):
                    score = self._cosine_similarity(query_embedding, embeddings[i])
                else:
                    # Fallback to keyword matching
                    score = self._keyword_match_score(query, chunk)
                
                snippet: StandardSnippet = {
                    "source": metadata[i].get("source", filename) if i < len(metadata) else filename,
                    "file": filename,
                    "score": float(score),
                    "text": chunk
                }
                
                all_snippets.append((snippet, score))
        
        # Sort by score and return top k
        all_snippets.sort(key=lambda x: x[1], reverse=True)
        return [snippet for snippet, _ in all_snippets[:k]]


# Global instance
_standards_index: StandardsIndex | None = None


def get_standards_index() -> StandardsIndex:
    """Get or create the global standards index instance."""
    global _standards_index
    if _standards_index is None:
        _standards_index = StandardsIndex()
    return _standards_index


def retrieve_standards(
    contract_type: ContractType,
    clause_category: str,
    query: str,
    k: int = 5
) -> List[StandardSnippet]:
    """
    Convenience function to retrieve standards.
    
    Args:
        contract_type: "GC" | "CM" | "AE" | "Cx" | "DB"
        clause_category: Category of the clause
        query: Query text
        k: Number of results
        
    Returns:
        List of StandardSnippet objects
    """
    index = get_standards_index()
    return index.retrieve_standards(contract_type, clause_category, query, k)


if __name__ == "__main__":
    # Self-test
    print("Testing standards retrieval...")
    print("=" * 60)
    
    results = retrieve_standards("GC", "payment", "timely payment after application", k=3)
    
    if not results:
        print("❌ No results found. Make sure standards files exist in ./standards/")
        print(f"   Looking for files like: gc_a201_payment.md")
    else:
        print(f"✅ Found {len(results)} results:\n")
        for i, snippet in enumerate(results, 1):
            print(f"{i}. {snippet['source']} (score: {snippet['score']:.3f})")
            print(f"   File: {snippet['file']}")
            print(f"   Text: {snippet['text'][:150]}...")
            print()
