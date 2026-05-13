from __future__ import annotations

import time
from dataclasses import dataclass

from .chunking import build_child_chunks
from .config import get_settings
from .llm_client import chat_completion
from .reranking import EmbeddingReranker
from .retrieval import HybridSearch


@dataclass(frozen=True)
class RagResponse:
    question: str
    answer: str
    contexts: list[str]
    latency_ms: float
    version: str


class RagPipeline:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.search = HybridSearch()
        self.reranker = EmbeddingReranker()
        self.indexed = False

    def build(self) -> None:
        chunks = build_child_chunks()
        self.search.index(chunks)
        self.indexed = True

    def retrieve(self, question: str, *, improved: bool = True) -> list[str]:
        if not self.indexed:
            self.build()
        results = self.search.search(question, top_k=self.settings.hybrid_top_k if improved else 3)
        docs = [{"text": r.text, "score": r.score, "metadata": r.metadata} for r in results]
        if improved:
            reranked = self.reranker.rerank(question, docs, top_k=self.settings.rerank_top_k)
            return [item.text for item in reranked[:3]]
        return [item["text"] for item in docs[:3]]

    def answer(self, question: str, *, improved: bool = True) -> RagResponse:
        start = time.perf_counter()
        contexts = self.retrieve(question, improved=improved)
        context_text = "\n\n---\n\n".join(contexts)
        style = "ngắn gọn, có căn cứ và chỉ dựa trên context" if improved else "ngắn gọn"
        content = chat_completion(
            [
                {"role": "system", "content": f"Bạn là trợ lý RAG tiếng Việt. Trả lời {style}. Nếu không có thông tin, nói không tìm thấy trong tài liệu."},
                {"role": "user", "content": f"Context:\n{context_text}\n\nCâu hỏi: {question}"},
            ],
            temperature=0.0,
            max_tokens=500,
        ).strip()
        return RagResponse(question=question, answer=content, contexts=contexts, latency_ms=(time.perf_counter() - start) * 1000, version="improved" if improved else "baseline")


def run_batch(questions: list[str], *, improved: bool = True) -> list[RagResponse]:
    pipeline = RagPipeline()
    pipeline.build()
    return [pipeline.answer(question, improved=improved) for question in questions]
