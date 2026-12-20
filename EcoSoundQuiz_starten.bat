@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (
    echo Das Quiz ist noch nicht eingerichtet. Bitte zuerst Einrichten.bat doppelklicken.
    pause
    exit /b 1
)
call .venv\Scripts\activate.bat
python main.py
if errorlevel 1 pause
