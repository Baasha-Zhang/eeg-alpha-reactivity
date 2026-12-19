@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m src.run_all --subjects 1-30 --workers 8 --skip-existing
pause
