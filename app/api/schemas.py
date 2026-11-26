"""Схемы запросов и ответов API (то, что видно в /docs)."""
from __future__ import annotations

from datetime import datetime
from typing import Any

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
    create_missing: bool = Field(
        default=False, description="Создать узлы, упомянутые в requires, но не описанные в конспекте")


class ImportResult(BaseModel):
    graph: dict[str, Any]
    warnings: list[str]
