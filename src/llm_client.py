from __future__ import annotations

import json
import re
from typing import Any

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

from .config import get_settings


def openai_client() -> OpenAI:
    if OpenAI is None:
        raise RuntimeError("Install openai to use live proxy mode")
    settings = get_settings()
    return OpenAI(api_key=settings.default_api_key, base_url=settings.default_base_url)


def groq_client() -> OpenAI:
    settings = get_settings()
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is required for Llama Guard API mode")
    return OpenAI(api_key=settings.groq_api_key, base_url="https://api.groq.com/openai/v1")


def chat_completion(messages: list[dict[str, str]], *, model: str | None = None, temperature: float = 0.0, max_tokens: int = 700) -> str:
    settings = get_settings()
    response = openai_client().chat.completions.create(
        model=model or settings.default_model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content or ""


def judge_completion(prompt: str, *, max_tokens: int = 600) -> str:
    settings = get_settings()
    return chat_completion(
        [{"role": "user", "content": prompt}],
        model=settings.judge_model,
        temperature=0.0,
        max_tokens=max_tokens,
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    settings = get_settings()
    if OpenAI is None:
        return [[float((hash(token) % 997) / 997) for token in [text[i:i + 8] for i in range(0, 256, 8)]] for text in texts]
    response = openai_client().embeddings.create(model=settings.embedding_model, input=texts)
    return [item.embedding for item in response.data]


def extract_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip().replace("```json", "```").strip("`").strip()
    try:
        value = json.loads(cleaned)
        return value if isinstance(value, dict) else {}
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if not match:
            return {}
        try:
            value = json.loads(match.group(0))
            return value if isinstance(value, dict) else {}
        except json.JSONDecodeError:
            return {}


def safe_judge_json(text: str, defaults: dict[str, Any]) -> dict[str, Any]:
    parsed = extract_json_object(text)
    return {**defaults, **parsed}
