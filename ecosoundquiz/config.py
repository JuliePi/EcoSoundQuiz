"""Zentrale Pfade und Einstellungen.

Alle Pfade hängen am Projektordner (dort, wo main.py liegt). Dadurch ist egal,
aus welchem Ordner du das Programm startest.
"""
import json
import os
import sys
from pathlib import Path

# Im Projektordner: Ordner mit main.py. In der .exe: der entpackte Programmordner.
BASE_DIR = Path(__file__).resolve().parent.parent

# Läuft das Quiz als .exe (flet pack/PyInstaller oder flet build)?
IS_PACKAGED = getattr(sys, "frozen", False) or bool(os.getenv("FLET_APP_STORAGE_DATA"))

if IS_PACKAGED:
    # Der Programmordner einer .exe ist nur temporär bzw. schreibgeschützt.
    # Ergebnisse, Einstellungen und Cache landen deshalb im Benutzerprofil:
    # C:\Users\<Name>\AppData\Local\EcoSoundQuiz
    WRITABLE_DIR = Path(os.getenv("FLET_APP_STORAGE_DATA")
                        or Path(os.getenv("LOCALAPPDATA", Path.home())) / "EcoSoundQuiz")
else:
    WRITABLE_DIR = BASE_DIR

# --- Dinge, die du selbst ablegst -------------------------------------------
ASSETS_DIR = BASE_DIR / "assets"                  # wird von Flet ausgeliefert
MENU_IMAGES_DIR = ASSETS_DIR / "images" / "menu"  # Bilder für das Startmenü
RESULT_GIFS_DIR = ASSETS_DIR / "images" / "results"  # GIFs für die Ergebnisseite (level_1 … level_5)

DATA_DIR = BASE_DIR / "data"
# deine Artenliste: die neueste vorhandene Version wird genommen (…_4 vor …_3)
SPECIES_CSV = next((p for p in (DATA_DIR / "Europ_Species_4.csv", DATA_DIR / "Europ_Species_3.csv") if p.exists()),
                   DATA_DIR / "Europ_Species_4.csv")
# Region der Artenlisten -> Datei mit den Standardlisten. Gleicher Dateiname in data/user: vom Nutzer geänderte Fassung.
# Die Schlüssel sind dieselben wie in der CSV-Spalte "Kontinente".
REGION_LISTS = {"europe": "species_lists.json", "north_america": "species_lists_north_america.json",
                "south_america": "species_lists_south_america.json"}
DEFAULT_REGION = "europe"

# --- Dinge, die das Programm selbst anlegt ----------------------------------
USER_DIR = WRITABLE_DIR / "data" / "user"
SETTINGS_FILE = USER_DIR / "settings.json"        # letzte Quiz-Einstellungen
DB_FILE = USER_DIR / "game_results.db"            # alle Ergebnisse
CONFIG_FILE = USER_DIR / "config.json"            # z.B. Xeno-Canto API-Key
CUSTOM_LISTS_FILE = USER_DIR / "custom_lists.json"  # eigene Artenlisten (Grundeinstellungen)
NOTES_FILE = DATA_DIR / "species_notes.json"         # mitgelieferte Notizen je Art
USER_NOTES_FILE = USER_DIR / "species_notes.json"   # eigene Notizen, gelten vor den mitgelieferten
SEEDS_FILE = USER_DIR / "seeds.json"              # gespielte Seeds: Arten + Aufnahmen je Runde

CACHE_DIR = WRITABLE_DIR / "cache"                   # darf jederzeit gelöscht werden
BIRD_IMAGE_CACHE = CACHE_DIR / "bird_images"      # Wikipedia-Bilder je Art
AUDIO_CACHE = CACHE_DIR / "audio"                 # komplett geladene Aufnahmen

try:
    for _d in (USER_DIR, BIRD_IMAGE_CACHE, AUDIO_CACHE):
        _d.mkdir(parents=True, exist_ok=True)
except PermissionError as _e:
    raise SystemExit(
        f"\nFEHLER: Keine Schreibrechte für {_e.filename}\n"
        f"Das Quiz muss in seinem Ordner {WRITABLE_DIR} die Unterordner data/user und cache anlegen.\n"
        f"Linux/macOS: einmal  sudo chown -R \"$USER\" \"{WRITABLE_DIR}\"  ausführen.\n"
        f"Windows: den Ordner an einen Ort mit Schreibrechten verschieben, z.B. in Dokumente.\n"
    )
if not IS_PACKAGED:
    for _d in (MENU_IMAGES_DIR, RESULT_GIFS_DIR):
        _d.mkdir(parents=True, exist_ok=True)


def _load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def get_xc_api_key() -> str:
    """Xeno-Canto API-Key: zuerst Umgebungsvariable XC_API_KEY, sonst config.json."""
    return os.getenv("XC_API_KEY") or _load_config().get("xeno_canto_api_key", "")


def save_xc_api_key(key: str) -> None:
    set_pref("xeno_canto_api_key", key.strip())


# Grundeinstellungen für Aufnahmen und Anzeige (gelten für jedes Quiz, gespeichert in config.json)
MEDIA_SIZE_KEYS = ("small", "medium", "large")
MAX_LENGTH_KEYS = (0, 15, 30, 60, 120, 180, 240, 300)       # Sekunden, 0 = beliebig lang
# Standard, solange in den Grundeinstellungen nichts anderes gewählt wurde
DEFAULT_MIN_QUALITY = "B"       # ab B (gut)
DEFAULT_MAX_LENGTH = 120        # bis 2 Minuten


def get_min_quality() -> str:
    """'' = alle Aufnahmen, sonst 'C', 'B' oder 'A'."""
    q = get_pref("min_quality", DEFAULT_MIN_QUALITY)
    return q if q in ("", "A", "B", "C") else DEFAULT_MIN_QUALITY


def get_region() -> str:
    """Region, deren Artenlisten gerade angeboten werden."""
    region = get_pref("region", DEFAULT_REGION)
    return region if region in REGION_LISTS else DEFAULT_REGION


def get_media_size() -> str:
    size = get_pref("media_size", "medium")
    return size if size in MEDIA_SIZE_KEYS else "medium"


def get_show_notes() -> bool:
    """Notizen im Quiz anzeigen (Glühbirne und Stift). Standard: aus."""
    return bool(get_pref("show_notes", False))


def get_max_length() -> int:
    try:
        sec = int(get_pref("max_audio_seconds", DEFAULT_MAX_LENGTH))
    except (TypeError, ValueError):
        return DEFAULT_MAX_LENGTH
    return sec if sec in MAX_LENGTH_KEYS else DEFAULT_MAX_LENGTH


def get_pref(key: str, default=None):
    """Eine gespeicherte Grundeinstellung (z.B. Sprache) aus config.json lesen."""
    return _load_config().get(key, default)


def set_pref(key: str, value) -> None:
    cfg = _load_config()
    cfg[key] = value
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
