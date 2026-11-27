@echo off
rem Запуск проекта одной командой (Windows): scripts\run.bat
rem Создаёт .venv, ставит зависимости, при первом запуске создаёт демо-данные и стартует сервер.
setlocal
cd /d "%~dp0\.."
if "%PORT%"=="" set PORT=8000

if not exist .venv\Scripts\python.exe (
  echo Creating .venv ...
  where py >nul 2>nul
  if not errorlevel 1 (
    py -3 -m venv .venv
  ) else (
    python -m venv .venv
  )
  if errorlevel 1 goto nopython
)
.venv\Scripts\python.exe -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 goto nopython

.venv\Scripts\python.exe -c "import fastapi, uvicorn, pydantic, dotenv" 2>nul
if errorlevel 1 (
  echo Installing dependencies ...
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 exit /b 1
)

.venv\Scripts\python.exe scripts\reset_demo.py --if-empty
echo Open http://127.0.0.1:%PORT%   (stop: Ctrl+C)
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port %PORT%
exit /b 0

:nopython
echo Python 3.11 or newer is required: https://www.python.org/downloads/
exit /b 1
