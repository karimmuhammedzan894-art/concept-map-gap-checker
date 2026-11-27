"""Сброс демо-данных.
  python scripts/reset_demo.py             — восстановить демо-графы и стереть прогресс по ним
  python scripts/reset_demo.py --if-empty  — создать демо только если графов ещё нет (для run.sh / run.bat)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import PROJECT_ROOT  # noqa: E402
from app.demo import reset_demo, seed_if_empty  # noqa: E402
from app.dependencies import get_attempt_repository, get_graph_repository  # noqa: E402

if __name__ == "__main__":
    demo_dir = PROJECT_ROOT / "data" / "demo"
    graphs, attempts = get_graph_repository(), get_attempt_repository()
    if "--if-empty" in sys.argv:
        if seed_if_empty(demo_dir, graphs, attempts):
            print("Первый запуск: созданы демо-графы.")
    else:
        print("Демо-графы восстановлены:", ", ".join(reset_demo(demo_dir, graphs, attempts)))
