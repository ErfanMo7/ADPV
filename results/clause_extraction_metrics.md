# Clause Extraction & Classification Evaluation Results

## Overall Metrics by Contract

| Contract | Precision | Recall | F1 | Coverage | Macro-F1 |
|----------|-----------|--------|----|----------|----------|
| UF-638_SHCC_CM | 0.286 | 0.059 | 0.098 | 0.206 | 0.089 |
| UF-642_GC_Executed-1 | 0.649 | 0.361 | 0.464 | 0.556 | 0.485 |
| UF-638_SHCC_AE | 0.817 | 0.635 | 0.715 | 0.777 | 0.527 |
| UF-638_SHCC_Cx | 0.636 | 0.450 | 0.527 | 0.707 | 0.519 |
| UF-373_DB | 0.775 | 0.608 | 0.681 | 0.785 | 0.689 |

## Per-Category Metrics (Aggregated)

| Category | Precision | Recall | F1 |
|----------|-----------|--------|----|
| payment | 0.619 | 0.639 | 0.629 |
| schedule | 0.732 | 0.612 | 0.667 |
| change_orders | 0.714 | 0.588 | 0.645 |
| notices | 0.400 | 0.444 | 0.421 |
| submittals_approvals | 0.656 | 0.553 | 0.600 |
| risk_allocation | 0.719 | 0.561 | 0.630 |
| disputes_claims | 0.375 | 0.500 | 0.429 |
| termination | 0.625 | 0.357 | 0.455 |
| general_conditions | 0.627 | 0.396 | 0.486 |
| other | 0.753 | 0.416 | 0.536 |

## Detailed Per-Contract Category Metrics

### UF-638_SHCC_CM

| Category | Precision | Recall | F1 |
|----------|-----------|--------|----|
| schedule | 0.400 | 0.500 | 0.444 |
| notices | 0.000 | 0.000 | 0.000 |
| submittals_approvals | 0.000 | 0.000 | 0.000 |
| general_conditions | 0.000 | 0.000 | 0.000 |
| other | 0.000 | 0.000 | 0.000 |

### UF-642_GC_Executed-1

| Category | Precision | Recall | F1 |
|----------|-----------|--------|----|
| payment | 0.538 | 0.438 | 0.483 |
| schedule | 0.455 | 0.278 | 0.345 |
| change_orders | 0.667 | 0.500 | 0.571 |
| notices | 1.000 | 0.500 | 0.667 |
| submittals_approvals | 0.500 | 0.250 | 0.333 |
| risk_allocation | 0.500 | 0.200 | 0.286 |
| disputes_claims | 1.000 | 0.500 | 0.667 |
| general_conditions | 0.700 | 0.467 | 0.560 |
| other | 0.667 | 0.341 | 0.451 |

### UF-638_SHCC_AE

| Category | Precision | Recall | F1 |
|----------|-----------|--------|----|
| payment | 0.867 | 0.867 | 0.867 |
| schedule | 0.905 | 0.731 | 0.809 |
| change_orders | 0.500 | 0.500 | 0.500 |
| notices | 0.000 | 0.000 | 0.000 |
| submittals_approvals | 0.852 | 0.676 | 0.754 |
| risk_allocation | 0.750 | 0.600 | 0.667 |
| disputes_claims | 0.000 | 0.000 | 0.000 |
| termination | 1.000 | 0.286 | 0.444 |
| general_conditions | 0.667 | 0.538 | 0.596 |
| other | 0.774 | 0.539 | 0.636 |

### UF-638_SHCC_Cx

| Category | Precision | Recall | F1 |
|----------|-----------|--------|----|
| payment | 0.556 | 0.625 | 0.588 |
| schedule | 0.714 | 0.625 | 0.667 |
| change_orders | 0.333 | 0.333 | 0.333 |
| submittals_approvals | 0.448 | 0.520 | 0.481 |
| risk_allocation | 1.000 | 0.556 | 0.714 |
| disputes_claims | 1.000 | 0.500 | 0.667 |
| termination | 0.500 | 0.333 | 0.400 |
| general_conditions | 0.556 | 0.250 | 0.345 |
| other | 0.700 | 0.356 | 0.472 |

### UF-373_DB

| Category | Precision | Recall | F1 |
|----------|-----------|--------|----|
| payment | 0.538 | 0.636 | 0.583 |
| schedule | 0.778 | 0.724 | 0.750 |
| change_orders | 1.000 | 0.750 | 0.857 |
| notices | 0.600 | 0.600 | 0.600 |
| submittals_approvals | 0.694 | 0.641 | 0.667 |
| risk_allocation | 0.647 | 0.647 | 0.647 |
| disputes_claims | 1.000 | 1.000 | 1.000 |
| termination | 0.500 | 1.000 | 0.667 |
| general_conditions | 0.615 | 0.381 | 0.471 |
| other | 0.862 | 0.521 | 0.649 |


---

**Note:** Macro-F1 is computed over categories with non-zero support (tp + fn > 0) 
to avoid penalizing categories that do not occur in a given contract.