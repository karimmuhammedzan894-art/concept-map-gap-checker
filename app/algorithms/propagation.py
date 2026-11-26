"""Распространение информации по графу: подозрение на пререквизиты."""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from datetime import datetime

from app import constants
from app.algorithms.graph_utils import build_adjacency
from app.algorithms.mastery import age_in_days, decay_factor
from app.algorithms.types import AttemptData, SuspicionInfo


def ancestors_within(
    parents: dict[str, list[str]], start: str, max_depth: int
) -> dict[str, int]:
    """Обход в ширину (BFS) НАЗАД по рёбрам: все предки start на расстоянии
    не больше max_depth. Возвращает {предок: расстояние}. Сложность O(V + E).
    BFS идёт по слоям, поэтому первое найденное расстояние — кратчайшее."""
    dist: dict[str, int] = {start: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        if dist[cur] == max_depth:
            continue
        for p in parents[cur]:
            if p not in dist:
                dist[p] = dist[cur] + 1
                queue.append(p)
    del dist[start]
    return dist


def compute_suspicion(
    node_ids: Iterable[str],
    edges: Iterable[tuple[str, str]],
    attempts: Iterable[AttemptData],
    now: datetime,
) -> dict[str, SuspicionInfo]:
    """Подозрение: если я ошибся в узле B, причина может быть в его основах.
    Каждая ошибка в B даёт предкам на расстоянии d бонус
    SUSPICION_BONUS_BY_DISTANCE[d] * затухание(возраст ошибки).

    Ошибка перестаёт «подозревать», если проблема уже прояснилась:
      • позже был верный ответ на сам B, или
      • позже был верный ответ на проверяемого предка.
    Так поиск корневой причины заканчивается там, где знания подтверждены.
    """
    node_ids = list(node_ids)
    _, parents = build_adjacency(node_ids, edges)
    known = set(node_ids)
    attempts = [a for a in attempts if a.node_id in known]

    last_correct: dict[str, datetime] = {}
    for a in attempts:
        if a.correct and (a.node_id not in last_correct or a.timestamp > last_correct[a.node_id]):
            last_correct[a.node_id] = a.timestamp

    total = {n: 0.0 for n in node_ids}
    strongest: dict[str, tuple[float, str]] = {}   # узел -> (вклад, виновный узел)

    for a in attempts:
        if a.correct:
            continue
        if a.node_id in last_correct and last_correct[a.node_id] > a.timestamp:
            continue                                # сам B уже исправлен
        fade = decay_factor(age_in_days(a.timestamp, now))
        for anc, dist in ancestors_within(parents, a.node_id, constants.SUSPICION_MAX_DEPTH).items():
            if anc in last_correct and last_correct[anc] > a.timestamp:
                continue                            # предок уже проверен после ошибки
            contrib = constants.SUSPICION_BONUS_BY_DISTANCE.get(dist, 0.0) * fade
            total[anc] += contrib
            if anc not in strongest or contrib > strongest[anc][0]:
                strongest[anc] = (contrib, a.node_id)

    return {
        n: SuspicionInfo(min(total[n], constants.SUSPICION_CAP),
                         strongest[n][1] if n in strongest else None)
        for n in node_ids
    }
