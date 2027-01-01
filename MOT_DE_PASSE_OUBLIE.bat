@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto absent
".venv\Scripts\python.exe" manage.py changepassword admin
pause
exit /b
:absent
echo Lancez DEMARRER.bat pour la premiere installation.
pause
exit /b 1
