@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
  set "PYTHON=.venv\Scripts\python.exe"
) else (
  set "PYTHON=python"
)

start "Break the Classifier v3" /min %PYTHON% -m uvicorn app:app --host 127.0.0.1 --port 8770
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:8770"
endlocal
