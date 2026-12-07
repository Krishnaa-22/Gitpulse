@echo off
setlocal
cd /d "%~dp0"
title GitPulse Backend
color 0B
set "PYTHONPATH=%~dp0;%~dp0apps\api-gateway;%PYTHONPATH%"

echo [GitPulse Backend] Starting FastAPI on http://127.0.0.1:8000
echo [GitPulse Backend] API docs: http://127.0.0.1:8000/docs
echo.

"%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir "%~dp0apps\api-gateway" --reload --host 127.0.0.1 --port 8000

set "ERR=%ERRORLEVEL%"
echo.
if not "%ERR%"=="0" echo [ERROR] Backend exited with code %ERR%.
echo Press any key to close this window.
pause >nul
endlocal
