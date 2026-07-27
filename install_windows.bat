@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE="
if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python311\python.exe"
if not defined PYTHON_EXE if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PYTHON_EXE if exist "%LocalAppData%\Programs\Python\Python310\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python310\python.exe"
if not defined PYTHON_EXE set "PYTHON_EXE=python"

set "VENV_DIR=%LocalAppData%\LocalAudioToAI\venv"
set "VENV_PYTHON=%VENV_DIR%\Scripts\python.exe"

"%PYTHON_EXE%" --version >nul 2>&1
if errorlevel 1 (
  echo.
  echo Python was not found. Install Python 3.11 from https://www.python.org/downloads/
  echo During installation, select "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)

"%PYTHON_EXE%" -c "import sys; raise SystemExit(0 if sys.version_info[:2] in ((3, 10), (3, 11), (3, 12)) else 1)"
if errorlevel 1 (
  echo.
  echo Python 3.10, 3.11, or 3.12 is required. Python 3.11 is recommended.
  echo.
  pause
  exit /b 1
)

echo Creating the local tool environment outside OneDrive...
if not exist "%VENV_PYTHON%" "%PYTHON_EXE%" -m venv "%VENV_DIR%"
if errorlevel 1 goto :failed

echo Installing faster-whisper...
"%VENV_PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto :failed
"%VENV_PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 goto :failed

echo.
echo Installation complete. Put a recording in recordings and run run_windows.bat.
echo For optional Speaker 1 / Speaker 2 labels, run install_speaker_labels_windows.bat.
echo.
pause
exit /b 0

:failed
echo.
echo Installation failed. Copy the error above when asking for help.
echo.
pause
exit /b 1
