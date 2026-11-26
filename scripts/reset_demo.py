"""Сброс демо-данных: python scripts/reset_demo.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import PROJECT_ROOT  # noqa: E402
from app.dependencies import get_attempt_repository, get_graph_repository  # noqa: E402
from app.demo import reset_demo  # noqa: E402

if __name__ == "__main__":
    ids = reset_demo(PROJECT_ROOT / "data" / "demo", get_graph_repository(), get_attempt_repository())
    print("Демо-графы восстановлены:", ", ".join(ids))
