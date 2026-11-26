import pytest

from app.algorithms.answer_check import check_short_answer, normalize
from app.algorithms.levenshtein import fuzzy_equal, levenshtein


@pytest.mark.parametrize("a,b,d", [
    ("", "", 0), ("abc", "", 3), ("", "abc", 3), ("kitten", "sitting", 3),
    ("abc", "abc", 0), ("flaw", "lawn", 2), ("рекурсия", "рекурсея", 1),
])
def test_distance(a, b, d):
    assert levenshtein(a, b) == d
    assert levenshtein(b, a) == d


def test_fuzzy_thresholds():
    assert fuzzy_equal("граф", "графф")          # короткое слово: 1 опечатка ок
    assert not fuzzy_equal("граф", "грав" + "ы")  # 2 правки в коротком слове — уже нет
    assert fuzzy_equal("рекурсия", "рекурсея")
    assert fuzzy_equal("рекурсия", "ркурсея")     # длинное слово: 2 опечатки ок
    assert not fuzzy_equal("рекурсия", "рокурсея" + "х")


def test_normalize():
    assert normalize("  Ёлка,   ДЕРЕВО!! ") == "елка дерево"


def test_short_answer_exact_and_typo():
    assert check_short_answer("Бинарный поиск", "бинарный поиск")
    assert check_short_answer("бинарный поиск.", "Бинарный поиск")
    assert check_short_answer("бинарный пойск", "бинарный поиск")
    assert not check_short_answer("линейный поиск", "бинарный поиск")
    assert not check_short_answer("   ", "бинарный поиск")


def test_short_answer_keywords():
    kws = ["очередь", "ширину"]
    ref = "BFS использует очередь и обходит граф в ширину"
    assert check_short_answer("Обход в ширину через очередь", ref, kws)
    assert check_short_answer("обход в ширену через очередь", ref, kws)   # опечатка
    assert not check_short_answer("через стек", ref, kws)
    assert not check_short_answer("только очередь", ref, kws)             # нет всех слов
