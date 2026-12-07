"""Объяснение конспекта и понятий."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.dependencies import get_explainer
from app.services.explainer import Explainer

router = APIRouter()


@router.get("/graphs/{graph_id}/explain", tags=["Explain"], summary="Explain the whole note")
def explain_graph(graph_id: str, ex: Explainer = Depends(get_explainer)) -> dict[str, Any]:
    return ex.explain_graph(graph_id)


@router.get("/graphs/{graph_id}/nodes/{node_id}/explain", tags=["Explain"], summary="Explain one concept")
def explain_node(graph_id: str, node_id: str, ex: Explainer = Depends(get_explainer)) -> dict[str, Any]:
    return ex.explain_node(graph_id, node_id)
