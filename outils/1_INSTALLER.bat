@echo off
setlocal
cd /d "%~dp0.."
title ColdChain - Demarrage local
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"
echo ColdChain - Installation et demarrage local
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" installer.py --installation
  goto fin
)
py -3 -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>nul
if not errorlevel 1 (
  py -3 installer.py --installation
  goto fin
)
python -c "import sys;sys.exit(sys.version_info[:2] < (3,10))" >nul 2>nul
if errorlevel 1 goto absent
python installer.py --installation
:fin
if errorlevel 1 goto erreur
pause
exit /b 0
:absent
echo Python est introuvable. Installez Python 3.12 pour Windows avec pip et Add Python to PATH.
echo https://www.python.org/downloads/windows/
pause
exit /b 1
:erreur
echo Demarrage interrompu. Verifiez que le dossier est extrait et que Python et Internet sont disponibles.
pause
exit /b 1
