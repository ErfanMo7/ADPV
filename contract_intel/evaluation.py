"""
Evaluation harness for clause extraction and classification.

Implements clause matching, metrics computation, and evaluation reporting.
"""

from typing import Tuple, List, Dict, Optional
from dataclasses import dataclass
import random

from .models import Clause, Contract
from .utils import text_similarity
from .clause_extraction import CLAUSE_CATEGORIES


@dataclass
class ClauseExtractionMetrics:
    """Metrics for clause extraction and classification evaluation."""
    precision: float
    recall: float
    f1: float
    clause_coverage: float
    per_category: Dict[str, Dict[str, float]]  # {"payment": {"precision":..., "recall":..., "f1":...}, ...}
    macro_f1: float


def match_clauses(
    gt: Contract,
    pred: Contract,
    similarity_threshold: float = 0.85
) -> Tuple[List[Tuple[Clause, Clause]], List[Clause], List[Clause]]:
    """
    Match predicted clauses to GT clauses.
    
    Matching logic:
    1. First try exact ID match
    2. If no ID match, use semantic similarity (Jaccard on tokens)
    3. Ensure one-to-one matching
    
    Args:
        gt: Ground truth contract
        pred: Predicted contract
        similarity_threshold: Minimum similarity for matching (0.0-1.0)
        
    Returns:
        Tuple of:
        - matched_pairs: list of (gt_clause, pred_clause)
        - gt_unmatched: GT clauses with no match (FN candidates)
        - pred_unmatched: predicted clauses with no match (FP candidates)
    """
    matched_pairs: List[Tuple[Clause, Clause]] = []
    gt_matched = set()
    pred_matched = set()
    
    # Step 1: Try exact ID matches
    gt_by_id = {c.id: c for c in gt.clauses}
    pred_by_id = {c.id: c for c in pred.clauses}
    
    for clause_id in gt_by_id:
        if clause_id in pred_by_id:
            gt_clause = gt_by_id[clause_id]
            pred_clause = pred_by_id[clause_id]
            matched_pairs.append((gt_clause, pred_clause))
            gt_matched.add(gt_clause.id)
            pred_matched.add(pred_clause.id)
    
    # Step 2: Try similarity matching for unmatched clauses
    gt_unmatched_list = [c for c in gt.clauses if c.id not in gt_matched]
    pred_unmatched_list = [c for c in pred.clauses if c.id not in pred_matched]
    
    # Build similarity matrix for remaining clauses
    similarity_matrix: List[Tuple[int, int, float]] = []
    for i, gt_clause in enumerate(gt_unmatched_list):
        for j, pred_clause in enumerate(pred_unmatched_list):
            sim = text_similarity(gt_clause.text, pred_clause.text, method="jaccard")
            if sim >= similarity_threshold:
                similarity_matrix.append((i, j, sim))
    
    # Sort by similarity (highest first) and match greedily
    similarity_matrix.sort(key=lambda x: x[2], reverse=True)
    
    used_gt_indices = set()
    used_pred_indices = set()
    
    for gt_idx, pred_idx, sim in similarity_matrix:
        if gt_idx not in used_gt_indices and pred_idx not in used_pred_indices:
            gt_clause = gt_unmatched_list[gt_idx]
            pred_clause = pred_unmatched_list[pred_idx]
            matched_pairs.append((gt_clause, pred_clause))
            used_gt_indices.add(gt_idx)
            used_pred_indices.add(pred_idx)
            gt_matched.add(gt_clause.id)
            pred_matched.add(pred_clause.id)
    
    # Collect unmatched clauses
    gt_unmatched = [c for c in gt.clauses if c.id not in gt_matched]
    pred_unmatched = [c for c in pred.clauses if c.id not in pred_matched]
    
    return matched_pairs, gt_unmatched, pred_unmatched


def evaluate_clause_extraction(gt: Contract, pred: Contract) -> ClauseExtractionMetrics:
    """
    Compute overall and per-category metrics for clause extraction and classification.
    
    Args:
        gt: Ground truth contract
        pred: Predicted contract
        
    Returns:
        ClauseExtractionMetrics with all computed metrics
    """
    # Match clauses
    matched_pairs, gt_unmatched, pred_unmatched = match_clauses(gt, pred)
    
    # Clause extraction metrics
    tp = len(matched_pairs)
    fp = len(pred_unmatched)
    fn = len(gt_unmatched)
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    clause_coverage = len(pred.clauses) / len(gt.clauses) if len(gt.clauses) > 0 else 0.0
    
    # Per-category metrics
    per_category: Dict[str, Dict[str, float]] = {}
    category_f1_scores = []
    
    for category in CLAUSE_CATEGORIES:
        # Count TP, FP, FN for this category
        tp_cat = 0
        fp_cat = 0
        fn_cat = 0
        
        # TP: matched pairs where both have this category
        for gt_clause, pred_clause in matched_pairs:
            if gt_clause.category == category and pred_clause.category == category:
                tp_cat += 1
            elif gt_clause.category == category and pred_clause.category != category:
                fn_cat += 1
            elif gt_clause.category != category and pred_clause.category == category:
                fp_cat += 1
        
        # FN: unmatched GT clauses with this category
        for gt_clause in gt_unmatched:
            if gt_clause.category == category:
                fn_cat += 1
        
        # FP: unmatched pred clauses with this category
        for pred_clause in pred_unmatched:
            if pred_clause.category == category:
                fp_cat += 1
        
        # Compute metrics
        precision_cat = tp_cat / (tp_cat + fp_cat) if (tp_cat + fp_cat) > 0 else 0.0
        recall_cat = tp_cat / (tp_cat + fn_cat) if (tp_cat + fn_cat) > 0 else 0.0
        f1_cat = 2 * precision_cat * recall_cat / (precision_cat + recall_cat) if (precision_cat + recall_cat) > 0 else 0.0
        
        per_category[category] = {
            "precision": precision_cat,
            "recall": recall_cat,
            "f1": f1_cat,
            "tp": float(tp_cat),
            "fp": float(fp_cat),
            "fn": float(fn_cat),
        }
        
        category_f1_scores.append(f1_cat)
    
    # Macro-F1: average F1 across categories with support (tp + fn > 0 in GT)
    # Only count categories that actually appear in ground truth
    supported_categories = []
    for category in CLAUSE_CATEGORIES:
        if category in per_category:
            cat_metrics = per_category[category]
            # Check if category has support in GT (tp + fn > 0)
            if cat_metrics["tp"] + cat_metrics["fn"] > 0:
                supported_categories.append(category)
    
    # Compute macro-F1 only over supported categories
    if supported_categories:
        supported_f1_scores = [per_category[cat]["f1"] for cat in supported_categories]
        macro_f1 = sum(supported_f1_scores) / len(supported_f1_scores)
    else:
        macro_f1 = 0.0
    
    return ClauseExtractionMetrics(
        precision=precision,
        recall=recall,
        f1=f1,
        clause_coverage=clause_coverage,
        per_category=per_category,
        macro_f1=macro_f1,
    )


def run_platform_clause_extractor(
    contract: Contract,
    drop_rate: float = 0.0,
    misclassify_rate: float = 0.0,
    random_seed: Optional[int] = None
) -> Contract:
    """
    Placeholder/simulation for the platform clause extractor.
    
    For now, simulates system output by:
    - Starting from GT clauses
    - Optionally dropping some clauses (drop_rate)
    - Optionally misclassifying some categories (misclassify_rate)
    
    Args:
        contract: Ground truth contract
        drop_rate: Fraction of clauses to randomly drop (0.0-1.0)
        misclassify_rate: Fraction of clauses to misclassify (0.0-1.0)
        random_seed: Optional random seed for reproducibility
        
    Returns:
        Contract representing system output (potentially noisy)
    """
    if random_seed is not None:
        random.seed(random_seed)
    
    # Start with all GT clauses
    output_clauses = list(contract.clauses)
    
    # Optionally drop some clauses
    if drop_rate > 0.0:
        num_to_drop = int(len(output_clauses) * drop_rate)
        if num_to_drop > 0:
            indices_to_drop = random.sample(range(len(output_clauses)), num_to_drop)
            indices_to_drop.sort(reverse=True)  # Sort descending for safe removal
            for idx in indices_to_drop:
                output_clauses.pop(idx)
    
    # Optionally misclassify some categories
    if misclassify_rate > 0.0:
        num_to_misclassify = int(len(output_clauses) * misclassify_rate)
        if num_to_misclassify > 0:
            indices_to_misclassify = random.sample(range(len(output_clauses)), num_to_misclassify)
            for idx in indices_to_misclassify:
                clause = output_clauses[idx]
                # Pick a random different category
                other_categories = [c for c in CLAUSE_CATEGORIES if c != clause.category]
                if other_categories:
                    new_category = random.choice(other_categories)
                    # Create new clause with misclassified category
                    output_clauses[idx] = Clause(
                        id=clause.id,
                        text=clause.text,
                        contract_id=clause.contract_id,
                        section_id=clause.section_id,
                        heading=clause.heading,
                        category=new_category,
                        local_id=clause.local_id,
                    )
    
    return Contract(
        id=contract.id,
        name=contract.name,
        clauses=output_clauses
    )

