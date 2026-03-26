"""Validate KPI improvement calculations and invariants."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from _core import compute_kpi_improvements, compute_overall_improvement, load_json, save_json

KPIS = ["COI", "SDI", "CFA", "DF"]
KPI_WEIGHTS = {"COI": 0.35, "SDI": 0.30, "CFA": 0.20, "DF": 0.15}
EPS = 1e-6


def nearly_equal(a: float, b: float, eps: float = EPS) -> bool:
    return abs(a - b) <= eps


def validate_record(record: Dict, severity: float) -> List[str]:
    errors: List[str] = []
    clause_id = record.get("id") or record.get("clause_id") or "unknown_clause"
    kpi_percent = record.get("kpi_impact_percent", {})
    improvements = compute_kpi_improvements(kpi_percent, severity_0_1=severity)
    overall = compute_overall_improvement(improvements)

    for kpi in KPIS:
        share = (kpi_percent.get(kpi, 0.0) or 0.0) / 100.0
        expected = min(share * severity, 0.05)
        actual = improvements.get(kpi, 0.0)
        if actual < -EPS or actual > 0.05 + EPS:
            errors.append(f"{clause_id}: {kpi} out of range ({actual:.6f})")
        if not nearly_equal(actual, expected):
            errors.append(f"{clause_id}: {kpi} formula mismatch expected={expected:.6f} got={actual:.6f}")

    expected_overall = round(
        sum(improvements.get(k, 0.0) * KPI_WEIGHTS[k] for k in KPIS),
        4,
    )
    if not nearly_equal(overall, expected_overall):
        errors.append(f"{clause_id}: overall mismatch expected={expected_overall:.6f} got={overall:.6f}")

    if severity == 0.0 and any(v > EPS for v in improvements.values()):
        errors.append(f"{clause_id}: zero-severity invariant violated")

    return errors


def run(records: List[Dict], severities: List[float]) -> Tuple[int, List[str]]:
    all_errors: List[str] = []
    for s in severities:
        for r in records:
            all_errors.extend(validate_record(r, s))
    return len(records), all_errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate KPI score formulas and invariants.")
    parser.add_argument("--input", type=Path, default=Path("examples/sample_input.json"))
    parser.add_argument("--output", type=Path, default=Path("examples/validation_summary.json"))
    args = parser.parse_args()

    payload = load_json(args.input)
    records = payload["clauses"] if isinstance(payload, dict) else payload

    total, errors = run(records, severities=[0.0, 0.5, 1.0])
    summary = {
        "total_clauses": total,
        "validation_passed": len(errors) == 0,
        "total_errors": len(errors),
        "errors": errors[:50],
    }
    save_json(args.output, summary)
    print(f"Wrote validation summary to {args.output}")
    sys.exit(0 if len(errors) == 0 else 1)


if __name__ == "__main__":
    main()

