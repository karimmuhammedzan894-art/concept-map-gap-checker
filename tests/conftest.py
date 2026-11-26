import pytest

from app.models import ConceptGraph, Edge, Node


@pytest.fixture
def sample_graph() -> ConceptGraph:
    return ConceptGraph(
        title="Тест",
        nodes=[Node(id="a", title="A"), Node(id="b", title="B", importance=5)],
        edges=[Edge(source="a", target="b")],
    )
