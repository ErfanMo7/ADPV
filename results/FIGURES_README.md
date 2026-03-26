# Publication Figures - Generation Guide

## Overview

This directory contains all publication-quality figures for your academic paper, generated from actual contract data.

## Generated Figures

### 1. `fig_clause_heatmap_UF_373_Collection_DB_Services_2.png`
**Figure Type**: Clause Impact Heatmap  
**Shows**: KPI impact shares across clauses in the design-build contract  
**Use in**: Results section, "Clause-level KPI impact analysis" subsection

### 2. `fig_category_radar.png`
**Figure Type**: Category Impact Radar Chart  
**Shows**: Average KPI impact by governance category across all contracts  
**Use in**: Results section, after heatmap (higher-level synthesis)

### 3. `fig_contract_comparison.png`
**Figure Type**: Cross-Contract Comparison  
**Shows**: Impact concentration (top 5 and top 10 clause shares) by contract type  
**Use in**: Results section, "Cross-contract comparison" subsection

### 4. `fig_smart_contract_lift.png`
**Figure Type**: Smart Contract Improvement Lift Chart  
**Shows**: Estimated KPI improvements for selected clauses after automation  
**Use in**: Results section, "Smart contract generation and KPI improvement" subsection

## How to Regenerate

```bash
# Activate virtual environment
source venv/bin/activate

# Run the figure generation script
python scripts/generate_figures.py
```

## Figure Specifications

- **Resolution**: 300 DPI (publication quality)
- **Format**: PNG
- **Style**: Seaborn whitegrid style with consistent color schemes
- **Font sizes**: Optimized for readability in print

## Data Source

All figures are generated from:
- `data/contracts/processed/*_clauses.json` - Raw clause data
- Computed using `src/clause_importance.py` - Importance scoring
- Validated using `scripts/validate_all_scores.py` - Mathematical correctness

## Captions and Text

See `FIGURE_CAPTIONS_AND_TEXT.md` for:
- Ready-to-use figure captions (AiC style)
- Results section paragraphs
- Suggested placement in paper

## Customization

To customize figures:

1. **Change contract for heatmap**: Edit `figure_1_heatmap()` call in `scripts/generate_figures.py`
2. **Adjust colors**: Modify color arrays in each figure function
3. **Change figure size**: Adjust `figsize` parameter in `plt.subplots()`
4. **Modify labels**: Edit axis labels and titles in each function

## Notes

- Figure 4 uses actual data from UF-642 GC contract when available
- All calculations are validated for mathematical correctness
- Figures use consistent styling for professional appearance





