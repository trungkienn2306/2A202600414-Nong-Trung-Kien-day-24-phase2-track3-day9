from src.llm_client import extract_json_object, safe_judge_json


def test_extract_json_object_from_fenced_text():
    assert extract_json_object('```json\n{"winner":"A"}\n```')["winner"] == "A"


def test_safe_judge_json_keeps_defaults():
    parsed = safe_judge_json('{"winner":"B"}', {"winner": "tie", "reason": "fallback"})
    assert parsed == {"winner": "B", "reason": "fallback"}
