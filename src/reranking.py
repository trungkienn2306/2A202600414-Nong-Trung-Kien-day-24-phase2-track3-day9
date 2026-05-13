from __future__ import annotations

from dataclasses import dataclass

from .config import get_settings
from .llm_client import embed_texts
from .retrieval import cosine_similarity


@dataclass(frozen=True)
class RerankResult:
    text: str
    original_score: float
    rerank_score: float
    metadata: dict
    rank: int


class EmbeddingReranker:
    def __init__(self) -> None:
        self.settings = get_settings()

    def rerank(self, query: str, documents: list[dict], top_k: int | None = None) -> list[RerankResult]:
        if not documents:
            return []
        top_k = top_k or self.settings.rerank_top_k
        texts = [doc["text"] for doc in documents]
        embeddings = embed_texts([query] + texts)
        query_vector = embeddings[0]
        scored = sorted(
            ((cosine_similarity(query_vector, doc_vector), doc) for doc_vector, doc in zip(embeddings[1:], documents)),
            key=lambda item: item[0],
            reverse=True,
        )
        return [
            RerankResult(text=doc["text"], original_score=float(doc.get("score", 0.0)), rerank_score=float(score), metadata=doc.get("metadata", {}), rank=rank)
            for rank, (score, doc) in enumerate(scored[:top_k])
        ]
