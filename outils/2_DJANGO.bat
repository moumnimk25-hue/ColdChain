@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" goto absent
echo Ouvrez http://127.0.0.1:8000/ apres le demarrage de Django.
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000 --insecure --noreload
pause
exit /b
:absent
echo Lancez d'abord 1_INSTALLER.bat.
pause
exit /b 1
