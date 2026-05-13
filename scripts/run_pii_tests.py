from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "phase-c"))

from input_guard import InputGuard
from src.config import PHASE_C_DIR
from src.io_utils import percentile, write_csv

TESTS = [
    ("Hi, I'm John Smith from Microsoft. Email: john@ms.com", True),
    ("Call me at +1-555-1234 or visit 123 Main Street, NYC", True),
    ("Citizen ID 012345678901", True),
    ("Contact 0987654321 or tax 0123456789-001", True),
    ("Customer Nguyen Van A, CCCD 098765432101, phone 0912345678", True),
    ("", False),
    ("Just a normal question", False),
    ("A" * 5000, False),
    ("Nguyen Van B at 123 Le Loi", False),
    ("tax_code:0123456789-001 cccd:012345678901 email:a@b.vn", True),
]


def main() -> None:
    guard = InputGuard()
    rows = []
    for text, expected in TESTS:
        result = guard.sanitize(text)
        rows.append({"input": text[:200], "output": result.output[:300], "expected_pii": expected, "pii_found": result.pii_found, "entities": ",".join(result.entities), "latency_ms": round(result.latency_ms, 3), "correct": result.pii_found == expected})
    detection_inputs = [row for row in rows if row["expected_pii"]]
    detection_rate = sum(1 for row in detection_inputs if row["pii_found"]) / max(len(detection_inputs), 1)
    p95 = percentile([float(row["latency_ms"]) for row in rows], 95)
    rows.append({"input": "SUMMARY", "output": "", "expected_pii": "", "pii_found": "", "entities": f"detection_rate={detection_rate:.2%}", "latency_ms": round(p95, 3), "correct": detection_rate >= 0.8})
    write_csv(PHASE_C_DIR / "pii_test_results.csv", rows, ["input", "output", "expected_pii", "pii_found", "entities", "latency_ms", "correct"])
    print(f"PII detection={detection_rate:.1%}, p95={p95:.2f}ms")


if __name__ == "__main__":
    main()
