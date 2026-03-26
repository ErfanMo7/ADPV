"""
Lightweight FastAPI entrypoint for cloud deployment (Render).

Purpose:
- Start quickly and bind to $PORT reliably.
- Expose only the endpoints required by the deployed frontend prototype.
- Avoid importing heavy optional modules used by advanced local workflows.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.clause_importance import (
    compute_clause_importance,
    compute_contract_importance_summary,
    load_contract_clauses,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data" / "contracts" / "processed"

app = FastAPI(title="Contract Intelligence API (Render)", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ClauseImportanceClause(BaseModel):
    id: str
    text: str
    category: str
    kpis: List[str]
    importance_score: float
    importance_fraction: float
    importance_percent: float
    confidence: float
    kpi_contributions: Dict[str, Dict[str, float]]


class ClauseImportanceResponse(BaseModel):
    contract_id: str
    summary: Dict[str, Any]
    clauses: List[ClauseImportanceClause]


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/contracts/{contract_id}/clause-importance", response_model=ClauseImportanceResponse)
def get_clause_importance(contract_id: str) -> ClauseImportanceResponse:
    try:
        clauses = load_contract_clauses(contract_id, DATA_DIR)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Contract not found: {contract_id}")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed loading clauses: {exc}")

    if not clauses:
        raise HTTPException(status_code=404, detail=f"No clauses found for {contract_id}")

    clauses_with_importance = compute_clause_importance(clauses)
    summary = compute_contract_importance_summary(clauses_with_importance)

    response_clauses: List[ClauseImportanceClause] = []
    for c in clauses_with_importance:
        response_clauses.append(
            ClauseImportanceClause(
                id=str(c.get("id") or c.get("clause_id") or ""),
                text=str(c.get("text", "")),
                category=str(c.get("_computed_category") or c.get("category", "other")),
                kpis=list(c.get("_computed_kpis") or c.get("kpis") or c.get("kpis_impacted") or []),
                importance_score=float(c.get("importance_score", 0.0)),
                importance_fraction=float(c.get("importance_fraction", 0.0)),
                importance_percent=float(c.get("importance_percent", 0.0)),
                confidence=float(c.get("_computed_confidence", c.get("confidence", 0.6) or 0.6)),
                kpi_contributions=c.get("_kpi_contributions", {}),
            )
        )

    return ClauseImportanceResponse(
        contract_id=contract_id,
        summary=summary,
        clauses=response_clauses,
    )

