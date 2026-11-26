"""Разбор Markdown-конспекта в граф понятий.

Формат (подробности в README):
  # Название темы
  Описание темы (необязательно)
  ## Понятие                  <- каждый заголовок 2-го уровня = узел
  Описание понятия.
  requires: Другое, Третье    <- рёбра Другое -> Понятие, Третье -> Понятие
  importance: 4
  Q: Вопрос?                  <- короткий ответ
  A: Ответ
  K: ключ1, ключ2             <- (необязательно) ключевые слова для проверки
  Q(self): Вопрос?            <- «сам проверь»
  A: Эталон
  Q(mc): Вопрос с вариантами?
  - вариант
  - *правильный вариант
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.algorithms.cycles import find_cycle
from app.models import ConceptGraph, Edge, Node, Question, QuestionType

_H1 = re.compile(r"^#\s+(.+?)\s*#*\s*$")
_H2 = re.compile(r"^##\s+(.+?)\s*#*\s*$")
_REQUIRES = re.compile(r"^requires\s*:\s*(.*)$", re.IGNORECASE)
_IMPORTANCE = re.compile(r"^importance\s*:\s*(.*)$", re.IGNORECASE)
_QUESTION = re.compile(r"^Q\s*(?:\(\s*(\w+)\s*\))?\s*:\s*(.*)$", re.IGNORECASE)
_ANSWER = re.compile(r"^A\s*:\s*(.*)$", re.IGNORECASE)
_KEYWORDS = re.compile(r"^K\s*:\s*(.*)$", re.IGNORECASE)
_OPTION = re.compile(r"^-\s+(.*)$")

_QTYPES = {
    "": QuestionType.SHORT_ANSWER, "short": QuestionType.SHORT_ANSWER,
    "mc": QuestionType.MULTIPLE_CHOICE, "self": QuestionType.SELF_CHECK,
}


class MarkdownParseError(ValueError):
    """Фатальная ошибка разбора (например, цикл в requires)."""

    def __init__(self, message: str, cycle: list[str] | None = None) -> None:
        super().__init__(message)
        self.cycle = cycle


def norm_title(title: str) -> str:
    """Ключ для сопоставления названий: регистр и пробелы не важны."""
    return " ".join(title.split()).casefold()


@dataclass
class _RawQuestion:
    kind: str
    text: list[str]
    line: int
    answer: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    options: list[str] = field(default_factory=list)
    correct: str | None = None
    state: str = "text"          # куда добавлять продолжение строк: text | answer


@dataclass
class _RawNode:
    title: str
    line: int
    description: list[str] = field(default_factory=list)
    requires: list[str] = field(default_factory=list)
    importance: int = 3
    questions: list[_RawQuestion] = field(default_factory=list)


@dataclass
class ParseResult:
    graph: ConceptGraph
    warnings: list[str]
    missing: list[str]           # понятия из requires, которых нет в конспекте


def _split_list(value: str) -> list[str]:
    return [p.strip() for p in value.split(",") if p.strip()]


def parse_markdown(text: str, missing_policy: str = "skip",
                   title_override: str | None = None) -> ParseResult:
    """Разобрать конспект.

    missing_policy — что делать с requires на несуществующее понятие:
      'skip'   — пропустить такое ребро (с предупреждением);
      'create' — создать пустой узел с этим названием.
    В любом случае список таких понятий возвращается в result.missing.
    """
    warnings: list[str] = []
    graph_title: str | None = None
    graph_desc: list[str] = []
    raw_nodes: list[_RawNode] = []
    cur: _RawNode | None = None
    cur_q: _RawQuestion | None = None

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if m := _H2.match(line):
            cur, cur_q = _RawNode(m.group(1), lineno), None
            raw_nodes.append(cur)
            continue
        if (m := _H1.match(line)) and not line.startswith("##"):
            if graph_title is None:
                graph_title = m.group(1)
            else:
                warnings.append(f"Строка {lineno}: второй заголовок «# {m.group(1)}» проигнорирован")
            continue
        if cur is None:                                  # текст до первого «##»
            if line and graph_title is not None:
                graph_desc.append(line)
            elif line and (_QUESTION.match(line) or _REQUIRES.match(line)):
                warnings.append(f"Строка {lineno}: текст до первого «##» проигнорирован")
            continue

        if m := _REQUIRES.match(line):
            cur.requires.extend(_split_list(m.group(1)))
            cur_q = None
        elif m := _IMPORTANCE.match(line):
            try:
                value = int(m.group(1).strip())
                if not 1 <= value <= 5:
                    raise ValueError
                cur.importance = value
            except ValueError:
                warnings.append(f"Строка {lineno}: importance должен быть числом 1–5, "
                                f"оставлено 3 (узел «{cur.title}»)")
            cur_q = None
        elif m := _QUESTION.match(line):
            kind = (m.group(1) or "").lower()
            if kind not in _QTYPES:
                warnings.append(f"Строка {lineno}: неизвестный тип вопроса «{kind}», "
                                "использован обычный (короткий ответ)")
                kind = ""
            cur_q = _RawQuestion(kind, [m.group(2).strip()], lineno)
            cur.questions.append(cur_q)
        elif cur_q is not None and (m := _ANSWER.match(line)):
            cur_q.answer.append(m.group(1).strip())
            cur_q.state = "answer"
        elif cur_q is not None and (m := _KEYWORDS.match(line)):
            cur_q.keywords.extend(_split_list(m.group(1)))
        elif cur_q is not None and cur_q.kind == "mc" and (m := _OPTION.match(line)):
            option = m.group(1).strip()
            if option.startswith("*"):
                option = option[1:].strip()
                cur_q.correct = option
            cur_q.options.append(option)
        elif not line:
            continue
        elif cur_q is not None:                          # продолжение вопроса или ответа
            (cur_q.answer if cur_q.state == "answer" else cur_q.text).append(line)
        else:
            cur.description.append(line)

    if not raw_nodes:
        raise MarkdownParseError("В конспекте нет ни одного понятия: используйте заголовки «## Понятие»")

    # ---------- узлы ----------
    nodes: list[Node] = []
    by_key: dict[str, Node] = {}
    raw_of: dict[str, _RawNode] = {}
    for rn in raw_nodes:
        key = norm_title(rn.title)
        if key in by_key:
            warnings.append(f"Строка {rn.line}: понятие «{rn.title}» уже описано выше, дубликат пропущен")
            continue
        node = Node(title=rn.title.strip(), description="\n".join(rn.description),
                    importance=rn.importance)
        nodes.append(node)
        by_key[key] = node
        raw_of[key] = rn

    # ---------- рёбра ----------
    missing: list[str] = []
    edges: list[Edge] = []
    seen_edges: set[tuple[str, str]] = set()
    for key, rn in raw_of.items():
        target = by_key[key]
        for req in rn.requires:
            rk = norm_title(req)
            if rk == key:
                warnings.append(f"Понятие «{target.title}» не может требовать само себя, связь пропущена")
                continue
            if rk not in by_key:
                if req not in missing and norm_title(req) not in {norm_title(x) for x in missing}:
                    missing.append(req)
                if missing_policy == "create":
                    node = Node(title=req.strip())
                    nodes.append(node)
                    by_key[rk] = node
                else:
                    warnings.append(f"Понятие «{req}» из requires у «{target.title}» не найдено — "
                                    "связь пропущена (можно создать такой узел)")
                    continue
            source = by_key[rk]
            if (source.id, target.id) not in seen_edges:
                seen_edges.add((source.id, target.id))
                edges.append(Edge(source=source.id, target=target.id))

    cycle = find_cycle([n.id for n in nodes], [(e.source, e.target) for e in edges])
    if cycle:
        titles = {n.id: n.title for n in nodes}
        names = [titles[i] for i in cycle]
        raise MarkdownParseError("В requires обнаружен цикл: " + " → ".join(names), cycle=names)

    # ---------- вопросы ----------
    questions: list[Question] = []
    for key, rn in raw_of.items():
        node = by_key[key]
        for rq in rn.questions:
            q = _build_question(rq, node, warnings)
            if q is not None:
                questions.append(q)

    graph = ConceptGraph(
        title=(title_override or graph_title or "Без названия").strip(),
        description="\n".join(graph_desc),
        nodes=nodes, edges=edges, questions=questions,
    )
    return ParseResult(graph, warnings, missing)


def _build_question(rq: _RawQuestion, node: Node, warnings: list[str]) -> Question | None:
    text = "\n".join(t for t in rq.text if t).strip()
    where = f"Строка {rq.line} (узел «{node.title}»)"
    if not text:
        warnings.append(f"{where}: пустой текст вопроса, вопрос пропущен")
        return None
    qtype = _QTYPES[rq.kind]
    try:
        if qtype == QuestionType.MULTIPLE_CHOICE:
            if rq.correct is None:
                warnings.append(f"{where}: не отмечен правильный вариант (*), вопрос пропущен")
                return None
            return Question(node_id=node.id, type=qtype, text=text,
                            options=rq.options, correct_answer=rq.correct)
        answer = "\n".join(a for a in rq.answer if a).strip()
        if not answer:
            warnings.append(f"{where}: нет строки «A:» с ответом, вопрос пропущен")
            return None
        return Question(node_id=node.id, type=qtype, text=text, correct_answer=answer,
                        keywords=rq.keywords if qtype == QuestionType.SHORT_ANSWER else [])
    except ValueError as e:
        warnings.append(f"{where}: {str(e).splitlines()[-1]}; вопрос пропущен")
        return None
