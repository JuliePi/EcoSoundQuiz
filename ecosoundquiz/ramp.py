"""Spielmodus "Schwierigkeit steigern": in welcher Reihenfolge Arten dazukommen.

Man startet mit wenigen Arten, nach einer Serie richtiger Antworten kommt die nächste dazu. Die Reihenfolge:
1. die ausgewählten Arten, in jedem Spiel neu gemischt (aus dem Seed, damit sich eine Runde wiederholen lässt),
2. Arten aus verwandten Listen der eingestellten Region, also Listen, die Arten mit den bisherigen teilen
   (Laubwald -> Auenwald, Siedlung, Meisen, Spechte ...). Arten aus mehreren solchen Listen und häufige zuerst,
   danach Listen, die mit diesen verwandt sind, usw.,
3. reicht das nicht: übrige Arten derselben Tiergruppe aus allen Listen der Region, häufigste zuerst
   (nur wenn die Auswahl in der Region vorkommt),
4. dann die häufigsten Arten derselben Tiergruppe auf dem Kontinent der Auswahl.
Eingetippte Arten werden genauso behandelt wie eine ausgewählte Liste.
So kommen passende Arten und keine seltenen Irrgäste.
"""
import random
from collections import Counter

import pandas as pd

from .config import get_region
from .species import (CONTINENT_COLUMN, load_lists, lookup_species, recording_count, scientific_key, species_df,
                      species_group)


def _key(name) -> str | None:
    info = lookup_species(name)
    return scientific_key(info) if info else None


def _list_sets() -> list[set[str]]:
    """Alle Listen der Region (auch eigene) als Mengen von Artschlüsseln."""
    sets = []
    for lists in load_lists().values():
        for entry in lists.values():
            keys = {k for k in (_key(s) for s in entry.get("arten", "").split(",") if s.strip()) if k}
            if keys:
                sets.append(keys)
    return sets


def _common(s: str) -> int:
    return recording_count(s) or 0


def _continents(s: str) -> set[str]:
    rows = species_df.loc[species_df["Wissenschaftlich"].str.strip().str.lower() == s, CONTINENT_COLUMN] \
        if CONTINENT_COLUMN in species_df.columns else []
    return {c for v in rows for c in str(v).lower().split("|") if c and c != "nan"}


def _continent(chosen: list[str]) -> str:
    """Eingestellte Region, solange die Auswahl dort vorkommt; sonst der Kontinent der meisten gewählten Arten."""
    counts = Counter(c for s in chosen for c in _continents(s))
    region = get_region()
    return region if counts[region] * 2 >= len(chosen) or not counts else counts.most_common(1)[0][0]


def _fallback(known: set[str], group: str, continent: str) -> list[str]:
    """Häufigste Arten der Tiergruppe auf dem Kontinent, die noch nicht dabei sind.

    Ist das nicht die eingestellte Region (z.B. asiatische Arten eingetippt, Region Europa), kommen Arten zuerst,
    die es in der Region nicht gibt: sonst wären es wieder Amsel & Co., die auch in Asien leben."""
    if CONTINENT_COLUMN not in species_df.columns:
        rows = [(k, set()) for k in species_df["Wissenschaftlich"].dropna().str.strip().str.lower()]
    else:
        rows = [(str(k).strip().lower(), set(str(c).lower().split("|")))
                for k, c in zip(species_df["Wissenschaftlich"], species_df[CONTINENT_COLUMN].fillna("")) if pd.notna(k)]
        rows = [(k, cs) for k, cs in rows if continent in cs]
    region = get_region()
    best: dict[str, bool] = {}
    for k, cs in rows:
        if k not in known and species_group(k) == group:
            best[k] = continent != region and region in cs     # True = kommt auch in der Region vor
    return sorted(best, key=lambda k: (best[k], -_common(k), k))


def species_order(selected: list[str], limit: int, rng: random.Random) -> list[str]:
    """Reihenfolge, in der die Arten dazukommen (Schlüssel wie in species_mapping), höchstens limit."""
    chosen = sorted({k for k in (_key(s) for s in selected) if k})     # sortiert: Reihenfolge der Eingabe egal
    order = rng.sample(chosen, len(chosen))
    known = set(order)
    lists = _list_sets()
    while len(order) < limit:
        # Listen, die mit den bisherigen Arten etwas gemeinsam haben und noch neue Arten bringen
        related = [s for s in lists if s & known and not s <= known]
        if not related:
            break
        score = Counter(k for s in related for k in s - known)
        new = sorted(score, key=lambda k: (-score[k], -_common(k), k))
        order += new
        known |= set(new)
    if len(order) < limit and chosen:
        group = Counter(species_group(k) for k in chosen).most_common(1)[0][0]
        continent = _continent(chosen)
        if continent == get_region():
            # typische Arten der Region: alle ihre Listen, nur dieselbe Tiergruppe
            rest = {k for s in lists for k in s - known if species_group(k) == group}
            order += sorted(rest, key=lambda k: (-_common(k), k))
            known |= rest
        if len(order) < limit:
            order += _fallback(known, group, continent)
    return order[:limit]
