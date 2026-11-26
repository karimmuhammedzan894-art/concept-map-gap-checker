import pytest
from pydantic import ValidationError

from app.models import Attempt, Edge, Node, Question, QuestionType


def test_node_defaults():
    n = Node(title="Массивы")
    assert n.importance == 3 and len(n.id) == 8


@pytest.mark.parametrize("imp", [0, 6])
def test_node_importance_range(imp):
    with pytest.raises(ValidationError):
        Node(title="x", importance=imp)


def test_edge_self_loop_rejected():
    with pytest.raises(ValidationError):
        Edge(source="a", target="a")


def test_multiple_choice_validation():
    with pytest.raises(ValidationError):
        Question(node_id="a", type=QuestionType.MULTIPLE_CHOICE, text="?",
                 options=["1"], correct_answer="1")
    with pytest.raises(ValidationError):
        Question(node_id="a", type=QuestionType.MULTIPLE_CHOICE, text="?",
                 options=["1", "2"], correct_answer="3")
    q = Question(node_id="a", type=QuestionType.MULTIPLE_CHOICE, text="?",
                 options=["1", "2"], correct_answer="2")
    assert q.correct_answer == "2"


def test_short_answer_needs_answer():
    with pytest.raises(ValidationError):
        Question(node_id="a", type=QuestionType.SHORT_ANSWER, text="?")


@pytest.mark.parametrize("conf", [0, 6])
def test_attempt_confidence_range(conf):
    with pytest.raises(ValidationError):
        Attempt(graph_id="g", question_id="q", node_id="n", correct=True, confidence=conf)
