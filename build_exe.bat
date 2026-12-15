@echo off
REM ============================================================
REM  Baut SoundBirdQuiz.exe  (im Ordner dist\)
REM  Einfach doppelklicken oder im Terminal: build_exe.bat
REM ============================================================
cd /d "%~dp0"

REM Eigene, saubere Python-Umgebung nur fuer den Build (haelt die .exe kleiner)
if not exist .venv-build (
    py -m venv .venv-build
)
call .venv-build\Scripts\activate.bat
python -m pip install --upgrade pip
REM requirements-build.txt: PyInstaller und flet-cli ("flet pack").
REM flet-desktop (das Programmfenster) steht in requirements.txt.
python -m pip install -r requirements.txt -r requirements-build.txt
if errorlevel 1 (
    echo.
    echo FEHLER: Die Pakete konnten nicht installiert werden. Siehe Meldungen oben.
    pause
    exit /b 1
)

python tools\build_exe.py
if errorlevel 1 (
    echo.
    echo FEHLER: Es wurde keine .exe erzeugt. Bitte die Meldungen oben pruefen
    echo bzw. davon einen Screenshot machen.
    pause
    exit /b 1
)

echo.
echo Fertig! Die Datei liegt hier: %~dp0dist\SoundBirdQuiz.exe
pause
