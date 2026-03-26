# Step 1 Evaluation Summary - All 5 Contracts

## Overview

Complete evaluation of clause extraction and classification across **5 contracts**:
- **UF-638_SHCC_CM** (Construction Manager)
- **UF-642_GC_Executed-1** (General Contractor)
- **UF-638_SHCC_AE** (Architect/Engineer)
- **UF-638_SHCC_Cx** (Commissioning)
- **UF-373_DB** (Design-Build)

## Overall Performance by Contract

| Contract | Precision | Recall | F1 | Coverage | Macro-F1 |
|----------|-----------|--------|----|----------|----------|
| **UF-638_SHCC_CM** | 0.286 | 0.059 | 0.098 | 0.206 | 0.089 |
| **UF-642_GC_Executed-1** | 0.649 | 0.361 | 0.464 | 0.556 | 0.485 |
| **UF-638_SHCC_AE** | 0.817 | 0.635 | 0.715 | 0.777 | 0.527 |
| **UF-638_SHCC_Cx** | 0.636 | 0.450 | 0.527 | 0.707 | 0.519 |
| **UF-373_DB** | 0.775 | 0.608 | 0.681 | 0.785 | 0.689 |

### Key Observations

1. **Best Overall Performance**: UF-373_DB (F1: 0.681, Macro-F1: 0.689)
   - Highest coverage (0.785) and strong precision/recall balance

2. **Strong Performance**: UF-638_SHCC_AE (F1: 0.715)
   - Highest precision (0.817) and good recall (0.635)

3. **Needs Improvement**: UF-638_SHCC_CM (F1: 0.098)
   - Very low recall (0.059) suggests many clauses missed
   - Low coverage (0.206) indicates significant extraction gaps

## Per-Category Performance (Aggregated)

| Category | Precision | Recall | F1 | Messiness* |
|----------|-----------|--------|----|------------|
| **schedule** | 0.732 | 0.612 | **0.667** | 0.333 |
| **change_orders** | 0.714 | 0.588 | **0.645** | 0.355 |
| **payment** | 0.619 | 0.639 | **0.629** | 0.371 |
| **risk_allocation** | 0.719 | 0.561 | **0.630** | 0.370 |
| **submittals_approvals** | 0.656 | 0.553 | **0.600** | 0.400 |
| **other** | 0.753 | 0.416 | **0.536** | 0.464 |
| **general_conditions** | 0.627 | 0.396 | **0.486** | 0.514 |
| **termination** | 0.625 | 0.357 | **0.455** | 0.545 |
| **disputes_claims** | 0.375 | 0.500 | **0.429** | 0.571 |
| **notices** | 0.400 | 0.444 | **0.421** | 0.579 |

*Messiness = 1 - F1 (higher = more problematic)

### Category Insights

**Best Performing Categories** (F1 > 0.60):
- `schedule` (0.667) - Strong extraction and classification
- `change_orders` (0.645) - Well-handled across contracts
- `payment` (0.629) - Critical category with good performance
- `risk_allocation` (0.630) - Important for liability analysis

**Needs Improvement** (F1 < 0.50):
- `notices` (0.421) - Low precision suggests false positives
- `disputes_claims` (0.429) - Low precision, moderate recall
- `termination` (0.455) - Low recall suggests missed clauses

## Importance × Messiness Visualizations

Two visualizations have been generated:

### 1. Heat Map (`clause_importance_messiness_heatmap.png`)
- **X-axis**: Clause categories
- **Y-axis**: Importance (1-5 scale) and Messiness (1 - F1)
- **Color**: Red = high messiness/importance, Green = low messiness

### 2. Scatter Plot (`importance_vs_messiness_scatter.png`)
- **X-axis**: Messiness (1 - F1)
- **Y-axis**: Importance (1-5 scale)
- **Quadrant lines**: Thresholds at messiness=0.4 and importance=3.5
- Each point labeled with category name

**Key Findings from Visualizations**:

1. **High Importance, Low Messiness** (Ideal):
   - `payment` (Importance: 5, Messiness: 0.371) ✅
   - `schedule` (Importance: 4, Messiness: 0.333) ✅
   - `change_orders` (Importance: 4, Messiness: 0.355) ✅

2. **High Importance, High Messiness** (Needs Attention):
   - `notices` (Importance: 4, Messiness: 0.579) ⚠️
   - Priority for improvement

3. **Low Importance, High Messiness** (Acceptable):
   - `disputes_claims` (Importance: 3, Messiness: 0.571)
   - `termination` (Importance: 2, Messiness: 0.545)

**Scatter Plot Quadrant Analysis**:
- **Top-Left (High Importance, Low Messiness)**: Ideal categories - `payment`, `schedule`, `change_orders`
- **Top-Right (High Importance, High Messiness)**: Priority improvement - `notices`
- **Bottom-Left (Low Importance, Low Messiness)**: Well-handled low-priority - `other`
- **Bottom-Right (Low Importance, High Messiness)**: Acceptable - `termination`, `general_conditions`

## Contract Type Analysis

### Design-Build (UF-373_DB)
- **Best overall performance** (F1: 0.681)
- Strong across most categories
- Suggests DB contracts have clearer structure

### Architect/Engineer (UF-638_SHCC_AE)
- **Highest precision** (0.817)
- Excellent performance on `payment`, `schedule`, `submittals_approvals`
- Well-structured contract format

### Commissioning (UF-638_SHCC_Cx)
- Moderate performance (F1: 0.527)
- Good coverage (0.707)
- Balanced precision/recall

### General Contractor (UF-642_GC)
- Moderate performance (F1: 0.464)
- Lower recall (0.361) suggests extraction gaps
- Good precision (0.649)

### Construction Manager (UF-638_SHCC_CM)
- **Needs significant improvement** (F1: 0.098)
- Very low recall (0.059) - many clauses missed
- May indicate structural differences in CM contracts

## Recommendations

1. **Immediate Priority**: Improve extraction for `notices` category (high importance, high messiness)

2. **Contract-Specific**: Investigate why UF-638_SHCC_CM performs poorly - may need contract-specific parsing rules

3. **Category Enhancement**: Focus on `disputes_claims` and `termination` for better recall

4. **Leverage Strengths**: Use high-performing categories (`schedule`, `change_orders`, `payment`) as templates for improvement

## Files Generated

- `results/clause_extraction_metrics.json` - Machine-readable metrics
- `results/clause_extraction_metrics.md` - Detailed Markdown report
- `results/clause_importance_messiness_heatmap.png` - 2D heat map (300 DPI)
- `results/importance_vs_messiness_scatter.png` - Scatter plot visualization (300 DPI)

## Next Steps

1. **Paper Integration**: Use heat map and aggregated metrics in results section
2. **Baseline Comparison**: Add naive baseline extractor for comparison
3. **Error Analysis**: Deep dive into false positives/negatives for high-messiness categories
4. **Contract-Specific Tuning**: Develop specialized parsers for different contract types

