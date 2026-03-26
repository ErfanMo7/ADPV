from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

CATEGORY_IMPORTANCE: Dict[str, int] = {
    "payment": 5,
    "schedule": 4,
    "change_orders": 4,
    "notices": 4,
    "submittals_approvals": 3,
    "risk_allocation": 3,
    "disputes_claims": 3,
    "termination": 2,
    "general_conditions": 2,
    "other": 1,
}

KPI_WEIGHTS: Dict[str, float] = {
    "COI": 0.35,
    "SDI": 0.30,
    "CFA": 0.20,
    "DF": 0.15,
}

CATEGORY_KPIS: Dict[str, List[str]] = {
    "payment": ["COI", "SDI", "CFA"],
    "schedule": ["SDI", "COI"],
    "change_orders": ["COI", "SDI", "DF"],
    "notices": ["SDI", "DF"],
    "submittals_approvals": ["SDI"],
    "risk_allocation": ["COI", "DF"],
    "disputes_claims": ["DF"],
    "termination": ["COI", "DF"],
    "general_conditions": ["COI"],
    "other": [],
}


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def normalize_category(raw: str) -> str:
    category = (raw or "other").lower().strip()
    mapping = {
        "schedule/time": "schedule",
        "change order": "change_orders",
        "change orders": "change_orders",
        "notice": "notices",
        "submittals": "submittals_approvals",
        "approvals": "submittals_approvals",
        "risk": "risk_allocation",
        "disputes": "disputes_claims",
        "claims": "disputes_claims",
    }
    if category in CATEGORY_IMPORTANCE:
        return category
    return mapping.get(category, "other")


def clause_category(clause: Dict[str, Any]) -> str:
    raw = (
        clause.get("category")
        or clause.get("primary_category")
        or clause.get("clause_type")
        or "other"
    )
    return normalize_category(raw)


def clause_kpis(clause: Dict[str, Any], category: str) -> List[str]:
    if clause.get("kpis"):
        return list(clause["kpis"])
    if clause.get("kpis_impacted"):
        return list(clause["kpis_impacted"])
    return CATEGORY_KPIS.get(category, [])


def compute_clause_importance(
    clauses: List[Dict[str, Any]],
    kpi_weights: Dict[str, float] | None = None,
) -> List[Dict[str, Any]]:
    weights = kpi_weights or KPI_WEIGHTS
    enriched: List[Dict[str, Any]] = []
    raw_scores: List[float] = []

    for clause in clauses:
        category = clause_category(clause)
        kpis = clause_kpis(clause, category)
        raw = CATEGORY_IMPORTANCE.get(category, 1) * sum(weights.get(k, 0.0) for k in kpis)
        raw_scores.append(raw)
        enriched.append(
            {
                **clause,
                "_computed_category": category,
                "_computed_kpis": kpis,
                "raw_importance": raw,
            }
        )

    total_raw = sum(raw_scores) or 1.0
    for clause in enriched:
        raw = clause["raw_importance"]
        clause["importance_score"] = raw
        clause["importance_fraction"] = raw / total_raw
        clause["importance_percent"] = clause["importance_fraction"] * 100.0

        contributions: Dict[str, Dict[str, float]] = {}
        for kpi in clause["_computed_kpis"]:
            contribution = (
                CATEGORY_IMPORTANCE.get(clause["_computed_category"], 1) * weights.get(kpi, 0.0)
            ) / total_raw
            contributions[kpi] = {
                "weight": weights.get(kpi, 0.0),
                "contribution": contribution,
                "contribution_percent": contribution * 100.0,
            }
        clause["_kpi_contributions"] = contributions

    return sorted(enriched, key=lambda c: c["importance_score"], reverse=True)


def compute_kpi_improvements(kpi_impact_percent: Dict[str, float], severity_0_1: float) -> Dict[str, float]:
    severity = max(0.0, min(severity_0_1, 1.0))
    out: Dict[str, float] = {}
    for kpi in ["COI", "SDI", "CFA", "DF"]:
        share_fraction = (kpi_impact_percent.get(kpi, 0.0) or 0.0) / 100.0
        improvement_fraction = min(share_fraction * severity, 0.05)
        out[kpi] = improvement_fraction
    return out


def compute_overall_improvement(per_kpi: Dict[str, float]) -> float:
    overall = (
        per_kpi.get("COI", 0.0) * KPI_WEIGHTS["COI"]
        + per_kpi.get("SDI", 0.0) * KPI_WEIGHTS["SDI"]
        + per_kpi.get("CFA", 0.0) * KPI_WEIGHTS["CFA"]
        + per_kpi.get("DF", 0.0) * KPI_WEIGHTS["DF"]
    )
    return round(overall, 4)


def list_contract_ids(clauses: List[Dict[str, Any]]) -> List[str]:
    return sorted({c.get("contract_id", "") for c in clauses if c.get("contract_id")})

