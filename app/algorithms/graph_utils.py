"""Общие вспомогательные функции для графов. Граф задаётся списком id узлов и
списком рёбер (source, target), где source — пререквизит для target."""
from __future__ import annotations

from collections.abc import Iterable


class CycleError(ValueError):
    """В графе обнаружен цикл. Сам цикл лежит в поле cycle (первый узел повторён в конце)."""

    def __init__(self, cycle: list[str]) -> None:
        super().__init__("Обнаружен цикл: " + " → ".join(cycle))
        self.cycle = cycle


def build_adjacency(
    node_ids: Iterable[str], edges: Iterable[tuple[str, str]]
) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Строим списки смежности: children[a] — те, кто зависит от a (рёбра a -> x),
    parents[b] — пререквизиты b (рёбра x -> b). Порядок узлов сохраняется,
    дубликаты рёбер отбрасываются. Память и время: O(V + E)."""
    children: dict[str, list[str]] = {n: [] for n in node_ids}
    parents: dict[str, list[str]] = {n: [] for n in children}
    seen: set[tuple[str, str]] = set()
    for src, dst in edges:
        if src not in children or dst not in children:
            raise ValueError(f"Ребро {src!r} -> {dst!r} ссылается на несуществующий узел")
        if (src, dst) in seen:
            continue
        seen.add((src, dst))
        children[src].append(dst)
        parents[dst].append(src)
    return children, parents


def count_descendants(children: dict[str, list[str]]) -> dict[str, int]:
    """Для каждого узла — число достижимых потомков (поиск в глубину из каждого узла).
    Сложность O(V * (V + E)); для учебных графов этого более чем достаточно."""
    result: dict[str, int] = {}
    for start in children:
        visited: set[str] = set()
        stack = [start]
        while stack:
            cur = stack.pop()
            for nxt in children[cur]:
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append(nxt)
        result[start] = len(visited)
    return result
