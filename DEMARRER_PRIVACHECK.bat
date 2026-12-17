@echo off
chcp 65001 >nul
cd /d "%~dp0"
title PRIVACHECK AI
echo ===============================================
echo          PRIVACHECK AI - RGPD Assistant
echo ===============================================
where python >nul 2>nul
if errorlevel 1 (
  echo Python est introuvable. Installez Python 3.10+ et cochez "Add Python to PATH".
  pause
  exit /b 1
)
if not exist .venv (
  echo Creation de l'environnement virtuel...
  python -m venv .venv
  if errorlevel 1 goto error
)
call .venv\Scripts\activate.bat
if not exist .venv\installed.ok (
  echo Installation des dependances...
  python -m pip install --upgrade pip
  pip install -r requirements.txt
  if errorlevel 1 goto error
  echo ok>.venv\installed.ok
)
if not exist .env copy .env.example .env >nul
echo.
echo Demarrage de PRIVACHECK sur http://127.0.0.1:8000
start "" http://127.0.0.1:8000
python -m uvicorn app:app --host 127.0.0.1 --port 8000
goto end
:error
echo.
echo Une erreur est survenue pendant l'installation. Verifiez votre connexion et Python.
pause
:end
