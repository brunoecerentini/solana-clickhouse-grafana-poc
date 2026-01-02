\
@echo off
setlocal
call .venv\Scripts\activate
python src\ingest_validators.py
