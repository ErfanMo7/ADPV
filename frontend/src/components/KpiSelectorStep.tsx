import { useState } from "react";
import type { KPICode, KpiSelection } from "../types";

interface KpiSelectorStepProps {
  contracts: string[];
  onAnalyze: (contractId: string, kpis: KpiSelection[]) => void;
}

const KPI_LABELS: Record<KPICode, string> = {
  COI: "Cost Overrun Index",
  SDI: "Schedule Delay Index",
  CFA: "Cash Flow Adequacy",
  DF: "Dispute Frequency",
};

export default function KpiSelectorStep({
  contracts,
  onAnalyze,
}: KpiSelectorStepProps) {
  const [selectedKpis, setSelectedKpis] = useState<Set<KPICode>>(new Set(["COI"]));
  const [kpiValues, setKpiValues] = useState<Record<KPICode, { current: number; target: number }>>({
    COI: { current: 1.20, target: 1.05 },
    SDI: { current: 1.15, target: 1.00 },
    CFA: { current: 0.70, target: 0.85 },
    DF: { current: 0.45, target: 0.30 },
  });
  const [selectedContract, setSelectedContract] = useState<string>(contracts[0] || "");

  const handleKpiToggle = (kpi: KPICode) => {
    const newSet = new Set(selectedKpis);
    if (newSet.has(kpi)) {
      newSet.delete(kpi);
    } else {
      newSet.add(kpi);
    }
    setSelectedKpis(newSet);
  };

  const handleValueChange = (kpi: KPICode, field: "current" | "target", value: number) => {
    setKpiValues((prev) => ({
      ...prev,
      [kpi]: { ...prev[kpi], [field]: value },
    }));
  };

  const handleAnalyze = () => {
    const kpis: KpiSelection[] = Array.from(selectedKpis).map((kpi) => ({
      kpi,
      currentValue: kpiValues[kpi].current,
      targetValue: kpiValues[kpi].target,
    }));
    onAnalyze(selectedContract, kpis);
  };

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-gray-900 mb-2">
          Project Situation
        </h2>
        <p className="text-gray-600">
          Select KPIs to optimize and choose a contract to analyze.
        </p>
      </div>

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Select KPIs to Optimize
          </label>
          <div className="grid grid-cols-2 gap-4">
            {(["COI", "SDI", "CFA", "DF"] as KPICode[]).map((kpi) => (
              <label
                key={kpi}
                className="flex items-center space-x-3 p-3 border rounded-lg cursor-pointer hover:bg-gray-50"
              >
                <input
                  type="checkbox"
                  checked={selectedKpis.has(kpi)}
                  onChange={() => handleKpiToggle(kpi)}
                  className="w-4 h-4 text-blue-600 rounded"
                />
                <span className="font-medium text-gray-900">{KPI_LABELS[kpi]}</span>
                <span className="text-xs text-gray-500">({kpi})</span>
              </label>
            ))}
          </div>
        </div>

        {selectedKpis.size > 0 && (
          <div className="border-t pt-4">
            <label className="block text-sm font-medium text-gray-700 mb-3">
              KPI Values
            </label>
            <div className="space-y-3">
              {Array.from(selectedKpis).map((kpi) => (
                <div
                  key={kpi}
                  className="grid grid-cols-3 gap-4 p-3 bg-gray-50 rounded-lg"
                >
                  <div className="font-medium text-gray-900">{KPI_LABELS[kpi]}</div>
                  <div>
                    <label className="block text-xs text-gray-600 mb-1">
                      Current Value
                    </label>
                    <input
                      type="number"
                      step="0.01"
                      value={kpiValues[kpi].current}
                      onChange={(e) =>
                        handleValueChange(kpi, "current", parseFloat(e.target.value) || 0)
                      }
                      className="w-full px-3 py-2 border rounded-md text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-600 mb-1">
                      Target Value
                    </label>
                    <input
                      type="number"
                      step="0.01"
                      value={kpiValues[kpi].target}
                      onChange={(e) =>
                        handleValueChange(kpi, "target", parseFloat(e.target.value) || 0)
                      }
                      className="w-full px-3 py-2 border rounded-md text-sm"
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="border-t pt-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Select Contract
          </label>
          <select
            value={selectedContract}
            onChange={(e) => setSelectedContract(e.target.value)}
            className="w-full px-4 py-2 border rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          >
            {contracts.map((contract) => (
              <option key={contract} value={contract}>
                {contract}
              </option>
            ))}
          </select>
        </div>

        <button
          onClick={handleAnalyze}
          disabled={selectedKpis.size === 0 || !selectedContract}
          className="w-full py-3 px-4 bg-blue-600 text-white font-semibold rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
        >
          Analyze Contract
        </button>
      </div>
    </div>
  );
}


