"""Бизнес-логика графов: CRUD узлов, рёбер и вопросов.
Работает только через интерфейсы репозиториев."""
from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from app.algorithms.cycles import cycle_created_by_edge
from app.models import ConceptGraph, Edge, Node, Question
from app.parsers.markdown_exporter import export_markdown
from app.parsers.markdown_parser import MarkdownParseError, parse_markdown
from app.repositories.base import AttemptRepository, GraphRepository
from app.services.errors import ConflictError, InvalidDataError, NotFoundError


def validation_message(err: ValidationError) -> str:
    """Короткий читаемый текст из ошибки Pydantic."""
    parts = []
    for e in err.errors():
        loc = ".".join(str(x) for x in e["loc"])
        msg = e["msg"].removeprefix("Value error, ")
        parts.append(f"{loc}: {msg}" if loc else msg)
    return "; ".join(parts)


def _build(model, data: dict[str, Any]):
    """Создать/проверить модель, превращая ошибку Pydantic в понятную InvalidDataError."""
    try:
        return model.model_validate(data)
    except ValidationError as e:
        raise InvalidDataError(validation_message(e)) from e


class GraphService:
    def __init__(self, graphs: GraphRepository, attempts: AttemptRepository) -> None:
        self.graphs = graphs
        self.attempts = attempts

    # ---------- графы ----------
    def list_graphs(self) -> list[ConceptGraph]:
        return self.graphs.list()

    def get_graph(self, graph_id: str) -> ConceptGraph:
        graph = self.graphs.get(graph_id)
        if graph is None:
            raise NotFoundError(f"Граф «{graph_id}» не найден")
        return graph

    def create_graph(self, title: str, description: str = "") -> ConceptGraph:
        graph = _build(ConceptGraph, {"title": title.strip(), "description": description})
        self.graphs.save(graph)
        return graph

    def update_graph(self, graph_id: str, changes: dict[str, Any]) -> ConceptGraph:
        graph = self.get_graph(graph_id)
        data = graph.model_dump()
        data.update({k: v for k, v in changes.items() if k in ("title", "description")})
        updated = _build(ConceptGraph, data)
        self.graphs.save(updated)
        return updated

    def delete_graph(self, graph_id: str) -> None:
        self.get_graph(graph_id)
        self.graphs.delete(graph_id)
        self.attempts.delete_by_graph(graph_id)

    def save_graph(self, graph: ConceptGraph) -> None:
        """Сохранить готовый граф (используется импортом)."""
        self.graphs.save(graph)

    # ---------- узлы ----------
    @staticmethod
    def _find_node(graph: ConceptGraph, node_id: str) -> Node:
        for n in graph.nodes:
            if n.id == node_id:
                return n
        raise NotFoundError(f"Узел «{node_id}» не найден в графе")

    def add_node(self, graph_id: str, data: dict[str, Any]) -> Node:
        graph = self.get_graph(graph_id)
        node = _build(Node, {**data, "title": str(data.get("title", "")).strip()})
        if any(n.title.casefold() == node.title.casefold() for n in graph.nodes):
            raise ConflictError(f"Узел «{node.title}» уже есть в графе")
        graph.nodes.append(node)
        self.graphs.save(graph)
        return node

    def update_node(self, graph_id: str, node_id: str, changes: dict[str, Any]) -> Node:
        graph = self.get_graph(graph_id)
        old = self._find_node(graph, node_id)
        new = _build(Node, {**old.model_dump(), **changes, "id": old.id})
        if any(n.id != node_id and n.title.casefold() == new.title.casefold() for n in graph.nodes):
            raise ConflictError(f"Узел «{new.title}» уже есть в графе")
        graph.nodes[graph.nodes.index(old)] = new
        self.graphs.save(graph)
        return new

    def delete_node(self, graph_id: str, node_id: str) -> None:
        """Удаляем узел вместе с его рёбрами и вопросами. Старые попытки остаются
        в истории, но алгоритмы игнорируют попытки по несуществующим узлам."""
        graph = self.get_graph(graph_id)
        node = self._find_node(graph, node_id)
        graph.nodes.remove(node)
        graph.edges = [e for e in graph.edges if node_id not in (e.source, e.target)]
        graph.questions = [q for q in graph.questions if q.node_id != node_id]
        self.graphs.save(graph)

    # ---------- рёбра ----------
    def add_edge(self, graph_id: str, source: str, target: str) -> Edge:
        graph = self.get_graph(graph_id)
        titles = {n.id: n.title for n in graph.nodes}
        for node_id in (source, target):
            if node_id not in titles:
                raise NotFoundError(f"Узел «{node_id}» не найден в графе")
        edge = _build(Edge, {"source": source, "target": target})
        if any(e.source == source and e.target == target for e in graph.edges):
            raise ConflictError("Такая связь уже есть")
        pairs = [(e.source, e.target) for e in graph.edges]
        cycle = cycle_created_by_edge(list(titles), pairs, (source, target))
        if cycle:
            names = [titles[i] for i in cycle]
            raise ConflictError(
                "Нельзя добавить связь: получился бы цикл " + " → ".join(names),
                cycle=cycle, cycle_titles=names,
            )
        graph.edges.append(edge)
        self.graphs.save(graph)
        return edge

    def delete_edge(self, graph_id: str, source: str, target: str) -> None:
        graph = self.get_graph(graph_id)
        remaining = [e for e in graph.edges if not (e.source == source and e.target == target)]
        if len(remaining) == len(graph.edges):
            raise NotFoundError("Такой связи нет")
        graph.edges = remaining
        self.graphs.save(graph)

    # ---------- вопросы ----------
    def add_question(self, graph_id: str, data: dict[str, Any]) -> Question:
        graph = self.get_graph(graph_id)
        self._find_node(graph, str(data.get("node_id", "")))
        question = _build(Question, data)
        graph.questions.append(question)
        self.graphs.save(graph)
        return question

    def update_question(self, graph_id: str, question_id: str, changes: dict[str, Any]) -> Question:
        graph = self.get_graph(graph_id)
        old = next((q for q in graph.questions if q.id == question_id), None)
        if old is None:
            raise NotFoundError(f"Вопрос «{question_id}» не найден")
        self._find_node(graph, changes.get("node_id", old.node_id))
        new = _build(Question, {**old.model_dump(), **changes, "id": old.id})
        graph.questions[graph.questions.index(old)] = new
        self.graphs.save(graph)
        return new

    def delete_question(self, graph_id: str, question_id: str) -> None:
        graph = self.get_graph(graph_id)
        remaining = [q for q in graph.questions if q.id != question_id]
        if len(remaining) == len(graph.questions):
            raise NotFoundError(f"Вопрос «{question_id}» не найден")
        graph.questions = remaining
        self.graphs.save(graph)

    # ---------- импорт / экспорт ----------
    def import_markdown(self, graph_id: str | None, markdown: str, title: str | None = None,
                        missing: str = "ask") -> dict[str, Any]:
        """Импорт Markdown-конспекта: новый граф (graph_id=None) или замена содержимого
        существующего. При missing='ask' и ненайденных requires ничего не сохраняется:
        клиент получает список понятий и предложение создать их."""
        existing = self.get_graph(graph_id) if graph_id else None
        try:
            result = parse_markdown(markdown, "create" if missing == "create" else "skip", title)
        except MarkdownParseError as e:
            extra = {"cycle": e.cycle} if e.cycle else {}
            raise InvalidDataError(str(e), **extra) from e
        if result.missing and missing == "ask":
            return {"saved": False, "graph_id": None, "missing": result.missing,
                    "warnings": result.warnings}
        graph = result.graph
        if existing is not None:
            existing.nodes, existing.edges, existing.questions = graph.nodes, graph.edges, graph.questions
            if title:
                existing.title = title
            graph = existing
            self.attempts.delete_by_graph(graph.id)   # id узлов поменялись — старые попытки не нужны
        self.graphs.save(graph)
        return {"saved": True, "graph_id": graph.id, "missing": result.missing,
                "warnings": result.warnings}

    def export_markdown(self, graph_id: str) -> str:
        return export_markdown(self.get_graph(graph_id))
