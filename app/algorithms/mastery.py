"""Оценка освоения узла через бета-распределение."""
from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

from app import constants
from app.algorithms.graph_utils import build_adjacency
from app.algorithms.types import AttemptData, MasteryState


def attempt_weight(correct: bool, confidence: int) -> float:
    """Вес попытки по уверенности (1..5).
    Верный ответ с низкой уверенностью весит меньше (мог угадать);
    ошибка с высокой уверенностью весит больше (опасное заблуждение)."""
    if correct:
        return constants.CORRECT_WEIGHT_BASE + constants.CORRECT_WEIGHT_PER_CONF * confidence
    return constants.WRONG_WEIGHT_BASE + constants.WRONG_WEIGHT_PER_CONF * confidence


def age_in_days(timestamp: datetime, now: datetime) -> float:
    return max(0.0, (now - timestamp).total_seconds() / 86400.0)


def decay_factor(age_days: float) -> float:
    """Экспоненциальное затухание: за HALF_LIFE_DAYS вес уменьшается вдвое."""
    return 0.5 ** (age_days / constants.HALF_LIFE_DAYS)


def status_of(attempts_count: int, mastery: float) -> str:
    if attempts_count == 0:
        return "unchecked"
    if mastery < constants.WEAK_THRESHOLD:
        return "weak"
    if mastery < constants.STRONG_THRESHOLD:
        return "medium"
    return "strong"


def compute_mastery_states(
    node_ids: Iterable[str],
    edges: Iterable[tuple[str, str]],
    attempts: Iterable[AttemptData],
    now: datetime,
) -> dict[str, MasteryState]:
    """Оценка каждого узла.

      alpha = 1 + Σ вес(верных) * затухание   (+ частичный кредит от потомков)
      beta  = 1 + Σ вес(ошибок) * затухание
      mastery = alpha / (alpha + beta)         — среднее бета-распределения

    Частичный кредит: верный ответ на узел B добавляет к alpha его ПРЯМЫХ
    пререквизитов долю PARTIAL_CREDIT_FACTOR от веса попытки (если понял
    продвинутое — вероятно, понимает и основу). Кредит не делает узел
    «проверенным»: статус зависит только от прямых попыток.
    Сложность: O(A * P), где A — число попыток, P — число пререквизитов узла.
    """
    node_ids = list(node_ids)
    _, parents = build_adjacency(node_ids, edges)
    alpha = {n: 1.0 for n in node_ids}
    beta = {n: 1.0 for n in node_ids}
    counts = {n: 0 for n in node_ids}

    for a in attempts:
        if a.node_id not in alpha:      # попытка по удалённому узлу — игнорируем
            continue
        counts[a.node_id] += 1
        w = attempt_weight(a.correct, a.confidence) * decay_factor(age_in_days(a.timestamp, now))
        if a.correct:
            alpha[a.node_id] += w
            for prereq in parents[a.node_id]:
                alpha[prereq] += constants.PARTIAL_CREDIT_FACTOR * w
        else:
            beta[a.node_id] += w

    states: dict[str, MasteryState] = {}
    for n in node_ids:
        m = alpha[n] / (alpha[n] + beta[n])
        states[n] = MasteryState(n, alpha[n], beta[n], m, counts[n], status_of(counts[n], m))
    return states
