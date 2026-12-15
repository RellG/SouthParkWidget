@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Create the virtual environment and install requirements as described in README.md.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "garrison_widget.py"
