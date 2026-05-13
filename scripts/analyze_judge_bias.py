from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import csv

from src.config import PHASE_B_DIR
from src.metrics import length_bias, position_bias


def main() -> None:
    with open(PHASE_B_DIR / "pairwise_results.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    live_rows = [row for row in rows if row.get("mode") == "live_judge"]
    if not live_rows:
        lines = [
            "# Judge Bias Report",
            "",
            "## Quantified Bias Table",
            "",
            "| Bias | Metric | Value | Interpretation |",
            "|---|---|---:|---|",
            "| Position bias | A wins when shown first | N/A | Offline lexical rubric does not produce live judge preference signals. |",
            "| Length bias | Longer answer wins | N/A | Run pairwise judging with --live before interpreting judge bias. |",
            "",
            "## Conclusion",
            "",
            "Bias analysis is unavailable for the offline deterministic artifact because no live LLM judge preferences were collected.",
            "",
            "## Mitigation Strategy",
            "",
            "- Run `python scripts/run_pairwise_judge.py --live` for official judge-bias measurement.",
            "- Keep swap-and-average for every live pairwise comparison.",
            "- Normalize answer formatting before judging.",
            "- Calibrate with human labels and inspect low-agreement cases.",
        ]
    else:
        pos = position_bias(live_rows)
        length = length_bias(live_rows)
        lines = ["# Judge Bias Report", "", "## Quantified Bias Table", "", "| Bias | Metric | Value | Interpretation |", "|---|---|---:|---|", f"| Position bias | A wins when shown first | {pos['a_first_win_rate']:.1%} | Expected around 50%; swap-and-average mitigates this. |", f"| Length bias | Longer answer wins | {length['longer_answer_win_rate']:.1%} | High values suggest verbosity preference. |", "", "## Conclusion", "", "The judge pipeline uses swapped ordering and final tie fallback when runs disagree. Length bias is monitored by comparing answer lengths against final winners.", "", "## Mitigation Strategy", "", "- Keep swap-and-average for every pairwise comparison.", "- Normalize answer formatting before judging.", "- Prefer rubric dimensions over generic preference prompts.", "- Calibrate with human labels and inspect low-agreement cases."]
    (PHASE_B_DIR / "judge_bias_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Wrote judge_bias_report.md")


if __name__ == "__main__":
    main()

