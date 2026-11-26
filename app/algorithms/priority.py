"""Приоритет узлов и выбор следующего вопроса (очередь с приоритетом, heapq)."""
from __future__ import annotations

import heapq
from collections.abc import Iterable, Mapping, Sequence

from app import constants
from app.algorithms.graph_utils import build_adjacency, count_descendants
from app.algorithms.types import (
    MasteryState, NextQuestion, NodeInfo, NodePriority, SuspicionInfo,
)


def importance_score(importance: int, descendants: int, total_nodes: int) -> float:
    """Важность узла: собственный вес importance (1..5, нормируем до 0..1),
    умноженный на (1 + доля узлов, зависящих от него). Фундамент важнее листьев."""
    ratio = descendants / (total_nodes - 1) if total_nodes > 1 else 0.0
    return (importance / 5.0) * (1.0 + constants.DESCENDANTS_WEIGHT * ratio)


def uncertainty_bonus(attempts_count: int) -> float:
    """Чем меньше попыток, тем мы менее уверены в оценке и тем выше бонус."""
    return constants.UNCERTAINTY_MAX / (1 + attempts_count)


def compute_priorities(
    nodes: Sequence[NodeInfo],
    edges: Iterable[tuple[str, str]],
    states: Mapping[str, MasteryState],
    suspicion: Mapping[str, SuspicionInfo],
) -> dict[str, NodePriority]:
    """priority = (1 - mastery) * importance_score + uncertainty_bonus + suspicion_bonus"""
    ids = [n.id for n in nodes]
    children, _ = build_adjacency(ids, edges)
    descendants = count_descendants(children)       # DFS из каждого узла
    result: dict[str, NodePriority] = {}
    for n in nodes:
        st = states[n.id]
        imp = importance_score(n.importance, descendants[n.id], len(ids))
        weakness = (1.0 - st.mastery) * imp
        unc = uncertainty_bonus(st.attempts_count)
        sus = suspicion[n.id] if n.id in suspicion else SuspicionInfo(0.0, None)
        result[n.id] = NodePriority(
            n.id, weakness + unc + sus.value, weakness, imp, unc, sus.value, sus.culprit_id
        )
    return result


def pick_next_question(
    priorities: Mapping[str, NodePriority],
    questions_by_node: Mapping[str, Sequence[str]],
    asked_counts: Mapping[str, int] | None = None,
    last_question_id: str | None = None,
) -> NextQuestion | None:
    """Выбрать узел с максимальным приоритетом и вопрос в нём.

    Узлы кладём в кучу heapq (min-heap), поэтому приоритет берём со знаком минус;
    второй элемент кортежа — порядковый номер, он делает порядок при равенстве стабильным.
    Не задаём один и тот же вопрос подряд, если у узла есть другие. Если у узла единственный
    вопрос и он был только что — откладываем узел и берём следующий; к нему вернёмся,
    только если больше ничего нет.
    Сложность: O(V log V) на построение кучи + O(log V) на извлечение.
    """
    asked_counts = asked_counts or {}
    heap = [(-p.priority, i, node_id) for i, (node_id, p) in enumerate(priorities.items())
            if questions_by_node.get(node_id)]
    heapq.heapify(heap)

    fallback: NextQuestion | None = None
    while heap:
        _, _, node_id = heapq.heappop(heap)
        qs = list(questions_by_node[node_id])
        candidates = [q for q in qs if q != last_question_id]
        if not candidates:                              # единственный вопрос только что был задан
            if fallback is None:
                fallback = NextQuestion(node_id, qs[0], priorities[node_id])
            continue
        # среди кандидатов — тот, который задавали реже всего (при равенстве — первый)
        chosen = min(candidates, key=lambda q: asked_counts.get(q, 0))
        return NextQuestion(node_id, chosen, priorities[node_id])
    return fallback


def reason_code(priority: NodePriority, state: MasteryState) -> str:
    """Почему выбран узел: 'suspicion' (проверяем основу после чужой ошибки),
    'unchecked' (ещё не проверялся), 'weak' (слабое знание), 'refresh' (закрепление)."""
    if priority.culprit_id and priority.suspicion_bonus > 0:   # самая информативная причина
        return "suspicion"
    if state.status == "unchecked":
        return "unchecked"
    if state.status == "weak":
        return "weak"
    return "refresh"
