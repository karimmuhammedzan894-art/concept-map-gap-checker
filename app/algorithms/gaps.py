"""Отчёт о пробелах."""
from __future__ import annotations

from collections.abc import Iterable, Mapping

from app import constants
from app.algorithms.graph_utils import build_adjacency
from app.algorithms.toposort import kahn_order
from app.algorithms.types import GapReport, MasteryState


def _transitive_edges_between(
    subset: list[str], children: dict[str, list[str]]
) -> list[tuple[str, str]]:
    """Рёбра между узлами subset с учётом путей через узлы ВНЕ subset.
    Пример: слабый A -> сильный S -> слабый B. Если просто взять подграф из A и B,
    связь A -> B потеряется и порядок повторения может стать неверным.
    Из каждого узла subset идём обходом, «проходя сквозь» чужие узлы и останавливаясь на своих."""
    in_subset = set(subset)
    result: list[tuple[str, str]] = []
    for u in subset:
        seen: set[str] = set()
        stack = list(children[u])
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            if cur in in_subset:
                result.append((u, cur))      # дошли до узла из subset — дальше не идём
            else:
                stack.extend(children[cur])
    return result


def build_gap_report(
    node_ids: Iterable[str],
    edges: Iterable[tuple[str, str]],
    states: Mapping[str, MasteryState],
) -> GapReport:
    """Собираем отчёт.
      weak        — проверенные узлы с mastery < WEAK_THRESHOLD;
      unchecked   — узлы без попыток;
      root_gaps   — слабые узлы, у которых ВСЕ пререквизиты освоены (проверены и
                    не слабые): с них и надо начинать;
      review_order— слабые узлы в топологическом порядке (основы раньше).
    Сложность: O(V + E) плюс сортировка Кана на подмножестве.
    """
    node_ids = list(node_ids)
    edges = list(edges)
    children, parents = build_adjacency(node_ids, edges)

    weak = [n for n in node_ids if states[n].status == "weak"]
    unchecked = [n for n in node_ids if states[n].status == "unchecked"]

    def mastered(n: str) -> bool:
        s = states[n]
        return s.attempts_count > 0 and s.mastery >= constants.ROOT_GAP_PREREQ_THRESHOLD

    root_gaps = [n for n in weak if all(mastered(p) for p in parents[n])]
    review_order = kahn_order(weak, _transitive_edges_between(weak, children))
    strong = sum(1 for n in node_ids if states[n].status == "strong")
    return GapReport(weak, unchecked, root_gaps, review_order, strong, len(node_ids))
