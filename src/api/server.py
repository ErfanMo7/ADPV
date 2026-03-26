"""
FastAPI server for Smart Contract KPI Optimizer API.

Exposes endpoints for:
- Intervention planning (KPI → clause ranking)
- Standards comparison
- Smart contract generation
- KPI analysis
"""

from __future__ import annotations

from typing import Dict, List, Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from pathlib import Path
import json
import os

# Load .env so API key is set in worker process (uvicorn reload)
try:
    from dotenv import load_dotenv
    _env_file = Path(__file__).resolve().parent.parent.parent / ".env"
    load_dotenv(_env_file)
except ImportError:
    pass

# Import existing components
from src.clause_ranker import rank_clauses, load_enriched_clauses, compute_clause_kpi_score, load_friction_weights
from src.clause_importance import (
    compute_clause_importance,
    load_contract_clauses,
    compute_contract_importance_summary,
)
from src.orchestrator import (
    create_chroma_orchestrator_with_standards_and_templates,
)
from src.utils import extracted_to_sc_params
from src.intervention_planner import create_intervention_plan, load_intervention_plan, save_intervention_plan
from src.kpi_estimator import estimate_plan_impact, estimate_intervention_impact, estimate_kpi_impact
from src.standards_index import retrieve_standards, StandardSnippet, ContractType
from src.llm_client import LLMClient
from src.kpi_scoring import compute_kpi_improvements, compute_overall_improvement

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data" / "contracts" / "processed"

app = FastAPI(title="Smart Contract KPI Optimizer API", version="0.1.0")

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# --- Pydantic models ---

class KpiTargets(BaseModel):
    # All are optional; user can specify any subset
    COI: Optional[float] = None  # Cost Overrun Index deviation
    SDI: Optional[float] = None  # Schedule Delay Index deviation
    CFA: Optional[float] = None  # Cash Flow Adequacy deviation
    DF: Optional[float] = None   # Dispute Frequency deviation


class InterventionRequest(BaseModel):
    contract_id: str
    kpi_targets: KpiTargets
    top_n_per_kpi: int = 5


class ClauseSummary(BaseModel):
    clause_id: str
    contract_id: str
    local_id: str
    section_path: List[str]
    text: str
    score: float
    frictions: List[str]
    kpis_impacted: List[str]
    primary_category: Optional[str] = None


class InterventionPlanResponse(BaseModel):
    contract_id: str
    kpi_targets: Dict[str, float]
    kpi_rankings: Dict[str, List[ClauseSummary]]


class GenerateScRequest(BaseModel):
    clause_id: str
    clause_text: str
    standard_id: Optional[str] = None
    mapping_record: Optional[Dict[str, Any]] = None
    clause_type: str = "payment"  # default for now
    standard_family: Optional[str] = None
    remedy_tags: Optional[List[str]] = None


class GenerateScResponse(BaseModel):
    clause_id: str
    standard_id: Optional[str]
    sc_params: Dict[str, Any]
    sc_result: Dict[str, Any]
    expected_kpi_impact: Optional[Dict[str, float]] = None


class StandardsCompareRequest(BaseModel):
    clause_id: str


class StandardsCompareResponse(BaseModel):
    clause_id: str
    matched_standard_id: Optional[str]
    standard_family: Optional[str]
    confidence: float
    differences: List[str]
    remedy_tags: List[str]


class ClauseImportanceClause(BaseModel):
    id: str
    text: str
    category: str
    kpis: List[str]
    importance_score: float
    importance_fraction: float
    importance_percent: float
    confidence: float
    kpi_contributions: Dict[str, Dict[str, float]]  # {kpi: {"weight": ..., "contribution": ..., "contribution_percent": ...}}


class ClauseImportanceResponse(BaseModel):
    contract_id: str
    summary: Dict[str, Any]
    clauses: List[ClauseImportanceClause]


class AlignClauseRequest(BaseModel):
    contract_id: str
    contract_type: str  # "GC" | "CM" | "AE" | "Cx" | "DB"
    clause_id: str
    clause_category: str
    kpis: List[str]


class Discrepancy(BaseModel):
    type: str  # "missing_obligation" | "weaker_protection" | "stronger_than_standard" | "ambiguous"
    description: str
    referenced_standard_sources: List[str]
    affected_kpis: List[str]
    severity_score_0_1: float


class SuggestedRemedy(BaseModel):
    remedy_text: str
    linked_discrepancy_indices: List[int]
    rationale: str


class SmartContractPattern(BaseModel):
    pattern_type: str
    plain_english_logic: str
    example_pseudo_code: str


class AlignmentAssessment(BaseModel):
    status: str  # "aligned" | "partial" | "missing" | "conflicting"
    explanation: str


class AlignClauseResponse(BaseModel):
    summary_project_clause: str
    summary_standard_requirements: str
    alignment_assessment: AlignmentAssessment
    discrepancies: List[Discrepancy]
    suggested_remedies: List[SuggestedRemedy]
    smart_contract_pattern: SmartContractPattern
    analysis_basis: str  # "retrieved_standards" | "general_standards_practice"
    standard_snippets: Optional[List[Dict[str, str]]] = None


# --- Helper: load enriched clauses once (clauses_with_kpis) ---

def _load_enriched_clauses() -> List[Dict[str, Any]]:
    path = DATA_DIR / "clauses_with_kpis.json"
    if not path.exists():
        raise RuntimeError(f"clauses_with_kpis.json not found at {path}")
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("clauses", [])


# Load enriched clauses lazily to avoid startup errors
ENRICHED_CLAUSES_CACHE: List[Dict[str, Any]] = []

def _ensure_clauses_loaded():
    """Ensure clauses are loaded into cache."""
    global ENRICHED_CLAUSES_CACHE
    if not ENRICHED_CLAUSES_CACHE:
        try:
            ENRICHED_CLAUSES_CACHE = _load_enriched_clauses()
        except Exception as e:
            print(f"Warning: Failed to load enriched clauses: {e}")
            ENRICHED_CLAUSES_CACHE = []


def _get_available_contracts() -> List[str]:
    """Get list of unique contract IDs from enriched clauses."""
    _ensure_clauses_loaded()
    contract_ids = set()
    for clause in ENRICHED_CLAUSES_CACHE:
        contract_id = clause.get("contract_id")
        if contract_id:
            contract_ids.add(contract_id)
    return sorted(list(contract_ids))


def _rank_clauses_for_contract(
    target_kpi: str,
    clauses: List[Dict[str, Any]],
    friction_weights: Dict[str, Dict[str, float]]
) -> List[Dict[str, Any]]:
    """
    Rank a specific list of clauses by their predicted impact on a given KPI.
    
    This is a helper that works with a filtered clause list.
    """
    scored_clauses = []
    for clause in clauses:
        score = compute_clause_kpi_score(clause, friction_weights, target_kpi)
        
        ranked_entry = {
            "id": clause.get("id", ""),
            "contract_id": clause.get("contract_id", ""),
            "local_id": clause.get("local_id", ""),
            "section_path": clause.get("section_path", []),
            "text": clause.get("text", ""),
            "frictions": clause.get("frictions", []),
            "kpis_impacted": clause.get("kpis_impacted", []),
            "score": score,
            "primary_category": clause.get("primary_category")
        }
        scored_clauses.append(ranked_entry)
    
    # Sorting rule:
    # For COI, SDI, DF: sort descending (higher score = more risk).
    # For CFA: sort ascending (more negative = better stabilizing effect; higher = worse).
    if target_kpi == "CFA":
        reverse = False  # Ascending: negative scores (good) first
    else:
        reverse = True  # Descending: positive scores (bad) first
    
    scored_clauses.sort(key=lambda x: x["score"], reverse=reverse)
    return scored_clauses


# --- Endpoint: Health ---

@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


# --- Endpoint: Clause Importance ---

@app.get("/api/contracts/{contract_id}/clause-importance", response_model=ClauseImportanceResponse)
def get_clause_importance(contract_id: str) -> ClauseImportanceResponse:
    """
    Compute importance scores for all clauses in a contract.
    
    Returns clauses ranked by their impact on project success (COI, SDI, CFA, DF).
    """
    try:
        # Load clauses for this contract
        clauses = load_contract_clauses(contract_id, DATA_DIR)
        
        if not clauses:
            raise HTTPException(
                status_code=404,
                detail=f"No clauses found for contract {contract_id}"
            )
        
        # Compute importance scores
        clauses_with_importance = compute_clause_importance(clauses)
        
        # Compute summary
        summary = compute_contract_importance_summary(clauses_with_importance)
        
        # Convert to response format
        response_clauses = []
        for clause in clauses_with_importance:
            # Get KPIs
            kpis = clause.get("_computed_kpis", [])
            if not kpis:
                # Try to get from clause fields
                kpis = clause.get("kpis", []) or clause.get("kpis_impacted", [])
            
            # Get category - always use computed category if available, otherwise normalize from raw data
            category = clause.get("_computed_category")
            if not category:
                # Fallback to raw category and normalize it
                raw_category = (
                    clause.get("category") or
                    clause.get("primary_category") or
                    clause.get("clause_type") or
                    "other"
                )
                # Normalize the category (handle case variations)
                category_lower = raw_category.lower() if raw_category else "other"
                category_mapping = {
                    "payment": "payment",
                    "schedule": "schedule",
                    "schedule/time": "schedule",
                    "change_orders": "change_orders",
                    "notices": "notices",
                    "submittals_approvals": "submittals_approvals",
                    "disputes_claims": "disputes_claims",
                    "disputes/claims": "disputes_claims",
                    "governance/approvals": "general_conditions",
                    "information/reporting": "submittals_approvals",
                }
                category = category_mapping.get(category_lower, "other")
            
            # Get confidence
            confidence = clause.get("_computed_confidence", clause.get("confidence", 0.5))
            
            # Get KPI contributions
            kpi_contributions = clause.get("_kpi_contributions", {})
            
            response_clauses.append(
                ClauseImportanceClause(
                    id=clause.get("id") or clause.get("clause_id", ""),
                    text=clause.get("text", ""),
                    category=category,
                    kpis=kpis,  # This is the actual list used in calculation
                    importance_score=clause.get("importance_score", 0.0),
                    importance_fraction=clause.get("importance_fraction", 0.0),
                    importance_percent=clause.get("importance_percent", 0.0),
                    confidence=float(confidence),
                    kpi_contributions=kpi_contributions,
                )
            )
        
        return ClauseImportanceResponse(
            contract_id=contract_id,
            summary=summary,
            clauses=response_clauses,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error computing clause importance: {str(e)}")


# --- Endpoint: Get Available Contracts ---

@app.get("/api/contracts")
def get_contracts() -> Dict[str, List[str]]:
    """Get list of available contract IDs."""
    _ensure_clauses_loaded()
    contracts = _get_available_contracts()
    return {"contracts": contracts}


# --- Endpoint: KPI Analysis ---

@app.post("/api/kpi-analysis")
def kpi_analysis(req: InterventionRequest) -> Dict[str, Any]:
    """
    Analyze contract for KPI deviations and return impactful clauses.
    """
    kpi_targets_clean: Dict[str, float] = {
        k: v for k, v in req.kpi_targets.dict().items() if v is not None
    }
    if not kpi_targets_clean:
        raise HTTPException(status_code=400, detail="At least one KPI target must be provided.")

    _ensure_clauses_loaded()
    clauses_for_contract = [
        c for c in ENRICHED_CLAUSES_CACHE if c.get("contract_id") == req.contract_id
    ]
    if not clauses_for_contract:
        raise HTTPException(
            status_code=404,
            detail=f"No clauses found for contract_id={req.contract_id}"
        )

    friction_weights = load_friction_weights()
    if not friction_weights:
        raise HTTPException(status_code=500, detail="Failed to load friction weights")

    kpi_rankings: Dict[str, List[Dict[str, Any]]] = {}
    for kpi_code, deviation in kpi_targets_clean.items():
        ranked = _rank_clauses_for_contract(kpi_code, clauses_for_contract, friction_weights)
        kpi_rankings[kpi_code] = ranked[:req.top_n_per_kpi]

    return {
        "contract_id": req.contract_id,
        "kpi_targets": kpi_targets_clean,
        "kpi_rankings": kpi_rankings,
    }


# --- Endpoint: Standards Comparison ---

@app.post("/api/standards-compare", response_model=StandardsCompareResponse)
def standards_compare(req: StandardsCompareRequest) -> StandardsCompareResponse:
    """
    Compare a project clause with standard clauses.
    """
    _ensure_clauses_loaded()
    clause = next((c for c in ENRICHED_CLAUSES_CACHE if c.get("id") == req.clause_id), None)
    
    if not clause:
        raise HTTPException(status_code=404, detail=f"Clause {req.clause_id} not found")
    
    orchestrator = create_chroma_orchestrator_with_standards_and_templates()
    
    # Map to standards
    clause_text = clause.get("text", "")
    clause_type = clause.get("clause_type") or clause.get("primary_category", "payment")
    
    extract_result = orchestrator.run_task("extract", clause_type, {"raw_text": clause_text})
    map_result = orchestrator.run_task("map_standard", clause_type, {"extracted_clause": extract_result})
    
    remedy_tags = map_result.get("remedy_tags", [])
    if isinstance(remedy_tags, str):
        remedy_tags = [r.strip() for r in remedy_tags.split(",") if r.strip()]
    
    return StandardsCompareResponse(
        clause_id=req.clause_id,
        matched_standard_id=map_result.get("matched_standard_id"),
        standard_family=map_result.get("standard_family"),
        confidence=map_result.get("confidence", 0.0),
        differences=map_result.get("differences", []),
        remedy_tags=remedy_tags,
    )


# --- Endpoint: Intervention Planner ---

@app.post("/api/intervention/plan", response_model=InterventionPlanResponse)
def plan_intervention(req: InterventionRequest) -> InterventionPlanResponse:
    """
    Given KPI deviations + a selected contract, return the top-N
    most impactful clauses per KPI for that contract.

    This is the "brain" that glues KPI → clauses.
    """
    # Convert kpi_targets to a flat dict and drop Nones
    kpi_targets_clean: Dict[str, float] = {
        k: v for k, v in req.kpi_targets.dict().items() if v is not None
    }
    if not kpi_targets_clean:
        raise HTTPException(status_code=400, detail="At least one KPI target must be provided.")

    _ensure_clauses_loaded()
    clauses_for_contract = [
        c for c in ENRICHED_CLAUSES_CACHE if c.get("contract_id") == req.contract_id
    ]
    if not clauses_for_contract:
        raise HTTPException(
            status_code=404,
            detail=f"No clauses found for contract_id={req.contract_id}"
        )

    friction_weights = load_friction_weights()
    if not friction_weights:
        raise HTTPException(status_code=500, detail="Failed to load friction weights")

    kpi_rankings: Dict[str, List[ClauseSummary]] = {}

    for kpi_code, deviation in kpi_targets_clean.items():
        ranked = _rank_clauses_for_contract(kpi_code, clauses_for_contract, friction_weights)
        top_ranked = ranked[: req.top_n_per_kpi]

        summaries: List[ClauseSummary] = []
        for item in top_ranked:
            summaries.append(
                ClauseSummary(
                    clause_id=str(item.get("id", "")),
                    contract_id=str(item.get("contract_id", "")),
                    local_id=str(item.get("local_id", "")),
                    section_path=item.get("section_path", []),
                    text=item.get("text", ""),
                    score=float(item.get("score", 0.0)),
                    frictions=item.get("frictions", []),
                    kpis_impacted=item.get("kpis_impacted", []),
                    primary_category=item.get("primary_category"),
                )
            )
        kpi_rankings[kpi_code] = summaries

    # Create and save full intervention plan (optional, don't block response)
    # Skip if API key is not available - we can still return ranked clauses
    import os
    if os.getenv("OPENAI_API_KEY"):
        try:
            full_plan = create_intervention_plan(
                contract_id=req.contract_id,
                kpi_deviations=kpi_targets_clean,
                top_n_per_kpi=req.top_n_per_kpi
            )
            save_intervention_plan(full_plan)
        except Exception as e:
            # Don't fail the request if intervention plan creation fails
            print(f"Warning: Failed to create full intervention plan: {e}")
    else:
        print("Skipping full intervention plan creation (OPENAI_API_KEY not set)")

    return InterventionPlanResponse(
        contract_id=req.contract_id,
        kpi_targets=kpi_targets_clean,
        kpi_rankings=kpi_rankings,
    )


@app.get("/api/intervention/plan/{contract_id}")
def get_intervention_plan(contract_id: str) -> Dict[str, Any]:
    """Get the most recent intervention plan for a contract."""
    plan = load_intervention_plan()
    if plan and plan.get("contract_id") == contract_id:
        # Add KPI impact estimates
        if "interventions" in plan:
            plan["estimated_kpi_impact"] = estimate_plan_impact(plan["interventions"])
        return plan
    raise HTTPException(status_code=404, detail=f"No intervention plan found for contract_id={contract_id}")


# --- Endpoint: Generate Smart Contract (for a single clause) ---

@app.post("/api/intervention/generate_sc", response_model=GenerateScResponse)
def generate_sc(req: GenerateScRequest) -> GenerateScResponse:
    """
    Generate smart contract code for a clause, constrained by standard family.
    """
    orchestrator = create_chroma_orchestrator_with_standards_and_templates()

    # 1) Extract structured data from raw clause text
    extract_result = orchestrator.run_task(
        "extract",
        req.clause_type,
        {"raw_text": req.clause_text}
    )
    extracted = extract_result

    # 2) Map to standard
    map_input = {"extracted_clause": extracted}
    map_result = orchestrator.run_task(
        "map_standard",
        req.clause_type,
        map_input
    )

    # 3) Build SC params
    sc_params = extracted_to_sc_params(
        extracted_clause=extracted,
        mapping_record=map_result,
    )
    sc_params["original_clause_text"] = req.clause_text
    sc_params["standard_clause_id"] = map_result.get("matched_standard_id")
    sc_params["mapping_confidence"] = map_result.get("confidence")
    sc_params["standard_family"] = req.standard_family or map_result.get("standard_family")
    sc_params["remedy_tags"] = req.remedy_tags or map_result.get("remedy_tags", [])

    # 4) Generate smart contract code (constrained by standard family)
    sc_result = orchestrator.run_task(
        "generate_sc",
        req.clause_type,
        {"sc_params": sc_params}
    )

    # 5) Estimate KPI impact
    remedy_tags = sc_params.get("remedy_tags", [])
    if isinstance(remedy_tags, str):
        remedy_tags = [r.strip() for r in remedy_tags.split(",") if r.strip()]
    kpi_impacts = estimate_kpi_impact(remedy_tags)
    
    if isinstance(sc_result, dict):
        sc_result["expected_kpi_impact"] = kpi_impacts

    return GenerateScResponse(
        clause_id=req.clause_id,
        standard_id=sc_params.get("standard_clause_id"),
        sc_params=sc_params,
        sc_result=sc_result,
        expected_kpi_impact=kpi_impacts,
    )


# --- Alignment Prompt Template ---

ALIGNMENT_PROMPT_TEMPLATE = """You are a construction contract standards-alignment engine.

Goal:

Given (1) a project clause, (2) the contract type, (3) the clause category, (4) KPI info, and (5) a list of retrieved standard-form snippets, you must:

1. Summarize what the project clause actually does.
2. Summarize what the standard requires for this type of clause.
3. Compare them and classify the alignment.
4. Identify discrepancies and their KPI impact.
5. Propose textual remedies and a smart-contract pattern.

If `standard_snippets` is empty:
- First, infer generally accepted standard practice for that clause type (e.g., for payment: time limits, certification, interest on late payment, retainage).
- Say explicitly in the output that the analysis is based on "general standards practice" rather than a specific retrieved section.

Otherwise:
- Base your reasoning primarily on the provided `standard_snippets`.
- Quote or reference their `source` fields explicitly.

Inputs (JSON):

{{
  "contract_id": "{contract_id}",
  "contract_type": "{contract_type}",
  "clause_category": "{clause_category}",
  "kpis": {kpis},
  "project_clause": "{project_clause}",
  "standard_snippets": {standard_snippets},
  "kpi_weights": {{
    "COI": 0.35,
    "SDI": 0.30,
    "CFA": 0.20,
    "DF": 0.15
  }}
}}

Output strict JSON:

{{
  "summary_project_clause": "...",
  "summary_standard_requirements": "...",
  "alignment_assessment": {{
    "status": "aligned" | "partial" | "missing" | "conflicting",
    "explanation": "..."
  }},
  "discrepancies": [
    {{
      "type": "missing_obligation" | "weaker_protection" | "stronger_than_standard" | "ambiguous",
      "description": "...",
      "referenced_standard_sources": ["..."],
      "affected_kpis": ["CFA","SDI"],
      "severity_score_0_1": 0.72
    }}
  ],
  "suggested_remedies": [
    {{
      "remedy_text": "...",
      "linked_discrepancy_indices": [0],
      "rationale": "..."
    }}
  ],
  "smart_contract_pattern": {{
    "pattern_type": "payment_enforcement" | "notice_deadline" | "change_order_escalation" | "risk_sharing" | "termination_trigger",
    "plain_english_logic": "...",
    "example_pseudo_code": "..."
  }},
  "analysis_basis": "retrieved_standards" | "general_standards_practice"
}}

Rules:

- Always set `analysis_basis` to reflect whether `standard_snippets` was non-empty.
- Keep all explanations concise (1–3 sentences).
- Use KPI weights qualitatively: higher-weight KPIs should drive higher `severity_score_0_1`.
- Return ONLY valid JSON, no markdown formatting or code blocks.
"""


# --- Endpoint: Align Clause ---

@app.post("/api/alignClause", response_model=AlignClauseResponse)
def align_clause(req: AlignClauseRequest) -> AlignClauseResponse:
    """
    Align a project clause against standard-form requirements.
    
    Retrieves relevant standard snippets via RAG, then uses LLM to analyze
    discrepancies and suggest remedies.
    """
    # 1) Look up the project clause
    _ensure_clauses_loaded()
    clause = next(
        (c for c in ENRICHED_CLAUSES_CACHE 
         if c.get("contract_id") == req.contract_id 
         and (c.get("id") == req.clause_id or c.get("local_id") == req.clause_id)),
        None
    )
    
    if not clause:
        raise HTTPException(
            status_code=404,
            detail=f"Clause {req.clause_id} not found in contract {req.contract_id}"
        )
    
    project_clause_text = clause.get("text", "")
    if not project_clause_text:
        raise HTTPException(
            status_code=400,
            detail=f"Clause {req.clause_id} has no text content"
        )
    
    # 2) Retrieve relevant standard snippets via RAG
    # Use first 400 chars as query (optimal for semantic search)
    query = project_clause_text[:400] if len(project_clause_text) > 400 else project_clause_text
    standard_snippets: List[StandardSnippet] = retrieve_standards(
        contract_type=req.contract_type,  # type: ignore
        clause_category=req.clause_category,
        query=query,
        k=5
    )
    
    # Log retrieval results for debugging
    if standard_snippets:
        print(f"✓ Retrieved {len(standard_snippets)} standard snippets for {req.contract_type} + {req.clause_category}")
    else:
        print(f"⚠ No standard snippets found for {req.contract_type} + {req.clause_category}")
    
    # 3) Format standard snippets for prompt (and response)
    standard_snippets_json = [
        {
            "source": snippet["source"],
            "text": snippet["text"][:500] + "..." if len(snippet["text"]) > 500 else snippet["text"],
            "score": float(snippet.get("score", 0.0))  # Keep as float for LLM, but don't include in response
        }
        for snippet in standard_snippets
    ]
    
    # Format for response (without score, as frontend doesn't need it)
    standard_snippets_response = [
        {
            "source": snippet["source"],
            "text": snippet["text"]
        }
        for snippet in standard_snippets
    ]
    
    # Determine analysis basis
    analysis_basis = "retrieved_standards" if standard_snippets else "general_standards_practice"
    
    # 4) Build prompt
    prompt = ALIGNMENT_PROMPT_TEMPLATE.format(
        contract_id=req.contract_id,
        contract_type=req.contract_type,
        clause_category=req.clause_category,
        kpis=json.dumps(req.kpis),
        project_clause=project_clause_text.replace("{", "{{").replace("}", "}}"),
        standard_snippets=json.dumps(standard_snippets_json)
    )
    
    # 5) Call LLM
    import os
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        # Return mock response for testing without API key
        print("WARNING: OPENAI_API_KEY not set. Returning mock alignment response.")
        print("  To enable real analysis, set: export OPENAI_API_KEY='sk-your-key-here'")
        print("  See SET_API_KEY.md for instructions.")
        
        # Mock response for UI testing
        analysis_basis = "retrieved_standards" if standard_snippets else "general_standards_practice"
        result = {
            "summary_project_clause": f"This clause ({req.clause_category}) addresses key project obligations.",
            "summary_standard_requirements": f"Standard forms typically require clear obligations for {req.clause_category} clauses, including timing, conditions, and remedies.",
            "alignment_assessment": {
                "status": "partial",
                "explanation": "Mock analysis: This is a placeholder response. Set OPENAI_API_KEY to get real alignment analysis."
            },
            "discrepancies": [
                {
                    "type": "missing_obligation",
                    "description": "Mock: Standard forms typically require explicit timing and conditions for this clause type.",
                    "referenced_standard_sources": ["AIA A201 (general)"],
                    "affected_kpis": req.kpis[:2] if req.kpis else ["COI", "SDI"],
                    "severity_score_0_1": 0.65
                }
            ],
            "suggested_remedies": [
                {
                    "remedy_text": "Mock: Add explicit timing requirements and conditions precedent as specified in standard forms.",
                    "linked_discrepancy_indices": [0],
                    "rationale": "This would improve alignment with standard practices and reduce project risk."
                }
            ],
            "smart_contract_pattern": {
                "pattern_type": "payment_enforcement",
                "plain_english_logic": "Mock: Automate enforcement of timing and conditions based on standard form requirements.",
                "example_pseudo_code": "// Mock pattern\nif (conditionsMet && timeElapsed >= requiredDelay) {\n  executeAction();\n}"
            },
            "analysis_basis": analysis_basis
        }
    else:
        llm = LLMClient(model_name="gpt-4o-mini", api_key=api_key, max_tokens=2000)
        
        try:
            response_text = llm.generate(prompt)
            
            # Parse JSON response (handle markdown code blocks if present)
            response_text = response_text.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            result = json.loads(response_text)
        
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=500,
                detail=f"LLM returned invalid JSON: {str(e)}. Response: {response_text[:200]}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error during alignment analysis: {str(e)}"
            )
    
    # Convert to response model (works for both real and mock responses)
    try:
        return AlignClauseResponse(
            summary_project_clause=result.get("summary_project_clause", ""),
            summary_standard_requirements=result.get("summary_standard_requirements", ""),
            alignment_assessment=AlignmentAssessment(
                status=result.get("alignment_assessment", {}).get("status", "partial"),
                explanation=result.get("alignment_assessment", {}).get("explanation", "")
            ),
            discrepancies=[
                Discrepancy(**d) for d in result.get("discrepancies", [])
            ],
            suggested_remedies=[
                SuggestedRemedy(**r) for r in result.get("suggested_remedies", [])
            ],
            smart_contract_pattern=SmartContractPattern(
                **result.get("smart_contract_pattern", {
                    "pattern_type": "unknown",
                    "plain_english_logic": "",
                    "example_pseudo_code": ""
                })
            ),
            analysis_basis=result.get("analysis_basis", analysis_basis),
            standard_snippets=standard_snippets_response if standard_snippets_response else None
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error creating response: {str(e)}"
        )


# --- Smart Contract Generation Prompt Template ---

SMART_CONTRACT_PROMPT_TEMPLATE = """You are a smart-contract designer for construction projects.

Input JSON contains:
- project_clause: actual clause text
- standard_snippets: relevant standard-form obligations
- discrepancies: identified misalignments
- remedies: textual fixes to align the clause with standards
- kpi_impact_share: how much this clause contributes to each KPI (COI, SDI, CFA, DF) as a PERCENTAGE (e.g., 0.6 means 0.6%)
- severity: discrepancy severity (will be normalized to [0,1])

Tasks:
1. Summarize the current baseline behavior of the clause in plain English.
2. Describe the improved behavior once the remedies are implemented.
3. Generate a smart-contract logic block (Solidity-like pseudo-code) that enforces the improved behavior.

Note: KPI improvements will be calculated server-side using the formula:
improvement_k = (kpi_impact_share[k] / 100) * normalized_severity * remedy_effectiveness
where remedy_effectiveness = 1.0 and improvements are capped at 5% per KPI.

Return strict JSON:
{{
  "baseline_logic": "...",
  "smart_contract_logic": "...",
  "per_kpi_improvement": {{ "COI": float, "SDI": float, "CFA": float, "DF": float }},
  "overall_project_improvement": float
}}

Keep explanations concise. The smart_contract_logic should be Solidity-like pseudo-code that enforces the remedies.
Return ONLY valid JSON, no markdown formatting or code blocks.
"""


class GenerateSmartContractRequest(BaseModel):
    contract_id: str
    clause_id: str
    category: str
    project_clause: str
    standard_snippets: List[Dict[str, str]]
    discrepancies: List[Dict[str, Any]]
    remedies: List[Dict[str, Any]]
    kpi_impact_share: Dict[str, float]
    severity: float


class GenerateSmartContractResponse(BaseModel):
    baseline_logic: str
    smart_contract_logic: str
    per_kpi_improvement: Dict[str, float]
    overall_project_improvement: float


@app.post("/api/generateSmartContract", response_model=GenerateSmartContractResponse)
def generate_smart_contract(req: GenerateSmartContractRequest) -> GenerateSmartContractResponse:
    """
    Generate smart contract logic for a clause based on discrepancies and remedies.
    
    Calculates per-KPI improvements and overall project improvement.
    """
    # Build prompt
    prompt = SMART_CONTRACT_PROMPT_TEMPLATE.format(
        project_clause=req.project_clause.replace("{", "{{").replace("}", "}}"),
        standard_snippets=json.dumps(req.standard_snippets),
        discrepancies=json.dumps(req.discrepancies),
        remedies=json.dumps(req.remedies),
        kpi_impact_share=json.dumps(req.kpi_impact_share),
        severity=req.severity
    )
    
    # Call LLM
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        # Mock response for development
        print("⚠ OPENAI_API_KEY not set. Returning mock smart contract response.")
        
        # Use new calculation function
        per_kpi_improvement = compute_kpi_improvements(
            req.kpi_impact_share,
            req.severity,
            clause_id=req.clause_id
        )
        overall_improvement = compute_overall_improvement(per_kpi_improvement)
        
        # SCORING DEBUG: Log mock response values
        print(f"[SCORING DEBUG] Mock response for Clause {req.clause_id}:")
        print(f"  perKpiImprovement: {per_kpi_improvement}")
        print(f"  overallImprovement: {overall_improvement}")
        
        return GenerateSmartContractResponse(
            baseline_logic="Current clause behavior: " + req.project_clause[:200] + "...",
            smart_contract_logic="// Mock smart contract logic\nfunction enforceRemedy() public { /* ... */ }",
            per_kpi_improvement=per_kpi_improvement,
            overall_project_improvement=overall_improvement
        )
    
    try:
        from src.llm_client import LLMClient
        # Use smaller max_tokens for faster generation (smart contract code is usually concise)
        llm = LLMClient(api_key=api_key, max_tokens=600, model_name="gpt-4o-mini")
        response_text = llm.generate(prompt)
        
        # Parse JSON response
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        elif response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        result = json.loads(response_text)
        
        # Always recalculate improvements using the correct formula (ignore LLM-provided values)
        # This ensures consistency and proper normalization
        per_kpi_improvement = compute_kpi_improvements(
            req.kpi_impact_share,
            req.severity,
            clause_id=req.clause_id
        )
        
        # Calculate overall improvement using weighted formula
        overall_improvement = compute_overall_improvement(per_kpi_improvement)
        
        # SCORING DEBUG: Log final values before returning
        print(f"[SCORING DEBUG] Clause {req.clause_id}:")
        print(f"  perKpiImprovement: {per_kpi_improvement}")
        print(f"  overallImprovement: {overall_improvement}")
        print(f"  Calculation check:")
        print(f"    COI: {per_kpi_improvement.get('COI', 0.0)} * 0.35 = {per_kpi_improvement.get('COI', 0.0) * 0.35}")
        print(f"    SDI: {per_kpi_improvement.get('SDI', 0.0)} * 0.30 = {per_kpi_improvement.get('SDI', 0.0) * 0.30}")
        print(f"    CFA: {per_kpi_improvement.get('CFA', 0.0)} * 0.20 = {per_kpi_improvement.get('CFA', 0.0) * 0.20}")
        print(f"    DF:  {per_kpi_improvement.get('DF', 0.0)} * 0.15 = {per_kpi_improvement.get('DF', 0.0) * 0.15}")
        print(f"    Sum: {overall_improvement}")
        
        return GenerateSmartContractResponse(
            baseline_logic=result.get("baseline_logic", ""),
            smart_contract_logic=result.get("smart_contract_logic", ""),
            per_kpi_improvement=per_kpi_improvement,
            overall_project_improvement=overall_improvement
        )
        
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=500,
            detail=f"LLM returned invalid JSON: {str(e)}. Response: {response_text[:200]}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error during smart contract generation: {str(e)}"
        )


# --- Aggregated compilable Solidity generation (production-style) ---

AGGREGATED_SOLIDITY_PROMPT = """You are a senior Solidity engineer and construction contract automation expert.

Your task is to transform structured construction contract logic into a complete, valid, compilable Solidity smart contract.

The input may contain multiple clauses covering:
- payment certification
- payment release
- notice submission deadlines
- approval workflows
- change orders
- late payment penalties
- dispute escalation
- milestone completion
- retention release
- owner / contractor / architect-engineer roles

Your output must produce production-style Solidity code, not pseudo-code.

CORE REQUIREMENTS

1. Always begin with:
pragma solidity ^0.8.20;

2. The output must be a single complete Solidity file.

3. The code must compile syntactically in Solidity.

4. Use a meaningful contract name based on the input, such as:
ConstructionAgreement
PaymentComplianceContract
SmartConstructionGovernance

5. Include contract roles as addresses, as needed:
- owner
- contractor
- architect
- engineer
- contractAdministrator
- disputeResolver

6. Use Solidity best practices:
- explicit visibility
- modifiers
- events
- enums
- structs
- require checks
- checks-effects-interactions
- no pseudo-code comments in place of implementation

7. Implement clause logic as executable on-chain functions wherever possible.

8. Where a clause cannot be fully automated on-chain, represent it with:
- state flags
- events
- approval records
- timestamps
- documented placeholder hooks

9. Preserve legal logic faithfully. Do not invent unrelated business rules.

10. Output code only. Do not explain the code before or after.

CONTRACT FEATURES TO SUPPORT

A. Role management: initialize all actors in constructor; define modifiers (onlyOwner, onlyContractor, onlyArchitect, onlyDisputeResolver).

B. Payment workflow: certified payment amount, architect/engineer approval before release, payment release by owner, optional escrow, events on certification and release.

C. Notice deadlines: submit notice, validate timing against deadline, record timestamp and reason, emit notice events.

D. Change orders: create/approve/reject change orders, update amount/time, enum status tracking.

E. Milestone and retention: register milestones, mark complete after approval, release retention when final conditions met.

F. Dispute escalation: create dispute, record type/reason, escalation flag, resolver closes dispute.

G. Penalty logic: late payment penalty calculation, time-based penalty if overdue, function to compute current penalty.

H. Auditability: emit events for major actions; use structs for notices, change orders, disputes, milestones.

REQUIRED CODE STRUCTURE: pragma; contract declaration; state variables (roles, balances, deadlines, approvals, penalty rates, milestones, notices, disputes, change orders); enums (ChangeOrderStatus, MilestoneStatus, DisputeStatus); structs (Notice, ChangeOrder, Milestone, Dispute, PaymentCertificate); events (NoticeSubmitted, WorkCertified, PaymentReleased, ChangeOrderRequested, ChangeOrderApproved, DisputeOpened, DisputeResolved, RetentionReleased); modifiers; constructor; functions; fallback/receive only if needed.

Translate input logic into Solidity: payment due within X days → store certification/due timestamps, enforce release timing; architect approval required → approval function and state; notice within X days → block.timestamp vs deadline; change order owner approval → request + approval workflow; late payment penalty → compute from overdue duration and rate; dispute escalation → dispute struct + resolver action; milestone completion → struct + confirmation + release eligibility; retention after final completion → release gated by completion and approval.

If a clause refers to off-chain judgment: model via approval function for the appropriate role, emit events; do not omit the logic.

The contract must look like code a blockchain engineer would write. No placeholders like "// implement logic here" unless unavoidable. Use uint256 for times and monetary values. Include comments only where they improve clarity.

Return a JSON object with exactly two keys:
- "solidity_code": the full Solidity source code as a single string (use \\n for newlines).
- "test_script": a Foundry (Solidity) or Hardhat (JavaScript) test file that deploys and runs basic tests on the contract (use \\n for newlines).

Return ONLY valid JSON, no markdown code fences or extra text.

Structured construction contract logic to convert:

{aggregated_logic}
"""


class AggregatedClauseInput(BaseModel):
    clause_id: str
    category: str
    baseline_logic: str = ""
    smart_contract_logic: str = ""
    remedies: List[Dict[str, Any]] = []


class GenerateAggregatedSmartContractRequest(BaseModel):
    project_name: Optional[str] = None
    roles: Optional[List[Dict[str, str]]] = None  # e.g. [{"name": "owner", "description": "University"}]
    clauses: List[AggregatedClauseInput]


class GenerateAggregatedSmartContractResponse(BaseModel):
    solidity_code: str
    test_script: str


def _build_aggregated_logic_text(project_name: Optional[str], roles: Optional[List[Dict[str, str]]], clauses: List[Dict]) -> str:
    """Build the structured logic text passed to the Solidity prompt."""
    lines = []
    if project_name:
        lines.append(f"Project: {project_name}")
    if roles:
        lines.append("Roles:")
        for r in roles:
            name = r.get("name", "")
            desc = r.get("description", r.get("role", ""))
            lines.append(f"  - {name}: {desc}")
    lines.append("")
    lines.append("Clauses:")
    for i, c in enumerate(clauses, 1):
        lines.append(f"{i}. [{c.get('category', 'general')}] {c.get('clause_id', '')}")
        if c.get("baseline_logic"):
            lines.append(f"   Baseline: {c['baseline_logic'][:500]}")
        if c.get("smart_contract_logic"):
            lines.append(f"   Logic to implement:\n{c['smart_contract_logic']}")
        remedies = c.get("remedies", [])
        if remedies:
            for rem in remedies:
                if isinstance(rem, dict) and rem.get("remedy_text"):
                    lines.append(f"   Remedy: {rem['remedy_text']}")
                elif isinstance(rem, str):
                    lines.append(f"   Remedy: {rem}")
        lines.append("")
    return "\n".join(lines)


@app.post("/api/generateAggregatedSmartContract", response_model=GenerateAggregatedSmartContractResponse)
def generate_aggregated_smart_contract(req: GenerateAggregatedSmartContractRequest) -> GenerateAggregatedSmartContractResponse:
    """
    Transform aggregated clause logic into one compilable Solidity contract and a test script.
    """
    aggregated_logic = _build_aggregated_logic_text(
        req.project_name,
        req.roles,
        [c.model_dump() for c in req.clauses],
    )
    prompt = AGGREGATED_SOLIDITY_PROMPT.format(aggregated_logic=aggregated_logic)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY not set. Set it to generate compilable Solidity."
        )

    try:
        llm = LLMClient(api_key=api_key, max_tokens=8000, model_name="gpt-4o")
        response_text = llm.generate(prompt)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM error: {str(e)}")

    response_text = response_text.strip()
    if response_text.startswith("```json"):
        response_text = response_text[7:]
    elif response_text.startswith("```"):
        response_text = response_text[3:]
    if response_text.endswith("```"):
        response_text = response_text[:-3].strip()
    try:
        result = json.loads(response_text)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=500,
            detail=f"LLM did not return valid JSON: {str(e)}. Preview: {response_text[:300]}"
        )
    solidity_code = result.get("solidity_code", "").replace("\\n", "\n")
    test_script = result.get("test_script", "").replace("\\n", "\n")
    return GenerateAggregatedSmartContractResponse(solidity_code=solidity_code, test_script=test_script)
