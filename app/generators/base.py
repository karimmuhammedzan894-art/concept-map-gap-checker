"""Место для будущей генерации графа нейросетью (LLM).

Чтобы подключить LLM, нужно написать класс с методом generate(), который по тексту
возвращает ConceptGraph (узлы, рёбра, вопросы), и вернуть его из get_graph_generator()
в app/dependencies.py. Остальной код менять не придётся.
"""
from __future__ import annotations

from typing import Protocol

from app.models import ConceptGraph


class GraphGenerator(Protocol):
    def generate(self, source_text: str, title: str | None = None) -> ConceptGraph:
        """Построить граф понятий по теме, конспекту или структуре проекта."""


class NotConfiguredGenerator:
    """Заглушка: генерация через нейросеть пока не подключена."""

    def generate(self, source_text: str, title: str | None = None) -> ConceptGraph:
        raise NotImplementedError("Генерация графа нейросетью пока не подключена")
