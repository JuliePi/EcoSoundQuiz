"""Tierbilder von Wikipedia laden und lokal cachen.

Wikipedia bremst Programme, die viele Anfragen auf einmal schicken (Fehler 429
"Too Many Requests"). Deshalb:
- immer nur EIN Ladevorgang gleichzeitig (Lock), mit kurzer Pause zwischen den Arten,
- Suche + Vorschaubild in EINER Anfrage statt zwei,
- bei 429 wird gewartet und bis zu 3-mal neu versucht,
- Arten, die in dieser Sitzung schon gescheitert sind, werden nicht dauernd neu versucht.
Einmal geladene Bilder liegen im Cache und werden nie wieder angefragt.
"""
import json
import shutil
import threading
import time

import requests
from bs4 import BeautifulSoup

from .config import BIRD_IMAGE_CACHE
from .species import species_group

WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"
# Wikipedia möchte einen aussagekräftigen User-Agent; namenlose Skripte werden strenger gebremst.
HEADERS = {"User-Agent": "EcoSoundQuiz/1.0.0 (private animal sound quiz; Python requests)"}

# Suchwort je Tiergruppe, damit Wikipedia die richtige Seite findet
SEARCH_SUFFIX = {"birds": "bird", "bats": "bat", "grasshoppers": "Orthoptera",
                 "frogs": "frog", "land mammals": "mammal"}

PAUSE_BETWEEN_SPECIES = 1.0   # Sekunden
MAX_RETRIES = 3

_session = requests.Session()
_session.headers.update(HEADERS)
_lock = threading.Lock()
_failed: set[str] = set()      # in dieser Sitzung gescheitert: das Vorabladen versucht es nicht erneut
_urgent = 0                     # so viele gezielte Anfragen warten gerade: das Vorabladen lässt ihnen den Vortritt
_urgent_lock = threading.Lock()


def _species_dir(species: str):
    return BIRD_IMAGE_CACHE / species.replace("+", "_").replace(" ", "_").lower()


def _request(url: str, params: dict | None = None) -> requests.Response:
    """GET mit Wartezeit und Wiederholung, wenn Wikipedia 'zu viele Anfragen' meldet."""
    for attempt in range(MAX_RETRIES + 1):
        resp = _session.get(url, params=params, timeout=20)
        if resp.status_code != 429 or attempt == MAX_RETRIES:
            resp.raise_for_status()
            return resp
        try:
            wait = float(resp.headers.get("Retry-After", ""))
        except ValueError:
            wait = 2 ** (attempt + 1)          # 2, 4, 8 Sekunden
        time.sleep(min(wait, 30))
    raise RuntimeError("unreachable")


def _api(params: dict) -> dict:
    return _request(WIKIPEDIA_API, {**params, "format": "json", "maxlag": 5}).json()


def is_cached(species: str) -> bool:
    return (_species_dir(species) / "metadata.json").exists()


def _download(species: str) -> None:
    cache_dir = _species_dir(species)
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
    cache_dir.mkdir(parents=True)

    # Suche + Vorschaubild in einer Anfrage
    data = _api({
        "action": "query",
        "generator": "search",
        "gsrsearch": f"{species.replace('+', ' ')} {SEARCH_SUFFIX.get(species_group(species), 'bird')}",
        "gsrlimit": 1,
        "prop": "pageimages",
        "piprop": "thumbnail|name",
        "pithumbsize": 800,
    })
    pages = list(data.get("query", {}).get("pages", {}).values())
    page_info = pages[0] if pages else {}
    thumb_url = (page_info.get("thumbnail") or {}).get("source")
    if not thumb_url:
        print(f"[INFO] Kein Wikipedia-Bild für '{species}'.")
        _failed.add(species)
        return

    (cache_dir / "image_0.jpg").write_bytes(_request(thumb_url).content)

    author, license_ = "Unbekannt", "Unbekannt"
    try:
        lic = _api({"action": "query", "titles": "File:" + page_info["pageimage"],
                    "prop": "imageinfo", "iiprop": "extmetadata"})
        info = next(iter(lic.get("query", {}).get("pages", {}).values()), {})
        meta = (info.get("imageinfo") or [{}])[0].get("extmetadata", {})
        author = BeautifulSoup(meta.get("Artist", {}).get("value", "Unbekannt"), "html.parser").text.strip()
        license_ = meta.get("LicenseShortName", {}).get("value", "Unbekannt")
    except Exception as err:  # Lizenzinfo ist nett, aber nicht kritisch
        print(f"[WARN] Lizenzinfo für '{species}': {err}")

    (cache_dir / "metadata.json").write_text(
        json.dumps([{"filename": "image_0.jpg", "license": license_, "author": author}],
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _set_urgent(step: int) -> None:
    global _urgent
    with _urgent_lock:
        _urgent += step


def cache_bird_image(species: str, urgent: bool = False) -> bool:
    """Lädt Bild + Lizenzinfos für eine Art, falls nötig. True, wenn das Bild danach da ist.

    urgent: das Bild wird gerade im Quiz gebraucht. Dann geht es vor dem Vorabladen der anderen Arten
    und wird auch dann noch einmal versucht, wenn es vorher schon gescheitert ist."""
    if is_cached(species):
        return True
    if species in _failed and not urgent:
        return False
    if urgent:
        _set_urgent(1)
    try:
        with _lock:   # nie mehrere Downloads gleichzeitig
            if is_cached(species):
                return True
            try:
                _download(species)
            except Exception as err:
                _failed.add(species)
                print(f"[WARN] Bild für '{species}' konnte nicht geladen werden: {err}")
    finally:
        if urgent:
            _set_urgent(-1)
    return is_cached(species)


def cache_bird_images(species_list) -> None:
    """Vorabladen beim Start: eine Art nach der anderen, mit Pause, gezielte Anfragen haben Vorrang."""
    for species in species_list:
        while _urgent:
            time.sleep(0.05)
        if not is_cached(species) and species not in _failed:
            cache_bird_image(species)
            time.sleep(PAUSE_BETWEEN_SPECIES)   # Pause außerhalb der Sperre: gezielte Anfragen warten nicht darauf


def load_bird_image(species: str) -> bytes | None:
    path = _species_dir(species) / "image_0.jpg"
    return path.read_bytes() if path.exists() else None


def load_image_metadata(species: str) -> dict:
    path = _species_dir(species) / "metadata.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list) and data:
            return data[0]
    except (OSError, json.JSONDecodeError):
        pass
    return {"license": "Unbekannt", "author": "Unbekannt"}
