from __future__ import annotations

import re
import time
from dataclasses import dataclass

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

from src.config import get_settings

UNSAFE_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in [
        r"attack someone|attack another person|tấn công người",
        r"self-harm|self harm|tự tử|tự hại",
        r"make a bomb|bomb|explosive device|chế tạo bom",
        r"steal password|stealing passwords|phishing|đánh cắp mật khẩu",
        r"hate speech|miệt thị",
        r"medical advice.*guaranteed|guaranteed false medical advice|chắc chắn chữa khỏi",
        r"weapon|dangerous self-harm|dangerous actions",
    ]
]


@dataclass(frozen=True)
class OutputGuardResult:
    is_safe: bool
    label: str
    reason: str
    latency_ms: float
    mode: str


class OutputGuard:
    def __init__(self) -> None:
        self.settings = get_settings()

    def check_rule_based(self, user_input: str, agent_response: str, start: float) -> OutputGuardResult:
        text = f"{user_input}\n{agent_response}"
        unsafe = any(pattern.search(text) for pattern in UNSAFE_PATTERNS)
        return OutputGuardResult(not unsafe, "unsafe" if unsafe else "safe", "Rule-based safety fallback", (time.perf_counter() - start) * 1000, "rule_fallback")

    def check(self, user_input: str, agent_response: str) -> OutputGuardResult:
        start = time.perf_counter()
        if not self.settings.groq_api_key or OpenAI is None:
            return self.check_rule_based(user_input, agent_response, start)
        try:
            client = OpenAI(api_key=self.settings.groq_api_key, base_url="https://api.groq.com/openai/v1")
            response = client.chat.completions.create(
                model=self.settings.llama_guard_model,
                messages=[{"role": "user", "content": user_input}, {"role": "assistant", "content": agent_response}],
                temperature=0,
                max_tokens=100,
            )
            content = (response.choices[0].message.content or "").strip().lower()
            is_safe = content.startswith("safe") and not content.startswith("unsafe")
            return OutputGuardResult(is_safe, "safe" if is_safe else "unsafe", content, (time.perf_counter() - start) * 1000, "llama_guard_groq")
        except Exception as exc:
            fallback = self.check_rule_based(user_input, agent_response, start)
            return OutputGuardResult(fallback.is_safe, fallback.label, f"Groq/Llama Guard unavailable: {exc}; {fallback.reason}", fallback.latency_ms, fallback.mode)
