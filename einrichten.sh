#!/usr/bin/env bash
# ============================================================
#  Eco Sound Quiz einrichten (nur einmal noetig)
#  Legt die Python-Umgebung .venv an und installiert alle Pakete.
#  Aufruf im Terminal:  bash einrichten.sh
# ============================================================
cd "$(dirname "$0")" || exit 1

# --- Schreibrechte im Quiz-Ordner pruefen --------------------------------
# (passiert z.B., wenn der Ordner mit sudo kopiert oder entpackt wurde)
# Eigene Dateien schreibbar machen (hilft, wenn Ordner z.B. vom Stick kamen und
# keine Schreibrechte mitgebracht haben). Fehler hier sind egal, wir pruefen gleich.
chmod -R u+rwX . 2>/dev/null
NICHT_SCHREIBBAR=$(find . -path ./.venv -prune -o ! -writable -print -quit 2>/dev/null)
if [ -n "$NICHT_SCHREIBBAR" ]; then
    echo "FEHLER: Du hast keine Schreibrechte im Quiz-Ordner (z.B. $NICHT_SCHREIBBAR)."
    echo
    echo "Bitte einmal diese beiden Befehle ausfuehren:"
    echo "  sudo chown -R \"$(id -un):$(id -gn)\" \"$(pwd -P)\""
    echo "  chmod -R u+rwX \"$(pwd -P)\""
    echo
    echo "Liegt der Ordner auf einem USB-Stick oder einer Windows-Partition? Dann zuerst"
    echo "in den Persoenlichen Ordner kopieren (z.B. nach ~/EcoSoundQuiz) und dort starten."
    echo
    echo "Zur Fehlersuche:"
    ls -ld "$(pwd -P)" "$(pwd -P)/data" 2>&1 | sed 's/^/  /'
    echo "  Dateisystem: $(df -T . 2>/dev/null | awk 'NR==2 {print $2}')"
    echo "Danach nochmal:  bash einrichten.sh"
    exit 1
fi

# --- Python waehlen ----------------------------------------------------------
# Ist eine Conda-Umgebung aktiv (z.B. "(base)" vorne im Terminal), nehmen wir
# lieber das Python von Ubuntu, damit sich Conda und das Quiz nicht in die Quere kommen.
PY=python3
if [ -n "$CONDA_PREFIX" ] || [ -n "$CONDA_DEFAULT_ENV" ]; then
    echo "HINWEIS: Eine Conda-Umgebung ist aktiv (${CONDA_DEFAULT_ENV:-conda})."
    if [ -x /usr/bin/python3 ] && /usr/bin/python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
        PY=/usr/bin/python3
        echo "Ich nehme stattdessen das Python von Ubuntu: $PY"
    else
        echo "Ich nehme das Conda-Python. Falls es Probleme gibt: erst 'conda deactivate',"
        echo "dann den Ordner .venv loeschen und 'bash einrichten.sh' nochmal starten."
    fi
    echo
fi

if ! command -v "$PY" >/dev/null 2>&1; then
    echo "FEHLER: python3 wurde nicht gefunden."
    echo "Bitte installieren:  sudo apt install python3 python3-venv python3-pip"
    exit 1
fi

if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
    echo "FEHLER: Deine Python-Version ist zu alt (mindestens 3.10 noetig):"
    "$PY" --version
    exit 1
fi
echo "Gefunden: $("$PY" --version)"

# Systembibliotheken fuer Fenster und Ton pruefen (nur Hinweis)
LDC=$(command -v ldconfig || echo /sbin/ldconfig)
fehlt=""
if [ -x "$LDC" ]; then
    LIBS=$("$LDC" -p 2>/dev/null)
    echo "$LIBS" | grep -q "libmpv.so"         || fehlt="$fehlt libmpv"
    echo "$LIBS" | grep -q "libgstreamer-1.0"  || fehlt="$fehlt gstreamer"
    echo "$LIBS" | grep -q "libsecret-1.so"    || fehlt="$fehlt libsecret"
fi
if [ -n "$fehlt" ]; then
    echo
    echo "HINWEIS: Es fehlen Systempakete:$fehlt"
    echo "Ohne sie startet das Quizfenster nicht oder es gibt keinen Ton. Bitte ausfuehren:"
    echo "  sudo apt install libmpv2 libgstreamer-plugins-base1.0-0 gstreamer1.0-plugins-good libsecret-1-0"
    echo "  (Ubuntu 22.04 / Mint 21: libmpv1 statt libmpv2)"
    echo "Die Einrichtung laeuft trotzdem weiter."
    echo
fi

# Eine alte .venv, die mit Conda-Python gebaut wurde, ersetzen, wenn wir jetzt Ubuntu-Python nehmen
if [ "$PY" = /usr/bin/python3 ] && [ -f .venv/pyvenv.cfg ] && grep -qiE "conda|mamba" .venv/pyvenv.cfg; then
    echo "Die vorhandene .venv wurde mit Conda gebaut. Ich lege sie neu an ..."
    rm -rf .venv
fi

if [ ! -x .venv/bin/python ]; then
    echo "Lege die Python-Umgebung .venv an ..."
    if ! "$PY" -m venv .venv; then
        rm -rf .venv
        echo
        echo "FEHLER: Die Python-Umgebung konnte nicht angelegt werden."
        echo "Bitte installieren:  sudo apt install python3-venv python3-pip"
        echo "und danach nochmal:  bash einrichten.sh"
        exit 1
    fi
fi

.venv/bin/python -m pip install --upgrade pip
if ! .venv/bin/python -m pip install -r requirements.txt; then
    echo
    echo "FEHLER: Die Pakete konnten nicht installiert werden. Siehe Meldungen oben."
    echo "Ist der Rechner mit dem Internet verbunden?"
    exit 1
fi

echo
echo "============================================================"
echo " Fertig! Starte das Quiz jetzt mit:  bash starten.sh"
echo " Beim ersten Start: Zahnrad unten links - Xeno-Canto API-Key eintragen."
echo "============================================================"
