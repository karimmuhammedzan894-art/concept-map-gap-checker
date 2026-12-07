"""Режим обучения: порядок, mastery, следующий вопрос, ответы, отчёт."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Response

from app.api.schemas import AttemptCreate
from app.dependencies import get_study_service
from app.services.study_service import StudyService

router = APIRouter()


@router.get("/graphs/{graph_id}/study-order", tags=["Study"],
            summary="Study order (topological sort)")
def study_order(graph_id: str, svc: StudyService = Depends(get_study_service)) -> dict[str, Any]:
    return {"order": svc.study_order(graph_id)}


@router.get("/graphs/{graph_id}/mastery", tags=["Study"],
            summary="Status and mastery of every node")
def mastery(graph_id: str, svc: StudyService = Depends(get_study_service)) -> list[dict[str, Any]]:
    return svc.mastery(graph_id)


@router.get("/graphs/{graph_id}/next-question", tags=["Study"],
            summary="Next question and why it was chosen")
def next_question(graph_id: str, node_id: str | None = None,
                  svc: StudyService = Depends(get_study_service)) -> dict[str, Any]:
    return svc.next_question(graph_id, node_id)


@router.get("/graphs/{graph_id}/questions/{question_id}/answer", tags=["Study"],
            summary="Reference answer (Show answer button)")
def question_answer(graph_id: str, question_id: str,
                    svc: StudyService = Depends(get_study_service)) -> dict[str, Any]:
    return svc.question_answer(graph_id, question_id)


@router.get("/graphs/{graph_id}/gaps", tags=["Study"], summary="Gap report")
def gaps(graph_id: str, svc: StudyService = Depends(get_study_service)) -> dict[str, Any]:
    return svc.gaps(graph_id)


@router.get("/graphs/{graph_id}/attempts", tags=["Attempts"], summary="Attempt history")
def list_attempts(graph_id: str, svc: StudyService = Depends(get_study_service)):
    return svc.list_attempts(graph_id)


@router.delete("/graphs/{graph_id}/attempts", status_code=204, tags=["Attempts"],
               summary="Reset progress")
def reset_progress(graph_id: str, svc: StudyService = Depends(get_study_service)):
    svc.reset_progress(graph_id)
    return Response(status_code=204)


@router.post("/attempts", status_code=201, tags=["Attempts"],
             summary="Submit an answer")
def create_attempt(body: AttemptCreate, svc: StudyService = Depends(get_study_service)) -> dict[str, Any]:
    return svc.submit_attempt(body.graph_id, body.question_id, body.confidence, body.answer, body.known)
