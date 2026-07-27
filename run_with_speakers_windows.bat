@echo off
setlocal
cd /d "%~dp0"

call run_windows.bat --speaker-labels %*
exit /b %ERRORLEVEL%
