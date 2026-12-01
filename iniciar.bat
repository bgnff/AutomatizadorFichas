@echo off
cd /d "%~dp0"

REM Cole sua chave da API do Gemini abaixo (entre = e o fim da linha, sem aspas)
set GEMINI_API_KEY=SUA_CHAVE_AQUI

start http://127.0.0.1:8000
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
