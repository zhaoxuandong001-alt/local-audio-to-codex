@echo off
setlocal
cd /d "%~dp0"

set "VENV_PYTHON=%LocalAppData%\AudioToBrief\venv\Scripts\python.exe"
if not exist "%VENV_PYTHON%" (
  echo.
  echo The local environment is missing. Run install_windows.bat first.
  echo.
  pause
  exit /b 1
)

"%VENV_PYTHON%" "skills\audio-to-brief\scripts\transcribe.py" %*
set "EXIT_CODE=%ERRORLEVEL%"
echo.
pause
exit /b %EXIT_CODE%
