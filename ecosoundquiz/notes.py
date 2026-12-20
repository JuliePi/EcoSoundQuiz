"""Notizen je Art: Merkmale, Merksprüche, Hinweise. Sie gehören zur Art und erscheinen bei jeder ihrer Aufnahmen.

Mitgelieferte Notizen: data/species_notes.json (Schlüssel = Artname in irgendeiner Sprache der CSV oder wissenschaftlich).
Eigene Notizen und Änderungen: data/user/species_notes.json (Schlüssel = wissenschaftlicher Name). Sie gelten vor den
mitgelieferten und bleiben bei einem Update erhalten. Ein leerer Text dort heißt: mitgelieferte Notiz gelöscht.
"""
import json
from functools import cache

from .config import NOTES_FILE, USER_NOTES_FILE
from .species import lookup_species, scientific_key


def _key(name: str) -> str:
    info = lookup_species(name)
    return scientific_key(info) if info else str(name).strip().lower()


def _read(path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, str) and not k.startswith("_")} if isinstance(data, dict) else {}


@cache
def _defaults() -> dict:
    out = {}
    for name, text in _read(NOTES_FILE).items():
        if not lookup_species(name):
            print(f"[WARN] species_notes.json: Art „{name}“ nicht in der Artenliste")
        if text.strip():
            out[_key(name)] = text.strip()
    return out


def _user() -> dict:
    return {_key(k): v for k, v in _read(USER_NOTES_FILE).items()}


def _write_user(data: dict) -> None:
    tmp = USER_NOTES_FILE.with_suffix(".tmp")   # erst fertig schreiben, dann ersetzen
    tmp.write_text(json.dumps(dict(sorted(data.items())), ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(USER_NOTES_FILE)


def get(species: str) -> str:
    """Notiz zu einer Art ("" = keine). Die eigene Fassung gilt vor der mitgelieferten."""
    key, user = _key(species), _user()
    return user[key] if key in user else _defaults().get(key, "")


def save(species: str, text: str) -> None:
    """Notiz speichern. Leerer Text löscht sie (auch eine mitgelieferte)."""
    key, text, user = _key(species), (text or "").strip(), _user()
    default = _defaults().get(key, "")
    if text == default:
        user.pop(key, None)          # wieder wie mitgeliefert (oder ganz ohne Notiz)
    else:
        user[key] = text
    _write_user(user)


def all_notes() -> dict:
    """{wissenschaftlicher Name: Notiz} aller Arten, die gerade eine Notiz haben."""
    merged = {**_defaults(), **_user()}
    return {k: v for k, v in merged.items() if v}


def defaults_changed() -> bool:
    """Wurde eine mitgelieferte Notiz geändert oder gelöscht?"""
    return any(k in _defaults() for k in _user())


def restore_defaults() -> None:
    """Mitgelieferte Notizen wieder herstellen. Notizen zu anderen Arten bleiben."""
    _write_user({k: v for k, v in _user().items() if k not in _defaults()})
