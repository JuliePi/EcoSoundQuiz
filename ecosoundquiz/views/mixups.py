"""Ergebnisseite, Reiter „Verwechslungen“: die häufigsten Verwechslungen anhören und Notizen dazu schreiben."""
import flet as ft
import flet_audio as fa
import pandas as pd

from .. import notes, ui
from ..config import get_max_length, get_min_quality
from ..i18n import t
from ..species import display_name
from ..state import AppState, QuizSettings
from ..xenocanto import XenoCantoError, download_audio, get_random_recording
from .notes_editor import open_note_dialog

MAX_PAIRS = 5       # so viele Verwechslungen werden höchstens gezeigt


class RecordingPlayer:
    """Spielt Aufnahmen über Play-Knöpfe ab, immer nur eine gleichzeitig. Zweiter Klick auf den Knopf: Stopp."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.audio: fa.Audio | None = None
        self.button: ft.IconButton | None = None
        self.job = None         # der aktuelle Klick; damit überholte Ladevorgänge nichts mehr abspielen

    def make_button(self, tooltip: str, load) -> ft.IconButton:
        """load: async-Funktion, liefert Datei oder Adresse der Aufnahme (None = keine gefunden)."""
        button = ft.IconButton(icon=ft.Icons.PLAY_CIRCLE_OUTLINE, icon_color=ui.ACCENT_LINE, tooltip=tooltip, data=tooltip)

        async def clicked(e):
            await self._toggle(button, load)
        button.on_click = clicked
        return button

    async def _toggle(self, button: ft.IconButton, load):
        again = button is self.button
        await self.stop()
        if again:
            return
        job = self.job = object()
        self.button = button
        button.icon = ft.ProgressRing(width=20, height=20, stroke_width=2, color=ui.ACCENT_LINE)
        button.tooltip = t("results.mixup_stop")
        self.page.update()
        error = t("game.no_recording")
        try:
            src = await load()
        except XenoCantoError as err:
            src, error = None, str(err)
        except Exception as err:        # Netzwerkfehler usw.
            src, error = None, t("game.load_error", err=err)
        if self.job is not job:         # inzwischen gestoppt, andere Aufnahme gewählt oder Seite verlassen
            return
        if not src:
            await self.stop()
            ui.snack(self.page, error)
            return

        async def state_changed(e):
            if e.state == fa.AudioState.COMPLETED and self.job is job:
                await self.stop()
        self.audio = fa.Audio(src=src, autoplay=True, volume=1.0, on_state_change=state_changed)
        button.icon = ft.Icons.STOP_CIRCLE_OUTLINED
        self.page.update()

    async def stop(self):
        audio, button = self.audio, self.button
        self.audio = self.button = self.job = None
        if button is not None:
            button.icon, button.tooltip = ft.Icons.PLAY_CIRCLE_OUTLINE, button.data
            self.page.update()
        if audio is not None:
            try:
                await audio.release()
            except Exception:
                pass


def _played_recording(state: AppState, species: str, selected: str | None = None) -> dict | None:
    """Aufnahme dieser Art aus der gerade gespielten Runde.

    selected: genau die Aufnahme, die mit dieser Art verwechselt wurde. Sonst am liebsten eine richtig erkannte."""
    played = [p for p in state.extra.get("played") or [] if p["species"] == species]
    if selected is not None:
        played = [p for p in played if p["selected"] == selected]
    else:
        played.sort(key=lambda p: p["selected"] == species)
    return played[-1]["recording"] if played else None


def build_mixups_card(page: ft.Page, state: AppState, results: pd.DataFrame, col=None) -> ft.Container:
    """Häufigste Verwechslungen der Runde: beide Arten anhören, Notizen ansehen und ändern.

    results: Zeilen der Runde aus der Datenbank (wissenschaftliche Namen)."""
    player: RecordingPlayer = state.extra["player"]
    settings = QuizSettings.load()
    refresh_notes = []      # eine Art kann in mehreren Verwechslungen stehen: Notiz überall neu anzeigen

    def species_row(species: str, selected: str | None):
        recording = {"rec": _played_recording(state, species, selected)}
        from_round = recording["rec"] is not None
        credit = ft.Container(ft.Icon(ft.Icons.COPYRIGHT_OUTLINED, size=16, color=ui.TEXT_MUTED), padding=6)
        note = ft.Text(size=12, color=ui.TEXT_MUTED)
        edit = ft.IconButton(icon=ft.Icons.EDIT_NOTE, icon_size=20, icon_color=ui.TEXT_MUTED)

        def show_credit():
            rec = recording["rec"]
            credit.visible, credit.tooltip = rec is not None, rec and rec["copyright_info"]

        def show_note():
            note.value = notes.get(species)
            note.visible = bool(note.value)
            edit.tooltip = t("notes.edit" if note.value else "notes.add")

        async def load():
            if recording["rec"] is None:    # in dieser Runde nicht zu hören: eine Aufnahme zum Vergleich holen
                recording["rec"] = await get_random_recording(
                    species, settings.sound_type, settings.Geschlecht, settings.Lifestage,
                    min_quality=get_min_quality(), max_seconds=get_max_length())
            rec = recording["rec"]
            if rec is None:
                return None
            show_credit()
            src = await download_audio(rec["audio_url"], rec["id"], time_expand=rec["time_expand"]) or rec["audio_url"]
            if page.web and src and not src.startswith("http"):     # ein Browser kommt nicht an die Datei heran
                with open(src, "rb") as f:
                    return f.read()
            return src

        def notes_changed():
            for refresh in refresh_notes:
                refresh()
            page.update()

        edit.on_click = lambda e: open_note_dialog(page, [species], notes_changed)
        refresh_notes.append(show_note)
        show_note()
        show_credit()
        return ft.Row([
            player.make_button(t("results.mixup_play" if from_round else "results.mixup_play_other"), load),
            ft.Column([ft.Text(display_name(species), size=13, weight=ft.FontWeight.W_600, color=ui.TEXT), note],
                      spacing=0, tight=True, expand=True),
            credit, edit], spacing=4)

    wrong = results[(results["is_correct"] == 0) & results["selected_species"].astype(bool)]
    pairs = wrong.groupby(["correct_species", "selected_species"]).size()
    pairs = sorted(pairs.items(), key=lambda p: (-p[1], display_name(p[0][0]), display_name(p[0][1])))[:MAX_PAIRS]
    blocks = [ft.Column([
        ft.Row([ft.Text(t("results.mixup_item", heard=display_name(heard), answered=display_name(answered)), size=14,
                        color=ui.TEXT, expand=True), ui.badge(f"{n}×")], spacing=12),
        species_row(heard, answered),
        species_row(answered, None),
    ], spacing=2, tight=True) for (heard, answered), n in pairs]
    if not blocks:
        body = [ft.Text(t("results.mixup_none"), color=ui.TEXT_MUTED, italic=True)]
    else:
        body = [blocks[0]]
        for block in blocks[1:]:
            body += [ft.Divider(height=1, thickness=1, color=ui.DIVIDER), block]
    title = ui.card_title(t("results.mixup_title"), t("results.mixup_sub") if blocks else None)
    return ui.card(ft.Column([title, *body], spacing=14), padding=24, col=col)
