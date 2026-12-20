"""Ergänzt in der Artenliste die Spalte "Kontinente" (z.B. "europe|asia") aus den Fundorten bei GBIF (gbif.org).

Aufruf:  python tools/add_continents.py            (füllt nur Arten ohne Eintrag)
         python tools/add_continents.py --all      (berechnet alle Arten neu)

Erst werden je Kontinent die Fundzahlen aller Arten einer Tiergruppe geladen (rund 100 Anfragen), dann für jeden Namen
der Artenliste die passende Art bei GBIF gesucht. Die Suche landet in cache/gbif_names.jsonl, ein Abbruch kostet
deshalb nicht viel: einfach nochmal starten.
"""
import argparse
import csv
import io
import json
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "data" / "Europ_Species_4.csv"
CACHE_FILE = ROOT / "cache" / "gbif_names.jsonl"
COLUMN = "Kontinente"
API = "https://api.gbif.org/v1/"
CONTINENTS = ("europe", "asia", "africa", "north_america", "south_america", "oceania", "antarctica")
# GBIF-Nummern: Vögel, Säugetiere, Amphibien, Heuschrecken
TAXA = {"Aves": 212, "Mammalia": 359, "Amphibia": 131, "Orthoptera": 1458}
PAGE = 1000              # mehr Arten gibt GBIF je Anfrage nicht heraus
# Ohne Fossilien und ohne Tiere aus Zoos
RECORD_TYPES = ("HUMAN_OBSERVATION", "MACHINE_OBSERVATION", "OBSERVATION", "PRESERVED_SPECIMEN",
                "MATERIAL_SAMPLE", "OCCURRENCE")
WORKERS = 6
MAX_FAILED = 10          # so viele Fehler hintereinander: GBIF blockt oder ist offline, dann abbrechen
# Ein Kontinent zählt ab diesem Anteil an allen Funden der Art. So fallen Irrgäste und falsche Koordinaten weg.
MIN_SHARE = 0.01
# In Europa und Nordamerika wird viel mehr gemeldet. Viele Funde zählen deshalb auch bei kleinem Anteil.
MANY_RECORDS, MIN_SHARE_MANY = 500, 0.0003
# Bei wenigen Funden reicht sonst schon ein einziger falscher Eintrag.
FEW_RECORDS, MIN_SHARE_FEW = 20, 0.1

# Arten, die GBIF unter ihrem neuen Namen (noch) nicht kennt. Gilt nur, wenn die Suche nichts ergibt.
BY_HAND = {
    "africa": "Dicrurus divaricatus, Dicrurus atactus, Bradypterus seebohmi, Melaenornis microrhynchus, "
              "Melaenornis infuscatus, Melaenornis mariquensis, Circaetus spectabilis, Spermestes nigriceps, "
              "Bubo capensis, Cossypha ansorgei, Lupulella adustus, Lupulella mesomelas, Mops jobimena, "
              "Mops atsinanana, Mops major",
    "asia": "Calamornis heudei, Curruca althaea, Alcurus tympanistrigus, Gracula enganensis, Petaurista grandis",
    "europe": "Pelophylax 'esculentus', Pelophylax 'grafi'",
    "north_america": "Amerana draytonii, Aquarana clamitans, Aquarana grylio, Aquarana septentrionalis, "
                     "Boreorana sylvatica",
    "south_america": "Ortalis guttata, Percnostola fortis, Percnostola goeldii, Percnostola melanoceps, "
                     "Percnostola immaculata, Brachycephalus rotenbergae, Odontophrynus asper",
    "north_america|south_america": "Percnostola zeledoni",
    "europe|asia|north_america|south_america": "Aquarana catesbeiana",      # vielerorts eingeführt
}
BY_HAND = {name: where for where, names in BY_HAND.items() for name in names.split(", ")}


class Pace:
    """Gemeinsames Tempo aller Anfragen: GBIF sagt mit HTTP 429 "zu schnell", dann werden alle langsamer."""
    def __init__(self, gap: float):
        self.lock, self.next, self.gap, self.min_gap = threading.Lock(), 0.0, gap, gap

    def wait(self):
        with self.lock:
            start = max(self.next, time.monotonic())
            self.next = start + self.gap
        time.sleep(max(0, start - time.monotonic()))

    def ok(self):
        with self.lock:
            self.gap = max(self.min_gap, self.gap * 0.995)

    def too_fast(self, seconds: float):
        with self.lock:
            now = time.monotonic()
            if self.next < now + seconds:      # mehrere 429 gleichzeitig zählen nur einmal
                self.gap = min(3.0, self.gap * 1.3)
                self.next = now + seconds


PACES = {"species/match": Pace(0.05), "occurrence/search": Pace(0.15)}      # GBIF begrenzt beide getrennt


def get(path: str, params) -> dict:
    url = API + path + "?" + urllib.parse.urlencode(params, doseq=True)
    pace = PACES[path]
    reason, errors, give_up = "", 0, time.monotonic() + 600
    while errors < 5 and time.monotonic() < give_up:
        pace.wait()
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "species-continents-script/1.0"})
            with urllib.request.urlopen(request, timeout=60) as response:
                data = json.load(response)
            pace.ok()
            return data
        except urllib.error.HTTPError as e:
            reason = f"HTTP {e.code}"
            if e.code == 429:
                wait = e.headers.get("Retry-After") or ""
                pace.too_fast(min(int(wait), 120) if wait.isdigit() else 5)
                continue
            if e.code < 500:
                raise
        except (OSError, ValueError) as e:
            reason = repr(e)
        errors += 1
        time.sleep(2 ** errors)
    raise RuntimeError(f"GBIF antwortet nicht ({reason})")


def find(name: str) -> dict:
    """Sucht die Art bei GBIF. key ist None, wenn es nur die Gattung o.ä. gibt: lieber leer als falsch."""
    match = get("species/match", {"name": name, "kingdom": "Animalia"})
    found = match.get("rank") in ("SPECIES", "SUBSPECIES")
    return {"name": name, "match": match.get("matchType"), "matched": match.get("canonicalName"),
            "class": match.get("class"), "key": match.get("speciesKey") if found else None}


def load_counts() -> dict[str, dict]:
    """{GBIF-Artnummer: {Kontinent: Zahl der Funde}} für alle Tiergruppen."""
    counts: dict[str, dict] = {}

    def load(taxon: int, continent: str) -> dict:
        result, offset = {}, 0
        while True:
            data = get("occurrence/search", {
                "taxonKey": taxon, "continent": continent.upper(), "limit": 0, "facet": "speciesKey",
                "facetLimit": PAGE, "facetOffset": offset, "basisOfRecord": RECORD_TYPES})
            page = data["facets"][0]["counts"] if data["facets"] else []
            result.update((c["name"], c["count"]) for c in page)
            if len(page) < PAGE:
                return result
            offset += PAGE

    with ThreadPoolExecutor(3) as pool:
        jobs = {pool.submit(load, key, c): (taxon, c) for taxon, key in TAXA.items() for c in CONTINENTS}
        for job in as_completed(jobs):
            taxon, continent = jobs[job]
            print(f"{taxon} {continent}: {len(job.result())} Arten", flush=True)
            for species, n in job.result().items():
                counts.setdefault(species, {})[continent] = n
    return counts


def continents(counts: dict) -> str:
    total = sum(counts.values())

    def occurs(n: int) -> bool:
        limit = MIN_SHARE_FEW if n < FEW_RECORDS else MIN_SHARE_MANY if n >= MANY_RECORDS else MIN_SHARE
        return n > 0 and n / total >= limit

    return "|".join(c for c in CONTINENTS if occurs(counts.get(c, 0)))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="auch vorhandene Einträge neu berechnen")
    args = parser.parse_args()

    with CSV_FILE.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = list(reader.fieldnames), list(reader)
    if COLUMN not in fields:
        fields.append(COLUMN)
    key = lambda row: row["Wissenschaftlich"].replace("+", " ").strip()
    todo = [r for r in rows if key(r) and (args.all or not r.get(COLUMN))]

    CACHE_FILE.parent.mkdir(exist_ok=True)
    cache = {}
    if CACHE_FILE.exists():
        for line in CACHE_FILE.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
                cache[entry["name"]] = entry
            except ValueError:
                pass             # halbe Zeile nach einem Abbruch
    names = [n for n in dict.fromkeys(map(key, todo)) if n not in cache]
    print(f"{len(todo)} Arten, {len(names)} davon noch zu laden", flush=True)

    failed, in_a_row, start = [], 0, time.time()
    with (CACHE_FILE.open("a", encoding="utf-8") as out, ThreadPoolExecutor(1) as background,
          ThreadPoolExecutor(WORKERS) as pool):
        counts_job = background.submit(load_counts)      # unabhängig von den Namen, läuft nebenher
        jobs = {pool.submit(find, n): n for n in names}
        for i, job in enumerate(as_completed(jobs), 1):
            try:
                entry = job.result()
            except Exception as e:
                failed.append(jobs[job])
                in_a_row += 1
                print(f"FEHLER {jobs[job]}: {e}", flush=True)
                if in_a_row >= MAX_FAILED:
                    pool.shutdown(wait=False, cancel_futures=True)
                    break
                continue
            in_a_row = 0
            cache[entry["name"]] = entry
            out.write(json.dumps(entry, ensure_ascii=False) + "\n")
            out.flush()
            if i % 2000 == 0:
                print(f"{i}/{len(names)} nach {time.time() - start:.0f} s", flush=True)
    if failed:
        print(f"Nicht alle Arten geladen ({len(failed)} Fehler). CSV unverändert, bitte nochmal starten.")
        return 1

    counts = counts_job.result()
    for row in todo:
        row[COLUMN] = continents(counts.get(str(cache[key(row)]["key"]), {})) or BY_HAND.get(key(row), "")
    text = io.StringIO(newline="")
    writer = csv.DictWriter(text, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    tmp = CSV_FILE.with_suffix(".tmp")
    tmp.write_text(text.getvalue(), encoding="utf-8", newline="")
    tmp.replace(CSV_FILE)
    print(f"Fertig. Ohne Kontinent: {sum(not r.get(COLUMN) for r in rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
