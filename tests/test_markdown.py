import pytest

from app.models import QuestionType
from app.parsers.markdown_exporter import export_markdown
from app.parsers.markdown_parser import MarkdownParseError, parse_markdown

SAMPLE = """# Основы алгоритмов
Короткое описание темы.

## Массивы
Последовательность элементов.
importance: 5
Q: Какова сложность доступа по индексу?
A: O(1)
K: o1, константа

## Сортировки
Упорядочивание данных.
requires: Массивы, Сложность O(n)
Q(self): Что такое устойчивая сортировка?
A: Сохраняет порядок равных элементов
Q(mc): Какая сортировка быстрее в среднем?
- пузырьком
- *быстрая
- выбором

## Бинарный поиск
requires: массивы,  сортировки
importance: 4
"""


def parse(text=SAMPLE, **kw):
    return parse_markdown(text, **kw)


def by_title(res):
    return {n.title: n for n in res.graph.nodes}


def test_basic_structure():
    res = parse()
    g = res.graph
    assert g.title == "Основы алгоритмов" and g.description == "Короткое описание темы."
    assert [n.title for n in g.nodes] == ["Массивы", "Сортировки", "Бинарный поиск"]
    n = by_title(res)
    assert n["Массивы"].importance == 5 and n["Массивы"].description == "Последовательность элементов."
    assert n["Сортировки"].importance == 3 and n["Бинарный поиск"].importance == 4


def test_edges_direction_and_case_insensitive():
    res = parse()
    n = by_title(res)
    pairs = {(e.source, e.target) for e in res.graph.edges}
    assert (n["Массивы"].id, n["Сортировки"].id) in pairs          # prerequisite -> target
    assert (n["Массивы"].id, n["Бинарный поиск"].id) in pairs      # «массивы» нашлись без учёта регистра
    assert (n["Сортировки"].id, n["Бинарный поиск"].id) in pairs


def test_missing_requires_warns_and_skips_edge():
    res = parse()
    assert res.missing == ["Сложность O(n)"]
    assert any("Сложность O(n)" in w for w in res.warnings)
    assert len(res.graph.edges) == 3                               # ребро на несуществующее не создано


def test_missing_policy_create():
    res = parse(missing_policy="create")
    assert "Сложность O(n)" in by_title(res) and len(res.graph.edges) == 4
    assert res.missing == ["Сложность O(n)"]


def test_questions_types():
    res = parse()
    n = by_title(res)
    qs = {q.type: q for q in res.graph.questions}
    short = qs[QuestionType.SHORT_ANSWER]
    assert short.node_id == n["Массивы"].id and short.correct_answer == "O(1)"
    assert short.keywords == ["o1", "константа"]
    assert qs[QuestionType.SELF_CHECK].correct_answer.startswith("Сохраняет")
    mc = qs[QuestionType.MULTIPLE_CHOICE]
    assert mc.options == ["пузырьком", "быстрая", "выбором"] and mc.correct_answer == "быстрая"


def test_no_nodes_is_error():
    with pytest.raises(MarkdownParseError):
        parse("# Только заголовок\nтекст")


def test_cycle_is_error_with_cycle():
    with pytest.raises(MarkdownParseError) as e:
        parse("# T\n## A\nrequires: B\n## B\nrequires: A\n")
    assert "Cycle" in str(e.value) and e.value.cycle[0] == e.value.cycle[-1]


def test_bad_input_gives_warnings_not_crashes():
    res = parse("""# T
## A
importance: 9
Q: без ответа?
Q(mc): без правильного?
- один
- два
requires: A
## a
дубликат
""")
    text = "\n".join(res.warnings)
    assert "importance" in text and "no 'A:'" in text and "no correct option" in text
    assert "cannot require itself" in text and "duplicate" in text
    assert len(res.graph.nodes) == 1 and res.graph.questions == [] and res.graph.edges == []


def test_multiline_question_and_answer():
    res = parse("# T\n## A\nQ: Первая строка\nвторая строка\nA: ответ\nпродолжение\n")
    q = res.graph.questions[0]
    assert q.text == "Первая строка\nвторая строка" and q.correct_answer == "ответ\nпродолжение"


def test_title_override_and_default():
    assert parse("## A\n", title_override="Свой").graph.title == "Свой"
    assert parse("## A\n").graph.title == "Untitled"


def test_export_roundtrip():
    first = parse(missing_policy="create").graph
    md = export_markdown(first)
    second = parse_markdown(md).graph
    assert second.title == first.title
    assert [n.title for n in second.nodes] == [n.title for n in first.nodes]
    assert [n.importance for n in second.nodes] == [n.importance for n in first.nodes]

    def edge_titles(g):
        t = {n.id: n.title for n in g.nodes}
        return sorted((t[e.source], t[e.target]) for e in g.edges)
    assert edge_titles(second) == edge_titles(first)

    def qs(g):
        t = {n.id: n.title for n in g.nodes}
        return sorted((t[q.node_id], q.type.value, q.text, q.correct_answer, tuple(q.options),
                       tuple(q.keywords)) for q in g.questions)
    assert qs(second) == qs(first)
