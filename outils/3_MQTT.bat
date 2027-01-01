@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" goto absent
echo Mosquitto doit deja etre en cours. Gardez un seul terminal MQTT ouvert.
".venv\Scripts\python.exe" manage.py mqtt_subscriber
pause
exit /b
:absent
echo Lancez d'abord 1_INSTALLER.bat.
pause
exit /b 1
