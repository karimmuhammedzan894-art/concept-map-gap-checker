"""Поиск циклов: поиск в глубину (DFS) с тремя цветами. Сложность O(V + E)."""
from __future__ import annotations

from collections.abc import Iterable

from app.algorithms.graph_utils import build_adjacency

WHITE, GRAY, BLACK = 0, 1, 2  # не посещён / в стеке обхода / полностью обработан


def find_cycle(node_ids: Iterable[str], edges: Iterable[tuple[str, str]]) -> list[str] | None:
    """Вернуть любой цикл как список узлов [a, b, c, a] или None, если графа без циклов.

    Идея: серый узел — тот, что лежит на текущем пути DFS. Если из текущего узла
    есть ребро в СЕРЫЙ узел, мы вернулись на свой же путь — это цикл.
    Реализовано циклом со своим стеком (а не рекурсией), чтобы не упереться в лимит рекурсии.
    """
    node_ids = list(node_ids)
    children, _ = build_adjacency(node_ids, edges)
    color = {n: WHITE for n in node_ids}

    for start in node_ids:
        if color[start] != WHITE:
            continue
        color[start] = GRAY
        path = [start]                       # текущий путь DFS
        iters = [iter(children[start])]      # у каждого узла пути — итератор по его детям
        while path:
            try:
                nxt = next(iters[-1])
            except StopIteration:            # все дети обработаны — узел становится чёрным
                color[path.pop()] = BLACK
                iters.pop()
                continue
            if color[nxt] == WHITE:
                color[nxt] = GRAY
                path.append(nxt)
                iters.append(iter(children[nxt]))
            elif color[nxt] == GRAY:         # ребро назад по пути = цикл
                return path[path.index(nxt):] + [nxt]
            # BLACK: уже полностью исследован, цикла через него нет
    return None


def find_path(children: dict[str, list[str]], src: str, dst: str) -> list[str] | None:
    """Путь из src в dst обходом в глубину (включая оба конца) или None."""
    parent: dict[str, str | None] = {src: None}
    stack = [src]
    while stack:
        cur = stack.pop()
        if cur == dst:
            path = [cur]
            while parent[path[-1]] is not None:
                path.append(parent[path[-1]])
            return path[::-1]
        for nxt in children[cur]:
            if nxt not in parent:
                parent[nxt] = cur
                stack.append(nxt)
    return None


def cycle_created_by_edge(
    node_ids: Iterable[str], edges: Iterable[tuple[str, str]], new_edge: tuple[str, str]
) -> list[str] | None:
    """Создаст ли новое ребро source -> target цикл? Если да, вернуть этот цикл.

    Ребро замкнёт цикл ровно тогда, когда из target уже можно дойти до source.
    Тогда цикл: source -> target -> ... -> source.
    """
    source, target = new_edge
    children, _ = build_adjacency(node_ids, edges)
    path = find_path(children, target, source)
    if path is None:
        return None
    return [source] + path
