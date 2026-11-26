"""Доменные модели (Pydantic). Они не знают ни про API, ни про хранилище."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field, model_validator


def new_id() -> str:
    """Короткий уникальный идентификатор (8 hex-символов)."""
    return uuid.uuid4().hex[:8]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class QuestionType(str, Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    SHORT_ANSWER = "short_answer"
    SELF_CHECK = "self_check"


class Node(BaseModel):
    """Понятие (вершина графа)."""
    id: str = Field(default_factory=new_id)
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    importance: int = Field(default=3, ge=1, le=5)  # вес понятия, 1..5


class Edge(BaseModel):
    """Ребро source -> target: source является пререквизитом для target,
    т.е. «чтобы понять target, сначала нужно понять source»."""
    source: str
    target: str

    @model_validator(mode="after")
    def _no_self_loop(self) -> "Edge":
        if self.source == self.target:
            raise ValueError("Понятие не может зависеть от самого себя")
        return self


class Question(BaseModel):
    id: str = Field(default_factory=new_id)
    node_id: str
    type: QuestionType
    text: str = Field(min_length=1)
    options: list[str] = Field(default_factory=list)   # только для multiple_choice
    correct_answer: str = ""                            # правильный вариант / эталон
    keywords: list[str] = Field(default_factory=list)   # только для short_answer

    @model_validator(mode="after")
    def _check_by_type(self) -> "Question":
        if self.type == QuestionType.MULTIPLE_CHOICE:
            if len(self.options) < 2:
                raise ValueError("Для вопроса с вариантами нужно минимум 2 варианта")
            if self.correct_answer not in self.options:
                raise ValueError("Правильный ответ должен совпадать с одним из вариантов")
        elif not self.correct_answer.strip():
            raise ValueError("Нужно указать правильный (эталонный) ответ")
        return self


class ConceptGraph(BaseModel):
    id: str = Field(default_factory=new_id)
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    nodes: list[Node] = Field(default_factory=list)
    edges: list[Edge] = Field(default_factory=list)
    questions: list[Question] = Field(default_factory=list)


class Attempt(BaseModel):
    """Одна попытка ответа на вопрос.
    graph_id добавлен к полям из задания, чтобы быстро выбирать попытки по графу."""
    id: str = Field(default_factory=new_id)
    graph_id: str
    question_id: str
    node_id: str
    correct: bool
    confidence: int = Field(ge=1, le=5)  # насколько я был уверен
    timestamp: datetime = Field(default_factory=utcnow)
