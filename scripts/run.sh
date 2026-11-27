#!/bin/sh
# Запуск проекта одной командой (macOS и Linux): sh scripts/run.sh
# Создаёт .venv, ставит зависимости, при первом запуске создаёт демо-данные и стартует сервер.
# Порт можно поменять: PORT=8080 sh scripts/run.sh
set -e
cd "$(dirname "$0")/.."
PORT="${PORT:-8000}"

pick_python() {   # первый найденный Python 3.11 или новее
  for c in python3.13 python3.12 python3.11 python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      echo "$c"; return 0
    fi
  done
  return 1
}

if [ ! -x .venv/bin/python ]; then
  PY=$(pick_python) || { echo "Нужен Python 3.11 или новее (https://www.python.org/downloads/)."; exit 1; }
  echo "Создаю окружение .venv ($PY)..."
  "$PY" -m venv .venv
fi
VPY=.venv/bin/python

if ! "$VPY" -c "import fastapi, uvicorn, pydantic, dotenv" 2>/dev/null; then
  echo "Устанавливаю зависимости..."
  "$VPY" -m pip --version >/dev/null 2>&1 || "$VPY" -m ensurepip --upgrade
  "$VPY" -m pip install -r requirements.txt
fi

"$VPY" scripts/reset_demo.py --if-empty

echo "Открой в браузере: http://127.0.0.1:$PORT   (остановить: Ctrl+C)"
exec "$VPY" -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT"
