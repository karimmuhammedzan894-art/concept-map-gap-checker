"""Тесты Explain: API (local), LlmExplainer с заглушкой (настоящих запросов к API нет)."""
import json

import pytest
from fastapi.testclient import TestClient

from app import dependencies
from app.config import load_settings
from app.main import create_app
from app.models import Attempt, ConceptGraph, Edge, Node, Question, QuestionType
from app.repositories.json_repo import JsonAttemptRepository, JsonGraphRepository
from app.services.explainer import MAX_WORDS, LlmExplainer, LocalExplainer


@pytest.fixture
def repos(tmp_path):
    graphs, attempts = JsonGraphRepository(tmp_path), JsonAttemptRepository(tmp_path)
    a = Node(id="a", title="Arrays", description="Items stored by index.", importance=5)
    b = Node(id="b", title="Sorting", description="Putting items in order.")
    q = Question(id="qa", node_id="a", type=QuestionType.SHORT_ANSWER, text="SECRET QUESTION TEXT?",
                 correct_answer="SECRET ANSWER")
    g = ConceptGraph(id="g1", title="Basics", nodes=[a, b], edges=[Edge(source="a", target="b")], questions=[q])
    graphs.save(g)
    attempts.save(Attempt(graph_id="g1", question_id="qa", node_id="a", correct=False, confidence=5))
    return graphs, attempts, tmp_path


def make_llm(repos, complete, api_key="k"):
    graphs, attempts, tmp = repos
    return LlmExplainer(LocalExplainer(graphs, attempts), graphs, api_key=api_key,
                        model="test-model", cache_dir=tmp / "explanations", complete=complete)


# ---------- local mode through the API ----------

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SEED_DEMO", "0")
    monkeypatch.delenv("EXPLAINER", raising=False)
    dependencies._build_repositories.cache_clear()
    with TestClient(create_app()) as c:
        g = c.post("/api/graphs", json={"title": "T"}).json()["id"]
        ids = {t: c.post(f"/api/graphs/{g}/nodes", json={"title": t, "description": f"About {t}"}).json()["id"]
               for t in ("A", "B")}
        c.post(f"/api/graphs/{g}/edges", json={"source": ids["A"], "target": ids["B"]})
        c.post(f"/api/graphs/{g}/questions", json={"node_id": ids["A"], "type": "short_answer",
                                                    "text": "Q?", "correct_answer": "ans"})
        yield c, g, ids
    dependencies._build_repositories.cache_clear()


def test_api_explain_graph_local(client):
    c, g, ids = client
    r = c.get(f"/api/graphs/{g}/explain")
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "local" and body["basic_mode"] is True and body["summary"] is None
    assert body["concept_count"] == 2 and [x["title"] for x in body["longest_chain"]] == ["A", "B"]
    assert [s["title"] for s in body["study_order"]] == ["A", "B"]
    assert any(w["kind"] == "no_questions" for w in body["warnings"])


def test_api_explain_node_local(client):
    c, g, ids = client
    c.post("/api/attempts", json={"graph_id": g, "question_id": c.get(f"/api/graphs/{g}/questions").json()[0]["id"],
                                  "answer": "wrong", "confidence": 5})
    body = c.get(f"/api/graphs/{g}/nodes/{ids['A']}/explain").json()
    assert body["what"] == "About A" and body["node"]["status"] == "weak"
    assert body["weak_spots"] == [{"question_id": body["weak_spots"][0]["question_id"], "question": "Q?", "answer": "ans"}]
    assert [u["title"] for u in body["unlocks"]] == ["B"]
    b = c.get(f"/api/graphs/{g}/nodes/{ids['B']}/explain").json()
    assert b["next_step"].startswith("Fix 'A' first")


def test_api_explain_errors(client):
    c, g, ids = client
    assert c.get("/api/graphs/nope/explain").status_code == 404
    assert c.get(f"/api/graphs/{g}/nodes/nope/explain").status_code == 404
    assert "not found" in c.get(f"/api/graphs/{g}/nodes/nope/explain").json()["detail"]


# ---------- llm mode with a stub ----------

def test_llm_adds_summary_and_keeps_local_data(repos):
    ex = make_llm(repos, lambda system, user: "Arrays keep items in numbered slots, like lockers.")
    r = ex.explain_node("g1", "a")
    assert r["mode"] == "llm" and r["basic_mode"] is False
    assert r["summary"].startswith("Arrays keep items")
    assert r["weak_spots"][0]["answer"] == "SECRET ANSWER"          # local sections are still there


def test_llm_prompt_has_no_answer_history_or_questions(repos):
    seen = []
    ex = make_llm(repos, lambda s, u: seen.append((s, u)) or "ok")
    ex.explain_node("g1", "a")
    ex.explain_graph("g1")
    assert len(seen) == 2
    for system, user in seen:
        assert "SECRET" not in user and "SECRET" not in system
        assert "confidence" not in user.lower() and "mastery" not in user.lower()
    node_prompt, graph_prompt = seen[0][1], seen[1][1]
    assert "Arrays" in node_prompt and "Items stored by index." in node_prompt and "Unlocks: Sorting" in node_prompt
    assert "Putting items in order." in graph_prompt and "(needs: Arrays)" in graph_prompt


def test_llm_results_are_cached(repos):
    calls = []
    ex = make_llm(repos, lambda s, u: calls.append(1) or "Cached text.")
    ex.explain_graph("g1")
    ex.explain_graph("g1")
    assert len(calls) == 1
    files = list((repos[2] / "explanations").glob("graph_*.json"))
    assert len(files) == 1 and json.loads(files[0].read_text(encoding="utf-8")) == {"text": "Cached text."}
    ex.explain_node("g1", "a")                                       # a different prompt is a new call
    assert len(calls) == 2


def test_llm_text_is_cut_to_120_words(repos):
    ex = make_llm(repos, lambda s, u: "word " * 300)
    assert len(ex.explain_graph("g1")["summary"].split()) <= MAX_WORDS


@pytest.mark.parametrize("complete", [None, "boom", "empty"])
def test_llm_falls_back_silently(repos, complete):
    def boom(s, u):
        raise RuntimeError("network down")
    fn = {None: None, "boom": boom, "empty": lambda s, u: "   "}[complete]
    ex = make_llm(repos, fn, api_key="" if complete is None else "k")
    r = ex.explain_node("g1", "a")
    assert r["mode"] == "local" and r["basic_mode"] is True and r["summary"] is None
    assert r["what"] == "Items stored by index."


def test_llm_does_not_cache_failures(repos):
    ex = make_llm(repos, lambda s, u: "   ")
    ex.explain_graph("g1")
    assert not list((repos[2] / "explanations").glob("*.json"))


# ---------- choice of the mode in one place ----------

def test_dependencies_choose_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    dependencies._build_repositories.cache_clear()
    monkeypatch.delenv("EXPLAINER", raising=False)
    assert isinstance(dependencies.get_explainer(), LocalExplainer)
    monkeypatch.setenv("EXPLAINER", "llm")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    ex = dependencies.get_explainer()
    assert isinstance(ex, LlmExplainer) and ex.complete is None      # no key: nothing is sent anywhere
    dependencies._build_repositories.cache_clear()


def test_api_key_is_not_in_settings_repr(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-secret-123")
    s = load_settings()
    assert s.anthropic_api_key == "sk-test-secret-123" and "secret-123" not in repr(s)
    assert load_settings().explain_model == "claude-sonnet-5-5"
