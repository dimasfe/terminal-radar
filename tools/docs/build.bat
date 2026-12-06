@echo off
cd /d "%~dp0"
if not exist .venv (
  echo [docs] Membuat virtual environment...
  python -m venv .venv
  .venv\Scripts\python -m pip install -q -r requirements.txt
)
if not exist node_modules (
  echo [docs] Memasang docx...
  call npm install --silent
)
.venv\Scripts\python build.py %*
