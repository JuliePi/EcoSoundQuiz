"""Seeds: eine Quizrunde mit denselben Arten und denselben Aufnahmen wiederholen.

Jedes Spiel hat einen Seed (z.B. "482913"). Aus dem Seed wird für jede Runde ein eigener
Zufallsgenerator gebaut, der die Art und die Aufnahme auslost. Gleicher Seed + gleiche
Einstellungen = gleiche Reihenfolge.

Damit es auch dann exakt gleich bleibt, wenn auf Xeno-Canto neue Aufnahmen dazukommen,
merkt sich das Quiz außerdem in data/user/seeds.json, welche Aufnahme in welcher Runde lief.
Beim Wiederholen werden genau diese Aufnahmen wieder geholt.
"""
import hashlib
import json
import random
import secrets
from datetime import datetime

from .config import SEEDS_FILE

MAX_SEEDS = 100     # ältere Seeds werden aus seeds.json gelöscht


def new_seed() -> str:
    return str(secrets.randbelow(900_000) + 100_000)   # 6 Ziffern, leicht zu merken/abzuschreiben


def clean(seed: str) -> str:
    return (seed or "").strip()[:40]


def round_rng(seed: str, index) -> random.Random:
    """Zufallsgenerator für Runde index (0, 1, "3-1" ...) – unabhängig davon, was vorher passiert ist."""
    digest = hashlib.sha256(f"{seed}|{index}".encode()).hexdigest()
    return random.Random(int(digest[:16], 16))


def signature(species: list[str], settings, min_quality: str, max_seconds: int) -> str:
    """Alles, was beeinflusst, welche Aufnahmen kommen. Nur bei gleicher Signatur passen gespeicherte Runden."""
    parts = ["|".join(sorted(s.strip().lower().replace("+", " ") for s in species)),
             settings.sound_type, settings.Geschlecht, settings.Lifestage, settings.game_mode,
             str(settings.mix_count) if settings.game_mode == "mix" else "",
             str(settings.mix_offset) if settings.game_mode == "mix" else "",
             min_quality, str(max_seconds)]
    return hashlib.sha1("§".join(parts).encode()).hexdigest()[:12]


def _load() -> dict:
    try:
        return json.loads(SEEDS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _save(data: dict) -> None:
    if len(data) > MAX_SEEDS:
        newest = sorted(data.items(), key=lambda kv: kv[1].get("date", ""), reverse=True)[:MAX_SEEDS]
        data = dict(newest)
    SEEDS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def stored_round(seed: str, sig: str, index: int) -> list | None:
    """[[wiss. Name, Aufnahme-ID], ...] einer früher gespielten Runde, sonst None."""
    entry = _load().get(f"{seed}#{sig}")
    if not entry:
        return None
    return entry.get("rounds", {}).get(str(index))


def remember_round(seed: str, sig: str, index: int, picks: list, settings) -> None:
    """Merkt sich, welche Aufnahmen in dieser Runde liefen (und die Einstellungen dazu)."""
    data = _load()
    key = f"{seed}#{sig}"
    entry = data.setdefault(key, {"seed": seed, "rounds": {}})
    entry["date"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    entry["settings"] = {
        "species_list": settings.species_list, "sound_type": settings.sound_type,
        "Geschlecht": settings.Geschlecht, "Lifestage": settings.Lifestage,
        "game_mode": settings.game_mode, "mix_count": settings.mix_count, "mix_offset": settings.mix_offset,
    }
    entry["rounds"].setdefault(str(index), picks)
    _save(data)


def recent(n: int = 15) -> list[dict]:
    """Die zuletzt gespielten Seeds, neueste zuerst: {"seed", "date", "settings", "rounds"}."""
    entries = sorted(_load().values(), key=lambda e: e.get("date", ""), reverse=True)
    out, seen = [], set()
    for e in entries:
        if e.get("seed") and e["seed"] not in seen and e.get("settings"):
            seen.add(e["seed"])
            out.append({**e, "rounds": len(e.get("rounds", {}))})
        if len(out) >= n:
            break
    return out


def find(seed: str) -> dict | None:
    """Zuletzt gespielter Eintrag zu diesem Seed (egal mit welchen Einstellungen)."""
    seed = clean(seed)
    return next((e for e in recent(MAX_SEEDS) if e["seed"] == seed), None)
