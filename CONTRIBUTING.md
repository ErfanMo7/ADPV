# Contributing

Thanks for your interest.

This repository is a **curated showcase implementation** focused on controlled AI pipeline design for contract intelligence. Contributions should prioritize clarity, truthfulness, and reproducibility over feature volume.

## Scope

Good contributions:
- Improve readability, reliability, or evaluation rigor.
- Add small, verifiable examples.
- Improve docs for architecture, assumptions, and limitations.

Out of scope:
- Expanding into a full proprietary/internal platform replica.
- Adding speculative capabilities not backed by code or outputs.

## Guidelines

1. Keep scripts small and auditable.
2. Prefer explicit rule/validation logic over hidden heuristics.
3. Update `README.md` when behavior or outputs change.
4. If adding outputs, place representative artifacts in `examples/` or `docs/`.

## Local check

```bash
python -m py_compile scripts/*.py
python scripts/run_discrepancy_pipeline.py
python scripts/evaluate_ranking_robustness.py
python scripts/validate_kpi_scores.py
python scripts/generate_results_figures.py
```

