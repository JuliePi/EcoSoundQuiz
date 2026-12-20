@echo off
chcp 65001 >nul
REM ============================================================
REM  Eco Sound Quiz einrichten (nur einmal noetig)
REM  Legt die Python-Umgebung .venv an und installiert alle Pakete.
REM ============================================================
cd /d "%~dp0"

REM Python waehlen: am liebsten 3.12 (damit ist alles getestet), sonst 3.13/3.14/3.11/3.10,
REM sonst das Standard-Python.
set "PY="
where py >nul 2>nul
if not errorlevel 1 (
    for %%V in (3.12 3.13 3.14 3.11 3.10) do (
        if not defined PY (
            py -%%V --version >nul 2>nul && set "PY=py -%%V"
        )
    )
    if not defined PY set "PY=py"
) else (
    set "PY=python"
)
%PY% --version >nul 2>nul
if errorlevel 1 (
    echo.
    echo FEHLER: Python wurde nicht gefunden.
    echo Bitte Python 3.12 von https://www.python.org/downloads/windows/ installieren
    echo und dabei den Haken "Add python.exe to PATH" setzen. Danach nochmal starten.
    pause
    exit /b 1
)

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
    echo.
    echo FEHLER: Deine Python-Version ist zu alt. Bitte Python 3.12 installieren.
    %PY% --version
    pause
    exit /b 1
)

echo Gefunden:
%PY% --version
echo.

if not exist .venv (
    echo Lege die Python-Umgebung .venv an ...
    %PY% -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo FEHLER: Die Pakete konnten nicht installiert werden. Siehe Meldungen oben.
    echo Ist der Rechner mit dem Internet verbunden?
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  Fertig! Starte das Quiz jetzt mit EcoSoundQuiz_starten.bat
echo  Beim ersten Start: Zahnrad unten links - Xeno-Canto API-Key eintragen.
echo ============================================================
pause
