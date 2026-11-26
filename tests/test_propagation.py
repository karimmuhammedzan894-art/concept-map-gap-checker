import pytest

from app import constants
from app.algorithms.mastery import attempt_weight, compute_mastery_states
from app.algorithms.propagation import ancestors_within, compute_suspicion
from tests.algo_helpers import NOW, att

# цепочка a -> b -> c -> d, плюс x -> d
NODES = "abcdx"
EDGES = [("a", "b"), ("b", "c"), ("c", "d"), ("x", "d")]
PARENTS = {"a": [], "b": ["a"], "c": ["b"], "d": ["c", "x"], "x": []}


def test_bfs_ancestors_depth_limit():
    assert ancestors_within(PARENTS, "d", 2) == {"c": 1, "x": 1, "b": 2}
    assert ancestors_within(PARENTS, "d", 1) == {"c": 1, "x": 1}
    assert ancestors_within(PARENTS, "a", 2) == {}


def test_bfs_shortest_distance_in_diamond():
    parents = {"a": [], "b": ["a"], "c": ["a", "b"]}
    assert ancestors_within(parents, "c", 2) == {"a": 1, "b": 1}


def test_suspicion_after_error():
    s = compute_suspicion(NODES, EDGES, [att("d", False)], NOW)
    assert s["c"].value == pytest.approx(constants.SUSPICION_BONUS_BY_DISTANCE[1])
    assert s["x"].value == pytest.approx(constants.SUSPICION_BONUS_BY_DISTANCE[1])
    assert s["b"].value == pytest.approx(constants.SUSPICION_BONUS_BY_DISTANCE[2])
    assert s["a"].value == 0                   # расстояние 3 — вне глубины
    assert s["c"].culprit_id == "d"
    assert s["d"].value == 0                   # сам узел не подозревается


def test_suspicion_cleared_by_later_correct_answer_on_node():
    s = compute_suspicion(NODES, EDGES, [att("d", False, days_ago=2), att("d", True, days_ago=1)], NOW)
    assert all(v.value == 0 for v in s.values())


def test_suspicion_cleared_for_ancestor_checked_after_error():
    s = compute_suspicion(NODES, EDGES, [att("d", False, days_ago=2), att("c", True, days_ago=1)], NOW)
    assert s["c"].value == 0 and s["x"].value > 0


def test_suspicion_fades_with_time():
    fresh = compute_suspicion(NODES, EDGES, [att("d", False)], NOW)["c"].value
    old = compute_suspicion(NODES, EDGES, [att("d", False, days_ago=28)], NOW)["c"].value
    assert old == pytest.approx(fresh / 4)


def test_suspicion_capped():
    many = [att("d", False) for _ in range(10)]
    assert compute_suspicion(NODES, EDGES, many, NOW)["c"].value == constants.SUSPICION_CAP


def test_partial_credit_for_direct_prereqs_only():
    st = compute_mastery_states(NODES, EDGES, [att("d", True, 4)], NOW)
    w = attempt_weight(True, 4)
    assert st["c"].alpha == pytest.approx(1 + constants.PARTIAL_CREDIT_FACTOR * w)
    assert st["x"].alpha == pytest.approx(1 + constants.PARTIAL_CREDIT_FACTOR * w)
    assert st["b"].alpha == 1                                   # не прямой пререквизит
    assert st["d"].alpha == pytest.approx(1 + w)
    assert st["c"].alpha < st["d"].alpha                        # кредит меньше прямого ответа
    assert st["c"].status == "unchecked"                        # кредит не делает узел проверенным
