"""Проверка короткого текстового ответа."""
from __future__ import annotations

import re
import unicodedata

from app.algorithms.levenshtein import fuzzy_equal


def normalize(text: str) -> str:
    """Регистр, ё→е, без знаков препинания, одиночные пробелы."""
    text = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    text = "".join(ch for ch in text if not unicodedata.category(ch).startswith("P"))
    return re.sub(r"\s+", " ", text).strip()


def _contains_keyword(answer_words: list[str], keyword: str) -> bool:
    """Ключевое слово (или фраза) найдено, если каждое его слово нечётко совпало
    с каким-то словом ответа."""
    parts = keyword.split()
    return bool(parts) and all(any(fuzzy_equal(w, p) for w in answer_words) for p in parts)


def check_short_answer(user_answer: str, reference: str, keywords: list[str] | None = None) -> bool:
    """Верно, если после нормализации ответ совпал с эталоном (с допуском опечаток)
    ИЛИ в ответе есть все ключевые слова."""
    ans = normalize(user_answer)
    if not ans:
        return False
    ref = normalize(reference)
    if ref and fuzzy_equal(ans, ref):
        return True
    kws = [normalize(k) for k in (keywords or []) if normalize(k)]
    if kws:
        words = ans.split()
        return all(_contains_keyword(words, k) for k in kws)
    return False


def check_multiple_choice(chosen: str, correct: str) -> bool:
    """Выбор варианта — точное совпадение."""
    return chosen == correct
