@echo off
rem Perfect World 0.5.0 Closed Beta: instala o cliente (a partir do Perfect-world2_closebeta047.rar, ou dos
rem CDs data1.cab + data2.cab, so na primeira vez), prepara-o, abre o servidor numa janela propria e depois o jogo.
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python 3 nao encontrado. Instale o Python 3.10 ou mais novo: https://www.python.org/downloads/
  pause
  exit /b 1
)
if not exist "pw-2005\element\ElementClient.exe" (
  %PY% tools\install_client.py
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
%PY% tools\setup_client.py
if errorlevel 1 (
  pause
  exit /b 1
)
netstat -an | "%SystemRoot%\System32\find.exe" "127.0.0.1:29050" | "%SystemRoot%\System32\find.exe" "LISTENING" >nul
if errorlevel 1 (
  start "Servidor PW 0.5.0 local" cmd /c ""%~dp0IniciarServidor.bat""
  timeout /t 5 /nobreak >nul
)
rem "game:pw" e o argumento que o launcher original passa; sem ele o cliente pede para abrir o Launcher
start "" /d "%~dp0pw-2005\element" "%~dp0pw-2005\element\ElementClient.exe" game:pw
