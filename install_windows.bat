@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE="
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PYTHON_EXE if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python311\python.exe"
if not defined PYTHON_EXE if exist "%LocalAppData%\Programs\Python\Python310\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python310\python.exe"
if not defined PYTHON_EXE set "PYTHON_EXE=python"

"%PYTHON_EXE%" --version >nul 2>&1
if errorlevel 1 (
  echo.
  echo Python was not found. Install Python 3.11 from https://www.python.org/downloads/
  echo During installation, select "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)

"%PYTHON_EXE%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
  echo.
  echo Python 3.10 or newer is required. Python 3.11 is recommended.
  echo.
  pause
  exit /b 1
)

echo Creating local virtual environment...
"%PYTHON_EXE%" -m venv .venv
if errorlevel 1 goto :failed

echo Installing faster-whisper...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :failed

echo.
echo Installation complete. Put a recording in recordings and run run_windows.bat.
echo.
pause
exit /b 0

:failed
echo.
echo Installation failed. Copy the error above when asking for help.
echo.
pause
exit /b 1
