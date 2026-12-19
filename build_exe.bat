@echo off
REM ============================================================
REM  Baut SoundBirdQuiz.exe  (im Ordner dist\)
REM  Einfach doppelklicken oder im Terminal: build_exe.bat
REM ============================================================
cd /d "%~dp0"

REM Neueste Artenliste nehmen (Europ_Species_4.csv vor Europ_Species_3.csv)
set CSV=
if exist data\Europ_Species_3.csv set CSV=data\Europ_Species_3.csv
if exist data\Europ_Species_4.csv set CSV=data\Europ_Species_4.csv
if "%CSV%"=="" (
    echo FEHLER: data\Europ_Species_4.csv fehlt. Bitte zuerst dorthin kopieren.
    pause
    exit /b 1
)

REM Eigene, saubere Python-Umgebung nur fuer den Build (haelt die .exe kleiner)
if not exist .venv-build (
    py -m venv .venv-build
)
call .venv-build\Scripts\activate.bat
python -m pip install --upgrade pip
REM flet-cli liefert den Befehl "flet pack", flet-desktop das Programmfenster.
REM Beide sind NICHT automatisch in "flet" enthalten.
python -m pip install -r requirements.txt pyinstaller "flet-cli==1.1.2" "flet-desktop==1.1.2"
if errorlevel 1 (
    echo.
    echo FEHLER: Die Pakete konnten nicht installiert werden. Siehe Meldungen oben.
    pause
    exit /b 1
)

REM Fehler in flet-cli 1.1.2 beheben ("binary mode doesn't take an encoding argument")
python tools\fix_flet_pack.py

set ICON=
if exist assets\icon.ico set ICON=--icon assets\icon.ico

flet pack main.py --name SoundBirdQuiz %ICON% ^
    --product-name "Sound-BirdQuiz" --product-version 3.13 ^
    --add-data "assets:assets" ^
    --add-data "%CSV%:data" ^
    --add-data "data\species_lists.json:data" ^
    -y

if not exist dist\SoundBirdQuiz.exe (
    echo.
    echo FEHLER: Es wurde keine .exe erzeugt. Bitte die Meldungen oben pruefen
    echo bzw. davon einen Screenshot machen.
    pause
    exit /b 1
)

echo.
echo Fertig! Die Datei liegt hier: %~dp0dist\SoundBirdQuiz.exe
pause
