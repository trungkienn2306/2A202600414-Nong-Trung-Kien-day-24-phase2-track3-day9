from __future__ import annotations

import math
from collections import Counter

try:
    from sklearn.metrics import cohen_kappa_score
except ImportError:
    cohen_kappa_score = None


def normalize_winner(value: str) -> str:
    normalized = str(value).strip().lower()
    if normalized in {"a", "answer_a", "baseline"}:
        return "A"
    if normalized in {"b", "answer_b", "improved"}:
        return "B"
    return "tie"


def agreement_kappa(human: list[str], judge: list[str]) -> float:
    labels = ["A", "B", "tie"]
    human_norm = [normalize_winner(x) for x in human]
    judge_norm = [normalize_winner(x) for x in judge]
    if cohen_kappa_score is not None:
        score = float(cohen_kappa_score(human_norm, judge_norm, labels=labels))
        if math.isnan(score):
            return 1.0 if human_norm == judge_norm else 0.0
        return score
    total = len(human_norm) or 1
    observed = sum(1 for h, j in zip(human_norm, judge_norm) if h == j) / total
    human_counts = Counter(human_norm)
    judge_counts = Counter(judge_norm)
    expected = sum((human_counts[label] / total) * (judge_counts[label] / total) for label in labels)
    return 0.0 if expected == 1 else float((observed - expected) / (1 - expected))


def position_bias(rows: list[dict]) -> dict[str, float]:
    total = len(rows) or 1
    a_first_wins = sum(1 for row in rows if normalize_winner(row.get("run1_winner", "tie")) == "A")
    return {"a_first_win_rate": a_first_wins / total, "a_first_wins": a_first_wins, "total": len(rows)}


def length_bias(rows: list[dict]) -> dict[str, float]:
    longer_wins = 0
    comparable = 0
    for row in rows:
        answer_a = str(row.get("answer_a", ""))
        answer_b = str(row.get("answer_b", ""))
        winner = normalize_winner(row.get("winner_after_swap", "tie"))
        if len(answer_a) == len(answer_b) or winner == "tie":
            continue
        comparable += 1
        if (len(answer_a) > len(answer_b) and winner == "A") or (len(answer_b) > len(answer_a) and winner == "B"):
            longer_wins += 1
    return {"longer_answer_win_rate": longer_wins / max(comparable, 1), "longer_wins": longer_wins, "comparable": comparable}


def label_distribution(labels: list[str]) -> dict[str, int]:
    return dict(Counter(normalize_winner(label) for label in labels))
