@echo off
rem wp - web-pilot wrapper for Windows
setlocal
set "HERE=%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%HERE%scripts\web_pilot.py" %*
) else (
  python "%HERE%scripts\web_pilot.py" %*
)
exit /b %errorlevel%
