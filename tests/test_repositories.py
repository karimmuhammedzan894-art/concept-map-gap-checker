import os

import pytest

from app.models import Attempt
from app.repositories.json_repo import (
    JsonAttemptRepository, JsonGraphRepository, StorageError, atomic_write_text,
)


def test_graph_roundtrip(tmp_path, sample_graph):
    repo = JsonGraphRepository(tmp_path)
    assert repo.get(sample_graph.id) is None
    repo.save(sample_graph)
    loaded = repo.get(sample_graph.id)
    assert loaded == sample_graph
    assert [g.id for g in repo.list()] == [sample_graph.id]


def test_graph_save_overwrites_and_delete(tmp_path, sample_graph):
    repo = JsonGraphRepository(tmp_path)
    repo.save(sample_graph)
    sample_graph.title = "Новое имя"
    repo.save(sample_graph)
    assert repo.get(sample_graph.id).title == "Новое имя"
    assert repo.delete(sample_graph.id) is True
    assert repo.delete(sample_graph.id) is False
    assert repo.list() == []


def test_no_tmp_files_left(tmp_path, sample_graph):
    JsonGraphRepository(tmp_path).save(sample_graph)
    assert not list((tmp_path / "graphs").glob("*.tmp"))


def test_atomic_write_keeps_old_file_on_failure(tmp_path, monkeypatch):
    target = tmp_path / "f.json"
    atomic_write_text(target, "старое")

    def boom(*a, **k):
        raise OSError("сбой")
    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        atomic_write_text(target, "новое")
    assert target.read_text(encoding="utf-8") == "старое"
    assert not list(tmp_path.glob("*.tmp"))


def test_unsafe_id_rejected(tmp_path):
    with pytest.raises(StorageError):
        JsonGraphRepository(tmp_path).get("../evil")


def test_corrupt_file_gives_clear_error(tmp_path):
    (tmp_path / "graphs").mkdir()
    (tmp_path / "graphs" / "bad.json").write_text("{не json", encoding="utf-8")
    with pytest.raises(StorageError):
        JsonGraphRepository(tmp_path).get("bad")


def test_attempts(tmp_path):
    repo = JsonAttemptRepository(tmp_path)
    assert repo.list_attempts_by_graph("g1") == []
    a1 = Attempt(graph_id="g1", question_id="q", node_id="n", correct=True, confidence=4)
    a2 = Attempt(graph_id="g1", question_id="q", node_id="n", correct=False, confidence=5)
    other = Attempt(graph_id="g2", question_id="q", node_id="n", correct=True, confidence=1)
    for a in (a1, a2, other):
        repo.save(a)
    assert [a.id for a in repo.list_attempts_by_graph("g1")] == [a1.id, a2.id]
    assert repo.get(other.id) == other
    assert repo.delete_by_graph("g1") == 2
    assert repo.list_attempts_by_graph("g1") == []
    assert len(repo.list_attempts_by_graph("g2")) == 1
