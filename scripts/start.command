#!/bin/sh
# Двойной клик по этому файлу запускает сервер и открывает сайт в браузере.
cd "$(dirname "$0")/.."
(sleep 2 && open "http://127.0.0.1:8000") &
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
