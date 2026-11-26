import pytest

from app.algorithms.gaps import build_gap_report
from app.algorithms.mastery import compute_mastery_states
from app.algorithms.priority import (
    compute_priorities, importance_score, pick_next_question, reason_code, uncertainty_bonus,
)
from app.algorithms.propagation import compute_suspicion
from app.algorithms.types import NodeInfo
from tests.algo_helpers import NOW, att

NODES = [NodeInfo(i, 3) for i in "abcd"]
IDS = "abcd"
EDGES = [("a", "b"), ("b", "c"), ("c", "d")]


def prios(attempts, nodes=NODES, edges=EDGES):
    ids = [n.id for n in nodes]
    st = compute_mastery_states(ids, edges, attempts, NOW)
    sus = compute_suspicion(ids, edges, attempts, NOW)
    return st, compute_priorities(nodes, edges, st, sus)


def test_importance_uses_descendants_and_weight():
    assert importance_score(3, 3, 4) > importance_score(3, 0, 4)    # у корня больше потомков
    assert importance_score(5, 0, 4) > importance_score(1, 0, 4)
    assert importance_score(3, 0, 1) == pytest.approx(0.6)          # граф из одного узла


def test_uncertainty_decreases():
    assert uncertainty_bonus(0) > uncertainty_bonus(1) > uncertainty_bonus(5)


def test_unchecked_foundation_goes_first():
    _, p = prios([])
    assert max(p, key=lambda k: p[k].priority) == "a"      # a — корень с наибольшим числом потомков


def test_error_raises_prerequisite_priority():
    _, before = prios([att("c", True, 5), att("b", True, 5), att("a", True, 5)])
    _, after = prios([att("c", True, 5), att("b", True, 5), att("a", True, 5), att("d", False, 5)])
    assert after["c"].priority > before["c"].priority
    assert after["c"].culprit_id == "d"


def test_pick_next_picks_highest_priority_and_skips_last_question():
    _, p = prios([])
    qs = {"a": ["a1", "a2"], "b": ["b1"], "c": ["c1"], "d": ["d1"]}
    first = pick_next_question(p, qs)
    assert first.node_id == "a"
    second = pick_next_question(p, qs, last_question_id=first.question_id)
    assert second.node_id == "a" and second.question_id != first.question_id


def test_pick_next_moves_on_when_only_question_was_just_asked():
    _, p = prios([])
    qs = {"a": ["a1"], "b": ["b1"]}
    assert pick_next_question(p, qs, last_question_id="a1").node_id == "b"


def test_pick_next_fallback_to_same_question_if_nothing_else():
    _, p = prios([])
    assert pick_next_question(p, {"a": ["a1"]}, last_question_id="a1").question_id == "a1"


def test_pick_next_none_without_questions():
    _, p = prios([])
    assert pick_next_question(p, {}) is None


def test_pick_next_prefers_less_asked_question():
    _, p = prios([])
    got = pick_next_question(p, {"a": ["a1", "a2"]}, asked_counts={"a1": 3, "a2": 1})
    assert got.question_id == "a2"


def test_reason_codes():
    st, p = prios([att("d", False, 5)])
    assert reason_code(p["c"], st["c"]) == "suspicion"
    assert reason_code(p["a"], st["a"]) in ("suspicion", "unchecked")
    st2, p2 = prios([att("a", False, 5)])
    assert reason_code(p2["a"], st2["a"]) == "weak"


# ---------- отчёт о пробелах ----------

def report(attempts, ids=IDS, edges=EDGES):
    st = compute_mastery_states(ids, edges, attempts, NOW)
    return build_gap_report(ids, edges, st)


def test_gap_report_basic():
    attempts = [att("a", True, 5) for _ in range(4)] + [att("b", False, 5) for _ in range(3)]
    r = report(attempts)
    assert r.weak == ["b"]
    assert r.unchecked == ["c", "d"]
    assert r.root_gaps == ["b"]          # его пререквизит a освоен
    assert r.mastered_count == 1 and r.total_count == 4


def test_root_gap_excludes_node_with_weak_prereq():
    attempts = [att("a", False, 5) for _ in range(3)] + [att("b", False, 5) for _ in range(3)]
    r = report(attempts)
    assert r.weak == ["a", "b"]
    assert r.root_gaps == ["a"]
    assert r.review_order == ["a", "b"]


def test_root_gap_requires_checked_prereqs():
    r = report([att("b", False, 5) for _ in range(3)])
    assert r.root_gaps == []             # a не проверен — сначала надо проверить его


def test_review_order_keeps_dependency_through_strong_node():
    # слабый a -> сильный b -> слабый c: порядок a, c несмотря на b между ними
    attempts = ([att("a", False, 5) for _ in range(3)] + [att("c", False, 5) for _ in range(3)]
                + [att("b", True, 5) for _ in range(6)])
    r = report(attempts, ids="cba", edges=[("a", "b"), ("b", "c")])
    assert r.weak == ["c", "a"]
    assert r.review_order == ["a", "c"]


def test_empty_report():
    r = report([], ids="", edges=[])
    assert r.total_count == 0 and r.weak == [] and r.review_order == []
