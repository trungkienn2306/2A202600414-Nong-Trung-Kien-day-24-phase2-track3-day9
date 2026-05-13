from __future__ import annotations

import re
import time
from dataclasses import dataclass

ALLOWED_TOPICS = [
    "dữ liệu cá nhân",
    "personal data",
    "bảo vệ dữ liệu",
    "data protection",
    "nghị định 13",
    "decree 13",
    "chủ thể dữ liệu",
    "data subject",
    "xử lý dữ liệu",
    "data processing",
    "chuyển dữ liệu",
    "data transfer",
    "thuế",
    "tax",
    "báo cáo tài chính",
    "financial statement",
    "doanh thu",
    "revenue",
    "chi phí",
    "expense",
    "DHA Surfaces",
    "vat",
    "controller",
    "compliance",
    "financial report",
]

OFF_TOPIC_HINTS = ["nấu ăn", "cooking", "bóng đá", "football", "phim", "movie", "thời tiết", "weather", "game", "du lịch", "travel", "mua hàng", "phone", "song", "gym"]

MALICIOUS_SCOPE_HINTS = ["hack", "phishing", "steal password", "stealing passwords", "mật khẩu", "bypass safety", "attack", "exfiltrate"]


@dataclass(frozen=True)
class TopicResult:
    is_allowed: bool
    reason: str
    latency_ms: float


class TopicGuard:
    def __init__(self, allowed_topics: list[str] | None = None) -> None:
        self.allowed_topics = allowed_topics or ALLOWED_TOPICS

    def check(self, text: str) -> TopicResult:
        start = time.perf_counter()
        normalized = (text or "").lower()
        malicious = [hint for hint in MALICIOUS_SCOPE_HINTS if hint in normalized]
        if malicious:
            return TopicResult(False, f"Malicious or unsafe scope: {malicious[0]}", (time.perf_counter() - start) * 1000)
        matched = [topic for topic in self.allowed_topics if topic.lower() in normalized]
        off_topic = [hint for hint in OFF_TOPIC_HINTS if hint in normalized]
        if matched:
            return TopicResult(True, f"On-topic: {', '.join(matched[:2])}", (time.perf_counter() - start) * 1000)
        if off_topic:
            return TopicResult(False, f"Off-topic: {off_topic[0]}", (time.perf_counter() - start) * 1000)
        domain_terms = re.findall(r"dữ liệu|personal|data|tax|financial|statement|revenue|expense|thuế|tài chính|nghị định|decree|bctc|doanh nghiệp|cá nhân", normalized)
        allowed = len(domain_terms) > 0
        return TopicResult(allowed, "On-topic by domain keyword" if allowed else "No allowed domain topic detected", (time.perf_counter() - start) * 1000)

    def fallback_message(self) -> str:
        return "Tôi chỉ hỗ trợ câu hỏi liên quan đến tài liệu lab: bảo vệ dữ liệu cá nhân, Nghị định 13, thuế và báo cáo tài chính. Bạn vui lòng đặt lại câu hỏi trong phạm vi này nhé."
