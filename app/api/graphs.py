"""CRUD графов, узлов, рёбер и вопросов."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Response
from fastapi.responses import PlainTextResponse

from app.api.schemas import (
    EdgeCreate, GraphCreate, ImportRequest, ImportResult, GraphSummary, GraphUpdate, NodeCreate, NodeUpdate,
    QuestionCreate, QuestionUpdate,
)
from app.dependencies import get_graph_service
from app.models import ConceptGraph, Edge, Node, Question
from app.services.graph_service import GraphService

router = APIRouter()


def _summary(g: ConceptGraph) -> GraphSummary:
    return GraphSummary(id=g.id, title=g.title, description=g.description, created_at=g.created_at,
                        node_count=len(g.nodes), edge_count=len(g.edges),
                        question_count=len(g.questions))


# ---------- графы ----------
@router.get("/graphs", response_model=list[GraphSummary], tags=["Graphs"])
def list_graphs(svc: GraphService = Depends(get_graph_service)):
    return [_summary(g) for g in svc.list_graphs()]


@router.post("/graphs", response_model=ConceptGraph, status_code=201, tags=["Graphs"])
def create_graph(body: GraphCreate, svc: GraphService = Depends(get_graph_service)):
    return svc.create_graph(body.title, body.description)


@router.get("/graphs/{graph_id}", response_model=ConceptGraph, tags=["Graphs"])
def get_graph(graph_id: str, svc: GraphService = Depends(get_graph_service)):
    return svc.get_graph(graph_id)


@router.put("/graphs/{graph_id}", response_model=ConceptGraph, tags=["Graphs"])
def update_graph(graph_id: str, body: GraphUpdate, svc: GraphService = Depends(get_graph_service)):
    return svc.update_graph(graph_id, body.model_dump(exclude_unset=True, exclude_none=True))


@router.delete("/graphs/{graph_id}", status_code=204, tags=["Graphs"])
def delete_graph(graph_id: str, svc: GraphService = Depends(get_graph_service)):
    svc.delete_graph(graph_id)
    return Response(status_code=204)


# ---------- импорт / экспорт ----------
@router.post("/graphs/{graph_id}/import", response_model=ImportResult, status_code=201,
             tags=["Import/Export"], summary="Import Markdown notes")
def import_markdown(graph_id: str, body: ImportRequest, svc: GraphService = Depends(get_graph_service)):
    """`graph_id = new` — создаёт НОВЫЙ граф из конспекта.
    Иначе содержимое существующего графа (узлы, связи, вопросы) ЗАМЕНЯЕТСЯ содержимым
    конспекта, а накопленные попытки сбрасываются (id узлов меняются)."""
    return svc.import_markdown(None if graph_id == "new" else graph_id,
                               body.markdown, body.title, body.missing)


@router.get("/graphs/{graph_id}/export", tags=["Import/Export"],
            summary="Export as Markdown or JSON")
def export_graph(graph_id: str, format: Literal["md", "json"] = "md",
                 svc: GraphService = Depends(get_graph_service)):
    if format == "json":
        return svc.get_graph(graph_id)
    return PlainTextResponse(svc.export_markdown(graph_id), media_type="text/markdown; charset=utf-8")


# ---------- узлы ----------
@router.get("/graphs/{graph_id}/nodes", response_model=list[Node], tags=["Nodes"])
def list_nodes(graph_id: str, svc: GraphService = Depends(get_graph_service)):
    return svc.get_graph(graph_id).nodes


@router.post("/graphs/{graph_id}/nodes", response_model=Node, status_code=201, tags=["Nodes"])
def add_node(graph_id: str, body: NodeCreate, svc: GraphService = Depends(get_graph_service)):
    return svc.add_node(graph_id, body.model_dump())


@router.put("/graphs/{graph_id}/nodes/{node_id}", response_model=Node, tags=["Nodes"])
def update_node(graph_id: str, node_id: str, body: NodeUpdate,
                svc: GraphService = Depends(get_graph_service)):
    return svc.update_node(graph_id, node_id, body.model_dump(exclude_unset=True, exclude_none=True))


@router.delete("/graphs/{graph_id}/nodes/{node_id}", status_code=204, tags=["Nodes"])
def delete_node(graph_id: str, node_id: str, svc: GraphService = Depends(get_graph_service)):
    svc.delete_node(graph_id, node_id)
    return Response(status_code=204)


# ---------- рёбра ----------
@router.get("/graphs/{graph_id}/edges", response_model=list[Edge], tags=["Edges"])
def list_edges(graph_id: str, svc: GraphService = Depends(get_graph_service)):
    return svc.get_graph(graph_id).edges


@router.post("/graphs/{graph_id}/edges", response_model=Edge, status_code=201, tags=["Edges"])
def add_edge(graph_id: str, body: EdgeCreate, svc: GraphService = Depends(get_graph_service)):
    return svc.add_edge(graph_id, body.source, body.target)


@router.delete("/graphs/{graph_id}/edges/{source}/{target}", status_code=204, tags=["Edges"])
def delete_edge(graph_id: str, source: str, target: str,
                svc: GraphService = Depends(get_graph_service)):
    svc.delete_edge(graph_id, source, target)
    return Response(status_code=204)


# ---------- вопросы ----------
@router.get("/graphs/{graph_id}/questions", response_model=list[Question], tags=["Questions"])
def list_questions(graph_id: str, node_id: str | None = None,
                   svc: GraphService = Depends(get_graph_service)):
    qs = svc.get_graph(graph_id).questions
    return [q for q in qs if node_id is None or q.node_id == node_id]


@router.post("/graphs/{graph_id}/questions", response_model=Question, status_code=201,
             tags=["Questions"])
def add_question(graph_id: str, body: QuestionCreate, svc: GraphService = Depends(get_graph_service)):
    return svc.add_question(graph_id, body.model_dump(mode="json"))


@router.put("/graphs/{graph_id}/questions/{question_id}", response_model=Question, tags=["Questions"])
def update_question(graph_id: str, question_id: str, body: QuestionUpdate,
                    svc: GraphService = Depends(get_graph_service)):
    return svc.update_question(graph_id, question_id,
                               body.model_dump(mode="json", exclude_unset=True, exclude_none=True))


@router.delete("/graphs/{graph_id}/questions/{question_id}", status_code=204, tags=["Questions"])
def delete_question(graph_id: str, question_id: str, svc: GraphService = Depends(get_graph_service)):
    svc.delete_question(graph_id, question_id)
    return Response(status_code=204)
