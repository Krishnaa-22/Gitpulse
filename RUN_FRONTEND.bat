@echo off
setlocal
cd /d "%~dp0apps\frontend"
title GitPulse Frontend
color 09

echo [GitPulse Frontend] Starting Next.js on http://127.0.0.1:3000
echo.

call npm.cmd run dev

set "ERR=%ERRORLEVEL%"
echo.
if not "%ERR%"=="0" echo [ERROR] Frontend exited with code %ERR%.
echo Press any key to close this window.
pause >nul
endlocal
