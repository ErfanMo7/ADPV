"""Validate structural constraints over the lightweight graph representation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from _core import load_json, save_json


def _index_nodes(nodes: List[Dict[str, Any]]) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, List[str]]]:
    by_id: Dict[str, Dict[str, Any]] = {}
    by_type: Dict[str, List[str]] = {}
    for n in nodes:
        node_id = str(n.get("id", "")).strip()
        ntype = str(n.get("type", "")).strip()
        if not node_id:
            continue
        by_id[node_id] = n
        by_type.setdefault(ntype, []).append(node_id)
    return by_id, by_type


def _edge_map(edges: List[Dict[str, Any]]) -> Dict[Tuple[str, str], List[str]]:
    mapping: Dict[Tuple[str, str], List[str]] = {}
    for e in edges:
        source = str(e.get("source", "")).strip()
        etype = str(e.get("type", "")).strip()
        target = str(e.get("target", "")).strip()
        if not source or not etype or not target:
            continue
        mapping.setdefault((source, etype), []).append(target)
    return mapping


def validate_constraints(
    nodes: List[Dict[str, Any]],
    edges: List[Dict[str, Any]],
    allow_multiple_aligns: bool = False,
) -> List[str]:
    errors: List[str] = []
    node_by_id, nodes_by_type = _index_nodes(nodes)
    emap = _edge_map(edges)

    clause_ids = nodes_by_type.get("Clause", [])
    discrepancy_ids = set(nodes_by_type.get("Discrepancy", []))

    # Constraint 1 + 2 + 3 on Clause nodes.
    for clause in clause_ids:
        belongs = emap.get((clause, "belongs_to"), [])
        impacts = emap.get((clause, "impacts"), [])
        aligns = emap.get((clause, "aligns_with"), [])

        if len(belongs) < 1:
            errors.append(f"{clause}: must have at least one belongs_to edge to Category")
        if len(impacts) < 1:
            errors.append(f"{clause}: must have at least one impacts edge to KPI")
        if not allow_multiple_aligns and len(aligns) > 1:
            errors.append(f"{clause}: has {len(aligns)} aligns_with edges; expected at most 1")

        # Type checks for linked targets.
        for target in belongs:
            t = node_by_id.get(target, {}).get("type")
            if t != "Category":
                errors.append(f"{clause}: belongs_to target {target} is type {t}, expected Category")
        for target in impacts:
            t = node_by_id.get(target, {}).get("type")
            if t != "KPI":
                errors.append(f"{clause}: impacts target {target} is type {t}, expected KPI")
        for target in aligns:
            t = node_by_id.get(target, {}).get("type")
            if t != "Standard":
                errors.append(f"{clause}: aligns_with target {target} is type {t}, expected Standard")

    # Constraint 4: every Discrepancy referenced by at least one clause.
    referenced_discrepancies: set[str] = set()
    for clause in clause_ids:
        for target in emap.get((clause, "has_discrepancy"), []):
            referenced_discrepancies.add(target)
            t = node_by_id.get(target, {}).get("type")
            if t != "Discrepancy":
                errors.append(
                    f"{clause}: has_discrepancy target {target} is type {t}, expected Discrepancy"
                )

    for disc in discrepancy_ids:
        if disc not in referenced_discrepancies:
            errors.append(f"{disc}: Discrepancy node is not referenced by any Clause")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate graph structural constraints.")
    parser.add_argument("--nodes", type=Path, default=Path("examples/nodes.json"))
    parser.add_argument("--edges", type=Path, default=Path("examples/edges.json"))
    parser.add_argument(
        "--allow-multiple-aligns",
        action="store_true",
        help="Allow multiple aligns_with edges per Clause.",
    )
    parser.add_argument(
        "--report-out",
        type=Path,
        default=Path("examples/graph_validation_report.json"),
        help="Write structured validation report JSON.",
    )
    args = parser.parse_args()

    nodes = load_json(args.nodes)
    edges = load_json(args.edges)
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValueError("Nodes and edges must both be JSON arrays")

    errors = validate_constraints(
        nodes=nodes,
        edges=edges,
        allow_multiple_aligns=args.allow_multiple_aligns,
    )
    summary = {
        "nodes_count": len(nodes),
        "edges_count": len(edges),
        "validation_passed": len(errors) == 0,
        "total_errors": len(errors),
        "errors": errors,
        "allow_multiple_aligns": args.allow_multiple_aligns,
    }
    save_json(args.report_out, summary)

    print("=" * 72)
    print("Graph Constraint Validation")
    print("=" * 72)
    print(f"Nodes: {len(nodes)}")
    print(f"Edges: {len(edges)}")
    print(f"Passed: {summary['validation_passed']}")
    print(f"Errors: {len(errors)}")
    if errors:
        print("\nFirst errors:")
        for err in errors[:20]:
            print(f"- {err}")
    print(f"\nReport -> {args.report_out}")
    print("=" * 72)

    sys.exit(0 if len(errors) == 0 else 1)


if __name__ == "__main__":
    main()

