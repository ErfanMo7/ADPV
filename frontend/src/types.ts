export type KPICode = "COI" | "SDI" | "CFA" | "DF";

export interface KpiSelection {
  kpi: KPICode;
  currentValue: number;
  targetValue: number;
}

export interface ClauseSummary {
  id: string;
  contractId: string;
  sectionPath: string;
  primaryCategory: string;
  frictions: string[];
  kpisImpacted: KPICode[];
  scores: Record<KPICode, number>;
  text: string;
}

export interface StandardMapping {
  clauseId: string;
  matchedStandardId: string | null;
  confidence: number;
  mappingRationale: string;
  differences: string[];
  projectText: string;
  standardText: string;
}

export interface SmartContractModule {
  clauseId: string;
  kpi: KPICode;
  moduleName: string;
  expectedDelta: number;
  summary: string;
  contractCode: string;
  keyFunctions: string[];
  assumptions: string[];
}








