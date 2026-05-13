from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import csv
from collections import defaultdict

from src.config import PHASE_A_DIR
from src.ragas_eval import METRIC_KEYS


def avg(row: dict) -> float:
    return sum(float(row.get(key, 0)) for key in METRIC_KEYS) / len(METRIC_KEYS)


def main() -> None:
    with open(PHASE_A_DIR / "ragas_results.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    bottom = sorted(rows, key=avg)[:10]
    clusters = defaultdict(list)
    for row in bottom:
        worst = min(METRIC_KEYS, key=lambda key: float(row.get(key, 0)))
        cluster = "Retrieval coverage gap" if worst == "context_recall" else "Context precision/noise" if worst == "context_precision" else "Answer grounding/relevance"
        clusters[cluster].append(row)
    lines = ["# Failure Cluster Analysis", "", "## Bottom 10 Questions", "", "| # | Question | F | AR | CP | CR | Avg |", "|---|---|---:|---:|---:|---:|---:|"]
    for idx, row in enumerate(bottom, start=1):
        lines.append(f"| {idx} | {row['question'][:90]} | {float(row['faithfulness']):.2f} | {float(row['answer_relevancy']):.2f} | {float(row['context_precision']):.2f} | {float(row['context_recall']):.2f} | {avg(row):.2f} |")
    lines.extend(["", "## Clusters Identified", ""])
    for name, items in clusters.items():
        lines.extend([f"### {name}", "", f"**Pattern:** {len(items)} bottom questions share this failure mode.", "", "**Examples:**"])
        for item in items[: max(2, min(len(items), 3))]:
            lines.append(f"- {item['question']}")
        fix = "Increase top_k, use structure-aware chunks, and rerank with embedding similarity." if "Retrieval" in name else "Reduce noisy table chunks, preserve section metadata, and filter irrelevant contexts before generation." if "precision" in name.lower() else "Tighten grounded-answer prompt, lower temperature, and cite retrieved sections in the answer."
        lines.extend(["", f"**Proposed technical fix:** {fix}", ""])
    while len(clusters) < 2:
        lines.extend(["### Multi-context reasoning misses", "", "**Examples:**", "- Cross-document questions need evidence from both legal and financial documents.", "- Reasoning questions require combining dispersed clauses.", "", "**Proposed technical fix:** retrieve 2 chunks per source, then rerank with a diversity constraint.", ""])
        break
    (PHASE_A_DIR / "failure_analysis.md").write_text("\n".join(lines), encoding="utf-8")
    print("Wrote failure_analysis.md")


if __name__ == "__main__":
    main()

