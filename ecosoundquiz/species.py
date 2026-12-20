"""Artenliste (CSV), Namens-Übersetzung und vordefinierte Listen."""
import json

import pandas as pd

from .config import CUSTOM_LISTS_FILE, DATA_DIR, REGION_LISTS, SPECIES_CSV, USER_DIR, get_region
from .i18n import get_language, get_name_mode, t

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
# Wissenschaftliche Namen zuerst: "Prinia striata" ist z.B. auch der italienische Name einer anderen Art.
_LOOKUP: dict[str, dict] = {}
_INFOS = [{col: _cell(_row[col]) for col in NAME_COLUMNS} for _, _row in species_df.iterrows()]
for _cols in (NAME_COLUMNS[:1], NAME_COLUMNS[1:]):
    for _info in _INFOS:
        for _col in _cols:
            if _info[_col]:
                _LOOKUP.setdefault(_norm(_info[_col]), {**_info, "display_language": _col})


# Tiergruppe je Art (Spalte "Gruppe": birds, bats, grasshoppers, frogs, land mammals – so heißen die Gruppen bei
# Xeno-Canto). Fehlt die Spalte oder ein Eintrag, gilt die Art als Vogel.
GROUP_COLUMN = "Gruppe"
_GROUPS: dict[str, str] = {}
if GROUP_COLUMN in species_df.columns:
    for _, _row in species_df.iterrows():
        _g = _cell(_row[GROUP_COLUMN]).lower()
        if _g and _cell(_row["Wissenschaftlich"]):
            _GROUPS[_norm(_row["Wissenschaftlich"])] = _g


def species_group(scientific) -> str:
    """'birds', 'bats', 'grasshoppers', 'frogs' oder 'land mammals' für einen wissenschaftlichen Namen."""
    return _GROUPS.get(_norm(scientific), "birds")


# Kontinente je Art (Spalte "Kontinente", z.B. "europe|asia", darf auch fehlen). Füllt tools/add_continents.py.
CONTINENT_COLUMN = "Kontinente"
CONTINENTS = ("europe", "asia", "africa", "north_america", "south_america", "oceania", "antarctica")


# Zahl der Aufnahmen auf Xeno-Canto je Art (Spalte "Aufnahmen", darf auch fehlen)
RECORDINGS_COLUMN = "Aufnahmen"
_RECORDINGS: dict[str, int] = {}
if RECORDINGS_COLUMN in species_df.columns:
    _counts = pd.to_numeric(species_df[RECORDINGS_COLUMN], errors="coerce")
    _RECORDINGS = {_norm(sci): int(n) for sci, n in zip(species_df["Wissenschaftlich"], _counts) if pd.notna(n)}


def recording_count(scientific) -> int | None:
    """So viele Aufnahmen gibt es auf Xeno-Canto, None wenn es nicht in der CSV steht."""
    return _RECORDINGS.get(_norm(scientific))


def random_species(n: int) -> list[str]:
    """n zufällige Arten (wissenschaftlich) aus allen Tiergruppen. Jede Art der CSV ist gleich wahrscheinlich."""
    names = species_df["Wissenschaftlich"].dropna().drop_duplicates()
    return [_cell(name).replace("+", " ") for name in names.sample(n=min(n, len(names)))]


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


# ------------------------------------------------------------ Artenlisten
# Aufbau: {"Ordner": {"Listenname": {"arten": "...", "name_en": "...", "soundtyp": "...", "other": "..."}}}
# Jede Region hat eine mitgelieferte Datei in data/ (config.REGION_LISTS). Ändert man diese Listen in den
# Grundeinstellungen, liegt die eigene Fassung unter demselben Namen in data/user/ und ersetzt sie.
# Der Ordner "Eigene Listen" hat eine eigene Datei und gilt für alle Regionen.
MY_LISTS = "Eigene Listen"


def _standard_file():
    return DATA_DIR / REGION_LISTS[get_region()]


def _user_file():
    """Geänderte Standardlisten der Region, gibt es erst nach der ersten Änderung."""
    return USER_DIR / REGION_LISTS[get_region()]


def _read_json(path) -> dict | None:
    """Inhalt der Datei, None wenn sie fehlt oder kaputt ist."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _write_json(path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")   # erst fertig schreiben, dann ersetzen: so geht bei einem Absturz nichts verloren
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _only_lists(lists) -> dict:
    """Nur gültige Einträge, falls jemand die Datei von Hand geändert hat."""
    lists = lists if isinstance(lists, dict) else {}
    return {str(k): v for k, v in lists.items() if isinstance(v, dict) and v.get("arten")}


def lists_changed() -> bool:
    """Wurden die Standardlisten der Region schon einmal geändert?"""
    return _user_file().exists()


def load_lists() -> dict:
    """Alle Ordner der eingestellten Region mit ihren Listen, "Eigene Listen" zuerst."""
    main = _read_json(_user_file())
    if main is None:            # nichts geändert (oder eigene Datei kaputt)
        main = _read_json(_standard_file()) or {}
    own = _only_lists(_read_json(CUSTOM_LISTS_FILE))
    return {MY_LISTS: dict(sorted(own.items(), key=lambda kv: kv[0].lower())),
            **{str(k): _only_lists(v) for k, v in main.items() if k != MY_LISTS}}


def save_lists(folders: dict) -> None:
    """Speichert nur, was sich geändert hat. So bleiben unveränderte Standardlisten bei Updates aktuell."""
    old = load_lists()
    if folders[MY_LISTS] != old[MY_LISTS]:
        _write_json(CUSTOM_LISTS_FILE, folders[MY_LISTS])
    main = {k: v for k, v in folders.items() if k != MY_LISTS}
    if list(main.items()) != [(k, v) for k, v in old.items() if k != MY_LISTS]:
        _write_json(_user_file(), main)


def restore_standard_lists() -> None:
    """Standardlisten der Region wie mitgeliefert. Selbst angelegte Ordner und Listen bleiben."""
    folders = load_lists()
    for folder, lists in (_read_json(_standard_file()) or {}).items():
        folders[folder] = {**lists, **{n: e for n, e in folders.get(folder, {}).items() if n not in lists}}
    save_lists(folders)


def folder_title(folder: str) -> str:
    """Ordnername in der Spielsprache (selbst angelegte Ordner heißen überall gleich)."""
    return t("settings.my_lists") if folder == MY_LISTS else t(f"cat:{folder}", default=folder)


def list_title(name: str, entry: dict) -> str:
    """Listenname in der Spielsprache (name_en, name_it, ...), sonst Englisch, sonst wie gespeichert."""
    lang = get_language()
    return name if lang == "de" else entry.get(f"name_{lang}") or entry.get("name_en") or name


def all_species() -> list[dict]:
    """Alle Arten der CSV für die Übersicht: Anzeigename, wissenschaftlicher Name, Gruppe, Kontinente, Suchtext."""
    rows, seen = [], set()
    for _, row in species_df.iterrows():
        sci = _cell(row["Wissenschaftlich"])
        if not sci or _norm(sci) in seen:
            continue
        seen.add(_norm(sci))
        info = lookup_species(sci) or {}
        names = " ".join(_cell(row[c]) for c in NAME_COLUMNS)
        rows.append({"name": display_name(info) if info else sci, "scientific": sci.replace("+", " "),
                     "group": species_group(sci),
                     "continents": set(_cell(row.get(CONTINENT_COLUMN)).lower().split("|")) - {""},
                     "search": _norm(names)})
    return sorted(rows, key=lambda r: r["name"].lower())
