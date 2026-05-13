from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import csv
import json

from src.config import PHASE_B_DIR
from src.metrics import agreement_kappa


def interpret(kappa: float) -> str:
    if kappa < 0:
        return "Worse than chance"
    if kappa < 0.2:
        return "Slight agreement"
    if kappa < 0.4:
        return "Fair agreement"
    if kappa < 0.6:
        return "Moderate agreement; review root causes before production use"
    if kappa < 0.8:
        return "Substantial agreement"
    return "Almost perfect agreement"


def main() -> None:
    with open(PHASE_B_DIR / "human_labels.csv", encoding="utf-8-sig", newline="") as f:
        human_rows = list(csv.DictReader(f))
    with open(PHASE_B_DIR / "pairwise_results.csv", encoding="utf-8-sig", newline="") as f:
        judge_rows = {row["question_id"]: row for row in csv.DictReader(f)}
    ready_rows = [row for row in human_rows if row.get("human_winner", "").strip() in {"A", "B", "tie"} and str(row.get("is_draft", "")).lower() != "true"]
    if len(ready_rows) < len(human_rows):
        result = {
            "status": "pending_human_labels",
            "cohen_kappa": None,
            "interpretation": "Kappa not computed because human_labels.csv still contains draft or blank labels.",
            "num_labels": len(ready_rows),
            "required_action": "Fill human_winner with A, B, or tie and set is_draft to false before recomputing kappa.",
        }
    else:
        human = [row["human_winner"] for row in ready_rows]
        judge = [judge_rows[row["question_id"]]["winner_after_swap"] for row in ready_rows]
        kappa = agreement_kappa(human, judge)
        result = {"status": "computed", "cohen_kappa": round(kappa, 4), "interpretation": interpret(kappa), "num_labels": len(ready_rows)}
        if kappa < 0.6:
            result["root_cause_analysis"] = "Agreement is below production target. Review label ambiguity, answer length bias, and whether tie criteria are too strict."
    (PHASE_B_DIR / "kappa_results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (PHASE_B_DIR / "kappa_analysis.py").write_text(__file__ and open(__file__, encoding="utf-8").read(), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

