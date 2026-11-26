"""Абстрактные интерфейсы хранилища (паттерн «репозиторий»).

Сервисы и API зависят ТОЛЬКО от этих интерфейсов. Благодаря typing.Protocol
любая реализация (JSON, SQL…) подходит, если у неё есть нужные методы —
наследоваться от интерфейса не обязательно.
"""
from __future__ import annotations

from typing import Protocol

from app.models import Attempt, ConceptGraph


class GraphRepository(Protocol):
    def get(self, graph_id: str) -> ConceptGraph | None:
        """Вернуть граф или None, если такого нет."""

    def list(self) -> list[ConceptGraph]:
        """Все графы (новые первыми)."""

    def save(self, graph: ConceptGraph) -> None:
        """Создать или полностью перезаписать граф."""

    def delete(self, graph_id: str) -> bool:
        """Удалить граф. True, если он существовал."""


class AttemptRepository(Protocol):
    def get(self, attempt_id: str) -> Attempt | None:
        ...

    def save(self, attempt: Attempt) -> None:
        """Добавить попытку (или обновить, если id уже есть)."""

    def list_attempts_by_graph(self, graph_id: str) -> list[Attempt]:
        """Все попытки по графу в хронологическом порядке."""

    def delete_by_graph(self, graph_id: str) -> int:
        """Удалить все попытки графа, вернуть их количество."""
