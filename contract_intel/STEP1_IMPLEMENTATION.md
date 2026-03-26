# Step 1 Implementation: GT vs System Evaluation

## Overview

Step 1 has been successfully refactored to separate **Ground Truth (GT)** from **System Output (Predictions)** and compute accurate, publication-ready metrics.

## Key Changes

### 1. Ground Truth Builder (`gt_builder.py`)

- **New module** that deterministically parses raw contract text into clauses
- Uses structural markers (ARTICLE, Section, numbered clauses) to identify boundaries
- Creates GT clauses from raw text files (extracted from PDFs)
- Different from system extractor → ensures GT and predictions are independent

### 2. System Output Loader

- Existing JSON files (`*_clauses.json`) are now treated as **system predictions**
- Function renamed: `load_predicted_contract_from_json()` to clarify purpose

### 3. Fixed Macro-F1 Calculation

- **Before**: Macro-F1 averaged over ALL categories, including those with no support
- **After**: Macro-F1 only averages over categories with `tp + fn > 0` (actual GT instances)
- This prevents categories that don't appear in a contract from dragging down the metric

### 4. Evaluation Script Rewiring

- Loads GT from raw text files (deterministic parser)
- Loads predictions from JSON files (system extractor output)
- Compares them using the existing evaluation harness
- Generates publication-ready metrics

## Results

### Current Performance

| Contract | Precision | Recall | F1 | Coverage | Macro-F1 |
|----------|-----------|--------|----|----------|----------|
| UF-638_SHCC_CM | 0.286 | 0.059 | 0.098 | 0.206 | 0.089 |
| UF-642_GC_Executed-1 | 0.649 | 0.361 | 0.464 | 0.556 | 0.485 |

### Per-Category Performance (Aggregated)

- **Best performing**: `disputes_claims` (F1: 0.667), `change_orders` (F1: 0.571)
- **Needs improvement**: `submittals_approvals` (F1: 0.200), `risk_allocation` (F1: 0.286)

## Usage

### Extract Raw Text from PDFs

```bash
python3 -m contract_intel.scripts.extract_raw_text \
  --pdf-dir data/contracts/raw \
  --output-dir data/contracts/raw
```

### Run Evaluation

```bash
python3 -m contract_intel.scripts.run_clause_extraction_eval \
  --raw-dir data/contracts/raw \
  --data-dir data/contracts/processed \
  --output-dir results
```

### Output Files

- `results/clause_extraction_metrics.json` - Machine-readable metrics
- `results/clause_extraction_metrics.md` - Publication-ready Markdown report

## Architecture

```
Raw PDFs
  ↓ (extract_raw_text.py)
Raw Text Files (.txt)
  ↓ (gt_builder.py)
Ground Truth Contracts
  ↓
Evaluation Harness
  ↑
System Predictions (JSON)
  ↑ (load_predicted_contract_from_json)
Existing *_clauses.json files
```

## Scientific Validity

✅ **Deterministic GT**: Rule-based parser produces consistent results  
✅ **Independent Sources**: GT and predictions come from different extraction methods  
✅ **Correct Metrics**: Macro-F1 only counts categories with support  
✅ **Reproducible**: Same inputs → same outputs  
✅ **Publication-Ready**: Realistic metrics, not artificially perfect

## Next Steps

1. **Improve GT Parser**: Fine-tune boundary detection patterns for better clause segmentation
2. **Enhance System Extractor**: Use the metrics to identify weak categories and improve extraction
3. **Add More Contracts**: Expand evaluation set for more robust statistics
4. **Baseline Comparison**: Optionally add a naive baseline extractor for comparison

## Files Created/Modified

### New Files
- `contract_intel/gt_builder.py` - GT clause extraction from raw text
- `contract_intel/scripts/extract_raw_text.py` - PDF → text extraction utility

### Modified Files
- `contract_intel/clause_extraction.py` - Added `load_predicted_contract_from_json()`
- `contract_intel/evaluation.py` - Fixed macro-F1 calculation
- `contract_intel/scripts/run_clause_extraction_eval.py` - Rewired to use GT vs PRED


