from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .config import get_settings
from .llm_client import embed_texts


@dataclass(frozen=True)
class SearchResult:
    text: str
    score: float
    metadata: dict
    method: str


def segment_vietnamese(text: str) -> str:
    try:
        from underthesea import word_tokenize

        return word_tokenize(text, format="text").replace("_", " ")
    except Exception:
        return re.sub(r"[^\w\sÀ-ỹ]", " ", text.lower())


class BM25Search:
    def __init__(self) -> None:
        self.documents: list[dict] = []
        self.corpus_tokens: list[list[str]] = []
        self.bm25 = None

    def index(self, chunks: list[dict]) -> None:
        from rank_bm25 import BM25Okapi

        self.documents = chunks
        self.corpus_tokens = [segment_vietnamese(chunk["text"]).split() for chunk in chunks]
        self.bm25 = BM25Okapi(self.corpus_tokens)

    def search(self, query: str, top_k: int = 8) -> list[SearchResult]:
        if self.bm25 is None or not self.documents:
            return []
        scores = self.bm25.get_scores(segment_vietnamese(query).split())
        indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [
            SearchResult(text=self.documents[i]["text"], score=float(scores[i]), metadata=self.documents[i].get("metadata", {}), method="bm25")
            for i in indices
            if scores[i] > 0
        ]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    return 0.0 if norm_a == 0 or norm_b == 0 else dot / (norm_a * norm_b)


class DenseInMemorySearch:
    def __init__(self) -> None:
        self.documents: list[dict] = []
        self.vectors: list[list[float]] = []

    def index(self, chunks: list[dict]) -> None:
        self.documents = chunks
        texts = [chunk["text"] for chunk in chunks]
        self.vectors = []
        for start in range(0, len(texts), 64):
            self.vectors.extend(embed_texts(texts[start:start + 64]))

    def search(self, query: str, top_k: int = 8) -> list[SearchResult]:
        if not self.documents or not self.vectors:
            return []
        query_vector = embed_texts([query])[0]
        scored = sorted(((cosine_similarity(query_vector, vector), idx) for idx, vector in enumerate(self.vectors)), reverse=True)[:top_k]
        return [
            SearchResult(text=self.documents[idx]["text"], score=float(score), metadata=self.documents[idx].get("metadata", {}), method="dense")
            for score, idx in scored
        ]


def reciprocal_rank_fusion(results_list: list[list[SearchResult]], k: int = 60, top_k: int = 10) -> list[SearchResult]:
    scores: dict[str, dict] = {}
    for results in results_list:
        for rank, result in enumerate(results):
            key = result.text
            current = scores.get(key, {"score": 0.0, "result": result})
            scores[key] = {"score": current["score"] + 1.0 / (k + rank + 1), "result": result}
    fused = sorted(scores.values(), key=lambda item: item["score"], reverse=True)[:top_k]
    return [SearchResult(text=item["result"].text, score=item["score"], metadata=item["result"].metadata, method="hybrid") for item in fused]


class HybridSearch:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.bm25 = BM25Search()
        self.dense = DenseInMemorySearch()

    def index(self, chunks: list[dict]) -> None:
        self.bm25.index(chunks)
        self.dense.index(chunks)

    def search(self, query: str, top_k: int | None = None) -> list[SearchResult]:
        top_k = top_k or self.settings.hybrid_top_k
        bm25_results = self.bm25.search(query, self.settings.bm25_top_k)
        dense_results = self.dense.search(query, self.settings.dense_top_k)
        return reciprocal_rank_fusion([bm25_results, dense_results], top_k=top_k)
