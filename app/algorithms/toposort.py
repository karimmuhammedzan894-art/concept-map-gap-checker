"""Топологическая сортировка алгоритмом Кана. Сложность O(V + E)."""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable

from app.algorithms.cycles import find_cycle
from app.algorithms.graph_utils import CycleError, build_adjacency


def kahn_order(node_ids: Iterable[str], edges: Iterable[tuple[str, str]]) -> list[str]:
    """Порядок изучения: каждый пререквизит стоит раньше тех, кто от него зависит.

    Алгоритм Кана: берём узлы со входящей степенью 0 (у них нет невыполненных
    пререквизитов), «выкидываем» их из графа и уменьшаем входящие степени детей.
    Если после работы обработаны не все узлы — в графе есть цикл (CycleError).
    Порядок среди равноправных узлов — как в исходном списке (результат детерминирован).
    """
    node_ids = list(node_ids)
    edges = list(edges)
    children, parents = build_adjacency(node_ids, edges)
    indegree = {n: len(parents[n]) for n in node_ids}

    queue = deque(n for n in node_ids if indegree[n] == 0)
    order: list[str] = []
    while queue:
        cur = queue.popleft()
        order.append(cur)
        for child in children[cur]:
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)

    if len(order) != len(node_ids):
        cycle = find_cycle(node_ids, edges) or []
        raise CycleError(cycle)
    return order
