# Contract Intelligence - Step 1: Clause Extraction & Validation

This package implements Step 1 of the RAG-Based Contract Intelligence pipeline: **Clause Extraction & Classification** with comprehensive evaluation metrics.

## Overview

The system provides:
- **Deterministic clause extraction** from JSON files
- **Rule-based clause classification** into 10 standard categories
- **Evaluation harness** with precision, recall, F1, and macro-F1 metrics
- **Ground truth comparison** for scientific validation

## Package Structure

```
contract_intel/
├── __init__.py              # Package initialization
├── models.py                 # Data models (Clause, Contract)
├── clause_extraction.py      # Load clauses from JSON files
├── clause_rules.py           # Rule-based classification heuristics
├── evaluation.py            # Matching, metrics, evaluation logic
├── utils.py                  # Text similarity functions
└── scripts/
    └── run_clause_extraction_eval.py  # Main evaluation script
```

## Clause Categories

The system classifies clauses into 10 standard categories:

1. **payment** - Payment terms, invoices, retainage
2. **schedule** - Time, completion dates, delays, extensions
3. **change_orders** - Variations, modifications, extra work
4. **notices** - Notification requirements
5. **submittals_approvals** - Shop drawings, RFIs, approvals
6. **risk_allocation** - Indemnification, insurance, liability
7. **disputes_claims** - Dispute resolution, claims procedures
8. **termination** - Contract termination, default, suspension
9. **general_conditions** - General contract terms
10. **other** - Fallback category

## Usage

### Basic Evaluation (No Noise)

```bash
python3 -m contract_intel.scripts.run_clause_extraction_eval
```

This will:
- Load ground truth contracts from `data/contracts/processed/`
- Assign categories using rule-based heuristics
- Compare GT to GT (perfect match, for baseline)
- Generate metrics and save to `results/`

### Evaluation with Simulated Noise

To test the evaluation pipeline with realistic errors:

```bash
# Drop 10% of clauses, misclassify 15% of categories
python3 -m contract_intel.scripts.run_clause_extraction_eval \
  --drop-rate 0.1 \
  --misclassify-rate 0.15
```

### Custom Data Directory

```bash
python3 -m contract_intel.scripts.run_clause_extraction_eval \
  --data-dir path/to/clauses
```

### All Options

```bash
python3 -m contract_intel.scripts.run_clause_extraction_eval \
  --data-dir data/contracts/processed \
  --drop-rate 0.0 \
  --misclassify-rate 0.0 \
  --random-seed 42 \
  --output-dir results
```

## Output

The script generates:

1. **Console output** with:
   - Per-contract metrics (Precision, Recall, F1, Coverage, Macro-F1)
   - Markdown tables for easy reading

2. **JSON file** (`results/clause_extraction_metrics.json`):
   - Machine-readable metrics for all contracts
   - Per-category breakdown

3. **Markdown report** (`results/clause_extraction_metrics.md`):
   - Formatted tables
   - Detailed per-contract category metrics

## Example Output

```
================================================================================
Overall Metrics by Contract
================================================================================

| Contract | Precision | Recall | F1 | Coverage | Macro-F1 |
|----------|-----------|--------|----|----------|----------|
| UF-638_SHCC_CM | 1.000 | 1.000 | 1.000 | 1.000 | 0.300 |
| UF-642_GC_Executed-1 | 1.000 | 0.904 | 0.949 | 0.904 | 0.900 |
```

## Integration with Real Extractor

To integrate your actual RAG-based clause extractor:

1. Replace `run_platform_clause_extractor()` in `evaluation.py` with your extractor
2. The function signature should remain: `(contract: Contract) -> Contract`
3. Your extractor should return a `Contract` object with extracted clauses

Example:

```python
def run_platform_clause_extractor(contract: Contract) -> Contract:
    # Your RAG-based extraction logic here
    extracted_clauses = your_extractor.extract(contract)
    return Contract(
        id=contract.id,
        name=contract.name,
        clauses=extracted_clauses
    )
```

## Metrics Explained

- **Precision**: TP / (TP + FP) - Of predicted clauses, how many are correct?
- **Recall**: TP / (TP + FN) - Of ground truth clauses, how many were found?
- **F1**: Harmonic mean of precision and recall
- **Coverage**: len(predicted) / len(ground_truth) - How many clauses were extracted?
- **Macro-F1**: Average F1 across all categories (unweighted)

## Ground Truth

Currently, ground truth is loaded from:
- `UF-638_SHCC_CM_signed_contract_clauses.json`
- `UF-642_GC_Executed-1_clauses.json`

These files are treated as canonical clause boundaries. Categories are assigned using deterministic rule-based heuristics.

## Future Enhancements

- [ ] Add raw text → clause segmentation pipeline
- [ ] Support for LLM-based classification (with fallback to rules)
- [ ] More sophisticated similarity matching (sentence-transformers)
- [ ] Support for partial clause matches
- [ ] Visualization of confusion matrices

## Scientific Reproducibility

All evaluation is:
- **Deterministic** - Rule-based classification produces consistent results
- **Reproducible** - Random seed can be set for noise simulation
- **Objective** - No human judgment required
- **Zero-survey** - Fully automated evaluation


