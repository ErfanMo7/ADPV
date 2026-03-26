"""
Representative discrepancy pipeline for controlled contract intelligence.

This script intentionally showcases a constrained, auditable approach:
1) Normalize clause category + KPI links
2) Apply explicit rule checks per category
3) Emit structured discrepancy records with severity and rationale

It is a curated implementation excerpt for portfolio review.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List

from _core import clause_category, clause_kpis, load_json, save_json


def _contains_any(text: str, terms: List[str]) -> bool:
    lowered = text.lower()
    return any(t in lowered for t in terms)


def detect_discrepancies(clause: Dict[str, Any]) -> List[Dict[str, Any]]:
    text = (clause.get("text") or "").strip()
    category = clause_category(clause)
    kpis = clause_kpis(clause, category)
    out: List[Dict[str, Any]] = []

    if not text:
        return [
            {
                "discrepancy_type": "missing",
                "severity": 0.8,
                "kpis": kpis or ["COI", "SDI"],
                "standard_source": "Controlled pipeline schema",
                "reason": "Clause text missing; cannot establish standards alignment.",
            }
        ]

    if category == "payment":
        if not _contains_any(text, ["day", "days", "within"]):
            out.append(
                {
                    "discrepancy_type": "missing",
                    "severity": 0.72,
                    "kpis": ["CFA", "SDI"],
                    "standard_source": "Payment timing obligation",
                    "reason": "No explicit payment timeline detected.",
                }
            )
        if not _contains_any(text, ["invoice", "application for payment", "certification"]):
            out.append(
                {
                    "discrepancy_type": "weaker",
                    "severity": 0.58,
                    "kpis": ["COI", "CFA"],
                    "standard_source": "Payment verification control",
                    "reason": "Payment trigger lacks explicit verification artifact.",
                }
            )

    if category == "schedule":
        if not _contains_any(text, ["milestone", "schedule", "critical path"]):
            out.append(
                {
                    "discrepancy_type": "ambiguous",
                    "severity": 0.55,
                    "kpis": ["SDI"],
                    "standard_source": "Schedule control requirement",
                    "reason": "Schedule obligations are underspecified.",
                }
            )

    if category in {"change_orders", "risk_allocation"} and not _contains_any(
        text, ["approval", "written", "notice"]
    ):
        out.append(
            {
                "discrepancy_type": "missing",
                "severity": 0.66,
                "kpis": ["COI", "DF"],
                "standard_source": "Change governance / notice requirement",
                "reason": "No explicit approval or notice gate found.",
            }
        )

    if not out:
        return []
    return out


def normalize_clause_record(clause: Dict[str, Any]) -> Dict[str, Any]:
    category = clause_category(clause)
    kpis = clause_kpis(clause, category)
    discrepancies = detect_discrepancies(clause)
    severity = round(max((d["severity"] for d in discrepancies), default=0.0), 2)
    alignment_status = "aligned" if not discrepancies else "partial"
    return {
        "clause_id": clause.get("id") or clause.get("clause_id") or "",
        "contract_id": clause.get("contract_id") or "",
        "contract_type": clause.get("contract_type") or "unknown",
        "category": category,
        "kpi_links": {k: 1.0 for k in kpis},
        "analysis_basis": "controlled_rule_checks",
        "alignment_status": alignment_status,
        "severity": severity,
        "discrepancies": discrepancies,
    }


def load_clauses(input_path: Path) -> List[Dict[str, Any]]:
    data = load_json(input_path)
    if isinstance(data, dict) and "clauses" in data:
        return data["clauses"]
    if isinstance(data, list):
        return data
    raise ValueError(f"Unsupported input format in {input_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run controlled discrepancy pipeline.")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("examples/sample_input.json"),
        help="Input clauses JSON file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("examples/sample_output.json"),
        help="Output structured discrepancy JSON file.",
    )
    args = parser.parse_args()

    clauses = load_clauses(args.input)
    results = [normalize_clause_record(c) for c in clauses]
    save_json(args.output, results)
    print(f"Wrote {len(results)} clause records to {args.output}")


if __name__ == "__main__":
    main()

