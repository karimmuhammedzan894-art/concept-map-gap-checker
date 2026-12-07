"""Настройки приложения: читаются из переменных окружения / файла .env."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Корень проекта = папка, в которой лежит каталог app/
PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    storage_backend: str  # "json" (в будущем "sql")
    data_dir: Path        # где лежат JSON-файлы
    seed_demo: bool       # создавать демо-графы при первом запуске
    explainer: str = "local"                                # "local" или "llm"
    anthropic_api_key: str = field(default="", repr=False)  # только из .env, нигде не логируется
    explain_model: str = "claude-sonnet-5-5"


def load_settings() -> Settings:
    """Читаем .env и собираем настройки. Вызывается при каждом создании репозитория,
    поэтому тесты могут подменять переменные окружения."""
    load_dotenv(PROJECT_ROOT / ".env")
    data_dir = Path(os.getenv("DATA_DIR", "data"))
    if not data_dir.is_absolute():
        data_dir = PROJECT_ROOT / data_dir
    return Settings(
        storage_backend=os.getenv("STORAGE_BACKEND", "json").lower(),
        data_dir=data_dir,
        seed_demo=os.getenv("SEED_DEMO", "1").lower() not in ("0", "false", "no"),
        explainer=os.getenv("EXPLAINER", "local").strip().lower(),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", "").strip(),
        explain_model=os.getenv("EXPLAIN_MODEL", "").strip() or "claude-sonnet-5-5",
    )
