"""Aufnahmen von xeno-canto.org holen.

Die alte API v2 gibt es nicht mehr. API v3 braucht einen kostenlosen API-Key
(xeno-canto.org -> Account) und Suchbegriffe mit Tags, z.B. sp:"parus major".

Audios werden VOR dem Abspielen komplett heruntergeladen (download_audio). Beim
direkten Streamen der URL hat der Windows-Player manchmal nach ~1 Sekunde
aufgehört, wenn der xeno-canto-Server zu langsam nachgeliefert hat.

Fledermäuse und Heuschrecken liegen bei Xeno-Canto in eigenen Gruppen (grp:bats,
grp:grasshoppers). Fledermausrufe sind Ultraschall: solche WAV-Aufnahmen werden
10-fach verlangsamt abgespielt (Zeitdehnung), damit man sie hören kann.
"""
import asyncio
import hashlib
import os
import random
import struct
from pathlib import Path

import aiohttp

from .config import AUDIO_CACHE, get_xc_api_key
from .i18n import t
from .species import species_group

XC_API = "https://xeno-canto.org/api/3/recordings"
HEADERS = {"User-Agent": "EcoSoundQuiz/1.0.0 (private Python animal sound quiz)"}

MAX_AUDIO_BYTES = 40 * 1024 * 1024   # größere Dateien (lange WAVs) werden weiter gestreamt
MAX_CACHED_AUDIOS = 300              # ältere Aufnahmen fliegen aus dem Cache

_cache: dict[tuple, list] = {}


class XenoCantoError(Exception):
    pass


def _https(url: str | None) -> str | None:
    if not url:
        return None
    return "https:" + url if url.startswith("//") else url


async def _fetch_recordings(scientific: str, sound_type: str, sex: str, stage: str) -> list:
    key = (scientific, sound_type, sex, stage)
    if key in _cache:
        return _cache[key]

    api_key = get_xc_api_key()
    if not api_key:
        raise XenoCantoError(t("xc.no_key"))

    parts = [f'sp:"{scientific.replace("+", " ").strip()}"']
    group = species_group(scientific)
    if group != "birds":
        parts.append(f'grp:"{group}"')
    if sound_type:
        parts.append(f'type:"{sound_type.lower()}"')
    if sex:
        parts.append(f'sex:"{sex.lower()}"')
    if stage:
        parts.append(f'stage:"{stage.lower()}"')

    params = {"query": " ".join(parts), "key": api_key}
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(headers=HEADERS, timeout=timeout) as session:
        async with session.get(XC_API, params=params) as resp:
            data = await resp.json(content_type=None)

    if resp.status != 200 or "error" in data:
        msg = data.get("message") or data.get("error") or f"HTTP {resp.status}"
        raise XenoCantoError(t("xc.error", msg=msg))

    recordings = data.get("recordings", [])
    _cache[key] = recordings
    return recordings


QUALITY_ORDER = "ABCDE"         # Xeno-Canto bewertet Aufnahmen von A (sehr gut) bis E (schlecht)


def _pick_quality(recordings: list, min_quality: str) -> list:
    """Nur Aufnahmen mit mindestens dieser Qualität. Gibt es keine, die beste vorhandene Stufe."""
    if min_quality not in QUALITY_ORDER or not min_quality:
        return recordings
    allowed = QUALITY_ORDER[:QUALITY_ORDER.index(min_quality) + 1]
    good = [r for r in recordings if r.get("q") and r["q"] in allowed]
    if good:
        return good
    rated = [r for r in recordings if len(r.get("q") or "") == 1 and r["q"] in QUALITY_ORDER]
    if not rated:
        return recordings
    best = min(QUALITY_ORDER.index(r["q"]) for r in rated)
    return [r for r in rated if QUALITY_ORDER.index(r["q"]) == best]


def _format_date(date: str) -> str:
    """'2021-05-12' -> '12.05.2021' (Xeno-Canto kennt manchmal nur Jahr/Monat: '2021-05-00')."""
    parts = (date or "").split("-")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return date or ""
    y, m, d = parts
    if m == "00":
        return y
    return f"{m}.{y}" if d == "00" else f"{d}.{m}.{y}"


def _seconds(length: str) -> int | None:
    """Xeno-Canto-Länge '1:05' oder '1:02:03' -> Sekunden."""
    try:
        sec = 0
        for part in (length or "").split(":"):
            sec = sec * 60 + int(part)
        return sec
    except ValueError:
        return None


def _pick_length(recordings: list, max_seconds: int) -> list:
    """Nur Aufnahmen bis max_seconds. Gibt es keine, die 3 kürzesten (statt gar keiner)."""
    if not max_seconds:
        return recordings
    timed = [(s, r) for r in recordings if (s := _seconds(r.get("length", ""))) is not None]
    short = [r for s, r in timed if s <= max_seconds]
    if short:
        return short
    return [r for _, r in sorted(timed, key=lambda x: x[0])[:3]] or recordings


async def _fetch_by_id(rec_id: str) -> dict | None:
    """Eine bestimmte Aufnahme über ihre Katalognummer holen (für Seeds, falls nicht schon im Cache)."""
    api_key = get_xc_api_key()
    if not api_key or not rec_id:
        return None
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(headers=HEADERS, timeout=timeout) as session:
        async with session.get(XC_API, params={"query": f"nr:{rec_id}", "key": api_key}) as resp:
            data = await resp.json(content_type=None)
    for rec in data.get("recordings", []) if isinstance(data, dict) else []:
        if str(rec.get("id")) == str(rec_id):
            return rec
    return None


async def get_random_recording(scientific: str, sound_type="", sex="", stage="", min_quality="",
                               max_seconds=0, rng: random.Random | None = None,
                               rec_id: str | None = None) -> dict | None:
    """Eine Aufnahme dieser Art.

    rng: Zufallsgenerator (bei einem Seed immer gleich, damit dieselbe Aufnahme kommt).
    rec_id: genau diese Aufnahme nehmen (gespeicherter Seed). Gibt es sie nicht mehr, wird gelost.
    """
    recordings = await _fetch_recordings(scientific, sound_type, sex, stage)
    if not recordings:
        return None
    rec = None
    if rec_id:
        rec = next((r for r in recordings if str(r.get("id")) == str(rec_id)), None)
        if rec is None:
            try:
                rec = await _fetch_by_id(rec_id)
            except Exception:
                rec = None
    if rec is None:
        # Erst Qualität, dann Länge – beides mit Rückfall, damit immer eine Aufnahme kommt.
        # Nach Katalognummer sortiert, damit ein Seed unabhängig von der Reihenfolge der API ist.
        candidates = sorted(_pick_length(_pick_quality(recordings, min_quality), max_seconds),
                            key=lambda r: int(r["id"]) if str(r.get("id", "")).isdigit() else 0)
        rec = (rng or random).choice(candidates)
    return _build_recording(rec, scientific)


_DETAIL_TEXTS = {"call": "settings.call", "song": "settings.song", "male": "settings.male", "female": "settings.female",
                 "adult": "settings.adult", "juvenile": "settings.juvenile", "nestling": "settings.nestling"}


def _details(rec: dict) -> str:
    """Laut, Geschlecht und Alter, z.B. "Gesang · Männlich · Adult". Was Xeno-Canto nicht weiß, fehlt einfach."""
    groups = []
    for field in ("type", "sex", "stage"):
        values = [v.strip() for v in (rec.get(field) or "").split(",")]
        names = [t(_DETAIL_TEXTS.get(v.lower(), f"sound:{v.capitalize()}"), default=v[0].upper() + v[1:])
                 for v in values if v and v.lower() not in ("uncertain", "unknown", "?")]
        if names:
            groups.append(", ".join(dict.fromkeys(names)))
    return " · ".join(groups)


def _build_recording(rec: dict, scientific: str) -> dict:
    # Herkunft, Datum und Qualität stehen mit im ©-Tooltip (Land/Ort kommen von Xeno-Canto auf Englisch)
    info = []
    place = ", ".join(p for p in (rec.get("cnt"), rec.get("loc")) if p)
    if place:
        info.append(t("game.origin", place=place))
    extra = [p for p in (_format_date(rec.get("date", "")),
                         t("game.quality", q=rec["q"]) if rec.get("q") else "") if p]
    if extra:
        info.append(" · ".join(extra))
    if rec.get("rec"):
        info.append(t("xc.recorded_by", name=rec["rec"]))
    if rec.get("lic"):
        info.append(t("xc.license", url=_https(rec["lic"])))
    if rec.get("id"):
        info.append(f"https://xeno-canto.org/{rec['id']}")

    return {
        "id": str(rec.get("id") or ""),
        "audio_url": _https(rec.get("file")),
        "sonogram_url": _https((rec.get("sono") or {}).get("med")),
        "sonogram_large_url": _https((rec.get("sono") or {}).get("large") or (rec.get("sono") or {}).get("med")),
        "correct_species": scientific,
        "details": _details(rec),
        "time_expand": species_group(scientific) == "bats",
        "copyright_info": "\n".join(info) or t("game.no_info"),
    }


def _prune_audio_cache() -> None:
    files = sorted((p for p in AUDIO_CACHE.iterdir() if p.suffix != ".part"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    for old in files[MAX_CACHED_AUDIOS:]:
        try:
            old.unlink()
        except OSError:
            pass


ULTRASOUND_RATE = 96_000      # ab dieser Abtastrate gilt eine Aufnahme als Ultraschall-Aufnahme
TIME_EXPANSION = 10           # so viel langsamer (und tiefer) werden Ultraschall-Aufnahmen abgespielt


def time_expand_wav(data: bytes, factor: int = TIME_EXPANSION) -> bytes:
    """Ultraschall-WAV hörbar machen: Abtastrate im Header durch factor teilen.

    Die Tondaten bleiben gleich, die Aufnahme läuft nur factor-mal langsamer und
    entsprechend tiefer (wie ein Zeitdehnungs-Detektor). Keine WAV-Datei oder schon
    hörbare Abtastrate (z.B. bereits gedehnte Aufnahmen): Daten bleiben unverändert.
    """
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return data
    pos = 12
    while pos + 8 <= len(data):
        chunk_id = data[pos:pos + 4]
        size = struct.unpack_from("<I", data, pos + 4)[0]
        if chunk_id == b"fmt " and size >= 16:
            rate, byte_rate = struct.unpack_from("<II", data, pos + 12)
            if rate < ULTRASOUND_RATE:
                return data
            out = bytearray(data)
            struct.pack_into("<II", out, pos + 12, rate // factor, byte_rate // factor)
            return bytes(out)
        pos += 8 + size + (size & 1)
    return data


def _audio_suffix(head: bytes) -> str:
    """Dateiendung nach dem Inhalt. Der Mac-Player erkennt das Format sonst nicht immer."""
    for magic, suffix in ((b"RIFF", ".wav"), (b"ID3", ".mp3"), (b"fLaC", ".flac"), (b"OggS", ".ogg")):
        if head.startswith(magic):
            return suffix
    if head[4:8] == b"ftyp":
        return ".m4a"
    return ".mp3" if len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0 else ".audio"


def _cached_audio(stem: str) -> Path | None:
    for path in AUDIO_CACHE.glob(f"{stem}.*"):
        if path.suffix == ".part":
            continue
        try:
            if path.suffix == ".audio":      # ältere Fassungen haben alles als .audio gespeichert
                with path.open("rb") as f:
                    head = f.read(12)
                path = path.replace(path.with_suffix(_audio_suffix(head)))
            os.utime(path)                   # gerade gebraucht: fliegt nicht als "alt" aus dem Cache
        except OSError:
            pass
        return path
    return None


async def download_audio(url: str | None, rec_id: str, time_expand: bool = False) -> str | None:
    """Lädt die komplette Aufnahme (oder nimmt sie aus dem Cache) und gibt den Dateipfad zurück.

    time_expand=True (Fledermäuse): Ultraschall-WAVs werden verlangsamt, siehe time_expand_wav.
    Gibt None zurück, wenn das nicht klappt. Dann wird wie früher die URL gestreamt.
    """
    if not url:
        return None
    name = rec_id or hashlib.md5(url.encode()).hexdigest()
    stem = f"{name}{'_te' if time_expand else ''}"
    if cached := _cached_audio(stem):
        return str(cached)

    timeout = aiohttp.ClientTimeout(total=90, sock_read=30)
    try:
        async with aiohttp.ClientSession(headers=HEADERS, timeout=timeout) as session:
            async with session.get(url, allow_redirects=True) as resp:
                if resp.status != 200:
                    print(f"[WARN] Audio {rec_id}: HTTP {resp.status}")
                    return None
                if (resp.content_length or 0) > MAX_AUDIO_BYTES:
                    return None
                data = await resp.read()
                expected = resp.content_length
    except Exception as err:   # Timeout, Verbindung abgebrochen ...
        print(f"[WARN] Audio {rec_id} konnte nicht geladen werden: {err}")
        return None

    if expected and len(data) < expected:
        print(f"[WARN] Audio {rec_id} unvollständig ({len(data)} von {expected} Bytes)")
        return None
    head = data[:200].lstrip().lower()
    if len(data) < 2000 or head.startswith((b"<", b"{")):
        # z.B. eine HTML-Seite der Bot-Schutz-Abfrage statt einer Audiodatei
        print(f"[WARN] Audio {rec_id}: keine Audiodatei erhalten")
        return None

    if time_expand:
        data = time_expand_wav(data)

    path = AUDIO_CACHE / f"{stem}{_audio_suffix(data[:12])}"
    tmp = path.with_suffix(".part")
    try:
        tmp.write_bytes(data)
        tmp.replace(path)
    except OSError as err:     # z.B. Platte voll: dann streamen
        print(f"[WARN] Audio {rec_id} konnte nicht gespeichert werden: {err}")
        return None
    _prune_audio_cache()
    return str(path)


async def download_image(url: str) -> bytes | None:
    """Lädt ein Sonogramm (bei einem Fehler ein zweiter Versuch). None, wenn das nicht klappt
    (dann lädt die Oberfläche es selbst über die URL)."""
    for attempt in range(2):
        try:
            async with aiohttp.ClientSession(headers=HEADERS, timeout=aiohttp.ClientTimeout(total=15)) as session:
                async with session.get(url) as resp:
                    data = await resp.read()
            if resp.status == 200 and data.startswith((b"\x89PNG", b"\xff\xd8")):
                return data
            print(f"[WARN] Sonogramm: Antwort {resp.status}")
        except Exception as err:
            print(f"[WARN] Sonogramm konnte nicht geladen werden: {err}")
        if attempt == 0:
            await asyncio.sleep(1)
    return None
