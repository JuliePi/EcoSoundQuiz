"""Artenliste (CSV), Namens-Übersetzung und vordefinierte Listen."""
import json

import pandas as pd

from .config import CUSTOM_LISTS_FILE, SPECIES_CSV, SPECIES_LISTS_JSON
from .i18n import get_language, get_name_mode

species_df = pd.read_csv(SPECIES_CSV, encoding="utf-8-sig")

# Spalte der CSV je Spielsprache (mehrere mögliche Schreibweisen erlaubt)
LANGUAGE_COLUMNS = {
    "de": ("Deutsch",),
    "en": ("Englisch", "English"),
    "it": ("Italienisch", "Italiano", "Italian"),
    "es": ("Spanisch", "Español", "Espanol", "Spanish"),
    "fr": ("Französisch", "Franzoesisch", "Français", "French"),
    "pt": ("Portugiesisch", "Português", "Portugues", "Portuguese"),
}
# Welche dieser Spalten es in deiner CSV wirklich gibt
NAME_COLUMN = {lang: next((c for c in cols if c in species_df.columns), None)
               for lang, cols in LANGUAGE_COLUMNS.items()}
NAME_COLUMNS = ["Wissenschaftlich"] + [c for c in NAME_COLUMN.values() if c]


def _norm(name) -> str:
    return str(name).strip().lower().replace("+", " ")


def _cell(value) -> str:
    return "" if pd.isna(value) else str(value).strip()


# Einmal ein Nachschlage-Dictionary bauen: jeder Name in jeder Sprache -> alle Namen der Art.
# So kannst du Arten in jeder Sprache der CSV eintippen.
_LOOKUP: dict[str, dict] = {}
for _, _row in species_df.iterrows():
    _info = {col: _cell(_row[col]) for col in NAME_COLUMNS}
    for _col in NAME_COLUMNS:
        if _info[_col]:
            _LOOKUP.setdefault(_norm(_info[_col]), {**_info, "display_language": _col})


# Tiergruppe je Art (Spalte "Gruppe": birds, bats, grasshoppers – so heißen die Gruppen bei
# Xeno-Canto). Fehlt die Spalte oder ein Eintrag, gilt die Art als Vogel.
GROUP_COLUMN = "Gruppe"
_GROUPS: dict[str, str] = {}
if GROUP_COLUMN in species_df.columns:
    for _, _row in species_df.iterrows():
        _g = _cell(_row[GROUP_COLUMN]).lower()
        if _g and _cell(_row["Wissenschaftlich"]):
            _GROUPS[_norm(_row["Wissenschaftlich"])] = _g


def species_group(scientific) -> str:
    """'birds', 'bats' oder 'grasshoppers' für einen wissenschaftlichen Namen."""
    return _GROUPS.get(_norm(scientific), "birds")


def bird_species_df() -> pd.DataFrame:
    """Nur die Vögel der CSV (z.B. für das Zufallsquiz)."""
    if GROUP_COLUMN not in species_df.columns:
        return species_df
    groups = species_df[GROUP_COLUMN].fillna("birds").astype(str).str.strip().str.lower()
    return species_df[groups.isin(("birds", ""))]


def lookup_species(name) -> dict | None:
    """Sucht eine Art über ihren Namen in irgendeiner Sprache der CSV oder wissenschaftlich."""
    return _LOOKUP.get(_norm(name))


def display_name(name) -> str:
    """Artname so, wie er gerade angezeigt werden soll (Spielsprache oder wissenschaftlich)."""
    info = name if isinstance(name, dict) else lookup_species(name)
    if not info:
        return str(name)
    if get_name_mode() == "scientific":
        sci = info["Wissenschaftlich"].replace("+", " ").strip()
        return sci[:1].upper() + sci[1:].lower()
    col = NAME_COLUMN.get(get_language())
    # Fehlt die Spalte oder der Eintrag, erst Englisch, dann Deutsch nehmen
    return info.get(col) or info.get(NAME_COLUMN["en"] or "") or info.get("Deutsch") or str(name)


def display_list(species_str: str) -> str:
    """'Amsel, Kohlmeise' in die aktuelle Anzeigesprache umschreiben (Unbekanntes bleibt)."""
    parts = [s.strip() for s in (species_str or "").split(",") if s.strip()]
    # dict.fromkeys entfernt doppelte Arten (z.B. "Amsel, Merle noir"), Reihenfolge bleibt
    return ", ".join(dict.fromkeys(display_name(p) for p in parts))


def scientific_key(info: dict) -> str:
    """Schlüssel, unter dem eine Art in der Datenbank gespeichert wird."""
    return info["Wissenschaftlich"].strip().lower()


def convert_species_list(species_str: str) -> tuple[dict, list]:
    """'Amsel, Kohlmeise' -> ({wissenschaftlich: Anzeigename}, [nicht gefundene])."""
    mapping, unknown = {}, []
    for raw in (s.strip() for s in (species_str or "").split(",")):
        if not raw:
            continue
        info = lookup_species(raw)
        if info:
            mapping[scientific_key(info)] = display_name(info)
        else:
            unknown.append(raw)
    return mapping, unknown


def load_species_lists() -> dict:
    """Vordefinierte Listen aus data/species_lists.json.

    Aufbau: {"Kategorie": {"Listenname": {"arten": "...", "name_en": "...", "soundtyp": "...", "other": "..."}}}
    """
    if not SPECIES_LISTS_JSON.exists():
        return {}
    return json.loads(SPECIES_LISTS_JSON.read_text(encoding="utf-8"))


# ------------------------------------------------------------ Eigene Listen
def load_custom_lists() -> dict:
    """Eigene Listen aus data/user/custom_lists.json: {"Listenname": {"arten": "wiss. Namen, ..."}}."""
    try:
        data = json.loads(CUSTOM_LISTS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {str(k): v for k, v in data.items() if isinstance(v, dict) and v.get("arten")}


def save_custom_list(name: str, species_str: str) -> list:
    """Eigene Liste speichern (gleicher Name = überschreiben). Gibt die nicht gefundenen Namen zurück.

    Gespeichert werden die wissenschaftlichen Namen, damit die Liste in jeder Sprache funktioniert.
    """
    mapping, unknown = convert_species_list(species_str)
    if mapping:
        lists = load_custom_lists()
        lists[name] = {"arten": ", ".join(s.replace("+", " ") for s in mapping)}
        _write_custom_lists(lists)
    return unknown


def delete_custom_list(name: str) -> None:
    lists = load_custom_lists()
    lists.pop(name, None)
    _write_custom_lists(lists)


def _write_custom_lists(lists: dict) -> None:
    CUSTOM_LISTS_FILE.write_text(json.dumps(lists, ensure_ascii=False, indent=2), encoding="utf-8")


def all_species() -> list[dict]:
    """Alle Arten der CSV für die Übersicht: Anzeigename, wissenschaftlicher Name, Gruppe, Suchtext."""
    rows, seen = [], set()
    for _, row in species_df.iterrows():
        sci = _cell(row["Wissenschaftlich"])
        if not sci or _norm(sci) in seen:
            continue
        seen.add(_norm(sci))
        info = lookup_species(sci) or {}
        names = " ".join(_cell(row[c]) for c in NAME_COLUMNS)
        rows.append({"name": display_name(info) if info else sci, "scientific": sci.replace("+", " "),
                     "group": species_group(sci), "search": _norm(names)})
    return sorted(rows, key=lambda r: r["name"].lower())
