"""Flet-Programmfenster beim ersten Start sicher vorbereiten.

Beim allerersten Start lädt Flet sein Programmfenster (ca. 100 MB) herunter, entpackt es
in einen Hilfsordner und benennt ihn dann in ~/.flet/client/flet-desktop-… um.
Unter Windows blockiert der Virenscanner (Defender) die frisch entpackten Dateien oft
ein paar Sekunden lang. Dann schlägt das Umbenennen mit "Zugriff verweigert" (WinError 5)
fehl. Hier räumen wir übrig gebliebene Hilfsordner weg und versuchen es noch einmal.
"""
import re
import shutil
import sys
import time
from pathlib import Path

CLIENT_DIR = Path.home() / ".flet" / "client"
# Hilfsordner von abgebrochenen Versuchen: <Name>.<8 Zufallszeichen>
_TEMP_RE = re.compile(r"^flet-desktop-.+\.[A-Za-z0-9]{8}$")


def _cleanup_leftovers() -> None:
    if not CLIENT_DIR.is_dir():
        return
    for p in CLIENT_DIR.iterdir():
        if p.is_dir() and _TEMP_RE.match(p.name):
            shutil.rmtree(p, ignore_errors=True)


def prepare(attempts: int = 4) -> None:
    """Sorgt dafür, dass das Flet-Programmfenster entpackt bereitliegt."""
    try:
        import flet_desktop
    except ImportError:          # z.B. reiner Web-Modus
        return
    ensure = getattr(flet_desktop, "ensure_client_cached", None)
    if ensure is None:           # andere Flet-Version: Flet macht es dann selbst
        return

    for attempt in range(1, attempts + 1):
        _cleanup_leftovers()
        try:
            ensure()
            return
        except OSError as e:
            if attempt == attempts:
                print(
                    "\nFEHLER: Das Flet-Programmfenster konnte nicht vorbereitet werden.\n"
                    f"({e})\n\n"
                    "Bitte alle Quiz-Fenster schließen, den Ordner\n"
                    f"  {CLIENT_DIR}\n"
                    "löschen und das Quiz nochmal starten. Hilft das nicht, blockiert vermutlich\n"
                    "der Virenschutz die Dateien. Siehe README, Abschnitt 'Wenn etwas nicht klappt'.\n",
                    file=sys.stderr,
                )
                raise SystemExit(1)
            wait = 5 * attempt
            print(f"Das Programmfenster ist noch gesperrt (Virenscan?). "
                  f"Neuer Versuch {attempt + 1} von {attempts} in {wait} Sekunden ...")
            time.sleep(wait)
