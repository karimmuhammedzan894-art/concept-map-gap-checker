"""Объяснение конспекта и понятий (локальный режим, без интернета и без ИИ).

Все функции чистые: на входе простые структуры, на выходе словари, которые можно сразу
отдать в JSON. Хранилища и FastAPI здесь нет.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from app.algorithms.graph_utils import build_adjacency, count_descendants
from app.algorithms.toposort import kahn_order
from app.algorithms.types import AttemptData, MasteryState

KEY_CONCEPTS_LIMIT = 3          # сколько «ключевых» понятий показываем


@dataclass(frozen=True)
class Concept:
    id: str
    title: str
    description: str
    importance: int


@dataclass(frozen=True)
class QuestionRef:
    id: str
    node_id: str
    text: str
    answer: str


def _ref(concept: Concept, state: MasteryState) -> dict:
    """Короткая ссылка на понятие со статусом (для цветных меток в интерфейсе)."""
    return {
        "id": concept.id,
        "title": concept.title,
        "status": state.status,
        "mastery": round(state.mastery, 4) if state.attempts_count else None,
    }


def longest_chain(order: Sequence[str], parents: Mapping[str, Sequence[str]]) -> list[str]:
    """Самая длинная цепочка зависимостей A -> B -> C ... (по числу понятий).

    Динамическое программирование по топологическому порядку:
      best[v] = 1 + max(best[p] для всех пререквизитов p узла v)   (или 1, если их нет).
    Порядок Кана гарантирует, что к моменту обработки v все его пререквизиты уже посчитаны,
    поэтому каждое ребро просматривается один раз. Вместе с best храним prev[v] — какой
    пререквизит дал максимум, — чтобы потом восстановить саму цепочку обходом назад.
    Сложность O(V + E).
    """
    best: dict[str, int] = {}
    prev: dict[str, str | None] = {}
    for v in order:
        best[v], prev[v] = 1, None
        for p in parents[v]:
            if best[p] + 1 > best[v]:
                best[v], prev[v] = best[p] + 1, p
    if not order:
        return []
    end: str | None = max(order, key=lambda v: best[v])   # при равенстве — первый по порядку
    chain: list[str] = []
    while end is not None:
        chain.append(end)
        end = prev[end]
    return chain[::-1]


def _next_step(state: MasteryState, prereqs: list[dict], unlocks: list[dict],
               has_questions: bool, has_weak_spots: bool) -> str:
    """Одно предложение: что делать дальше. Сначала основы (корневая причина), потом само понятие."""
    weak = [p for p in prereqs if p["status"] == "weak"]
    if weak:
        worst = min(weak, key=lambda p: p["mastery"])
        return f"Fix '{worst['title']}' first: it is a weak prerequisite."
    unchecked = [p for p in prereqs if p["status"] == "unchecked"]
    if unchecked:
        return f"Check '{unchecked[0]['title']}' first."
    if not has_questions:
        return "Add a question so this concept can be checked."
    if state.status == "unchecked":
        return "Take a quiz on this concept."
    if state.status == "weak":
        return "Review the answers you missed, then try again." if has_weak_spots else "Review it, then try again."
    if state.status == "medium":
        return "Answer a few more questions to lock it in."
    ahead = [u for u in unlocks if u["status"] != "strong"]
    if ahead:
        return f"Mastered. Move on to '{ahead[0]['title']}'."
    return "Mastered. Nothing more to do here."


def explain_node(
    node_id: str,
    concepts: Sequence[Concept],
    edges: Iterable[tuple[str, str]],
    states: Mapping[str, MasteryState],
    questions: Sequence[QuestionRef],
    attempts: Iterable[AttemptData],
) -> dict:
    """Объяснение одного понятия: What it is / Why it matters / Learn first / Unlocks /
    Your weak spots / Next step."""
    by_id = {c.id: c for c in concepts}
    ids = list(by_id)
    children, parents = build_adjacency(ids, edges)
    descendants = count_descendants(children)                 # обход в глубину из каждого узла
    c = by_id[node_id]

    dependents, others = descendants[node_id], len(ids) - 1
    if dependents:
        why = f"Importance {c.importance}/5. {dependents} of {others} other concepts build on it."
    else:
        why = f"Importance {c.importance}/5. Nothing else depends on it."

    learn_first = [_ref(by_id[p], states[p]) for p in parents[node_id]]
    unlocks = [_ref(by_id[ch], states[ch]) for ch in children[node_id]]

    # Слабые места: вопросы этого понятия, где ПОСЛЕДНИЙ ответ был неверным.
    last: dict[str, AttemptData] = {}
    for a in attempts:
        if a.node_id == node_id and (a.question_id not in last or a.timestamp > last[a.question_id].timestamp):
            last[a.question_id] = a
    own = [q for q in questions if q.node_id == node_id]
    missed = sorted((q for q in own if q.id in last and not last[q.id].correct),
                    key=lambda q: last[q.id].timestamp, reverse=True)
    weak_spots = [{"question_id": q.id, "question": q.text, "answer": q.answer} for q in missed]

    return {
        "node": _ref(c, states[node_id]),
        "what": c.description.strip() or "No description yet.",
        "why": {"importance": c.importance, "dependents": dependents, "text": why},
        "learn_first": learn_first,
        "unlocks": unlocks,
        "weak_spots": weak_spots,
        "next_step": _next_step(states[node_id], learn_first, unlocks, bool(own), bool(weak_spots)),
    }


def explain_graph(
    concepts: Sequence[Concept],
    edges: Iterable[tuple[str, str]],
    states: Mapping[str, MasteryState],
    question_counts: Mapping[str, int],
) -> dict:
    """Объяснение всего конспекта. Бросает CycleError, если в графе цикл."""
    edges = list(edges)
    by_id = {c.id: c for c in concepts}
    ids = list(by_id)
    children, parents = build_adjacency(ids, edges)
    order = kahn_order(ids, edges)
    descendants = count_descendants(children)
    position = {v: i for i, v in enumerate(order)}

    ref = lambda i: _ref(by_id[i], states[i])                  # noqa: E731

    roots = [ref(i) for i in order if not parents[i]]
    key = sorted((i for i in ids if descendants[i] > 0),
                 key=lambda i: (-descendants[i], -by_id[i].importance, position[i]))[:KEY_CONCEPTS_LIMIT]
    key_concepts = [{**ref(i), "dependents": descendants[i]} for i in key]
    chain = [ref(i) for i in longest_chain(order, parents)]

    study_order = []
    for n, i in enumerate(order, start=1):
        if parents[i]:
            line = "Needs " + ", ".join(by_id[p].title for p in parents[i]) + "."
        else:
            line = "Start here, no prerequisites."
        if children[i]:
            line += f" Unlocks {len(children[i])}."
        study_order.append({**ref(i), "position": n, "line": line})

    def warn(kind: str, text: str, items: list[str]) -> list[dict]:
        return [{"kind": kind, "text": text, "concepts": [ref(i) for i in items]}] if items else []

    warnings = (
        warn("no_description", "No description", [i for i in order if not by_id[i].description.strip()])
        + warn("no_questions", "No questions", [i for i in order if not question_counts.get(i)])
        + warn("isolated", "Not linked to anything", [i for i in order if not parents[i] and not children[i]])
    )
    return {
        "concept_count": len(ids),
        "link_count": len(edges),
        "roots": roots,
        "key_concepts": key_concepts,
        "longest_chain": chain,
        "study_order": study_order,
        "warnings": warnings,
        "mastered": sum(1 for i in ids if states[i].status == "strong"),
    }
