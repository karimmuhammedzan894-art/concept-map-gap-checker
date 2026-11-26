"""Экспорт графа в тот же Markdown-формат, который понимает импорт."""
from __future__ import annotations

from app.models import ConceptGraph, QuestionType


def export_markdown(graph: ConceptGraph) -> str:
    titles = {n.id: n.title for n in graph.nodes}
    lines: list[str] = [f"# {graph.title}"]
    if graph.description.strip():
        lines += [graph.description.strip()]
    for node in graph.nodes:
        lines += ["", f"## {node.title}"]
        if node.description.strip():
            lines.append(node.description.strip())
        requires = [titles[e.source] for e in graph.edges if e.target == node.id and e.source in titles]
        if requires:
            lines.append("requires: " + ", ".join(requires))
        if node.importance != 3:
            lines.append(f"importance: {node.importance}")
        for q in (q for q in graph.questions if q.node_id == node.id):
            if q.type == QuestionType.MULTIPLE_CHOICE:
                lines.append(f"Q(mc): {q.text}")
                lines += [f"- {'*' if o == q.correct_answer else ''}{o}" for o in q.options]
            else:
                tag = "Q(self)" if q.type == QuestionType.SELF_CHECK else "Q"
                lines += [f"{tag}: {q.text}", f"A: {q.correct_answer}"]
                if q.keywords:
                    lines.append("K: " + ", ".join(q.keywords))
    return "\n".join(lines) + "\n"
