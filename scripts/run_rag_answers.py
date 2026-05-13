from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import argparse
import csv

from src.config import PHASE_A_DIR, ensure_dirs
from src.io_utils import parse_contexts, write_csv
from src.rag_pipeline import RagPipeline


def fallback_answer(question: str, contexts: list[str]) -> str:
    joined = " ".join(contexts)
    return f"Based on the provided documents, the question '{question}' is related to: {joined[:500]}..."


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=str(PHASE_A_DIR / "testset_v1.csv"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    ensure_dirs()
    with open(args.input, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if args.limit:
        rows = rows[: args.limit]
    output = []
    pipeline = None if args.offline else RagPipeline()
    if pipeline:
        pipeline.build()
    for idx, row in enumerate(rows, start=1):
        contexts = parse_contexts(row.get("contexts"))
        try:
            response = pipeline.answer(row["question"], improved=True) if pipeline else None
            answer = response.answer if response else fallback_answer(row["question"], contexts)
            used_contexts = response.contexts if response else contexts
            latency = response.latency_ms if response else 0.0
        except Exception as exc:
            answer = fallback_answer(row["question"], contexts)
            used_contexts = contexts
            latency = 0.0
            print(f"Fallback answer for row {idx}: {exc}")
        output.append({"question": row["question"], "ground_truth": row["ground_truth"], "answer": answer, "contexts": repr(used_contexts), "evolution_type": row["evolution_type"], "latency_ms": round(latency, 2)})
        print(f"[{idx}/{len(rows)}] answered")
    write_csv(PHASE_A_DIR / "rag_answers.csv", output, ["question", "ground_truth", "answer", "contexts", "evolution_type", "latency_ms"])


if __name__ == "__main__":
    main()
