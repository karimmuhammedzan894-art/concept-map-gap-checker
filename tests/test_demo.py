import pytest
from fastapi.testclient import TestClient

from app import dependencies
from app.algorithms.cycles import find_cycle
from app.config import PROJECT_ROOT
from app.demo import DEMO_FILES, load_demo_graph, reset_demo, seed_if_empty
from app.main import create_app
from app.models import Attempt, QuestionType
from app.repositories.json_repo import JsonAttemptRepository, JsonGraphRepository

DEMO_DIR = PROJECT_ROOT / "data" / "demo"


@pytest.mark.parametrize("filename", list(DEMO_FILES))
def test_demo_files_are_valid(filename):
    g = load_demo_graph(DEMO_DIR, filename)
    assert find_cycle([n.id for n in g.nodes], [(e.source, e.target) for e in g.edges]) is None
    per_node = {n.id: [q for q in g.questions if q.node_id == n.id] for n in g.nodes}
    assert all(len(qs) >= 2 for qs in per_node.values())
    assert {q.type for q in g.questions} == set(QuestionType)


def test_demo_sizes():
    assert 12 <= len(load_demo_graph(DEMO_DIR, "algorithms.md").nodes) <= 15


def test_reset_demo_restores_and_clears_progress(tmp_path):
    graphs, attempts = JsonGraphRepository(tmp_path), JsonAttemptRepository(tmp_path)
    assert seed_if_empty(DEMO_DIR, graphs, attempts) is True
    assert seed_if_empty(DEMO_DIR, graphs, attempts) is False         # уже не пусто
    g = graphs.get("demo-algorithms")
    attempts.save(Attempt(graph_id=g.id, question_id=g.questions[0].id, node_id=g.nodes[0].id,
                          correct=True, confidence=3))
    g.title = "испорчено"
    graphs.save(g)
    reset_demo(DEMO_DIR, graphs, attempts)
    assert graphs.get("demo-algorithms").title == "Основы алгоритмов"
    assert attempts.list_attempts_by_graph("demo-algorithms") == []


def test_app_seeds_demo_on_first_start(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SEED_DEMO", "1")
    dependencies._build_repositories.cache_clear()
    with TestClient(create_app()) as c:
        titles = {g["title"] for g in c.get("/api/graphs").json()}
    dependencies._build_repositories.cache_clear()
    assert titles == {"Основы алгоритмов", "Как устроен веб-сайт"}
