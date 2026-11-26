"""Схемы запросов и ответов API (то, что видно в /docs)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.models import QuestionType


class GraphCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""


class GraphUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None


class GraphSummary(BaseModel):
    id: str
    title: str
    description: str
    created_at: datetime
    node_count: int
    edge_count: int
    question_count: int


class NodeCreate(BaseModel):
    title: str
    description: str = ""
    importance: int = 3


class NodeUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    importance: int | None = None


class EdgeCreate(BaseModel):
    source: str = Field(description="Пререквизит (с чего нужно начать)")
    target: str = Field(description="Понятие, которое от него зависит")


class QuestionCreate(BaseModel):
    node_id: str
    type: QuestionType
    text: str
    options: list[str] = []
    correct_answer: str = ""
    keywords: list[str] = []


class QuestionUpdate(BaseModel):
    node_id: str | None = None
    type: QuestionType | None = None
    text: str | None = None
    options: list[str] | None = None
    correct_answer: str | None = None
    keywords: list[str] | None = None


class AttemptCreate(BaseModel):
    graph_id: str
    question_id: str
    confidence: int = Field(ge=1, le=5, description="Уверенность 1..5")
    answer: str | None = Field(default=None, description="Ответ (multiple_choice, short_answer)")
    known: bool | None = Field(default=None, description="Знал / не знал (self_check)")


class ImportRequest(BaseModel):
    markdown: str
    title: str | None = Field(default=None, description="Название графа (по умолчанию из # заголовка)")
    missing: Literal["ask", "create", "skip"] = Field(
        default="ask",
        description="Что делать с понятиями из requires, которых нет в конспекте: "
                    "ask — ничего не сохранять и вернуть список; create — создать узлы; skip — пропустить связи")


class ImportResult(BaseModel):
    saved: bool
    graph_id: str | None = None
    warnings: list[str]
    missing: list[str]
