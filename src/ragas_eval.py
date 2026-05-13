from __future__ import annotations

import math
import time
from dataclasses import dataclass

from .config import get_settings

METRIC_KEYS = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]


@dataclass(frozen=True)
class EvalResult:
    question: str
    answer: str
    contexts: list[str]
    ground_truth: str
    faithfulness: float
    answer_relevancy: float
    context_precision: float
    context_recall: float


def safe_float(value) -> float:
    if isinstance(value, (list, tuple)):
        value = value[0] if value else 0.0
    try:
        result = float(value)
        return 0.0 if math.isnan(result) else result
    except (TypeError, ValueError):
        return 0.0


def build_ragas_models():
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper

    settings = get_settings()
    llm = LangchainLLMWrapper(ChatOpenAI(model=settings.judge_model, api_key=settings.default_api_key, base_url=settings.default_base_url, temperature=0))
    emb = LangchainEmbeddingsWrapper(OpenAIEmbeddings(model=settings.embedding_model, api_key=settings.default_api_key, base_url=settings.default_base_url))
    return llm, emb


def evaluate_rows(rows: list[dict], *, limit: int | None = None) -> tuple[list[EvalResult], dict[str, float]]:
    from datasets import Dataset
    from ragas import evaluate
    from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness
    from ragas.run_config import RunConfig

    rows = rows[:limit] if limit else rows
    llm, emb = build_ragas_models()
    metric_defs = [("faithfulness", faithfulness), ("answer_relevancy", answer_relevancy), ("context_precision", context_precision), ("context_recall", context_recall)]
    run_cfg = RunConfig(max_workers=1, max_wait=180)
    output_rows: list[dict] = []
    for idx, row in enumerate(rows):
        result_row = {**row, **{key: 0.0 for key in METRIC_KEYS}}
        dataset = Dataset.from_dict({"question": [row["question"]], "answer": [row["answer"]], "contexts": [row["contexts"]], "ground_truth": [row["ground_truth"]]})
        print(f"[RAGAS] {idx + 1}/{len(rows)} {row['question'][:70]}", flush=True)
        for metric_name, metric in metric_defs:
            start = time.perf_counter()
            try:
                score = evaluate(dataset, metrics=[metric], llm=llm, embeddings=emb, run_config=run_cfg)
                result_row[metric_name] = safe_float(score[metric_name])
            except Exception as exc:
                print(f"  {metric_name}=0.0 error={exc}", flush=True)
            print(f"  {metric_name}={result_row[metric_name]:.3f} in {time.perf_counter() - start:.1f}s", flush=True)
        output_rows.append(result_row)
    aggregate = {key: sum(safe_float(row[key]) for row in output_rows) / max(len(output_rows), 1) for key in METRIC_KEYS}
    return [EvalResult(question=row["question"], answer=row["answer"], contexts=row["contexts"], ground_truth=row["ground_truth"], faithfulness=safe_float(row["faithfulness"]), answer_relevancy=safe_float(row["answer_relevancy"]), context_precision=safe_float(row["context_precision"]), context_recall=safe_float(row["context_recall"])) for row in output_rows], aggregate


def average_score(row: EvalResult) -> float:
    return (row.faithfulness + row.answer_relevancy + row.context_precision + row.context_recall) / 4
