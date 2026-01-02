\
@echo off
setlocal
if not exist .venv (
  echo Creating venv...
  python -m venv .venv
)
call .venv\Scripts\activate
pip install -r requirements.txt
if not exist .env (
  copy .env.example .env
)
python src\ingest_blocks.py
