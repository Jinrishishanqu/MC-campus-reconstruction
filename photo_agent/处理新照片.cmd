@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0.." || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    echo Please set up the local Python environment following photo_agent\README.md.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -B -X utf8 -u -m photo_agent inbox
set "CSU_RESULT=%ERRORLEVEL%"
pause
exit /b %CSU_RESULT%
