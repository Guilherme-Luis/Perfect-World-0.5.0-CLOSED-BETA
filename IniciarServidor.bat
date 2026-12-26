@echo off
rem Servidor local do Perfect World 0.5.0 Closed Beta (junho de 2005), porta 29050. Use -v para registrar cada pacote.
title Servidor PW 0.5.0 local
netstat -an | "%SystemRoot%\System32\find.exe" "127.0.0.1:29050" | "%SystemRoot%\System32\find.exe" "LISTENING" >nul
if not errorlevel 1 (
  echo O servidor ja esta rodando em outra janela.
  timeout /t 5 >nul
  exit /b
)
cd /d "%~dp0server"
rem escolhe o Python uma vez so: antes, "py ... || python ..." abria um segundo servidor quando o primeiro terminava com erro
set "PY="
if exist "%~dp0tools\venv\Scripts\python.exe" set PY="%~dp0tools\venv\Scripts\python.exe"
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY set "PY=python"
%PY% -m pwserver.main %*
if errorlevel 1 pause
