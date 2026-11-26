"""Режим обучения: mastery, следующий вопрос, ответы, отчёт о пробелах.
Склеивает хранилище и чистые алгоритмы из app/algorithms."""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from app.algorithms.answer_check import check_multiple_choice, check_short_answer
from app.algorithms.gaps import build_gap_report
from app.algorithms.graph_utils import CycleError
from app.algorithms.mastery import compute_mastery_states
from app.algorithms.priority import compute_priorities, pick_next_question, reason_code
from app.algorithms.propagation import compute_suspicion
from app.algorithms.toposort import kahn_order
from app.algorithms.types import AttemptData, NodeInfo
from app.models import Attempt, ConceptGraph, Question, QuestionType
from app.models.domain import utcnow
from app.repositories.base import AttemptRepository, GraphRepository
from app.services.errors import ConflictError, InvalidDataError, NotFoundError


def _to_data(a: Attempt) -> AttemptData:
    return AttemptData(a.node_id, a.question_id, a.correct, a.confidence, a.timestamp)


class StudyService:
    def __init__(self, graphs: GraphRepository, attempts: AttemptRepository) -> None:
        self.graphs = graphs
        self.attempts = attempts

    # ---------- вспомогательное ----------
    def _graph(self, graph_id: str) -> ConceptGraph:
        graph = self.graphs.get(graph_id)
        if graph is None:
            raise NotFoundError(f"Граф «{graph_id}» не найден")
        return graph

    def _analyze(self, graph: ConceptGraph, now: datetime | None = None):
        """Загрузить попытки и посчитать mastery и подозрение для всех узлов."""
        now = now or utcnow()
        ids = [n.id for n in graph.nodes]
        edges = [(e.source, e.target) for e in graph.edges]
        attempts = self.attempts.list_attempts_by_graph(graph.id)
        data = [_to_data(a) for a in attempts]
        states = compute_mastery_states(ids, edges, data, now)
        suspicion = compute_suspicion(ids, edges, data, now)
        return ids, edges, attempts, states, suspicion

    # ---------- порядок изучения ----------
    def study_order(self, graph_id: str) -> list[dict[str, Any]]:
        graph = self._graph(graph_id)
        try:
            order = kahn_order([n.id for n in graph.nodes], [(e.source, e.target) for e in graph.edges])
        except CycleError as e:
            raise ConflictError(str(e), cycle=e.cycle) from e
        by_id = {n.id: n for n in graph.nodes}
        return [{"id": i, "title": by_id[i].title, "importance": by_id[i].importance} for i in order]

    # ---------- mastery ----------
    def mastery(self, graph_id: str, now: datetime | None = None) -> list[dict[str, Any]]:
        graph = self._graph(graph_id)
        _, _, _, states, suspicion = self._analyze(graph, now)
        return [{
            "node_id": n.id,
            "mastery": round(states[n.id].mastery, 4),
            "status": states[n.id].status,
            "attempts_count": states[n.id].attempts_count,
            "suspicion": round(suspicion[n.id].value, 4),
        } for n in graph.nodes]

    # ---------- следующий вопрос ----------
    def next_question(self, graph_id: str, only_node_id: str | None = None,
                      now: datetime | None = None) -> dict[str, Any]:
        graph = self._graph(graph_id)
        if not graph.questions:
            raise NotFoundError("В графе пока нет вопросов — добавьте их к узлам")
        ids, edges, attempts, states, suspicion = self._analyze(graph, now)
        node_infos = [NodeInfo(n.id, n.importance) for n in graph.nodes]
        priorities = compute_priorities(node_infos, edges, states, suspicion)

        questions_by_node: dict[str, list[str]] = {}
        for q in graph.questions:
            if only_node_id is None or q.node_id == only_node_id:
                questions_by_node.setdefault(q.node_id, []).append(q.id)
        if only_node_id is not None and only_node_id not in questions_by_node:
            raise NotFoundError("У выбранного узла нет вопросов")

        asked = Counter(a.question_id for a in attempts)
        last_question_id = attempts[-1].question_id if attempts else None
        picked = pick_next_question(priorities, questions_by_node, asked, last_question_id)
        if picked is None:  # недостижимо при непустых вопросах, но на всякий случай
            raise NotFoundError("Нет подходящих вопросов")

        by_id = {n.id: n for n in graph.nodes}
        question = next(q for q in graph.questions if q.id == picked.question_id)
        state = states[picked.node_id]
        code = "chosen_by_user" if only_node_id else reason_code(picked.priority, state)
        culprit = by_id.get(picked.priority.culprit_id) if picked.priority.culprit_id else None
        node = by_id[picked.node_id]
        return {
            "node_id": node.id,
            "node_title": node.title,
            "question": public_question(question),
            "reason": {
                "code": code,
                "text": _reason_text(code, node.title, culprit.title if culprit else None, state.mastery),
                "related_node_id": culprit.id if culprit else None,
                "priority": round(picked.priority.priority, 4),
            },
        }

    def question_answer(self, graph_id: str, question_id: str) -> dict[str, Any]:
        """Эталонный ответ (для кнопки «показать ответ» в self_check)."""
        graph = self._graph(graph_id)
        q = next((q for q in graph.questions if q.id == question_id), None)
        if q is None:
            raise NotFoundError(f"Вопрос «{question_id}» не найден")
        return {"question_id": q.id, "correct_answer": q.correct_answer}

    # ---------- ответ ----------
    def submit_attempt(self, graph_id: str, question_id: str, confidence: int,
                       answer: str | None, known: bool | None) -> dict[str, Any]:
        graph = self._graph(graph_id)
        question = next((q for q in graph.questions if q.id == question_id), None)
        if question is None:
            raise NotFoundError(f"Вопрос «{question_id}» не найден в графе")
        correct = evaluate_answer(question, answer, known)
        attempt = Attempt(graph_id=graph_id, question_id=question.id, node_id=question.node_id,
                          correct=correct, confidence=confidence)
        self.attempts.save(attempt)
        state = next(m for m in self.mastery(graph_id) if m["node_id"] == question.node_id)
        return {
            "attempt": attempt.model_dump(mode="json"),
            "correct": correct,
            "correct_answer": question.correct_answer,
            "node": state,
        }

    def list_attempts(self, graph_id: str) -> list[Attempt]:
        self._graph(graph_id)
        return self.attempts.list_attempts_by_graph(graph_id)

    def reset_progress(self, graph_id: str) -> int:
        self._graph(graph_id)
        return self.attempts.delete_by_graph(graph_id)

    # ---------- отчёт ----------
    def gaps(self, graph_id: str, now: datetime | None = None) -> dict[str, Any]:
        graph = self._graph(graph_id)
        ids, edges, _, states, _ = self._analyze(graph, now)
        report = build_gap_report(ids, edges, states)
        by_id = {n.id: n for n in graph.nodes}

        def ref(i: str) -> dict[str, Any]:
            return {"id": i, "title": by_id[i].title,
                    "mastery": round(states[i].mastery, 4), "status": states[i].status}

        total = report.total_count
        return {
            "weak": [ref(i) for i in report.weak],
            "unchecked": [ref(i) for i in report.unchecked],
            "root_gaps": [ref(i) for i in report.root_gaps],
            "review_order": [ref(i) for i in report.review_order],
            "progress": {
                "mastered": report.mastered_count,
                "total": total,
                "percent": round(100 * report.mastered_count / total) if total else 0,
            },
        }


def public_question(q: Question) -> dict[str, Any]:
    """Вопрос без правильного ответа и ключевых слов — их показываем только после ответа."""
    return {"id": q.id, "node_id": q.node_id, "type": q.type.value, "text": q.text,
            "options": q.options}


def evaluate_answer(q: Question, answer: str | None, known: bool | None) -> bool:
    if q.type == QuestionType.SELF_CHECK:
        if known is None:
            raise InvalidDataError("Для вопроса «сам проверь» нужно указать known: знал или не знал")
        return known
    if answer is None or not answer.strip():
        raise InvalidDataError("Нужно указать ответ")
    if q.type == QuestionType.MULTIPLE_CHOICE:
        return check_multiple_choice(answer, q.correct_answer)
    return check_short_answer(answer, q.correct_answer, q.keywords)


def _reason_text(code: str, title: str, culprit_title: str | None, mastery: float) -> str:
    if code == "suspicion" and culprit_title:
        return f"Ты ошибся в узле «{culprit_title}», поэтому проверяем его основу — «{title}»."
    if code == "unchecked":
        return f"Узел «{title}» ещё не проверялся, а от таких узлов зависит много понятий."
    if code == "weak":
        return f"Знание узла «{title}» слабое ({round(mastery * 100)}%) — закрепляем."
    if code == "chosen_by_user":
        return f"Ты выбрал узел «{title}» для проверки."
    return f"Узел «{title}» уже освоен, но проверим его ещё раз, чтобы не забыть."
