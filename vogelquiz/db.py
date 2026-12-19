"""Alles rund um die SQLite-Datenbank mit den Spielergebnissen.

Früher wurde die Tabelle in AppData angelegt, gelesen und geschrieben wurde aber
eine andere Datei im aktuellen Ordner. Jetzt gibt es genau eine Datei: DB_FILE.
"""
import sqlite3
from contextlib import closing

import pandas as pd

from .config import DB_FILE

# Arten werden mal mit "+" und mal mit Leerzeichen gespeichert -> beim Vergleichen angleichen
_NORM_SPECIES = "REPLACE(LOWER(correct_species), '+', ' ')"


def _connect():
    return sqlite3.connect(DB_FILE)


def init_db() -> None:
    with closing(_connect()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                correct_species TEXT,
                selected_species TEXT,
                is_correct INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Rekordliste für den Modus "3 Leben": eine Zeile pro Spiel, das jemand eingetragen hat
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS highscores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                list_key TEXT,
                name TEXT,
                score INTEGER,
                rounds INTEGER,
                session_id INTEGER UNIQUE,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Modus "Mehrere gleichzeitig": angekreuzte Arten, die gar nicht zu hören waren
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS false_alarms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                selected_species TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        try:  # sehr alte Datenbanken hatten noch keine session_id
            conn.execute("ALTER TABLE results ADD COLUMN session_id INTEGER")
        except sqlite3.OperationalError:
            pass
        conn.commit()


def next_session_id() -> int:
    with closing(_connect()) as conn:
        last = conn.execute("SELECT MAX(session_id) FROM results").fetchone()[0]
        last_mix = conn.execute("SELECT MAX(session_id) FROM false_alarms").fetchone()[0]
    last = max(last or 0, last_mix or 0)
    return (last or 0) + 1


def save_result(session_id: int, correct: str, selected: str, is_correct: bool) -> None:
    with closing(_connect()) as conn:
        conn.execute(
            "INSERT INTO results (session_id, correct_species, selected_species, is_correct) "
            "VALUES (?, ?, ?, ?)",
            (session_id, correct, selected, int(is_correct)),
        )
        conn.commit()


def save_false_alarm(session_id: int, selected: str) -> None:
    """Modus "mix": eine Art wurde angekreuzt, war aber nicht in der Aufnahme."""
    with closing(_connect()) as conn:
        conn.execute("INSERT INTO false_alarms (session_id, selected_species) VALUES (?, ?)",
                     (session_id, selected))
        conn.commit()


def session_false_alarms(session_id: int) -> int:
    with closing(_connect()) as conn:
        return conn.execute("SELECT COUNT(*) FROM false_alarms WHERE session_id = ?",
                            (session_id,)).fetchone()[0] or 0


def _query(sql: str, params=()) -> pd.DataFrame:
    with closing(_connect()) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def session_results(session_id: int) -> pd.DataFrame:
    return _query(
        "SELECT correct_species, selected_species, is_correct FROM results WHERE session_id = ?",
        (session_id,),
    )


def species_accuracy_for_session(session_id: int) -> pd.DataFrame:
    return _query(
        """
        SELECT correct_species, SUM(is_correct) * 100.0 / COUNT(*) AS accuracy, COUNT(*) AS total_count
        FROM results WHERE session_id = ? GROUP BY correct_species
        """,
        (session_id,),
    )


def species_accuracy_all(min_count: int = 10) -> pd.DataFrame:
    """Erkennungsrate je Art über alle Sessions, schlechteste zuerst."""
    return _query(
        """
        SELECT correct_species, SUM(is_correct) * 100.0 / COUNT(*) AS accuracy, COUNT(*) AS total_count
        FROM results GROUP BY correct_species HAVING total_count >= ? ORDER BY accuracy ASC
        """,
        (min_count,),
    )


def species_stats_all() -> pd.DataFrame:
    """Alle Arten über alle Sessions: correct_species, accuracy (%), total_count (wie oft gehört)."""
    return _query(
        f"""
        SELECT {_NORM_SPECIES} AS correct_species, SUM(is_correct) * 100.0 / COUNT(*) AS accuracy,
               COUNT(*) AS total_count
        FROM results GROUP BY {_NORM_SPECIES}
        """
    )


def accuracy_per_session(min_count: int = 10) -> pd.DataFrame:
    return _query(
        """
        SELECT session_id, AVG(is_correct) * 100 AS accuracy, COUNT(*) AS total_count
        FROM results GROUP BY session_id HAVING total_count >= ? ORDER BY session_id
        """,
        (min_count,),
    )


def species_accuracy_over_time(scientific: str, min_count: int = 5) -> pd.DataFrame:
    name = scientific.strip().lower().replace("+", " ")
    return _query(
        f"""
        SELECT session_id, ROUND(AVG(is_correct) * 100) AS accuracy, COUNT(*) AS total_count
        FROM results WHERE {_NORM_SPECIES} = ?
        GROUP BY session_id HAVING total_count >= ? ORDER BY session_id
        """,
        (name, min_count),
    )


def species_valid_for_line_chart(min_count: int = 5) -> pd.DataFrame:
    return _query(
        """
        SELECT correct_species, COUNT(DISTINCT session_id) AS valid_sessions, SUM(total_count) AS total_audios
        FROM (
            SELECT correct_species, session_id, COUNT(*) AS total_count
            FROM results GROUP BY correct_species, session_id HAVING total_count >= ?
        )
        GROUP BY correct_species ORDER BY valid_sessions DESC, total_audios DESC
        """,
        (min_count,),
    )


def daily_stats() -> pd.DataFrame:
    return _query(
        """
        SELECT strftime('%Y-%m-%d', timestamp) AS day, COUNT(*) AS total_audios,
               ROUND(AVG(is_correct) * 100) AS avg_accuracy
        FROM results GROUP BY day ORDER BY day
        """
    )


def overall_counts() -> tuple[int, int]:
    """(Anzahl Sessions, Anzahl Runden)."""
    with closing(_connect()) as conn:
        sessions, rounds = conn.execute(
            "SELECT COUNT(DISTINCT session_id), COUNT(*) FROM results"
        ).fetchone()
    return sessions or 0, rounds or 0


def reset_all() -> None:
    with closing(_connect()) as conn:
        conn.execute("DELETE FROM false_alarms")
        conn.execute("DELETE FROM results")   # Rekordlisten bleiben, die löscht delete_highscores()
        conn.commit()


# ------------------------------------------------------------------ Fehlerarten
def worst_species(n: int = 10, min_count: int = 3) -> pd.DataFrame:
    """Die n Arten mit der schlechtesten Erkennungsrate (nur Arten mit Fehlern und genug Versuchen).

    Spalten: correct_species, accuracy, total_count, confused_with (häufigste falsche Antwort), confused_count
    """
    df = _query(
        f"""
        SELECT {_NORM_SPECIES} AS correct_species, SUM(is_correct) * 100.0 / COUNT(*) AS accuracy,
               COUNT(*) AS total_count
        FROM results GROUP BY {_NORM_SPECIES}
        HAVING total_count >= ? AND accuracy < 100
        ORDER BY accuracy ASC, total_count DESC LIMIT ?
        """,
        (min_count, n),
    )
    if df.empty:
        return df.assign(confused_with=[], confused_count=[])
    wrong = _query(
        f"""
        SELECT {_NORM_SPECIES} AS correct_species, REPLACE(LOWER(selected_species), '+', ' ') AS selected,
               COUNT(*) AS n
        FROM results WHERE is_correct = 0 AND COALESCE(selected_species, '') != ''
        GROUP BY 1, 2 ORDER BY n DESC
        """
    ).drop_duplicates("correct_species")   # pro Art nur die häufigste Verwechslung
    df = df.merge(wrong, on="correct_species", how="left")
    return df.rename(columns={"selected": "confused_with", "n": "confused_count"})


# ------------------------------------------------------------------ Rekorde
def list_key(scientific_names) -> str:
    """Eindeutiger Schlüssel für eine Artenkombination (Reihenfolge egal)."""
    return "|".join(sorted({s.strip().lower().replace("+", " ") for s in scientific_names}))


def save_highscore(key: str, name: str, score: int, rounds: int, session_id: int) -> None:
    with closing(_connect()) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO highscores (list_key, name, score, rounds, session_id) VALUES (?, ?, ?, ?, ?)",
            (key, name, score, rounds, session_id),
        )
        conn.commit()


def top_highscores(key: str, n: int | None = None) -> pd.DataFrame:
    """Einträge für diese Artenkombination, beste zuerst (n=None: alle): name, score, rounds, day, session_id."""
    return _query(
        """
        SELECT name, score, rounds, strftime('%d.%m.%Y', timestamp) AS day, session_id
        FROM highscores WHERE list_key = ? ORDER BY score DESC, rounds ASC, timestamp ASC LIMIT ?
        """,
        (key, -1 if n is None else n),
    )


def delete_highscores(key: str | None = None) -> None:
    """Rekorde einer Artenkombination löschen (key=None: alle Rekordlisten)."""
    with closing(_connect()) as conn:
        if key is None:
            conn.execute("DELETE FROM highscores")
        else:
            conn.execute("DELETE FROM highscores WHERE list_key = ?", (key,))
        conn.commit()


def highscore_counts() -> tuple[int, int]:
    """(Anzahl Rekordlisten, Anzahl Einträge)."""
    with closing(_connect()) as conn:
        lists, entries = conn.execute("SELECT COUNT(DISTINCT list_key), COUNT(*) FROM highscores").fetchone()
    return lists or 0, entries or 0


def highscore_rank(key: str, score: int) -> int:
    """Welcher Platz wäre dieses Ergebnis (1 = neuer Rekord)?"""
    with closing(_connect()) as conn:
        better = conn.execute("SELECT COUNT(*) FROM highscores WHERE list_key = ? AND score >= ?",
                              (key, score)).fetchone()[0]
    return better + 1
