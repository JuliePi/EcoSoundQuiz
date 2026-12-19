"""Quiz-Einstellungen (settings.json) und Zustand, den mehrere Seiten teilen."""
import json
from dataclasses import asdict, dataclass, field

from .config import SETTINGS_FILE


@dataclass
class QuizSettings:
    species_list: str = "Blaumeise, Kohlmeise"
    sound_type: str = ""          # "" = alle, sonst z.B. "Call", "Song", "Flight call"
    show_images: bool = False
    show_spectrogram: bool = True
    Lifestage: str = ""
    Geschlecht: str = ""
    game_mode: str = "free"       # "free" = freies Üben, "lives" = nach 3 Fehlern ist Schluss,
                                  # "mix" = mehrere Aufnahmen gleichzeitig, alle gehörten Arten ankreuzen
    mix_count: int = 3            # Modus "mix": so viele Aufnahmen laufen gleichzeitig (0 = zufällig 1–5)
    mix_offset: bool = True       # Modus "mix": Aufnahmen starten leicht versetzt
    seed: str = ""                # "" = neue zufällige Runde, sonst wird genau diese Runde wiederholt

    @classmethod
    def load(cls) -> "QuizSettings":
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    def save(self) -> None:
        SETTINGS_FILE.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=4), encoding="utf-8")


@dataclass
class AppState:
    """Ersetzt page.session: einfach ein Python-Objekt pro geöffnetem Fenster."""
    session_id: int = 0                 # Session der zuletzt gespielten Runde
    current_game: object = None         # laufendes Game (zum Stoppen des Audios)
    extra: dict = field(default_factory=dict)
