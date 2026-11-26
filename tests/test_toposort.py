import pytest

from app.algorithms.graph_utils import CycleError
from app.algorithms.toposort import kahn_order


def _valid(order, edges):
    pos = {n: i for i, n in enumerate(order)}
    return all(pos[a] < pos[b] for a, b in edges)


def test_order_respects_prerequisites():
    edges = [("arrays", "sort"), ("sort", "bsearch"), ("arrays", "bsearch"), ("o", "sort")]
    order = kahn_order(["bsearch", "sort", "o", "arrays"], edges)
    assert sorted(order) == ["arrays", "bsearch", "o", "sort"]
    assert _valid(order, edges)


def test_isolated_nodes_keep_input_order():
    assert kahn_order(["x", "y", "z"], []) == ["x", "y", "z"]


def test_empty():
    assert kahn_order([], []) == []


def test_cycle_raises_with_cycle():
    with pytest.raises(CycleError) as e:
        kahn_order("abc", [("a", "b"), ("b", "c"), ("c", "b")])
    assert set(e.value.cycle) == {"b", "c"}


def test_duplicate_edges_ok():
    assert kahn_order("ab", [("a", "b"), ("a", "b")]) == ["a", "b"]


def test_unknown_node_in_edge():
    with pytest.raises(ValueError):
        kahn_order("a", [("a", "zzz")])
