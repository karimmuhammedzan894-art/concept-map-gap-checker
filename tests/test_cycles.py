from app.algorithms.cycles import cycle_created_by_edge, find_cycle


def test_no_cycle_in_dag():
    assert find_cycle("abcd", [("a", "b"), ("b", "c"), ("a", "d"), ("d", "c")]) is None


def test_empty_graph():
    assert find_cycle([], []) is None


def test_simple_cycle_is_closed_list():
    cycle = find_cycle("abc", [("a", "b"), ("b", "c"), ("c", "a")])
    assert cycle is not None and cycle[0] == cycle[-1]
    assert set(cycle) == {"a", "b", "c"}


def test_cycle_in_second_component():
    cycle = find_cycle("abcd", [("a", "b"), ("c", "d"), ("d", "c")])
    assert set(cycle) == {"c", "d"}


def test_cycle_not_including_start_node():
    # a -> b -> c -> b : a не входит в цикл
    cycle = find_cycle("abc", [("a", "b"), ("b", "c"), ("c", "b")])
    assert set(cycle) == {"b", "c"}


def test_diamond_is_not_a_cycle():
    # чёрный узел, достижимый двумя путями, не должен давать ложный цикл
    assert find_cycle("abcd", [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")]) is None


def test_new_edge_creating_cycle_is_reported():
    nodes, edges = "abc", [("a", "b"), ("b", "c")]
    assert cycle_created_by_edge(nodes, edges, ("c", "a")) == ["c", "a", "b", "c"]


def test_new_edge_without_cycle():
    assert cycle_created_by_edge("abc", [("a", "b")], ("a", "c")) is None


def test_self_loop_is_cycle():
    assert cycle_created_by_edge("a", [], ("a", "a")) == ["a", "a"]
