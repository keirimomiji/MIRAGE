@echo off
rem Opens the read-only MIRAGE monitor in its own window (no console). Closing the window stops it.
cd /d "%~dp0"
start "" "%~dp0.venv\Scripts\pythonw.exe" -m mirage monitor --app
