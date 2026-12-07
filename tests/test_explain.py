import pytest

from app.algorithms.explain import Concept, QuestionRef, explain_graph, explain_node, longest_chain
from app.algorithms.graph_utils import CycleError
from app.algorithms.mastery import compute_mastery_states
from app.algorithms.toposort import kahn_order
from tests.algo_helpers import NOW, att

# a -> b -> c -> d,  a -> e,  x isolated
IDS = "abcdex"
EDGES = [("a", "b"), ("b", "c"), ("c", "d"), ("a", "e")]
CONCEPTS = [Concept(i, i.upper(), "" if i == "x" else f"About {i}", 3 if i != "a" else 5) for i in IDS]
QUESTIONS = [QuestionRef(f"q{i}", i, f"Question {i}?", f"Answer {i}") for i in "abcd"]


def states(attempts):
    return compute_mastery_states(IDS, EDGES, attempts, NOW)


def node(node_id, attempts=()):
    return explain_node(node_id, CONCEPTS, EDGES, states(attempts), QUESTIONS, attempts)


# ---------- longest chain ----------

def test_longest_chain_basic():
    order = kahn_order(IDS, EDGES)
    parents = {"a": [], "b": ["a"], "c": ["b"], "d": ["c"], "e": ["a"], "x": []}
    assert longest_chain(order, parents) == ["a", "b", "c", "d"]


def test_longest_chain_uses_longer_branch_of_a_diamond():
    # a -> b -> d  and  a -> c ; d also needs c, c needs b2 ... pick the longest way into d
    parents = {"a": [], "b": ["a"], "c": ["b"], "d": ["a", "c"]}
    assert longest_chain(["a", "b", "c", "d"], parents) == ["a", "b", "c", "d"]


def test_longest_chain_edge_cases():
    assert longest_chain([], {}) == []
    assert longest_chain(["a"], {"a": []}) == ["a"]
    assert longest_chain(["a", "b"], {"a": [], "b": []}) == ["a"]     # no links: first node


# ---------- explain_node ----------

def test_node_sections_and_dependents_count():
    r = node("a")
    assert r["what"] == "About a"
    assert r["why"]["dependents"] == 4                                  # b, c, d, e
    assert "4 of 5 other concepts" in r["why"]["text"] and "5/5" in r["why"]["text"]
    assert [u["id"] for u in r["unlocks"]] == ["b", "e"] and r["learn_first"] == []


def test_node_without_description_and_dependents():
    r = node("x")
    assert r["what"] == "No description yet." and "Nothing else depends" in r["why"]["text"]
    assert "Add a question" in r["next_step"]


def test_learn_first_shows_status_and_mastery():
    r = node("c", [att("b", False, 5) for _ in range(3)])
    assert r["learn_first"][0]["id"] == "b" and r["learn_first"][0]["status"] == "weak"
    assert r["learn_first"][0]["mastery"] < 0.6
    assert r["next_step"] == "Fix 'B' first: it is a weak prerequisite."


def test_next_step_variants():
    assert node("a")["next_step"] == "Take a quiz on this concept."
    assert node("b")["next_step"] == "Check 'A' first."                    # prerequisite not checked
    good_a = [att("a", True, 5) for _ in range(4)]
    assert node("b", good_a)["next_step"] == "Take a quiz on this concept."
    assert node("b", good_a + [att("b", True, 4)])["next_step"] == "Answer a few more questions to lock it in."
    assert node("b", good_a + [att("b", False, 5, q="qb") for _ in range(3)])["next_step"].startswith("Review the answers you missed")
    strong = [att("a", True, 5) for _ in range(6)]
    assert node("a", strong)["next_step"] == "Mastered. Move on to 'B'."


def test_weak_spots_use_latest_attempt_and_include_answer():
    attempts = [att("a", False, 4, days_ago=3, q="qa"), att("a", True, 4, days_ago=1, q="qa")]
    assert node("a", attempts)["weak_spots"] == []                         # fixed later
    attempts = [att("a", True, 4, days_ago=3, q="qa"), att("a", False, 5, days_ago=1, q="qa")]
    spots = node("a", attempts)["weak_spots"]
    assert spots == [{"question_id": "qa", "question": "Question a?", "answer": "Answer a"}]
    assert node("b", attempts)["weak_spots"] == []                         # other nodes unaffected


# ---------- explain_graph ----------

def graph(attempts=()):
    counts = {q.node_id: 1 for q in QUESTIONS}
    return explain_graph(CONCEPTS, EDGES, states(attempts), counts)


def test_graph_overview():
    g = graph()
    assert g["concept_count"] == 6 and g["link_count"] == 4
    assert [r["id"] for r in g["roots"]] == ["a", "x"]
    assert [k["id"] for k in g["key_concepts"]] == ["a", "b", "c"]
    assert g["key_concepts"][0]["dependents"] == 4
    assert [c["id"] for c in g["longest_chain"]] == ["a", "b", "c", "d"]


def test_graph_study_order_lines():
    g = graph()
    order = [s["id"] for s in g["study_order"]]
    assert order.index("a") < order.index("b") < order.index("c") < order.index("d")
    lines = {s["id"]: s["line"] for s in g["study_order"]}
    assert lines["a"] == "Start here, no prerequisites. Unlocks 2."
    assert lines["c"] == "Needs B. Unlocks 1."
    assert lines["x"] == "Start here, no prerequisites."
    assert [s["position"] for s in g["study_order"]] == [1, 2, 3, 4, 5, 6]


def test_graph_warnings():
    w = {x["kind"]: [c["id"] for c in x["concepts"]] for x in graph()["warnings"]}
    assert w == {"no_description": ["x"], "no_questions": ["x", "e"], "isolated": ["x"]}


def test_graph_status_colours_follow_attempts():
    g = graph([att("a", True, 5) for _ in range(4)])
    assert g["roots"][0]["status"] == "strong" and g["mastered"] == 1


def test_graph_cycle_raises():
    with pytest.raises(CycleError):
        explain_graph([Concept(i, i, "d", 3) for i in "ab"], [("a", "b"), ("b", "a")],
                      compute_mastery_states("ab", [], [], NOW), {})


def test_empty_graph():
    g = explain_graph([], [], {}, {})
    assert g["concept_count"] == 0 and g["longest_chain"] == [] and g["warnings"] == []
