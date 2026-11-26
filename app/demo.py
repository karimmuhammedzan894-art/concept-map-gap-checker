"""Демо-данные: Markdown-файлы из data/demo/ превращаются в графы с постоянными id."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.models import ConceptGraph
from app.parsers.markdown_parser import parse_markdown
from app.repositories.base import AttemptRepository, GraphRepository

# имя файла -> постоянный id графа
DEMO_FILES = {"algorithms.md": "demo-algorithms", "website.md": "demo-website"}


def load_demo_graph(demo_dir: Path, filename: str) -> ConceptGraph:
    text = (demo_dir / filename).read_text(encoding="utf-8")
    result = parse_markdown(text)
    graph = result.graph
    graph.id = DEMO_FILES[filename]
    graph.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return graph


def reset_demo(demo_dir: Path, graphs: GraphRepository, attempts: AttemptRepository) -> list[str]:
    """Перезаписать демо-графы эталонными и стереть по ним прогресс.
    Остальные графы пользователя не затрагиваются."""
    ids = []
    for filename in DEMO_FILES:
        graph = load_demo_graph(demo_dir, filename)
        graphs.save(graph)
        attempts.delete_by_graph(graph.id)
        ids.append(graph.id)
    return ids


def seed_if_empty(demo_dir: Path, graphs: GraphRepository, attempts: AttemptRepository) -> bool:
    """При первом запуске (графов нет совсем) создать демо. True, если создали."""
    if graphs.list():
        return False
    reset_demo(demo_dir, graphs, attempts)
    return True
