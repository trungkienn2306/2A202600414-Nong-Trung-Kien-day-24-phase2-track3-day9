import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "phase-c"))

from input_guard import InputGuard


def test_pii_guard_detects_vn_phone_and_cccd():
    result = InputGuard().sanitize("CCCD 012345678901, phone 0912345678")
    assert result.pii_found
    assert "[CCCD]" in result.output
