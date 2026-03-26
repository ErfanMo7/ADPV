# Batch Standard Mapper - Setup and Usage

This document explains how to use the batch standard mapping system to generate mappings for the frontend UI.

## Overview

The batch mapper (`src/batch_standard_mapper.py`) runs extraction + mapping pipelines for all relevant clauses and saves results to a JSON file that the UI can consume.

## Prerequisites

Make sure you have run these scripts first:

```bash
# 1) Load and process clauses
python3 src/data_loader.py
python3 src/kpi_classifier.py
python3 src/clause_ranker.py

# 2) Index standards
python3 src/index_standards.py
```

## Running the Batch Mapper

### Basic Usage

```bash
# Run for all payment clauses (no filter)
python3 src/batch_standard_mapper.py

# Filter by KPI (e.g., COI)
python3 src/batch_standard_mapper.py --kpi COI

# Limit to first 10 clauses (for quick testing)
python3 src/batch_standard_mapper.py --limit 10 --kpi COI
```

### Output

The mapper generates:
- `data/contracts/processed/standards_mappings.json`

This file contains:
- `mappings`: Dictionary mapping clause_id to mapping data
- `stats`: Aggregate statistics about the mapping process

## Frontend Integration

### Step 1: Copy JSON to Frontend

After running the batch mapper, copy the generated JSON to the frontend:

```bash
# Copy to public directory (for Vite dev server)
cp data/contracts/processed/standards_mappings.json frontend/public/data/standardsMappings.json
```

Or create a symlink for development:

```bash
mkdir -p frontend/public/data
ln -s ../../../data/contracts/processed/standards_mappings.json frontend/public/data/standardsMappings.json
```

### Step 2: Use in React Components

The `StandardsComparisonStep` component automatically loads mappings from `/data/standardsMappings.json`.

You can also use the helper utilities directly:

```typescript
import { getStandardMappingForClause, getAllStandardMappings } from './utils/standardsMappings';

// Get mapping for a specific clause
const mapping = await getStandardMappingForClause('UF-373_Collection_DB_Services-2__7.4.9__123');

// Get all mappings
const allMappings = await getAllStandardMappings();
```

## JSON Schema

The generated JSON follows this structure:

```json
{
  "mappings": {
    "clause_id": {
      "clause_id": "...",
      "contract_id": "...",
      "section_path": ["PART 7", "Payment for Work"],
      "primary_category": "Payment",
      "frictions": ["Payment Friction", "Information Opacity"],
      "kpis_impacted": ["COI", "CFA"],
      "matched": true,
      "matched_standard_id": "FIDIC_Payment_1",
      "matched_standard_set": "FIDIC",
      "matched_standard_clause_ref": "14.7",
      "matched_standard_title": "Payment",
      "confidence": 0.78,
      "remedy_type": "MilestonePayment",
      "differences": [
        "Project clause lacks explicit 56-day payment timeline",
        "No Engineer certification step"
      ],
      "kpi_scores": {
        "COI": 1.16,
        "CFA": 0.92
      },
      "coi_score": 1.16
    }
  },
  "stats": {
    "total_clauses": 588,
    "eligible_for_mapping": 120,
    "processed": 120,
    "matched": 85,
    "avg_confidence": 0.73,
    "kpi_filter": "COI"
  }
}
```

## Notes

- The mapper currently only processes **payment clauses** (clauses with `primary_category == "Payment"` or `"Payment Friction"` in frictions)
- Non-payment clauses are skipped (but you can extend `is_payment_clause()` to include other types)
- The mapper attaches KPI scores from `ranked_clauses.json` if available
- Errors during mapping are captured in the `error` field of each mapping

## Troubleshooting

**No mappings found in UI:**
- Check that `standards_mappings.json` exists in `frontend/public/data/`
- Check browser console for fetch errors
- Verify the JSON file is valid JSON

**No clauses selected for mapping:**
- Check that clauses have `primary_category == "Payment"` or `"Payment Friction"` in frictions
- Verify `clauses_with_kpis.json` exists and has payment clauses

**Mapping errors:**
- Check that standards are indexed (`python3 src/index_standards.py`)
- Verify orchestrator can access ChromaDB collections
- Check LLM API key is set correctly





