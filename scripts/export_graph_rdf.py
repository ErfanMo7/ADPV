"""Export lightweight graph JSON into RDF triples (Turtle / N-Triples)."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List

from rdflib import Graph, Literal, Namespace, RDF, RDFS

from _core import load_json


def build_rdf(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> Graph:
    g = Graph()
    ex = Namespace("https://example.org/controlled-ai#")
    g.bind("ex", ex)
    g.bind("rdfs", RDFS)

    valid_node_ids = set()
    for n in nodes:
        node_id = str(n.get("id", "")).strip()
        if not node_id:
            continue
        valid_node_ids.add(node_id)

        node_uri = ex[node_id]
        node_type = str(n.get("type", "Entity"))
        node_label = str(n.get("label", node_id))
        g.add((node_uri, RDF.type, ex[node_type]))
        g.add((node_uri, RDFS.label, Literal(node_label)))

    for e in edges:
        source = str(e.get("source", "")).strip()
        target = str(e.get("target", "")).strip()
        predicate = str(e.get("type", "")).strip()
        if not source or not target or not predicate:
            continue
        if source not in valid_node_ids or target not in valid_node_ids:
            continue
        g.add((ex[source], ex[predicate], ex[target]))

    return g


def main() -> None:
    parser = argparse.ArgumentParser(description="Export graph JSON to RDF.")
    parser.add_argument("--nodes", type=Path, default=Path("examples/nodes.json"))
    parser.add_argument("--edges", type=Path, default=Path("examples/edges.json"))
    parser.add_argument("--ttl-out", type=Path, default=Path("examples/sample_graph.ttl"))
    parser.add_argument("--nt-out", type=Path, default=Path("examples/sample_graph.nt"))
    args = parser.parse_args()

    nodes = load_json(args.nodes)
    edges = load_json(args.edges)
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValueError("Nodes and edges must both be JSON arrays")

    g = build_rdf(nodes, edges)
    args.ttl_out.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=str(args.ttl_out), format="turtle")
    g.serialize(destination=str(args.nt_out), format="nt")

    print(f"Wrote RDF Turtle -> {args.ttl_out}")
    print(f"Wrote RDF N-Triples -> {args.nt_out}")
    print(f"Triples: {len(g)}")


if __name__ == "__main__":
    main()

