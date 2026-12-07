"""Тесты API через TestClient. Данные пишутся во временную папку."""
import pytest
from fastapi.testclient import TestClient

from app import dependencies
from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("STORAGE_BACKEND", "json")
    monkeypatch.setenv("SEED_DEMO", "0")
    dependencies._build_repositories.cache_clear()
    with TestClient(create_app()) as c:
        yield c
    dependencies._build_repositories.cache_clear()


def mk_graph(client, title="Тест"):
    r = client.post("/api/graphs", json={"title": title})
    assert r.status_code == 201
    return r.json()["id"]


def mk_node(client, gid, title, importance=3):
    r = client.post(f"/api/graphs/{gid}/nodes", json={"title": title, "importance": importance})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def mk_q(client, gid, nid, **kw):
    body = {"node_id": nid, "type": "short_answer", "text": "Вопрос?", "correct_answer": "ответ"}
    body.update(kw)
    r = client.post(f"/api/graphs/{gid}/questions", json=body)
    assert r.status_code == 201, r.text
    return r.json()["id"]


@pytest.fixture
def chain(client):
    """Граф a -> b -> c, у каждого узла по вопросу."""
    gid = mk_graph(client)
    ids = {t: mk_node(client, gid, t) for t in ("A", "B", "C")}
    assert client.post(f"/api/graphs/{gid}/edges", json={"source": ids["A"], "target": ids["B"]}).status_code == 201
    assert client.post(f"/api/graphs/{gid}/edges", json={"source": ids["B"], "target": ids["C"]}).status_code == 201
    qs = {t: mk_q(client, gid, i, text=f"Вопрос {t}?") for t, i in ids.items()}
    return gid, ids, qs


def test_docs_available(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_graph_crud(client):
    gid = mk_graph(client, "Алгоритмы")
    assert client.get(f"/api/graphs/{gid}").json()["title"] == "Алгоритмы"
    lst = client.get("/api/graphs").json()
    assert lst[0]["node_count"] == 0
    r = client.put(f"/api/graphs/{gid}", json={"title": "Новое"})
    assert r.json()["title"] == "Новое"
    assert client.delete(f"/api/graphs/{gid}").status_code == 204
    r = client.get(f"/api/graphs/{gid}")
    assert r.status_code == 404 and "not found" in r.json()["detail"]


def test_validation_error_is_readable(client):
    r = client.post("/api/graphs", json={"title": ""})
    assert r.status_code == 422 and "title" in r.json()["detail"]


def test_node_crud_and_duplicates(client):
    gid = mk_graph(client)
    nid = mk_node(client, gid, "Массивы")
    assert client.post(f"/api/graphs/{gid}/nodes", json={"title": "массивы"}).status_code == 409
    assert client.post(f"/api/graphs/{gid}/nodes", json={"title": "X", "importance": 9}).status_code == 422
    r = client.put(f"/api/graphs/{gid}/nodes/{nid}", json={"title": "Списки", "importance": 5})
    assert r.json()["title"] == "Списки" and r.json()["importance"] == 5
    assert client.delete(f"/api/graphs/{gid}/nodes/{nid}").status_code == 204
    assert client.get(f"/api/graphs/{gid}/nodes").json() == []


def test_delete_node_removes_edges_and_questions(client, chain):
    gid, ids, _ = chain
    client.delete(f"/api/graphs/{gid}/nodes/{ids['B']}")
    g = client.get(f"/api/graphs/{gid}").json()
    assert g["edges"] == [] and len(g["questions"]) == 2


def test_edge_cycle_returns_cycle(client, chain):
    gid, ids, _ = chain
    r = client.post(f"/api/graphs/{gid}/edges", json={"source": ids["C"], "target": ids["A"]})
    assert r.status_code == 409
    body = r.json()
    assert "cycle" in body["detail"]
    assert body["cycle_titles"] == ["C", "A", "B", "C"] and body["cycle"][0] == body["cycle"][-1]


def test_edge_errors(client, chain):
    gid, ids, _ = chain
    assert client.post(f"/api/graphs/{gid}/edges", json={"source": ids["A"], "target": ids["B"]}).status_code == 409
    assert client.post(f"/api/graphs/{gid}/edges", json={"source": ids["A"], "target": "zz"}).status_code == 404
    assert client.post(f"/api/graphs/{gid}/edges", json={"source": ids["A"], "target": ids["A"]}).status_code == 422
    assert client.delete(f"/api/graphs/{gid}/edges/{ids['A']}/{ids['B']}").status_code == 204
    assert client.delete(f"/api/graphs/{gid}/edges/{ids['A']}/{ids['B']}").status_code == 404


def test_question_crud_and_validation(client, chain):
    gid, ids, qs = chain
    r = client.post(f"/api/graphs/{gid}/questions", json={
        "node_id": ids["A"], "type": "multiple_choice", "text": "?", "options": ["1", "2"], "correct_answer": "3"})
    assert r.status_code == 422 and "options" in r.json()["detail"]
    r = client.post(f"/api/graphs/{gid}/questions", json={"node_id": "nope", "type": "self_check",
                                                         "text": "?", "correct_answer": "x"})
    assert r.status_code == 404
    r = client.put(f"/api/graphs/{gid}/questions/{qs['A']}", json={"text": "Новый текст"})
    assert r.json()["text"] == "Новый текст"
    assert client.delete(f"/api/graphs/{gid}/questions/{qs['A']}").status_code == 204
    assert client.delete(f"/api/graphs/{gid}/questions/{qs['A']}").status_code == 404
    assert len(client.get(f"/api/graphs/{gid}/questions", params={"node_id": ids["B"]}).json()) == 1


def test_study_order(client, chain):
    gid, ids, _ = chain
    order = [n["title"] for n in client.get(f"/api/graphs/{gid}/study-order").json()["order"]]
    assert order == ["A", "B", "C"]


def test_mastery_initially_unchecked(client, chain):
    gid, *_ = chain
    m = client.get(f"/api/graphs/{gid}/mastery").json()
    assert len(m) == 3 and all(x["status"] == "unchecked" and x["attempts_count"] == 0 for x in m)


def test_next_question_does_not_leak_answer(client, chain):
    gid, ids, _ = chain
    r = client.get(f"/api/graphs/{gid}/next-question").json()
    assert "correct_answer" not in r["question"] and r["reason"]["text"]
    assert r["node_id"] == ids["A"]          # самый базовый непроверенный узел


def test_next_question_without_questions(client):
    gid = mk_graph(client)
    mk_node(client, gid, "A")
    r = client.get(f"/api/graphs/{gid}/next-question")
    assert r.status_code == 404 and "questions" in r.json()["detail"]


def test_attempt_flow_and_suspicion(client, chain):
    gid, ids, qs = chain
    # верный ответ с высокой уверенностью
    r = client.post("/api/attempts", json={"graph_id": gid, "question_id": qs["A"],
                                           "answer": "Ответ!", "confidence": 5})
    assert r.status_code == 201 and r.json()["correct"] is True
    assert r.json()["node"]["status"] in ("medium", "strong")
    # ошибка в C -> подозрение на B
    r = client.post("/api/attempts", json={"graph_id": gid, "question_id": qs["C"],
                                           "answer": "не то", "confidence": 5})
    assert r.json()["correct"] is False and r.json()["correct_answer"] == "ответ"
    m = {x["node_id"]: x for x in client.get(f"/api/graphs/{gid}/mastery").json()}
    assert m[ids["C"]]["status"] == "weak" and m[ids["B"]]["suspicion"] > 0
    nq = client.get(f"/api/graphs/{gid}/next-question").json()
    assert nq["node_id"] == ids["B"] and nq["reason"]["code"] == "suspicion"
    assert "C" in nq["reason"]["text"]


def test_attempt_validation(client, chain):
    gid, ids, qs = chain
    base = {"graph_id": gid, "question_id": qs["A"], "confidence": 3}
    assert client.post("/api/attempts", json={**base, "confidence": 9}).status_code == 422
    assert client.post("/api/attempts", json=base).status_code == 422                  # нет ответа
    assert client.post("/api/attempts", json={**base, "question_id": "x", "answer": "a"}).status_code == 404


def test_self_check_and_multiple_choice(client):
    gid = mk_graph(client)
    nid = mk_node(client, gid, "N")
    sc = mk_q(client, gid, nid, type="self_check", correct_answer="эталон")
    mc = mk_q(client, gid, nid, type="multiple_choice", options=["да", "нет"], correct_answer="да")
    assert client.get(f"/api/graphs/{gid}/questions/{sc}/answer").json()["correct_answer"] == "эталон"
    assert client.post("/api/attempts", json={"graph_id": gid, "question_id": sc, "known": False,
                                              "confidence": 2}).json()["correct"] is False
    assert client.post("/api/attempts", json={"graph_id": gid, "question_id": sc,
                                              "confidence": 2}).status_code == 422
    assert client.post("/api/attempts", json={"graph_id": gid, "question_id": mc, "answer": "да",
                                              "confidence": 4}).json()["correct"] is True
    assert client.post("/api/attempts", json={"graph_id": gid, "question_id": mc, "answer": "Да ",
                                              "confidence": 4}).json()["correct"] is False  # точное совпадение


def test_no_same_question_twice_in_row(client):
    gid = mk_graph(client)
    nid = mk_node(client, gid, "N")
    q1, q2 = mk_q(client, gid, nid, text="1?"), mk_q(client, gid, nid, text="2?")
    first = client.get(f"/api/graphs/{gid}/next-question").json()["question"]["id"]
    client.post("/api/attempts", json={"graph_id": gid, "question_id": first, "answer": "ответ", "confidence": 3})
    second = client.get(f"/api/graphs/{gid}/next-question").json()["question"]["id"]
    assert second != first and {first, second} == {q1, q2}


def test_gaps_report_and_reset(client, chain):
    gid, ids, qs = chain
    for _ in range(3):
        client.post("/api/attempts", json={"graph_id": gid, "question_id": qs["A"], "answer": "ответ", "confidence": 5})
        client.post("/api/attempts", json={"graph_id": gid, "question_id": qs["B"], "answer": "x", "confidence": 5})
    rep = client.get(f"/api/graphs/{gid}/gaps").json()
    assert [n["title"] for n in rep["weak"]] == ["B"]
    assert [n["title"] for n in rep["root_gaps"]] == ["B"]
    assert [n["title"] for n in rep["unchecked"]] == ["C"]
    assert rep["progress"] == {"mastered": 1, "total": 3, "percent": 33}
    assert len(client.get(f"/api/graphs/{gid}/attempts").json()) == 6
    assert client.delete(f"/api/graphs/{gid}/attempts").status_code == 204
    assert client.get(f"/api/graphs/{gid}/gaps").json()["weak"] == []


def test_delete_graph_removes_attempts(client, chain, tmp_path):
    gid, ids, qs = chain
    client.post("/api/attempts", json={"graph_id": gid, "question_id": qs["A"], "answer": "ответ", "confidence": 3})
    client.delete(f"/api/graphs/{gid}")
    assert not list((tmp_path / "attempts").glob("*.json"))


def test_unsafe_graph_id(client):
    assert client.get("/api/graphs/..%2Fevil").status_code in (400, 404)


MD = """# Веб
## HTTP
Протокол.
Q: Что означает код 404?
A: не найдено
## API
requires: HTTP, Сервер
Q(self): Что такое API?
A: интерфейс
"""


def test_import_asks_about_missing_then_creates(client):
    r = client.post("/api/graphs/new/import", json={"markdown": MD})
    assert r.status_code == 201
    body = r.json()
    assert body["saved"] is False and body["missing"] == ["Сервер"]
    assert client.get("/api/graphs").json() == []                       # ничего не сохранено

    r = client.post("/api/graphs/new/import", json={"markdown": MD, "missing": "create"})
    gid = r.json()["graph_id"]
    g = client.get(f"/api/graphs/{gid}").json()
    assert {n["title"] for n in g["nodes"]} == {"HTTP", "API", "Сервер"} and len(g["edges"]) == 2

    r = client.post("/api/graphs/new/import", json={"markdown": MD, "missing": "skip"})
    assert r.json()["saved"] is True and r.json()["warnings"]


def test_import_cycle_error(client):
    r = client.post("/api/graphs/new/import", json={"markdown": "## A\nrequires: B\n## B\nrequires: A\n"})
    assert r.status_code == 422 and "Cycle" in r.json()["detail"] and r.json()["cycle"]


def test_import_into_existing_replaces_content(client, chain):
    gid, _, qs = chain
    client.post("/api/attempts", json={"graph_id": gid, "question_id": qs["A"], "answer": "ответ", "confidence": 3})
    r = client.post(f"/api/graphs/{gid}/import", json={"markdown": MD, "missing": "create"})
    assert r.json()["graph_id"] == gid
    g = client.get(f"/api/graphs/{gid}").json()
    assert {n["title"] for n in g["nodes"]} == {"HTTP", "API", "Сервер"}
    assert client.get(f"/api/graphs/{gid}/attempts").json() == []
    assert client.post("/api/graphs/nonexistent/import", json={"markdown": MD}).status_code == 404


def test_export_md_and_json(client, chain):
    gid, ids, _ = chain
    md = client.get(f"/api/graphs/{gid}/export").text
    assert "## B" in md and "requires: A" in md and md.startswith("# Тест")
    data = client.get(f"/api/graphs/{gid}/export", params={"format": "json"}).json()
    assert data["id"] == gid and len(data["nodes"]) == 3
    assert client.get(f"/api/graphs/{gid}/export", params={"format": "xml"}).status_code == 422
