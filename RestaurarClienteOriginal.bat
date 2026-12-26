@echo off
rem Desfaz as alteracoes feitas no cliente 0.5.0 (endereco/porta do servidor, fonte padrao e modo janela).
cd /d "%~dp0pw-2005\element"
if exist dbserver.conf.orig copy /y dbserver.conf.orig dbserver.conf >nul
if exist ElementClient.exe.orig copy /y ElementClient.exe.orig ElementClient.exe >nul
if exist userdata\SystemSettings.ini del userdata\SystemSettings.ini
echo Arquivos originais do cliente restaurados.
pause
