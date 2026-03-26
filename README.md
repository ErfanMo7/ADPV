# Controlled AI Contract Intelligence

Curated showcase repository for a controlled AI pipeline that transforms unstructured construction/project clauses into structured, constrained, and explainable outputs.  
Focus areas: standards alignment, KPI reasoning, discrepancy detection, validation/robustness, and lightweight knowledge graph integration.

## Architecture

**Documents -> Extraction -> Alignment -> KPI Reasoning -> Outputs**

- Diagram: `docs/architecture.svg`
- Mermaid source: `docs/architecture.md`

The control layer is explicit in the architecture (taxonomy, KPI mapping rules, validation, and human oversight).

## Quick Review Path (2-3 Minutes)

1. Open `docs/architecture.svg` for the controlled pipeline overview.
2. Inspect `docs/sample_clause_graph_clean.mmd` (graph-ready entity/edge view).
3. Review `examples/sample_output.json` -> `examples/nodes.json` / `examples/edges.json`.
4. Check `examples/sample_graph.ttl` and `examples/graph_validation_report.json`.

## Repository Mode

This is a **curated showcase repository with representative implementation excerpts**.  
Scripts are runnable on provided sample artifacts; broader internal components are intentionally abstracted.

## Core Scripts

- `scripts/run_discrepancy_pipeline.py` - controlled discrepancy pipeline over clause records
- `scripts/evaluate_ranking_robustness.py` - KPI-weight sensitivity and ranking stability checks
- `scripts/validate_kpi_scores.py` - formula and invariant checks for KPI scoring
- `scripts/generate_results_figures.py` - concise output visualizations
- `scripts/export_graph_example.py` - graph JSON export (`nodes.json`, `edges.json`)
- `scripts/export_graph_rdf.py` - RDF serialization (`sample_graph.ttl`, `sample_graph.nt`)
- `scripts/validate_graph_constraints.py` - graph structural constraint validation

## Knowledge Graph Integration

The pipeline emits graph-ready structured outputs without requiring a full graph platform.

- **Node types:** `Clause`, `Category`, `KPI`, `Standard`, `Discrepancy`
- **Edge types:** `belongs_to`, `impacts`, `aligns_with`, `has_discrepancy`

Primary artifacts:
- Graph JSON: `examples/nodes.json`, `examples/edges.json`
- Graph view: `docs/sample_clause_graph.mmd`, `docs/sample_clause_graph_clean.mmd`
- RDF: `examples/sample_graph.ttl`, `examples/sample_graph.nt`
- SHACL-style shapes: `examples/shapes.ttl`

## Graph Constraint Validation

`scripts/validate_graph_constraints.py` enforces deterministic structural checks:

- each `Clause` has at least one `belongs_to` edge to a `Category`
- each `Clause` has at least one `impacts` edge to a `KPI`
- each `Clause` has at most one `aligns_with` edge to a `Standard` (configurable)
- each `Discrepancy` is referenced by at least one `Clause` via `has_discrepancy`

Validation report artifact: `examples/graph_validation_report.json`

## Example Artifacts

- Input: `examples/sample_input.json`
- Structured output: `examples/sample_output.json`
- Robustness: `examples/robustness_summary.json`
- KPI validation: `examples/validation_summary.json`
- Graph input sample: `examples/sample_graph_input.json`
- Graph JSON: `examples/nodes.json`, `examples/edges.json`
- RDF: `examples/sample_graph.ttl`, `examples/sample_graph.nt`

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python scripts/run_discrepancy_pipeline.py
python scripts/export_graph_example.py
python scripts/export_graph_rdf.py
python scripts/validate_graph_constraints.py
```

## Note

This repository contains selected implementation components intended to illustrate controlled AI architecture and graph-oriented reasoning in construction intelligence. Some broader system components are abstracted as part of ongoing research and development.

