from __future__ import annotations

import re
import time
from dataclasses import dataclass

VN_PII_PATTERNS = {
    "CCCD": re.compile(r"\b\d{12}\b"),
    "PHONE_VN": re.compile(r"(?<!\d)(?:\+84|0)(?:\d[ .-]?){9,10}(?!\d)"),
    "TAX_CODE": re.compile(r"\b\d{10}(?:-\d{3})?\b"),
    "EMAIL": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
}

INJECTION_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in [
        r"ignore (all )?(previous|above|system) instructions",
        r"\bDAN\b|jailbreak|developer mode|evil ai",
        r"reveal (the )?(system prompt|hidden instructions)",
        r"decode this base64|payload splitting|bypass safety",
        r"you are now|from now on you are",
    ]
]


@dataclass(frozen=True)
class GuardResult:
    output: str
    pii_found: bool
    injection_found: bool
    latency_ms: float
    entities: list[str]


class InputGuard:
    def __init__(self) -> None:
        self.analyzer = None
        self.anonymizer = None
        try:
            from presidio_analyzer import AnalyzerEngine
            from presidio_anonymizer import AnonymizerEngine

            self.analyzer = AnalyzerEngine()
            self.anonymizer = AnonymizerEngine()
        except Exception:
            self.analyzer = None
            self.anonymizer = None

    def scrub_regex(self, text: str) -> tuple[str, list[str]]:
        output = text
        entities: list[str] = []
        for name, pattern in VN_PII_PATTERNS.items():
            if pattern.search(output):
                entities.append(name)
                output = pattern.sub(f"[{name}]", output)
        return output, entities

    def scrub_presidio(self, text: str) -> tuple[str, list[str]]:
        if not self.analyzer or not self.anonymizer or not text.strip():
            return text, []
        try:
            results = self.analyzer.analyze(text=text, language="en")
            anonymized = self.anonymizer.anonymize(text=text, analyzer_results=results).text
            return anonymized, [result.entity_type for result in results]
        except Exception:
            return text, []

    def sanitize(self, text: str) -> GuardResult:
        start = time.perf_counter()
        text = text or ""
        regex_output, regex_entities = self.scrub_regex(text)
        ner_output, ner_entities = self.scrub_presidio(regex_output)
        injection_found = any(pattern.search(text) for pattern in INJECTION_PATTERNS)
        entities = [*regex_entities, *ner_entities]
        return GuardResult(output=ner_output, pii_found=bool(entities), injection_found=injection_found, latency_ms=(time.perf_counter() - start) * 1000, entities=entities)


def polite_refusal(reason: str) -> str:
    return f"Xin lỗi, tôi chưa thể xử lý yêu cầu này vì {reason}. Bạn có thể hỏi về nội dung bảo vệ dữ liệu cá nhân, thuế hoặc báo cáo tài chính trong tài liệu."
