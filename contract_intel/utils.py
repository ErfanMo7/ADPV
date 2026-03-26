"""
Utility functions for clause extraction evaluation.

Provides text similarity functions for clause matching.
"""

from typing import Set
import re


def tokenize(text: str) -> Set[str]:
    """
    Tokenize text into a set of normalized tokens.
    
    Args:
        text: Input text
        
    Returns:
        Set of lowercase tokens (alphanumeric only)
    """
    # Normalize and tokenize
    text_lower = text.lower()
    # Extract words (alphanumeric sequences)
    tokens = re.findall(r'\b\w+\b', text_lower)
    return set(tokens)


def jaccard_similarity(text1: str, text2: str) -> float:
    """
    Compute Jaccard similarity between two texts based on token sets.
    
    Jaccard = |A ∩ B| / |A ∪ B|
    
    Args:
        text1: First text
        text2: Second text
        
    Returns:
        Similarity score between 0.0 and 1.0
    """
    tokens1 = tokenize(text1)
    tokens2 = tokenize(text2)
    
    if not tokens1 and not tokens2:
        return 1.0  # Both empty
    if not tokens1 or not tokens2:
        return 0.0  # One empty, one not
    
    intersection = len(tokens1 & tokens2)
    union = len(tokens1 | tokens2)
    
    return intersection / union if union > 0 else 0.0


def normalized_levenshtein(text1: str, text2: str) -> float:
    """
    Compute normalized Levenshtein distance (similarity).
    
    Returns 1.0 - (edit_distance / max_length)
    
    Args:
        text1: First text
        text2: Second text
        
    Returns:
        Similarity score between 0.0 and 1.0
    """
    # Simple implementation - for production, consider using python-Levenshtein
    def levenshtein_distance(s1: str, s2: str) -> int:
        if len(s1) < len(s2):
            return levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    max_len = max(len(text1), len(text2))
    if max_len == 0:
        return 1.0
    
    distance = levenshtein_distance(text1, text2)
    return 1.0 - (distance / max_len)


def text_similarity(text1: str, text2: str, method: str = "jaccard") -> float:
    """
    Compute similarity between two texts using specified method.
    
    Args:
        text1: First text
        text2: Second text
        method: "jaccard" or "levenshtein"
        
    Returns:
        Similarity score between 0.0 and 1.0
    """
    if method == "jaccard":
        return jaccard_similarity(text1, text2)
    elif method == "levenshtein":
        return normalized_levenshtein(text1, text2)
    else:
        raise ValueError(f"Unknown similarity method: {method}")


