#!/bin/bash
# Run Table S pipeline end-to-end

set -e

echo "=========================================="
echo "Table S Pipeline"
echo "=========================================="

echo ""
echo "Step 1: Generate discrepancy snapshot..."
python scripts/generate_discrepancy_snapshot.py

echo ""
echo "Step 2: Generate Table S..."
python scripts/generate_table_s.py

echo ""
echo "Step 3: Verify output files..."
ls -lh results/clauses_with_discrepancies.json results/table_s_discrepancy_analysis.tex

echo ""
echo "Step 4: Show first 40 lines of LaTeX table..."
head -40 results/table_s_discrepancy_analysis.tex

echo ""
echo "=========================================="
echo "Table S ready."
echo "=========================================="
