// frontend/src/api/client.ts

export type KpiTargets = {
  COI?: number;
  SDI?: number;
  CFA?: number;
  DF?: number;
};

export type ClauseSummary = {
  clause_id: string;
  contract_id: string;
  local_id: string;
  section_path: string[];
  text: string;
  score: number;
  frictions: string[];
  kpis_impacted: string[];
  primary_category?: string | null;
};

export type InterventionPlanResponse = {
  contract_id: string;
  kpi_targets: Record<string, number>;
  kpi_rankings: Record<string, ClauseSummary[]>;
};

export type GenerateScResponse = {
  clause_id: string;
  standard_id?: string | null;
  sc_params: any;
  sc_result: {
    contract_code?: string;
    explanation?: string;
    key_functions?: string[];
    assumptions?: string[];
    [key: string]: any;
  };
};

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8002";

export async function getContracts(): Promise<string[]> {
  const res = await fetch(`${API_BASE}/api/contracts`, {
    method: "GET",
    headers: { "Content-Type": "application/json" },
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`getContracts failed: ${res.status} ${text}`);
  }

  const data = await res.json();
  return data.contracts || [];
}

export async function planIntervention(
  contractId: string,
  kpiTargets: KpiTargets,
  topNPerKpi = 5
): Promise<InterventionPlanResponse> {
  const res = await fetch(`${API_BASE}/api/intervention/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      contract_id: contractId,
      kpi_targets: kpiTargets,
      top_n_per_kpi: topNPerKpi,
    }),
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`planIntervention failed: ${res.status} ${text}`);
  }

  return res.json();
}

export async function generateSmartContract(
  clauseId: string,
  clauseText: string
): Promise<GenerateScResponse> {
  const res = await fetch(`${API_BASE}/api/intervention/generate_sc`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      clause_id: clauseId,
      clause_text: clauseText,
      clause_type: "payment",
    }),
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`generateSmartContract failed: ${res.status} ${text}`);
  }

  return res.json();
}

