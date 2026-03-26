"""Create a cleaner, presentation-friendly graph export.

This variant keeps the same semantics as export_graph_example.py but uses short
stable IDs (Clause_1, Discrepancy_1, etc.) for readability in slides/screenshots.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List, Tuple

from _core import load_json, save_json


def build_presentation_graph(records: List[Dict[str, Any]]) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    nodes: List[Dict[str, str]] = []
    edges: List[Dict[str, str]] = []

    kpi_ids: Dict[str, str] = {}
    category_ids: Dict[str, str] = {}
    standard_ids: Dict[str, str] = {}

    def upsert(node_id: str, node_type: str, label: str) -> None:
        if not any(n["id"] == node_id for n in nodes):
            nodes.append({"id": node_id, "type": node_type, "label": label})

    discrepancy_count = 0
    for i, rec in enumerate(records, start=1):
        clause_node = f"Clause_{i}"
        clause_label = rec.get("clause_id", clause_node)
        upsert(clause_node, "Clause", clause_label)

        category = str(rec.get("category", "other"))
        if category not in category_ids:
            category_ids[category] = f"Category_{len(category_ids) + 1}"
            upsert(category_ids[category], "Category", category)
        edges.append({"source": clause_node, "target": category_ids[category], "type": "belongs_to"})

        for kpi in rec.get("kpi_links", {}).keys():
            if kpi not in kpi_ids:
                kpi_ids[kpi] = f"KPI_{kpi}"
                upsert(kpi_ids[kpi], "KPI", kpi)
            edges.append({"source": clause_node, "target": kpi_ids[kpi], "type": "impacts"})

        for disc in rec.get("discrepancies", []):
            discrepancy_count += 1
            disc_node = f"Discrepancy_{discrepancy_count}"
            disc_label = f'{disc.get("discrepancy_type", "unknown")} (sev={disc.get("severity", 0.0)})'
            upsert(disc_node, "Discrepancy", disc_label)
            edges.append({"source": clause_node, "target": disc_node, "type": "has_discrepancy"})

            standard = disc.get("standard_source")
            if standard:
                standard = str(standard)
                if standard not in standard_ids:
                    standard_ids[standard] = f"Standard_{len(standard_ids) + 1}"
                    upsert(standard_ids[standard], "Standard", standard)
                edges.append({"source": clause_node, "target": standard_ids[standard], "type": "aligns_with"})

    return nodes, edges


def to_mermaid(nodes: List[Dict[str, str]], edges: List[Dict[str, str]], output_path: Path) -> None:
    lines = ["flowchart LR"]
    for n in nodes:
        lines.append(f'  {n["id"]}["{n["type"]}: {n["label"]}"]')
    for e in edges:
        lines.append(f'  {e["source"]} -- {e["type"]} --> {e["target"]}')
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export presentation-friendly graph artifacts.")
    parser.add_argument("--input", type=Path, default=Path("examples/sample_output.json"))
    parser.add_argument("--nodes-out", type=Path, default=Path("examples/nodes_presentation.json"))
    parser.add_argument("--edges-out", type=Path, default=Path("examples/edges_presentation.json"))
    parser.add_argument("--mermaid-out", type=Path, default=Path("docs/sample_clause_graph_clean.mmd"))
    args = parser.parse_args()

    payload = load_json(args.input)
    records = payload["clauses"] if isinstance(payload, dict) and "clauses" in payload else payload
    if not isinstance(records, list):
        raise ValueError("Input must be a list of structured clause records")

    nodes, edges = build_presentation_graph(records)
    save_json(args.nodes_out, nodes)
    save_json(args.edges_out, edges)
    to_mermaid(nodes, edges, args.mermaid_out)

    print(f"Wrote {len(nodes)} nodes -> {args.nodes_out}")
    print(f"Wrote {len(edges)} edges -> {args.edges_out}")
    print(f"Wrote clean Mermaid graph -> {args.mermaid_out}")


if __name__ == "__main__":
    main()

