"""Простые структуры данных для алгоритмов (без Pydantic, FastAPI и хранилища)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AttemptData:
    """Попытка ответа в минимальном виде, достаточном для алгоритмов."""
    node_id: str
    question_id: str
    correct: bool
    confidence: int          # 1..5
    timestamp: datetime      # с часовым поясом (UTC)


@dataclass(frozen=True)
class NodeInfo:
    id: str
    importance: int          # 1..5


@dataclass(frozen=True)
class MasteryState:
    node_id: str
    alpha: float             # 1 + взвешенные верные ответы (+ частичный кредит)
    beta: float              # 1 + взвешенные ошибки
    mastery: float           # alpha / (alpha + beta)
    attempts_count: int      # число ПРЯМЫХ попыток по узлу
    status: str              # "unchecked" | "weak" | "medium" | "strong"


@dataclass(frozen=True)
class SuspicionInfo:
    value: float             # суммарный бонус подозрения (0..SUSPICION_CAP)
    culprit_id: str | None   # узел, из-за ошибки в котором возникло самое сильное подозрение


@dataclass(frozen=True)
class NodePriority:
    node_id: str
    priority: float
    weakness: float          # (1 - mastery) * importance_score
    importance_score: float
    uncertainty_bonus: float
    suspicion_bonus: float
    culprit_id: str | None


@dataclass(frozen=True)
class NextQuestion:
    node_id: str
    question_id: str
    priority: NodePriority


@dataclass(frozen=True)
class GapReport:
    weak: list[str]            # слабые узлы (проверены, mastery < порога)
    unchecked: list[str]       # узлы без попыток
    root_gaps: list[str]       # слабые узлы, у которых все пререквизиты освоены
    review_order: list[str]    # порядок повторения (топологический)
    mastered_count: int        # сколько узлов освоено (status == "strong")
    total_count: int
