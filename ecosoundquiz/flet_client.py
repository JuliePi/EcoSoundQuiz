"""Flet-Programmfenster beim ersten Start sicher vorbereiten.

Beim allerersten Start lädt Flet sein Programmfenster (ca. 100 MB) herunter, entpackt es
in einen Hilfsordner und benennt ihn dann in ~/.flet/client/flet-desktop-… um.
Unter Windows blockiert der Virenscanner (Defender) die frisch entpackten Dateien oft
ein paar Sekunden lang. Dann schlägt das Umbenennen mit "Zugriff verweigert" (WinError 5)
fehl. Hier räumen wir übrig gebliebene Hilfsordner weg und versuchen es noch einmal.

Außerdem prüfen wir, ob alle Dateien da sind: Flet selbst hält jeden vorhandenen Ordner für
vollständig, ein halb entpackter würde sonst bei jedem Start mit "Datei nicht gefunden" scheitern.
"""
import os
import re
import shutil
import sys
import time
import uuid
import zipfile
from pathlib import Path

CLIENT_DIR = Path.home() / ".flet" / "client"
# Hilfsordner von abgebrochenen Versuchen: <Name>.<8 Zufallszeichen>
_TEMP_RE = re.compile(r"^flet-desktop-.+\.[A-Za-z0-9]{8}$")
LEFTOVER_AGE = 3600     # Sekunden. Jüngere Hilfsordner kann ein zweiter Start gerade noch entpacken!


def _cleanup_leftovers() -> None:
    if not CLIENT_DIR.is_dir():
        return
    for p in CLIENT_DIR.iterdir():
        try:
            if _TEMP_RE.match(p.name) and p.is_dir() and time.time() - p.stat().st_mtime > LEFTOVER_AGE:
                shutil.rmtree(p, ignore_errors=True)
        except OSError:          # inzwischen fertig entpackt und umbenannt
            pass


def _is_complete(cache: Path, flet_desktop) -> bool:
    """Sind alle Dateien des Programmfensters da? (Ohne mitgeliefertes ZIP, z.B. am Mac: nur das Nötigste.)"""
    if sys.platform != "win32":
        return any(cache.iterdir())
    archive = os.path.join(flet_desktop.get_package_bin_dir(), flet_desktop.get_artifact_filename())
    if not os.path.exists(archive):
        return (cache / "flet" / "flet.exe").is_file()
    with zipfile.ZipFile(archive) as zf:
        files = [(cache / i.filename, i.file_size) for i in zf.infolist() if not i.is_dir()]
    return all(path.is_file() and path.stat().st_size == size for path, size in files)


def _discard(cache: Path) -> None:
    """Unvollständigen Ordner entfernen. Erst umbenennen: ist er in Benutzung, scheitert das, ohne etwas zu löschen."""
    trash = cache.with_name(f".trash-{uuid.uuid4().hex[:8]}")
    cache.rename(trash)
    shutil.rmtree(trash, ignore_errors=True)


def _fail(message: str) -> None:
    """Meldung zeigen und beenden. Die fertige .exe hat keine Konsole, dort als Fenster."""
    if sys.platform == "win32" and sys.stderr is None:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, "EcoSoundQuiz", 0x10)
    else:
        print(f"\n{message}\n", file=sys.stderr)
    raise SystemExit(1)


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
            for _ in range(2):
                cache = ensure()
                if _is_complete(cache, flet_desktop):
                    return
                _discard(cache)      # gleich noch einmal frisch entpacken
            raise OSError("incomplete files")
        except OSError as e:
            if attempt == attempts:
                _fail("The program window could not be prepared.\n"
                      f"({e})\n\n"
                      "Please close all EcoSoundQuiz windows, delete the folder\n"
                      f"{CLIENT_DIR}\n"
                      "and start the quiz again. If that does not help, your virus scanner is probably "
                      "blocking the files. See \"Troubleshooting\" in the README.")
            wait = 5 * attempt
            print(f"Das Programmfenster ist noch gesperrt (Virenscan?). "
                  f"Neuer Versuch {attempt + 1} von {attempts} in {wait} Sekunden ...")
            time.sleep(wait)
