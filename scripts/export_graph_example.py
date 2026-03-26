"""Export a lightweight graph layer from structured pipeline outputs.

This script intentionally stays minimal:
- Input: clause-level structured output (default: examples/sample_output.json)
- Output: graph JSON artifacts (nodes.json, edges.json)
- Optional: Mermaid graph file for quick visualization
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List, Tuple

from _core import load_json, save_json


def _safe_id(prefix: str, value: str) -> str:
    cleaned = (
        value.strip()
        .replace(" ", "_")
        .replace("/", "_")
        .replace("-", "_")
        .replace(".", "_")
    )
    return f"{prefix}_{cleaned}"


def build_graph(records: List[Dict[str, Any]]) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    nodes: Dict[str, Dict[str, str]] = {}
    edges: Dict[Tuple[str, str, str], Dict[str, str]] = {}

    for rec in records:
        clause_id = rec.get("clause_id", "")
        if not clause_id:
            continue

        clause_node_id = _safe_id("Clause", clause_id)
        nodes[clause_node_id] = {
            "id": clause_node_id,
            "type": "Clause",
            "label": clause_id,
        }

        category = rec.get("category", "other")
        category_node_id = _safe_id("Category", str(category))
        nodes[category_node_id] = {
            "id": category_node_id,
            "type": "Category",
            "label": str(category),
        }
        edges[(clause_node_id, category_node_id, "belongs_to")] = {
            "source": clause_node_id,
            "target": category_node_id,
            "type": "belongs_to",
        }

        # KPI links are available in current output schema.
        for kpi in rec.get("kpi_links", {}).keys():
            kpi_node_id = _safe_id("KPI", str(kpi))
            nodes[kpi_node_id] = {
                "id": kpi_node_id,
                "type": "KPI",
                "label": str(kpi),
            }
            edges[(clause_node_id, kpi_node_id, "impacts")] = {
                "source": clause_node_id,
                "target": kpi_node_id,
                "type": "impacts",
            }

        # Discrepancies and referenced standards are present when alignment is partial/misaligned.
        for i, disc in enumerate(rec.get("discrepancies", []), start=1):
            disc_label = f"{disc.get('discrepancy_type', 'unknown')}_{clause_id}_{i}"
            disc_node_id = _safe_id("Discrepancy", disc_label)
            nodes[disc_node_id] = {
                "id": disc_node_id,
                "type": "Discrepancy",
                "label": disc.get("discrepancy_type", "unknown"),
            }
            edges[(clause_node_id, disc_node_id, "has_discrepancy")] = {
                "source": clause_node_id,
                "target": disc_node_id,
                "type": "has_discrepancy",
            }

            standard_source = disc.get("standard_source")
            if standard_source:
                standard_node_id = _safe_id("Standard", str(standard_source))
                nodes[standard_node_id] = {
                    "id": standard_node_id,
                    "type": "Standard",
                    "label": str(standard_source),
                }
                edges[(clause_node_id, standard_node_id, "aligns_with")] = {
                    "source": clause_node_id,
                    "target": standard_node_id,
                    "type": "aligns_with",
                }

    return list(nodes.values()), list(edges.values())


def write_mermaid(nodes: List[Dict[str, str]], edges: List[Dict[str, str]], output_path: Path) -> None:
    id_to_label = {n["id"]: n["label"] for n in nodes}
    lines = ["flowchart LR"]
    for n in nodes:
        lines.append(f'  {n["id"]}["{n["type"]}: {n["label"]}"]')
    for e in edges:
        src = e["source"]
        tgt = e["target"]
        lines.append(f"  {src} -- {e['type']} --> {tgt}")
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export graph nodes/edges from structured output.")
    parser.add_argument("--input", type=Path, default=Path("examples/sample_output.json"))
    parser.add_argument("--nodes-out", type=Path, default=Path("examples/nodes.json"))
    parser.add_argument("--edges-out", type=Path, default=Path("examples/edges.json"))
    parser.add_argument(
        "--mermaid-out",
        type=Path,
        default=Path("docs/sample_clause_graph.mmd"),
        help="Optional Mermaid visualization output.",
    )
    args = parser.parse_args()

    payload = load_json(args.input)
    records = payload["clauses"] if isinstance(payload, dict) and "clauses" in payload else payload
    if not isinstance(records, list):
        raise ValueError(f"Unsupported input schema in {args.input}")

    nodes, edges = build_graph(records)
    save_json(args.nodes_out, nodes)
    save_json(args.edges_out, edges)
    write_mermaid(nodes, edges, args.mermaid_out)

    print(f"Wrote {len(nodes)} nodes -> {args.nodes_out}")
    print(f"Wrote {len(edges)} edges -> {args.edges_out}")
    print(f"Wrote Mermaid graph -> {args.mermaid_out}")


if __name__ == "__main__":
    main()

