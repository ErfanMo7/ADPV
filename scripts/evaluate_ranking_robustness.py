"""Evaluate robustness of clause ranking under KPI weight perturbations."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

from _core import compute_clause_importance, load_json, save_json

BASELINE = {"COI": 0.35, "SDI": 0.30, "CFA": 0.20, "DF": 0.15}
SCENARIOS: Dict[str, Dict[str, float]] = {
    "baseline": BASELINE,
    "more_schedule": {"COI": 0.30, "SDI": 0.35, "CFA": 0.20, "DF": 0.15},
    "more_cashflow": {"COI": 0.30, "SDI": 0.25, "CFA": 0.30, "DF": 0.15},
    "more_disputes": {"COI": 0.30, "SDI": 0.25, "CFA": 0.20, "DF": 0.25},
    "equal": {"COI": 0.25, "SDI": 0.25, "CFA": 0.25, "DF": 0.25},
}


def _clause_id(c: Dict) -> str:
    return str(c.get("id") or c.get("clause_id") or c.get("local_id") or "unknown")


def top_k_ids(clauses: List[Dict], k: int) -> List[str]:
    return [_clause_id(c) for c in clauses[:k]]


def jaccard(a: List[str], b: List[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 1.0
    return len(sa & sb) / len(sa | sb)


def spearman(ids_a: List[str], ids_b: List[str]) -> float:
    rank_a = {x: i for i, x in enumerate(ids_a)}
    rank_b = {x: i for i, x in enumerate(ids_b)}
    common = list(set(ids_a) & set(ids_b))
    if len(common) < 2:
        return 0.0
    ra = [rank_a[x] for x in common]
    rb = [rank_b[x] for x in common]
    n = len(common)
    ma = sum(ra) / n
    mb = sum(rb) / n
    num = sum((a - ma) * (b - mb) for a, b in zip(ra, rb))
    den_a = sum((a - ma) ** 2 for a in ra)
    den_b = sum((b - mb) ** 2 for b in rb)
    if den_a == 0 or den_b == 0:
        return 0.0
    return num / ((den_a * den_b) ** 0.5)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate ranking robustness.")
    parser.add_argument("--input", type=Path, default=Path("examples/sample_input.json"))
    parser.add_argument("--output", type=Path, default=Path("examples/robustness_summary.json"))
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()

    payload = load_json(args.input)
    clauses: List[Dict] = payload["clauses"] if isinstance(payload, dict) else payload

    ranked: Dict[str, List[Dict]] = {
        name: compute_clause_importance([dict(c) for c in clauses], kpi_weights=weights)
        for name, weights in SCENARIOS.items()
    }
    baseline_top = top_k_ids(ranked["baseline"], args.top_k)
    baseline_all = top_k_ids(ranked["baseline"], len(clauses))

    scenarios = {}
    for name, rows in ranked.items():
        if name == "baseline":
            continue
        variant_top = top_k_ids(rows, args.top_k)
        variant_all = top_k_ids(rows, len(clauses))
        scenarios[name] = {
            "overlap_count": len(set(baseline_top) & set(variant_top)),
            "jaccard_top_k": round(jaccard(baseline_top, variant_top), 3),
            "spearman_all": round(spearman(baseline_all, variant_all), 3),
        }

    out = {
        "top_k": args.top_k,
        "kpi_scenarios": SCENARIOS,
        "baseline_top_k_ids": baseline_top,
        "scenario_comparison": scenarios,
    }
    save_json(args.output, out)
    print(f"Wrote robustness summary to {args.output}")


if __name__ == "__main__":
    main()

