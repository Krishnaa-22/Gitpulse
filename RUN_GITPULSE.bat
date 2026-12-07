@echo off
setlocal
cd /d "%~dp0"
title GitPulse Launcher
color 0A

echo ========================================
echo   GitPulse - starting full stack
echo ========================================
echo.

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Python virtual environment not found.
  echo Run the first-time setup commands from README.md first.
  echo.
  pause
  exit /b 1
)

if not exist "apps\frontend\node_modules" (
  echo [ERROR] Frontend dependencies not found.
  echo Run: cd apps\frontend ^&^& npm install
  echo.
  pause
  exit /b 1
)

start "GitPulse Backend" cmd /k call "%~dp0RUN_BACKEND.bat"
timeout /t 2 /nobreak >nul
start "GitPulse Frontend" cmd /k call "%~dp0RUN_FRONTEND.bat"
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:3000/dashboard"

echo GitPulse backend and frontend were launched in separate windows.
echo You can close this launcher.
timeout /t 2 /nobreak >nul
endlocal
