"""Расстояние Левенштейна (реализовано вручную) и нечёткое сравнение слов."""
from __future__ import annotations

from app import constants


def levenshtein(a: str, b: str) -> int:
    """Минимум правок (вставка, удаление, замена символа), превращающих a в b.

    Динамическое программирование по двум строкам таблицы:
    d[i][j] = min(d[i-1][j] + 1,        # удалить символ из a
                  d[i][j-1] + 1,        # вставить символ
                  d[i-1][j-1] + (a[i-1] != b[j-1]))  # заменить (или совпало — 0)
    Время O(len(a) * len(b)), память O(min(len(a), len(b))).
    """
    if len(a) < len(b):
        a, b = b, a                      # b — более короткая, строки таблицы короче
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))       # расстояние от пустой a до префиксов b
    for i, ca in enumerate(a, start=1):
        cur = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost))
        prev = cur
    return prev[-1]


def typo_threshold(word: str) -> int:
    """Сколько опечаток допускаем: 1 для коротких слов, 2 для длинных."""
    if len(word) <= constants.SHORT_WORD_MAX_LEN:
        return constants.TYPO_THRESHOLD_SHORT
    return constants.TYPO_THRESHOLD_LONG


def fuzzy_equal(candidate: str, reference: str) -> bool:
    """Совпадают ли строки с учётом опечаток (порог берётся по эталонному слову)."""
    if candidate == reference:
        return True
    # Очень короткие слова ("o", "и") не нечувствительны к правке: иначе «а» == «б»
    if len(reference) <= 1:
        return False
    return levenshtein(candidate, reference) <= typo_threshold(reference)
