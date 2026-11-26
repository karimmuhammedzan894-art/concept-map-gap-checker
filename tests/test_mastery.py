import pytest

from app import constants
from app.algorithms.mastery import attempt_weight, compute_mastery_states, decay_factor
from tests.algo_helpers import NOW, att


def states(attempts, nodes="ab", edges=()):
    return compute_mastery_states(nodes, edges, attempts, NOW)


def test_no_attempts_unchecked_prior_half():
    s = states([])["a"]
    assert s.status == "unchecked" and s.mastery == pytest.approx(0.5)
    assert s.alpha == 1 and s.beta == 1


def test_formula_matches_alpha_beta():
    s = states([att("a", True, 5), att("a", False, 1)])["a"]
    wc, ww = attempt_weight(True, 5), attempt_weight(False, 1)
    assert s.alpha == pytest.approx(1 + wc) and s.beta == pytest.approx(1 + ww)
    assert s.mastery == pytest.approx((1 + wc) / (2 + wc + ww))


def test_confidence_weights():
    assert attempt_weight(True, 1) < attempt_weight(True, 5)      # уверенный верный весит больше
    assert attempt_weight(False, 5) > attempt_weight(False, 1)    # уверенная ошибка опаснее
    hi = states([att("a", False, 5)])["a"].mastery
    lo = states([att("a", False, 1)])["a"].mastery
    assert hi < lo


def test_correct_raises_wrong_lowers():
    assert states([att("a", True)])["a"].mastery > 0.5
    assert states([att("a", False)])["a"].mastery < 0.5


def test_half_life():
    assert decay_factor(0) == 1
    assert decay_factor(constants.HALF_LIFE_DAYS) == pytest.approx(0.5)
    fresh = states([att("a", False, days_ago=0)])["a"].mastery
    old = states([att("a", False, days_ago=60)])["a"].mastery
    assert old > fresh and old == pytest.approx(0.5, abs=0.05)   # старая ошибка почти забыта


def test_status_thresholds():
    many_good = [att("a", True, 5) for _ in range(10)]
    assert states(many_good)["a"].status == "strong"
    assert states([att("a", False, 5) for _ in range(3)])["a"].status == "weak"
    one = states([att("a", True, 3)])["a"]
    assert one.status in ("medium", "strong") and one.attempts_count == 1


def test_unknown_node_attempt_ignored():
    assert states([att("zzz", True)])["a"].attempts_count == 0
