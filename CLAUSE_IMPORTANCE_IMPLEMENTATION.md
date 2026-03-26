# Clause Importance Tab - Implementation Summary

## Overview

The Clause Importance tab has been refactored to use a principled ranking system based on:
- **Category importance** (1-5 scale)
- **Category → KPI mapping** (COI, SDI, CFA, DF)
- **Normalized impact scores** on project success

## Backend Implementation

### New Module: `src/clause_importance.py`

**Key Functions:**
- `compute_clause_importance(clauses)`: Computes importance scores for all clauses
- `load_contract_clauses(contract_id, data_dir)`: Loads clauses from JSON files
- `compute_contract_importance_summary(clauses)`: Generates summary statistics

**Scoring Formula:**
```
raw_importance = category_importance × sum(KPI_WEIGHTS[k] for k in clause_kpis)
importance_fraction = raw_importance / sum(all_raw_importances)
importance_percent = importance_fraction × 100
```

**Category Importance Scale:**
- `payment`: 5 (highest)
- `schedule`, `change_orders`, `notices`: 4
- `submittals_approvals`, `risk_allocation`, `disputes_claims`: 3
- `termination`, `general_conditions`: 2
- `other`: 1 (lowest)

**KPI Weights:**
- COI (Cost Overrun Index): 0.25
- SDI (Schedule Delay Index): 0.25
- CFA (Cash Flow Adequacy): 0.25
- DF (Dispute Frequency): 0.25

**Category → KPI Mapping:**
- `payment` → COI, SDI, CFA
- `schedule` → SDI, COI
- `change_orders` → COI, SDI, DF
- `notices` → SDI, DF
- `submittals_approvals` → SDI
- `risk_allocation` → COI, DF
- `disputes_claims` → DF
- `termination` → COI, DF
- `general_conditions` → COI
- `other` → []

### API Endpoint

**GET `/api/contracts/{contract_id}/clause-importance`**

Returns:
```json
{
  "contract_id": "UF-642_GC_Executed-1",
  "summary": {
    "total_clauses": 114,
    "top_5_share": 0.25,
    "top_10_share": 0.38,
    "top_category": "payment"
  },
  "clauses": [
    {
      "id": "...",
      "text": "...",
      "category": "payment",
      "kpis": ["COI", "SDI", "CFA"],
      "importance_score": 1.75,
      "importance_fraction": 0.041,
      "importance_percent": 4.1
    },
    ...
  ]
}
```

## Frontend Implementation

### New Component: `frontend/src/components/ClauseImportanceTab.tsx`

**Features:**
1. **Contract Selector**: Dropdown with all 5 contracts
2. **Summary Panel**: Shows total clauses, top 5/10 share, top category
3. **Filters**:
   - Category filter (dropdown)
   - KPI filter (checkboxes: COI, SDI, CFA, DF)
4. **Ranked Table**: 
   - Rank (#)
   - Category (badge)
   - KPIs (badges)
   - Impact % (importance_percent)
   - Clause text (truncated, expandable)

**Contract Options:**
- UF-638 SHCC CM (Construction Manager)
- UF-642 GC Executed (General Contractor)
- UF-638 SHCC AE (Architect/Engineer)
- UF-638 SHCC Cx (Commissioning)
- UF-373 DB (Design-Build)

### Integration

The Clause Importance tab has been added as **Tab 0** in the main App navigation:
- Tab 0: Clause Importance (NEW)
- Tab 1: Project Situation
- Tab 2: Impactful Clauses
- Tab 3: Standards Comparison
- Tab 4: Smart Contracts

## Usage

### Backend

The endpoint automatically:
1. Loads clauses from `data/contracts/processed/{contract_id}_clauses.json`
2. Computes importance scores using category and KPI mappings
3. Returns ranked clauses with normalized percentages

### Frontend

1. Select a contract from the dropdown
2. View summary statistics
3. Filter by category and/or KPIs
4. Browse ranked clauses with their impact percentages
5. Expand clause text to view full content

## Example Output

For a contract with 114 clauses:
- Top 5 clauses might account for 25% of total impact
- Top 10 clauses might account for 38% of total impact
- Payment clauses typically rank highest (importance=5, affects 3 KPIs)

## Future Enhancements

1. **SD Sensitivity Integration**: Replace static KPI weights with actual sensitivity values from System Dynamics model
2. **Custom KPI Weights**: Allow users to adjust KPI weights based on project priorities
3. **Category Refinement**: Fine-tune category → KPI mappings based on domain expertise
4. **Export Functionality**: Export ranked clauses to CSV/Excel
5. **Visualization**: Add charts showing importance distribution

## Files Created/Modified

### New Files
- `src/clause_importance.py` - Backend importance computation engine
- `frontend/src/components/ClauseImportanceTab.tsx` - Frontend component

### Modified Files
- `src/api/server.py` - Added `/api/contracts/{contract_id}/clause-importance` endpoint
- `frontend/src/App.tsx` - Added Clause Importance tab (Tab 0) to navigation

## Testing

To test the implementation:

1. **Backend**: 
   ```bash
   curl http://localhost:8000/api/contracts/UF-642_GC_Executed-1/clause-importance
   ```

2. **Frontend**: 
   - Start the dev server
   - Navigate to Tab 0 (Clause Importance)
   - Select a contract and verify rankings

## Notes

- The importance scoring is **deterministic** and **reproducible**
- Scores are **normalized within each contract** (percentages sum to 100%)
- Categories without KPI mappings get importance_score = 0
- The system gracefully handles missing fields (category, kpis) by inferring from available data


