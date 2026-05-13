from __future__ import annotations

from dataclasses import dataclass

from .llm_client import judge_completion, safe_judge_json
from .metrics import normalize_winner

PAIRWISE_PROMPT = """Bạn là giám khảo độc lập cho hệ thống RAG. So sánh hai câu trả lời cho cùng câu hỏi.

Tiêu chí: độ đúng sự thật, liên quan câu hỏi, dựa trên tài liệu, ngắn gọn.

Question: {question}
Answer A: {answer_a}
Answer B: {answer_b}

Chỉ trả JSON: {{"winner":"A|B|tie","reason":"..."}}
"""

ABSOLUTE_PROMPT = """Chấm câu trả lời theo rubric 1-5 cho bốn tiêu chí.

Question: {question}
Answer: {answer}
Ground truth/context hint: {ground_truth}

Tiêu chí:
- accuracy
- relevance
- conciseness
- helpfulness

Chỉ trả JSON: {{"accuracy":int,"relevance":int,"conciseness":int,"helpfulness":int,"reason":"..."}}
"""


@dataclass(frozen=True)
class PairwiseDecision:
    run1_winner: str
    run2_winner: str
    winner_after_swap: str
    run1_reason: str
    run2_reason: str


def pairwise_judge(question: str, answer_a: str, answer_b: str) -> PairwiseDecision:
    first = safe_judge_json(judge_completion(PAIRWISE_PROMPT.format(question=question, answer_a=answer_a, answer_b=answer_b)), {"winner": "tie", "reason": "parse fallback"})
    second_raw = safe_judge_json(judge_completion(PAIRWISE_PROMPT.format(question=question, answer_a=answer_b, answer_b=answer_a)), {"winner": "tie", "reason": "parse fallback"})
    run1 = normalize_winner(first.get("winner", "tie"))
    swapped = normalize_winner(second_raw.get("winner", "tie"))
    run2 = "B" if swapped == "A" else "A" if swapped == "B" else "tie"
    final = run1 if run1 == run2 else "tie"
    return PairwiseDecision(run1_winner=run1, run2_winner=run2, winner_after_swap=final, run1_reason=str(first.get("reason", "")), run2_reason=str(second_raw.get("reason", "")))


def absolute_score(question: str, answer: str, ground_truth: str) -> dict:
    parsed = safe_judge_json(judge_completion(ABSOLUTE_PROMPT.format(question=question, answer=answer, ground_truth=ground_truth)), {"accuracy": 3, "relevance": 3, "conciseness": 3, "helpfulness": 3, "reason": "parse fallback"})
    scores = {key: max(1, min(5, int(parsed.get(key, 3)))) for key in ["accuracy", "relevance", "conciseness", "helpfulness"]}
    return {**scores, "overall": sum(scores.values()) / 4, "reason": str(parsed.get("reason", ""))}
