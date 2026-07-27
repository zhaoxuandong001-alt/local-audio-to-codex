@echo off
setlocal
cd /d "%~dp0"

set "VENV_PYTHON=%LocalAppData%\LocalAudioToCodex\venv\Scripts\python.exe"
if not exist "%VENV_PYTHON%" (
  echo.
  echo The base environment is missing. Run install_windows.bat first.
  echo.
  pause
  exit /b 1
)

echo Installing optional pyannote speaker-label support...
echo This download is much larger than the base faster-whisper installation.
"%VENV_PYTHON%" -m pip install -r requirements-speakers.txt
if errorlevel 1 goto :failed

"%VENV_PYTHON%" -c "import torch; print('Speaker detection device:', 'NVIDIA GPU' if torch.cuda.is_available() else 'CPU')"
if errorlevel 1 goto :failed

echo.
echo Speaker-label support is installed.
echo Before first use, accept the Community-1 model terms on Hugging Face.
echo Run setup_huggingface_token_windows.bat once to save your token in the Hugging Face login cache.
echo Then double-click run_with_speakers_windows.bat.
echo.
pause
exit /b 0

:failed
echo.
echo Optional speaker-label installation failed. Copy the error above when asking for help.
echo.
pause
exit /b 1
