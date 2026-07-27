@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo.
  echo The local environment is missing. Run install_windows.bat first.
  echo.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" "skills\local-audio-to-codex\scripts\transcribe.py" %*
set "EXIT_CODE=%ERRORLEVEL%"
echo.
pause
exit /b %EXIT_CODE%
