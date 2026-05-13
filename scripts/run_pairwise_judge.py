from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import argparse
import csv
import re

from src.config import PHASE_A_DIR, PHASE_B_DIR, ensure_dirs
from src.io_utils import parse_contexts, write_csv
from src.judge import pairwise_judge
from src.rag_pipeline import RagPipeline


def offline_rag_answer(contexts: list[str], *, improved: bool) -> str:
    selected = contexts[:2] if improved else contexts[:1]
    segments = [" ".join(context.split())[:240] for context in selected]
    label = "Offline improved retrieval summary" if improved else "Offline baseline retrieval summary"
    return f"{label}: " + " | ".join(f"context_{idx + 1}: {segment}" for idx, segment in enumerate(segments))


def content_tokens(text: str) -> set[str]:
    return {token for token in re.findall(r"\w+", text.lower()) if len(token) > 3}


def groundedness_score(answer: str, reference: str) -> float:
    reference_tokens = content_tokens(reference)
    if not reference_tokens:
        return 0.0
    return len(content_tokens(answer).intersection(reference_tokens)) / len(reference_tokens)


def has_distinct_extra_context(contexts: list[str]) -> bool:
    if len(contexts) < 2:
        return False
    first_tokens = content_tokens(contexts[0])
    second_tokens = content_tokens(contexts[1])
    return len(second_tokens.difference(first_tokens)) >= 8


def offline_decision(answer_a: str, answer_b: str, reference: str, contexts: list[str]) -> tuple[str, str, str, str, str]:
    score_a = groundedness_score(answer_a, reference)
    score_b = groundedness_score(answer_b, reference)
    if score_b > score_a + 0.03:
        winner = "B"
        basis = "higher lexical groundedness"
    elif score_a > score_b + 0.03:
        winner = "A"
        basis = "higher lexical groundedness"
    elif has_distinct_extra_context(contexts):
        winner = "B"
        basis = "covers an additional distinct retrieved context"
    else:
        winner = "tie"
        basis = "similar groundedness and context coverage"
    reason = f"offline rubric: {basis}; groundedness A={score_a:.2f}, B={score_b:.2f}; run with --live for LLM judge decisions"
    return winner, winner, winner, reason, reason


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    ensure_dirs()
    with open(PHASE_A_DIR / "rag_answers.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))[: args.limit]
    output = []
    pipeline = RagPipeline() if args.live else None
    if pipeline:
        pipeline.build()
    for idx, row in enumerate(rows, start=1):
        contexts = parse_contexts(row.get("contexts"))
        if pipeline:
            answer_a = pipeline.answer(row["question"], improved=False).answer
            answer_b = pipeline.answer(row["question"], improved=True).answer
            decision = pairwise_judge(row["question"], answer_a, answer_b)
            run1, run2, final, reason1, reason2 = decision.run1_winner, decision.run2_winner, decision.winner_after_swap, decision.run1_reason, decision.run2_reason
            mode = "live_judge"
        else:
            answer_a = offline_rag_answer(contexts, improved=False)
            answer_b = offline_rag_answer(contexts, improved=True)
            run1, run2, final, reason1, reason2 = offline_decision(answer_a, answer_b, row["ground_truth"], contexts)
            mode = "offline_lexical_rubric"
        output.append(
            {
                "question_id": idx,
                "question": row["question"],
                "answer_a": answer_a,
                "answer_b": answer_b,
                "run1_winner": run1,
                "run2_winner": run2,
                "winner_after_swap": final,
                "run1_reason": reason1,
                "run2_reason": reason2,
                "mode": mode,
            }
        )
    write_csv(PHASE_B_DIR / "pairwise_results.csv", output, ["question_id", "question", "answer_a", "answer_b", "run1_winner", "run2_winner", "winner_after_swap", "run1_reason", "run2_reason", "mode"])
    print(f"Wrote {len(output)} pairwise rows")


if __name__ == "__main__":
    main()
