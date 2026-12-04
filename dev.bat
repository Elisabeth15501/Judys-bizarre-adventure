@echo off
cd /d "%~dp0"
if not exist ".venv" (
  echo [dev] creating venv...
  python -m venv .venv
)
call .venv\Scripts\activate.bat
python scripts\serve.py %*
