@echo off
setlocal
cd /d "%~dp0"

set "VENV_PYTHON=%LocalAppData%\LocalAudioToCodex\venv\Scripts\python.exe"
if not exist "%VENV_PYTHON%" (
  echo.
  echo The local environment is missing. Run install_windows.bat first.
  echo.
  pause
  exit /b 1
)

echo.
echo Paste your Hugging Face token when asked. Your input will be hidden.
echo.
"%VENV_PYTHON%" -c "from huggingface_hub import login; login()"
if errorlevel 1 (
  echo.
  echo Hugging Face login failed. Confirm the token and try again.
  echo.
  pause
  exit /b 1
)

echo.
echo Hugging Face token saved for this Windows user.
echo.
pause
