from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import csv

from src.config import PHASE_B_DIR, ensure_dirs
from src.io_utils import write_csv


def main() -> None:
    ensure_dirs()
    with open(PHASE_B_DIR / "pairwise_results.csv", encoding="utf-8-sig", newline="") as f:
        all_rows = list(csv.DictReader(f))
    selected_ids = []
    rows = []
    for label in ["B", "A", "tie"]:
        for row in all_rows:
            if row["winner_after_swap"] == label and row["question_id"] not in selected_ids:
                rows.append(row)
                selected_ids.append(row["question_id"])
                break
    for row in all_rows:
        if len(rows) >= 10:
            break
        if row["question_id"] not in selected_ids:
            rows.append(row)
            selected_ids.append(row["question_id"])
    to_label = [{"question_id": row["question_id"], "question": row["question"], "answer_a": row["answer_a"], "answer_b": row["answer_b"]} for row in rows]
    human = []
    for row in rows:
        human.append(
            {
                "question_id": row["question_id"],
                "human_winner": "",
                "confidence": "",
                "is_draft": True,
                "judge_suggestion": row["winner_after_swap"] if row["winner_after_swap"] in {"A", "B", "tie"} else "tie",
                "notes": "Draft row for human review; fill human_winner with A, B, or tie before computing kappa.",
            }
        )
    write_csv(PHASE_B_DIR / "to_label.csv", to_label, ["question_id", "question", "answer_a", "answer_b"])
    write_csv(PHASE_B_DIR / "human_labels.csv", human, ["question_id", "human_winner", "confidence", "is_draft", "judge_suggestion", "notes"])
    print("Wrote to_label.csv and draft human_labels.csv")


if __name__ == "__main__":
    main()

