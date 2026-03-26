"""Generate concise showcase figures from pipeline outputs (pure SVG)."""

from __future__ import annotations

import argparse
from pathlib import Path

from _core import load_json


def discrepancy_chart(discrepancies_path: Path, out_path: Path) -> None:
    rows = load_json(discrepancies_path)
    counts = {"missing": 0, "weaker": 0, "conflicting": 0, "ambiguous": 0, "other": 0}
    for row in rows:
        for d in row.get("discrepancies", []):
            key = d.get("discrepancy_type", "other")
            counts[key] = counts.get(key, 0) + 1

    labels = list(counts.keys())
    values = [counts[k] for k in labels]
    max_v = max(values) if max(values) > 0 else 1

    width = 880
    height = 360
    chart_x = 80
    chart_y = 40
    chart_w = 760
    chart_h = 240
    bar_w = int(chart_w / max(len(labels), 1) * 0.6)
    gap = int(chart_w / max(len(labels), 1))

    bars = []
    for i, (label, value) in enumerate(zip(labels, values)):
        x = chart_x + i * gap + (gap - bar_w) // 2
        h = int((value / max_v) * chart_h)
        y = chart_y + chart_h - h
        bars.append(
            f'<rect x="{x}" y="{y}" width="{bar_w}" height="{h}" fill="#0f172a"/>'
            f'<text x="{x + bar_w/2}" y="{chart_y + chart_h + 22}" text-anchor="middle" font-size="12">{label}</text>'
            f'<text x="{x + bar_w/2}" y="{y - 8}" text-anchor="middle" font-size="12">{value}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">
<rect width="100%" height="100%" fill="#ffffff"/>
<text x="24" y="24" font-family="Arial" font-size="18" font-weight="700">Discrepancy type distribution</text>
<line x1="{chart_x}" y1="{chart_y+chart_h}" x2="{chart_x+chart_w}" y2="{chart_y+chart_h}" stroke="#334155" stroke-width="1.5"/>
<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y+chart_h}" stroke="#334155" stroke-width="1.5"/>
{''.join(bars)}
</svg>"""
    out_path.write_text(svg, encoding="utf-8")


def robustness_chart(robustness_path: Path, out_path: Path) -> None:
    payload = load_json(robustness_path)
    scenarios = payload.get("scenario_comparison", {})
    labels = list(scenarios.keys())
    jaccard = [scenarios[s]["jaccard_top_k"] for s in labels]
    spearman = [scenarios[s]["spearman_all"] for s in labels]

    width = 880
    height = 380
    chart_x = 90
    chart_y = 50
    chart_w = 740
    chart_h = 250
    step = chart_w / max(len(labels) - 1, 1)

    def to_xy(i: int, val: float) -> tuple[float, float]:
        x = chart_x + i * step
        y = chart_y + (1.0 - val) * chart_h
        return (x, y)

    jac_points = [to_xy(i, v) for i, v in enumerate(jaccard)]
    spe_points = [to_xy(i, v) for i, v in enumerate(spearman)]
    jac_path = " ".join(f"{x},{y}" for x, y in jac_points)
    spe_path = " ".join(f"{x},{y}" for x, y in spe_points)

    x_labels = "".join(
        f'<text x="{to_xy(i, 0)[0]}" y="{chart_y+chart_h+22}" text-anchor="middle" font-size="12">{name}</text>'
        for i, name in enumerate(labels)
    )
    dots = "".join(
        f'<circle cx="{x}" cy="{y}" r="4" fill="#0f172a"/>'
        for x, y in jac_points
    ) + "".join(
        f'<circle cx="{x}" cy="{y}" r="4" fill="#2563eb"/>'
        for x, y in spe_points
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">
<rect width="100%" height="100%" fill="#ffffff"/>
<text x="24" y="24" font-family="Arial" font-size="18" font-weight="700">Ranking robustness across KPI-weight scenarios</text>
<line x1="{chart_x}" y1="{chart_y+chart_h}" x2="{chart_x+chart_w}" y2="{chart_y+chart_h}" stroke="#334155" stroke-width="1.5"/>
<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y+chart_h}" stroke="#334155" stroke-width="1.5"/>
<polyline points="{jac_path}" fill="none" stroke="#0f172a" stroke-width="2.5"/>
<polyline points="{spe_path}" fill="none" stroke="#2563eb" stroke-width="2.5"/>
{dots}
{x_labels}
<text x="{chart_x+chart_w-220}" y="{chart_y+24}" font-size="12" fill="#0f172a">Jaccard@k</text>
<text x="{chart_x+chart_w-220}" y="{chart_y+44}" font-size="12" fill="#2563eb">Spearman(all)</text>
</svg>"""
    out_path.write_text(svg, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate showcase result figures.")
    parser.add_argument(
        "--discrepancies",
        type=Path,
        default=Path("examples/sample_output.json"),
    )
    parser.add_argument(
        "--robustness",
        type=Path,
        default=Path("examples/robustness_summary.json"),
    )
    parser.add_argument("--out-dir", type=Path, default=Path("docs"))
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    discrepancy_chart(args.discrepancies, args.out_dir / "discrepancy_distribution.svg")
    robustness_chart(args.robustness, args.out_dir / "robustness_summary.svg")
    print(f"Wrote figures to {args.out_dir}")


if __name__ == "__main__":
    main()

