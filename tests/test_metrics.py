from src.metrics import agreement_kappa, normalize_winner


def test_normalize_winner():
    assert normalize_winner("answer_a") == "A"
    assert normalize_winner("B") == "B"
    assert normalize_winner("unknown") == "tie"


def test_agreement_kappa_perfect():
    assert agreement_kappa(["A", "B", "tie"], ["A", "B", "tie"]) == 1.0
