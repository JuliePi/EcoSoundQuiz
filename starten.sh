#!/usr/bin/env bash
# Eco Sound Quiz starten. Aufruf im Terminal:  bash starten.sh
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
    echo "Das Quiz ist noch nicht eingerichtet. Bitte zuerst ausfuehren:  bash einrichten.sh"
    exit 1
fi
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
    exit 1
fi
# Immer das Python aus .venv nehmen, egal ob Conda gerade aktiv ist
exec .venv/bin/python main.py
