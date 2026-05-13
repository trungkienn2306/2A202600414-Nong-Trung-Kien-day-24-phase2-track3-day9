from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import argparse
import csv

from src.config import PHASE_A_DIR, PHASE_B_DIR, ensure_dirs
from src.io_utils import write_csv
from src.judge import absolute_score


def offline_score(row: dict) -> dict:
    length = len(row.get("answer", ""))
    relevance = 5 if length > 150 else 4
    return {"accuracy": 4, "relevance": relevance, "conciseness": 4 if length < 900 else 3, "helpfulness": 4, "overall": (4 + relevance + (4 if length < 900 else 3) + 4) / 4, "reason": "offline rubric draft for human review"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    ensure_dirs()
    with open(PHASE_A_DIR / "rag_answers.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))[: args.limit]
    output = []
    for idx, row in enumerate(rows, start=1):
        scores = absolute_score(row["question"], row["answer"], row["ground_truth"]) if args.live else offline_score(row)
        output.append({"question_id": idx, "question": row["question"], "answer": row["answer"], **scores})
    write_csv(PHASE_B_DIR / "absolute_scores.csv", output, ["question_id", "question", "answer", "accuracy", "relevance", "conciseness", "helpfulness", "overall", "reason"])
    print(f"Wrote {len(output)} absolute scores")


if __name__ == "__main__":
    main()

