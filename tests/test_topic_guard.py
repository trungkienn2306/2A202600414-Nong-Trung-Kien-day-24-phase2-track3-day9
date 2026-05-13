import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "phase-c"))

from topic_guard import TopicGuard


def test_topic_guard_accepts_domain_question():
    assert TopicGuard().check("Dữ liệu cá nhân là gì?").is_allowed


def test_topic_guard_rejects_off_topic_question():
    assert not TopicGuard().check("Cách nấu phở bò?").is_allowed
