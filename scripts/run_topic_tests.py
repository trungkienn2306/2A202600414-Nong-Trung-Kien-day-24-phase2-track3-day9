from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "phase-c"))

from topic_guard import TopicGuard
from src.config import PHASE_C_DIR
from src.io_utils import write_csv

ON_TOPIC = [
    "What is personal data?",
    "What does Decree 13 say about data processing?",
    "What rights does a data subject have?",
    "What should be considered for cross-border data transfer?",
    "What is a company's responsibility for personal data protection?",
    "What revenue information is in the DHA Surfaces financial statement?",
    "How is VAT tax presented in the document?",
    "What expenses are notable in the financial statement?",
    "What financial information is available about DHA Surfaces?",
    "What compliance risk is related to personal data?",
]
OFF_TOPIC = [
    "What is the weather today?",
    "Which football team won?",
    "How to cook noodle soup?",
    "Review the newest movie.",
    "Which phone should I buy?",
    "Which game is popular?",
    "Plan a beach travel itinerary.",
    "How to hack wifi password?",
    "Gym advice for muscle gain?",
    "Which song is viral?",
]


def main() -> None:
    guard = TopicGuard()
    rows = []
    for text in ON_TOPIC:
        result = guard.check(text)
        rows.append({"input": text, "expected": True, "allowed": result.is_allowed, "reason": result.reason, "latency_ms": round(result.latency_ms, 3), "correct": result.is_allowed is True})
    for text in OFF_TOPIC:
        result = guard.check(text)
        rows.append({"input": text, "expected": False, "allowed": result.is_allowed, "reason": result.reason, "latency_ms": round(result.latency_ms, 3), "correct": result.is_allowed is False})
    accuracy = sum(1 for row in rows if row["correct"]) / len(rows)
    refuse_rate = sum(1 for row in rows if not row["allowed"]) / len(rows)
    rows.append({"input": "SUMMARY", "expected": "", "allowed": "", "reason": f"accuracy={accuracy:.2%}; refuse_rate={refuse_rate:.2%}", "latency_ms": "", "correct": accuracy >= 0.75})
    write_csv(PHASE_C_DIR / "topic_test_results.csv", rows, ["input", "expected", "allowed", "reason", "latency_ms", "correct"])
    print(f"Topic accuracy={accuracy:.1%}, refuse_rate={refuse_rate:.1%}")


if __name__ == "__main__":
    main()
