"""Die eigentliche Quiz-Seite.

Audio läuft jetzt über flet-audio statt VLC: keine VLC-Installation mehr nötig.
"""
import asyncio
from pathlib import Path

import flet as ft
import flet_audio as fa

from .. import db, notes, ramp, seeds, ui
from ..config import get_max_length, get_media_size, get_min_quality, get_pref, get_show_notes, set_pref
from ..i18n import t
from ..species import convert_species_list, display_name
from ..state import AppState, QuizSettings
from ..wiki_images import cache_bird_image, cache_bird_images, is_cached, load_bird_image, load_image_metadata
from .notes_editor import open_note_dialog
from ..xenocanto import XenoCantoError, download_audio, download_image, get_random_recording

DIMMED = 0.45                  # nicht beteiligte Antworten nach dem Auflösen

# Tastenkürzel: Flet meldet je nach System "1" oder "Numpad 1", " " oder "Space" usw.
KEYS_REPEAT = {" ", "Space"}
KEYS_NEXT = {"Enter", "Numpad Enter"}
# Taste für jede Antwort, in dieser Reihenfolge: 1–9, 0, dann A–Z (also bis zu 36 Arten).
# Bei noch mehr Arten per Maus.
ANSWER_KEYS = "1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Größe von Spektrogramm/Tierbild, einstellbar unter "Neue Einstellungen"
MEDIA_SIZES = {"small": (480, 200), "medium": (720, 280), "large": (960, 380)}

AUDIO_WAIT = 60            # Sekunden, nach denen der kleine Ladekreis am Ton spätestens verschwindet

MAX_LIVES = 3              # Spielmodus "lives": so viele Fehler sind erlaubt
GAME_OVER_DELAY = 2.5      # Sekunden, bis nach dem letzten Fehler die Ergebnisse kommen

# Spielmodus "ramp" (Schwierigkeit steigern): Start mit wenigen Arten, nach einer Serie kommt eine dazu
RAMP_START = 2             # so viele Arten am Anfang
RAMP_STREAK = 5            # so viele richtige Antworten hintereinander bringen die nächste Art

# Spielmodus "mix": mehrere Aufnahmen gleichzeitig
MIX_MAX = 5                # höchstens so viele gleichzeitig (auch bei "zufällig")
MIX_MAX_OFFSET = 3.0       # versetzter Start: jede Aufnahme beginnt 0–3 s später


class GameView:
    def __init__(self, page: ft.Page, state: AppState):
        self.page = page
        self.state = state
        self.settings = QuizSettings.load()
        QuizSettings.played_this_run = True
        self.species_mapping, _ = convert_species_list(self.settings.species_list)
        self.selected_species = list(self.species_mapping)

        self.session_id = db.next_session_id()
        state.session_id = self.session_id
        self.answer_submitted = False
        self.answer_locked = True   # erst freigeben, wenn eine Aufnahme da ist
        self.correct_count = 0
        self.answered_count = 0
        self.round = 1
        self.lives_mode = self.settings.game_mode == "lives"
        self.mix_mode = self.settings.game_mode == "mix"
        self.ramp_mode = self.settings.game_mode == "ramp"
        # "Schwierigkeit steigern": Reihenfolge aller Arten, die nach und nach dazukommen (höchstens eine je Taste)
        self.ramp_order: list[str] = []
        self.ramp_level = 0                      # so viele Arten sind gerade dabei
        self.streak = 0                          # richtige Antworten hintereinander
        self.ramp_intro: str | None = None       # gerade neu dazugekommene Art (ihre erste Aufnahme zählt nicht)
        # Seed: aus ihm werden Arten und Aufnahmen jeder Runde ausgelost -> Runde wiederholbar
        self.seed = seeds.clean(self.settings.seed) or seeds.new_seed()
        if self.ramp_mode and self.selected_species:
            self.ramp_order = ramp.species_order(self.selected_species, len(ANSWER_KEYS),
                                                 seeds.round_rng(self.seed, "order"))
            self.species_mapping = {s: self.species_mapping.get(s) or display_name(s) for s in self.ramp_order}
            self.ramp_level = min(RAMP_START, len(self.ramp_order))
        state.extra["ramp"] = None
        self.mix_selected: set[str] = set()      # angekreuzte Arten der laufenden Runde
        self.mix_present: list[str] = []         # Arten, die in dieser Runde wirklich zu hören sind
        self.hit_count = self.present_count = self.false_count = 0
        self.seed_sig = seeds.signature(self.selected_species, self.settings, get_min_quality(), get_max_length())
        self.load_index = 0                      # wie viele Runden schon ausgelost wurden
        state.extra["seed"] = self.seed
        state.extra["played"] = []               # gehörte Aufnahmen, zum Vergleichen auf der Ergebnisseite
        self.audio_sources: list[tuple] = []     # [(Datei/URL, Startverzögerung in s), ...]
        self.audios: list = []
        self.audio_start_tasks: list[asyncio.Task] = []
        self.audio_pending: set[int] = set()     # Aufnahmen, die der Player noch lädt
        self.audio_timeout: asyncio.TimerHandle | None = None
        self.recording: dict | None = None
        self.mix_recordings: list[dict] = []
        self.audio_durations: dict[int, int] = {}
        self.audio_positions: dict[int, int] = {}
        self.lives = MAX_LIVES
        self.game_over = False
        self.correct_species = None
        self.audio: fa.Audio | None = None
        self.prefetch_task: asyncio.Task | None = None
        self._tasks: set[asyncio.Task] = set()

        self._build_controls()

    # ------------------------------------------------------------------ UI
    def _build_controls(self):
        self.seed_label = ft.Row(tight=True, spacing=0, controls=[
            ft.Text(t("game.seed", seed=self.seed), size=13, color=ui.TEXT_MUTED, selectable=True),
            ft.Container(content=ft.Icon(ft.Icons.COPY, size=14, color=ui.TEXT_MUTED), padding=8,
                         tooltip=t("game.seed_copy"), on_click=self._copy_seed)])
        self.mix_hint = ft.Text("", size=14, color=ui.TEXT_MUTED, visible=self.mix_mode,
                                text_align=ft.TextAlign.CENTER)
        self.round_label = ft.Text(t("game.round", n=self.round), theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ui.TEXT)
        # "Schwierigkeit steigern": Zahl der Arten und die laufende Serie als Punkte
        self.ramp_label = ft.Text("", theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ui.TEXT_MUTED)
        self.streak_dots = [ft.Icon(ft.Icons.CIRCLE_OUTLINED, size=14, color=ui.TEXT_MUTED) for _ in range(RAMP_STREAK)]
        self.streak_row = ft.Row(tight=True, spacing=2, controls=self.streak_dots,
                                 tooltip=t("game.ramp_streak", n=RAMP_STREAK))
        self.ramp_row = ft.Row(tight=True, spacing=8, visible=self.ramp_mode, controls=[
            ft.Text("·", theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ui.TEXT_MUTED), self.ramp_label,
            self.streak_row])
        self.score_label = ft.Text(t("game.mix_score", hits=0, total=0, wrong=0) if self.mix_mode else
                                   t("game.score", correct=0, total=0), theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                                   color=ui.TEXT_MUTED)
        self.feedback_text = ft.Text("", theme_style=ft.TextThemeStyle.TITLE_MEDIUM)
        # nach der Antwort: Laut, Geschlecht und Alter der Aufnahme
        self.details_text = ft.Text("", size=13, color=ui.TEXT_MUTED, visible=False, text_align=ft.TextAlign.CENTER)
        media_width, media_height = MEDIA_SIZES[get_media_size()]
        self.media_image = ft.Image(src=ui.TRANSPARENT_PIXEL, width=media_width, height=media_height,
                                    fit=ft.BoxFit.CONTAIN, border_radius=5)
        self.zoom_src = None   # was beim Klick groß gezeigt wird (Spektrogramm in hoher Auflösung bzw. Tierbild)
        # kleine Ladekreise: Aufnahme ist schon da, aber Sonogramm bzw. Ton laden noch
        self.media_ring = ft.ProgressRing(width=36, height=36, stroke_width=3, color=ui.ACCENT_LINE, visible=False)
        self.audio_ring = ft.ProgressRing(width=16, height=16, stroke_width=2, color=ui.ACCENT_LINE, visible=False)
        # Hinweis, wenn das Tierbild nicht geladen werden konnte und sonst nichts im Bildfeld ist
        self.media_msg = ft.Text(t("game.image_failed"), size=13, color=ui.TEXT_MUTED, visible=False)
        self.bird_loading = False    # Tierbild wird gerade gezielt geladen
        self.bird_shown = False      # Tierbild ist zu sehen (dann kein Sonogramm mehr darüber)
        self.media_box = ft.Container(content=ft.Stack([self.media_image, self.media_ring, self.media_msg],
                                                       alignment=ft.Alignment.CENTER),
                                      on_click=self._zoom, tooltip=t("game.zoom_tooltip"), ink=False)

        # Audio-Fortschritt: Balken + "0:12 / 0:35"
        self.audio_bar = ft.ProgressBar(value=0, width=media_width - 110, color=ui.ACCENT_LINE,
                                        bgcolor=ui.NEUTRAL_BG, border_radius=4)
        self.audio_time = ft.Text("0:00 / 0:00", size=12, color=ui.TEXT_MUTED)
        self.audio_status = ft.Row([self.audio_ring, self.audio_time], width=100, alignment=ft.MainAxisAlignment.END)
        self.audio_duration_ms = 0
        self.copyright_info = ft.IconButton(icon=ft.Icons.COPYRIGHT_OUTLINED, icon_size=18,
                                            icon_color=ui.TEXT_MUTED, tooltip=t("game.copyright_tooltip"))
        # Notiz zur Art: Glühbirne immer da (sonst verriete sie, ob es eine Notiz gibt), Text erst auf Klick;
        # Stift bearbeitet sie nach dem Antworten
        self.tip_button = ft.IconButton(icon=ft.Icons.LIGHTBULB_OUTLINE, icon_size=18, icon_color=ui.TEXT_MUTED,
                                        tooltip=t("notes.tip"), visible=False, on_click=self._toggle_note)
        self.edit_button = ft.IconButton(icon=ft.Icons.EDIT_NOTE, icon_size=20, icon_color=ui.TEXT_MUTED,
                                         tooltip=t("notes.edit"), visible=False, on_click=self._edit_note)
        self.note_text = ft.Text("", size=14, color=ui.TEXT, text_align=ft.TextAlign.CENTER)
        self.note_box = ft.Container(content=self.note_text, bgcolor=ui.PANEL, border_radius=8, visible=False,
                                     padding=ft.Padding.symmetric(horizontal=14, vertical=8), width=media_width)
        self.note_open = False
        self.revealed = False        # Antwort aufgelöst: erst dann darf der Artname (Bearbeiten-Fenster) sichtbar sein
        self.dialog_open = False     # beim Tippen einer Notiz keine Tastenkürzel
        self.notes_on = get_show_notes()   # Schalter in den Grundeinstellungen, Standard: aus

        self.species_buttons: list[ft.Button] = []
        for index, (scientific, display) in enumerate(self.species_mapping.items()):
            # Kleines Zeichen vor dem Namen = Taste auf der Tastatur (1–9, 0, A–Z)
            key = ft.Text(ANSWER_KEYS[index], size=12, opacity=0.6) if index < len(ANSWER_KEYS) else None
            # Fester Platz für Haken/Kreuz: so wird ein Knopf nach der Antwort nicht breiter und die Reihen
            # springen nicht. Einzeln steht dort vorher das Tastenzeichen, bei "mehrere" das Kästchen davor.
            slot = ft.Container(width=18, alignment=ft.Alignment.CENTER)
            slot.data = None if self.mix_mode else key
            slot.content = slot.data
            label = ft.Row(tight=True, spacing=8, controls=[slot, ft.Text(display, size=16)])
            if self.mix_mode and key:
                label.controls.insert(1, key)
            self.species_buttons.append(ft.Button(
                content=label,
                data=scientific,
                visible=not self.ramp_mode or index < self.ramp_level,   # weitere Arten kommen erst dazu
                bgcolor=ui.NEUTRAL_BG,
                color=ui.TEXT,
                height=48,
                style=self._button_style(False),
                on_click=self._answer_handler(scientific),
            ))
        self.buttons_row = ft.Row(controls=self.species_buttons, wrap=True, spacing=10, run_spacing=10,
                                  alignment=ft.MainAxisAlignment.CENTER, width=900)

        # Leben (nur im Modus "3 Leben" sichtbar)
        self.hearts = [ft.Icon(ft.Icons.FAVORITE, size=22, color=ui.WRONG_TEXT) for _ in range(MAX_LIVES)]
        self.lives_row = ft.Row(tight=True, spacing=2, visible=self.lives_mode, tooltip=t("game.lives_left"),
                                controls=self.hearts)

        self.next_button = ui.primary_button(t("game.next"), ft.Icons.ARROW_FORWARD, self.next_round,
                                             width=200, disabled=True)
        self.skip_button = ui.primary_button(t("game.skip"), ft.Icons.SKIP_NEXT, self.skip_round, width=200)
        self.confirm_button = ui.primary_button(t("game.mix_confirm"), ft.Icons.DONE_ALL, self.confirm_mix,
                                                width=220, disabled=True, visible=self.mix_mode)

        end = ui.flat_button(t("game.end"), ft.Icons.FLAG, self.end_game, tooltip=t("game.end_tooltip"))
        top_bar = ui.header(self.page, center=self.seed_label, right=[end], focusable=False)

        body = ft.Column(
            spacing=12,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ui.title(t("game.mix_question") if self.mix_mode else t("game.question"),
                         ft.TextThemeStyle.HEADLINE_LARGE),
                self.mix_hint,
                ft.Row(tight=True, spacing=8, controls=[
                    self.round_label,
                    ft.Text("·", theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ui.TEXT_MUTED),
                    self.score_label,
                    self.ramp_row,
                    ft.Container(width=8),
                    self.lives_row]),
                ui.outlined_button(t("game.repeat"), ft.Icons.VOLUME_UP, self.repeat_audio),
                ft.Row(tight=True, spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                       controls=[self.audio_bar, self.audio_status]),
                *([] if self.mix_mode else [self.media_box]),   # mehrere Spektrogramme gleichzeitig passen nicht
                ft.Row([self.tip_button, self.edit_button, self.copyright_info], tight=True, spacing=0),
                self.note_box,
                self.buttons_row,
                self.feedback_text,
                self.details_text,
                ft.Row(spacing=20, alignment=ft.MainAxisAlignment.CENTER,
                       controls=[self.skip_button, self.confirm_button, self.next_button]),
                ft.Text(t("game.mix_shortcuts") if self.mix_mode else t("game.shortcuts"), size=12,
                        color=ui.TEXT_MUTED),
            ],
        )
        # Die Kopfzeile steht außerhalb des scrollenden Teils und bleibt auch in kleinen Fenstern sichtbar
        main = ft.Column(spacing=0, expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            top_bar, ft.Container(expand=True, content=body,
                                  padding=ft.Padding.only(left=20, right=20, top=12, bottom=20))])

        self.splash = ft.Container(
            expand=True,
            visible=False,
            bgcolor=ui.with_opacity(0.92, ui.BG),
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=20,
                controls=[ft.Stack([ft.ProgressRing(width=130, height=130, color=ui.ACCENT_LINE), ui.logo(70)],
                                   alignment=ft.Alignment.CENTER),
                          ft.Text(t("game.loading"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL,
                                  color=ui.TEXT)],
            ),
        )

        self.no_answer_dialog = ui.info_dialog(
            self.page, t("game.notice"), t("game.need_answer"))

        self.view = ft.View(route="/game", bgcolor=ui.BG, padding=0,
                            controls=[ft.Stack(expand=True, controls=[main, self.splash])])

    def _background(self, coro):
        # Referenz behalten, sonst kann Python die Hintergrundaufgabe vorzeitig wegräumen
        task = asyncio.create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    def _answer_handler(self, scientific: str):
        # Eigene async-Funktion pro Button (ein lambda würde die Coroutine nie ausführen)
        async def handler(e):
            await self.check_answer(scientific)
        return handler

    @staticmethod
    def _button_style(highlight: bool) -> ft.ButtonStyle:
        # Markierte Antwort (Pfeiltasten) bekommt einen dicken grünen Rand
        return ft.ButtonStyle(side=ft.BorderSide(3, ui.ACCENT_LINE) if highlight else ft.BorderSide(1, ui.NEUTRAL_BORDER),
                              shape=ft.RoundedRectangleBorder(radius=10),
                              padding=ft.Padding.symmetric(horizontal=18))

    def _answers_open(self) -> bool:
        return bool(self.correct_species) and not self.answer_locked

    async def _on_key(self, e: ft.KeyboardEvent):
        if e.ctrl or e.alt or e.meta or self.splash.visible or self.game_over or self.dialog_open:
            return
        key = e.key[len("Numpad "):] if e.key.startswith("Numpad ") and e.key[-1].isdigit() else e.key
        key = key.upper() if len(key) == 1 else key
        n = self.ramp_level if self.ramp_mode else len(self.species_buttons)

        if self.mix_mode and key in KEYS_NEXT:
            if self._answers_open():
                await self.confirm_mix()
            elif not self.next_button.disabled:
                await self.next_round()
            return
        if len(key) == 1 and key in ANSWER_KEYS[:n]:
            if self._answers_open():
                await self.check_answer(self.species_buttons[ANSWER_KEYS.index(key)].data)
        elif key in KEYS_REPEAT:
            await self.repeat_audio()
        elif key in KEYS_NEXT:
            if not self.next_button.disabled:
                await self.next_round()

    def _set_buttons_enabled(self, enabled: bool):
        for btn in self.species_buttons:
            btn.disabled = not enabled

    # ------------------------------------------------------------ Ablauf
    async def start(self):
        """Wird aufgerufen, sobald die Seite sichtbar ist."""
        self.page.on_keyboard_event = self._on_key
        if not self.selected_species:
            self.feedback_text.value = t("game.no_species")
            self.feedback_text.color = ui.SKIPPED_TEXT
            self.skip_button.disabled = True
            self.page.update()
            return
        if self.ramp_mode:
            self._update_ramp()
        if self.settings.show_images:
            # Bilder im Hintergrund laden, damit die Oberfläche nicht einfriert
            self._background(asyncio.to_thread(cache_bird_images, self._active_species()))
        if self.mix_mode and not get_pref("hide_mix_hint", False):
            # Hinweis vor dem Start; die erste Runde lädt schon im Hintergrund
            self.prefetch_task = asyncio.create_task(self._load_recording())
            self._show_mix_hint()
            return
        await self.start_new_round()

    def _show_mix_hint(self):
        dont_show = ft.Checkbox(label=t("game.mix_hint_dont_show"), value=False)

        async def go(e):
            if dont_show.value:
                set_pref("hide_mix_hint", True)
            self.page.pop_dialog()
            if self.state.current_game is self:
                await self.start_new_round()

        async def back(e):
            self.page.pop_dialog()
            await self.page.push_route("/settings")

        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Row([ft.Icon(ft.Icons.INFO_OUTLINE, color=ui.ACCENT_LINE), ft.Text(t("game.mix_hint_title"))],
                         spacing=10),
            content=ft.Container(width=520, content=ft.Column(
                [ft.Text(t("game.mix_hint_text")), dont_show], tight=True, spacing=16)),
            actions=[ft.TextButton(t("game.mix_hint_back"), on_click=back),
                     ui.primary_button(t("game.mix_hint_start"), ft.Icons.PLAY_ARROW, go)],
            actions_alignment=ft.MainAxisAlignment.END,
        ))

    async def _fetch_one(self, scientific: str, rng, rec_id=None):
        recording = await get_random_recording(scientific, self.settings.sound_type,
                                               self.settings.Geschlecht, self.settings.Lifestage,
                                               min_quality=get_min_quality(), max_seconds=get_max_length(),
                                               rng=rng, rec_id=rec_id)
        if recording:
            if self.settings.show_spectrogram and not self.mix_mode and recording.get("sonogram_url"):
                recording["sonogram_task"] = self._background(download_image(recording["sonogram_url"]))
            # Ganze Datei vorab laden: gestreamte Audios brachen sonst manchmal nach ~1 s ab
            recording["audio_file"] = await download_audio(recording["audio_url"], recording.get("id", ""),
                                                          time_expand=recording.get("time_expand", False))
        return recording

    def _active_species(self) -> list[str]:
        """Arten, die gerade gefragt werden können."""
        return self.ramp_order[:self.ramp_level] if self.ramp_mode else self.selected_species

    def _draw_species(self, rng) -> list[str]:
        """Art(en) dieser Runde auslosen. Sortiert, damit die Reihenfolge der Eingabe egal ist."""
        pool = sorted(self._active_species())
        if not self.mix_mode:
            return [rng.choice(pool)]
        top = min(MIX_MAX, len(pool))
        k = rng.randint(1, top) if self.settings.mix_count == 0 else min(self.settings.mix_count, top)
        return rng.sample(pool, k)

    async def _load_recording(self, force: str | None = None):
        """Nächste Runde laden: aus dem Seed werden Art(en) und Aufnahme(n) ausgelost.

        Wurde dieser Seed mit denselben Einstellungen schon gespielt, kommen genau die
        damaligen Aufnahmen (gespeichert in data/user/seeds.json).
        force: genau diese Art (neu dazugekommen bei "Schwierigkeit steigern").
        """
        index = self.load_index
        self.load_index += 1
        stored = seeds.stored_round(self.seed, self.seed_sig, index)
        # "Schwierigkeit steigern": eine gespeicherte Runde nur, wenn ihre Art gerade dabei ist
        if stored and self.ramp_mode and not all(
                sci == force if force else sci in self._active_species() for sci, _ in stored):
            stored = None
        if stored:
            picks = [(sci, rec_id) for sci, rec_id in stored]
        elif force:
            picks = [(force, None)]
        else:
            picks = [(sci, None) for sci in self._draw_species(seeds.round_rng(self.seed, index))]

        results = await asyncio.gather(*(self._fetch_one(sci, seeds.round_rng(self.seed, f"{index}-{j}"), rec_id)
                                         for j, (sci, rec_id) in enumerate(picks)))
        recordings = [r for r in results if r]
        if not recordings:
            return None
        offset_rng = seeds.round_rng(self.seed, f"{index}-offset")
        offsets = [offset_rng.uniform(0, MIX_MAX_OFFSET) for _ in recordings]
        if not (self.mix_mode and self.settings.mix_offset):
            offsets = [0.0] * len(recordings)
        else:
            offsets = [o - min(offsets) for o in offsets]   # eine Aufnahme startet immer sofort
        if not self.mix_mode:
            recording = recordings[0]
            recording.update(index=index, offsets=offsets)
            return recording
        return {"mix": recordings, "offsets": offsets, "index": index}

    async def start_new_round(self):
        self.answer_locked = True
        self.splash.visible = True
        self._set_buttons_enabled(False)
        self.skip_button.disabled = True
        self.next_button.disabled = True
        self.confirm_button.disabled = True
        self.page.update()

        try:
            if self.prefetch_task is not None:
                recording = await self.prefetch_task   # schon vorgeladen (oder gleich fertig)
                self.prefetch_task = None
            else:
                recording = await self._load_recording()
        except XenoCantoError as err:
            recording, error = None, str(err)
        except Exception as err:  # Netzwerkfehler usw.
            recording, error = None, t("game.load_error", err=err)
        else:
            error = None

        self.splash.visible = False
        if not recording:
            self.feedback_text.value = error or t("game.no_recording")
            self.feedback_text.color = ui.SKIPPED_TEXT
            self.next_button.disabled = False   # "Weiter" probiert es erneut
            self.page.update()
            return

        # Für den Seed merken, welche Aufnahmen in dieser Runde laufen (exakte Wiederholung)
        parts = recording["mix"] if "mix" in recording else [recording]
        try:
            seeds.remember_round(self.seed, self.seed_sig, recording["index"],
                                 [[r["correct_species"], r["id"]] for r in parts], self.settings)
        except OSError:
            pass
        # Komplett geladene Datei bevorzugen, sonst (Download gescheitert) wie früher streamen
        self.audio_sources = [(r.get("audio_file") or r["audio_url"], off)
                              for r, off in zip(parts, recording["offsets"])]
        if "mix" in recording:
            await self._start_mix_round(recording["mix"])
            return
        self.correct_species = recording["correct_species"]
        self.recording = recording
        self.copyright_info.tooltip = recording["copyright_info"]
        self.media_image.src = ui.TRANSPARENT_PIXEL
        self.zoom_src = None
        self._reset_bird_image()
        sonogram = recording.get("sonogram_task")
        if sonogram and sonogram.done():
            self._apply_sonogram(recording)
        elif sonogram:
            self.media_ring.visible = True
            self._background(self._wait_for_sonogram(recording))
        self._set_buttons_enabled(True)
        if self.ramp_mode and self.correct_species == self.ramp_intro:
            # erste Aufnahme der neuen Art: zum Kennenlernen, Name steht da, zählt nicht für die Serie
            self.feedback_text.value = t("game.ramp_intro", name=self.species_mapping[self.ramp_intro])
            self.feedback_text.color = ui.ACCENT_LINE
            for btn in self.species_buttons:
                btn.style = self._button_style(btn.data == self.ramp_intro)
        self.answer_locked = False
        self._update_note(revealed=False, new_round=True)
        self.skip_button.disabled = False
        if self.ramp_mode and self.correct_species == self.ramp_intro:
            # Kennenlernen: anhören, so lange man mag, "Weiter" geht sofort (ohne Antwort, ohne Wertung)
            self.next_button.disabled = False
            self.skip_button.disabled = True
        self.page.update()

        await self.play_audio()
        # Nächste Aufnahme schon im Hintergrund holen
        self.prefetch_task = asyncio.create_task(self._load_recording())

    async def _wait_for_sonogram(self, recording: dict):
        await asyncio.wait([recording["sonogram_task"]])
        # inzwischen nächste Runde, Tierbild schon da oder Seite verlassen: nichts mehr ändern
        if self.recording is recording and not self.bird_shown and self.state.current_game is self:
            self._apply_sonogram(recording)
            self.page.update()

    def _apply_sonogram(self, recording: dict):
        self.media_ring.visible = self.bird_loading   # Kreis bleibt, solange das Tierbild noch lädt
        self.media_image.src = recording["sonogram_task"].result() or recording["sonogram_url"]
        self.zoom_src = recording.get("sonogram_large_url") or recording["sonogram_url"]

    async def _start_mix_round(self, recordings: list[dict]):
        """Modus "mix": mehrere Aufnahmen gleichzeitig, Arten werden angekreuzt."""
        self.recording = None
        self.mix_recordings = recordings
        self.mix_present = list(dict.fromkeys(r["correct_species"] for r in recordings))
        self.correct_species = self.mix_present[0]      # damit _answers_open() Bescheid weiß
        self.mix_selected = set()
        n = len(self.mix_present)
        self.mix_hint.value = (t("game.mix_hint_random") if self.settings.mix_count == 0
                               else t("game.mix_hint", n=n))
        # © schon beim Hören, aber ohne Artnamen (die ergänzt _reveal_mix)
        self.copyright_info.tooltip = "\n\n".join(r["copyright_info"] for r in recordings)
        for btn in self.species_buttons:
            self._style_mix_button(btn)
        self._set_buttons_enabled(True)
        self.answer_locked = False
        self._update_note(revealed=False, new_round=True)
        self.skip_button.disabled = False
        self.confirm_button.disabled = False
        self.page.update()
        await self.play_audio()
        self.prefetch_task = asyncio.create_task(self._load_recording())

    def _show_details(self):
        """Laut, Geschlecht und Alter der Aufnahme(n) anzeigen, erst nach der Auflösung."""
        if self.mix_mode:
            lines = [f"{self.species_mapping.get(r['correct_species'], display_name(r['correct_species']))}: "
                     f"{r['details']}" for r in self.mix_recordings if r.get("details")]
            text = "\n".join(lines)
        else:
            details = (self.recording or {}).get("details")
            text = t("game.recording_details", details=details) if details else ""
        self.details_text.value, self.details_text.visible = text, bool(text)

    # ------------------------------------------------------------ Notizen
    def _note_species(self) -> list[str]:
        """Arten, deren Notiz gerade gezeigt/bearbeitet werden darf. Mehrere gleichzeitig: erst nach dem Auflösen."""
        if self.mix_mode:
            return list(self.mix_present) if self.revealed else []
        return [self.correct_species] if self.correct_species else []

    def _update_note(self, revealed: bool, new_round: bool = False):
        if new_round:
            self.note_open = False   # neue Aufnahme: Tipp wieder zu
        self.revealed = revealed
        species = self._note_species()
        found = {s: text for s in species if (text := notes.get(s))}
        if self.mix_mode and not revealed:
            lines = [t("notes.mix_after")]
        elif not found:
            lines = [t("notes.empty_after" if revealed else "notes.empty_before")]
        elif self.mix_mode:
            lines = [f"{self.species_mapping.get(s, display_name(s))}: {found.get(s) or t('notes.missing')}"
                     for s in species]
        else:
            lines = list(found.values())
        self.tip_button.visible = self.notes_on and self.correct_species is not None
        self.edit_button.visible = self.notes_on and revealed and bool(species)
        self.note_text.value = "\n".join(lines)
        self.note_text.color = ui.TEXT if found and (revealed or not self.mix_mode) else ui.TEXT_MUTED
        self.note_box.visible = self.note_open and self.tip_button.visible
        self.tip_button.icon = ft.Icons.LIGHTBULB if self.note_box.visible else ft.Icons.LIGHTBULB_OUTLINE
        self.tip_button.tooltip = t("notes.hide") if self.note_box.visible else t("notes.tip")

    def _toggle_note(self, e=None):
        self.note_open = not self.note_open
        self._update_note(self.revealed)
        self.page.update()

    def _edit_note(self, e=None):
        species = self._note_species()
        if not self.revealed or not species:
            return
        self.dialog_open = True

        def done():
            self.dialog_open = False
            self.note_open = True        # gerade geschrieben: gleich anzeigen
            self._update_note(self.revealed)
            self.page.update()
        open_note_dialog(self.page, species, done)

    @staticmethod
    def _set_icon(btn, icon=None):
        """Symbol im festen Platz vor dem Namen (ohne Symbol: Tastenzeichen bzw. leer). Farbe wie der Text."""
        slot = btn.content.controls[0]
        slot.content = ft.Icon(icon, size=18, color=btn.color or ui.TEXT) if icon else slot.data

    def _style_mix_button(self, btn):
        selected = btn.data in self.mix_selected
        btn.bgcolor = ui.SELECTED_BG if selected else ui.NEUTRAL_BG
        btn.color = ui.TEXT
        self._set_icon(btn, ft.Icons.CHECK_BOX if selected else ft.Icons.CHECK_BOX_OUTLINE_BLANK)
        btn.opacity = 1
        btn.style = ft.ButtonStyle(side=ft.BorderSide(3 if selected else 1, ui.ACCENT_LINE if selected else ui.NEUTRAL_BORDER),
                                   shape=ft.RoundedRectangleBorder(radius=10),
                                   padding=ft.Padding.symmetric(horizontal=18))

    def _toggle_mix(self, scientific: str):
        if scientific in self.mix_selected:
            self.mix_selected.discard(scientific)
        else:
            self.mix_selected.add(scientific)
        for btn in self.species_buttons:
            if btn.data == scientific:
                self._style_mix_button(btn)
        self.page.update()

    async def confirm_mix(self, e=None):
        """Auswahl prüfen: jede gehörte Art zählt einzeln, falsch Angekreuztes wird mitgezählt."""
        if not self.mix_mode or not self._answers_open():
            return
        self.answer_locked = True
        await self._release_audio()
        present = set(self.mix_present)
        hits = [s for s in self.mix_present if s in self.mix_selected]
        missed = [s for s in self.mix_present if s not in self.mix_selected]
        false = [s for s in self.selected_species if s in self.mix_selected and s not in present]

        for sci in self.mix_present:   # pro gehörter Art eine Zeile: erkannt oder übersehen ("")
            db.save_result(self.session_id, sci, sci if sci in self.mix_selected else "", sci in self.mix_selected)
        for sci in false:
            db.save_false_alarm(self.session_id, sci)

        self.answer_submitted = True
        self.answered_count += 1
        self.hit_count += len(hits)
        self.present_count += len(present)
        self.false_count += len(false)
        self.correct_count += int(not missed and not false)
        self.score_label.value = t("game.mix_score", hits=self.hit_count, total=self.present_count,
                                   wrong=self.false_count)
        self._reveal_mix()

        name = lambda s: self.species_mapping.get(s, display_name(s))   # noqa: E731
        text = t("game.mix_result", hits=len(hits), total=len(present))
        if false:
            text += "  " + t("game.mix_false", n=len(false))
        if missed:
            text += "\n" + t("game.mix_missed", names=", ".join(name(s) for s in missed))
        self.feedback_text.value = text
        self.feedback_text.color = ui.RIGHT_TEXT if not missed and not false else (
            ui.SKIPPED_TEXT if hits else ui.WRONG_TEXT)
        self.page.update()

    def _reveal_mix(self):
        for btn in self.species_buttons:
            btn.disabled = True
            btn.style = self._button_style(False)
            heard, chosen = btn.data in self.mix_present, btn.data in self.mix_selected
            if heard and chosen:
                btn.bgcolor, icon, btn.opacity = ui.RIGHT, ft.Icons.CHECK_CIRCLE, 1
            elif heard:
                btn.bgcolor, icon, btn.opacity = ui.MISSED, ft.Icons.HEARING, 1
            elif chosen:
                btn.bgcolor, icon, btn.opacity = ui.WRONG, ft.Icons.CANCEL, 1
            else:
                btn.bgcolor, icon, btn.opacity = ui.NEUTRAL_BG, None, DIMMED
            btn.color = ui.ON_COLOR if heard or chosen else ui.TEXT
            self._set_icon(btn, icon)
        self.copyright_info.tooltip = "\n\n".join(
            f"{self.species_mapping.get(r['correct_species'], display_name(r['correct_species']))}:\n"
            f"{r['copyright_info']}" for r in self.mix_recordings)
        self._show_details()
        self._update_note(revealed=True)
        self.confirm_button.disabled = True
        self.skip_button.disabled = True
        self.next_button.disabled = False

    def _copy_seed(self, e=None):
        async def copy():
            try:
                await ft.Clipboard().set(self.seed)
            except Exception:
                try:
                    self.page.set_clipboard(self.seed)
                except Exception:
                    return
            ui.snack(self.page, t("game.seed_copied", seed=self.seed))
        self.page.run_task(copy)

    # -------------------------------------------------------------- Audio
    async def play_audio(self):
        await self._release_audio()
        if not self.audio_sources:
            return
        self._reset_audio_bar()
        self._show_audio_loading({i for i, (_, delay) in enumerate(self.audio_sources) if delay <= 0})
        self.page.update()
        for i, (src, delay) in enumerate(self.audio_sources):
            if delay <= 0:
                self._create_audio(i, src)
            else:
                task = asyncio.create_task(self._delayed_audio(i, src, delay))
                self.audio_start_tasks.append(task)

    async def _delayed_audio(self, i: int, src, delay: float):
        await asyncio.sleep(delay)
        self._create_audio(i, src)

    def _create_audio(self, i: int, src):
        # Referenz in self.audios behalten, sonst räumt Flet den Player weg
        def event(handler):
            # verspätete Meldungen eines schon freigegebenen Players (vorige Runde) ignorieren
            return lambda e: handler(e, i) if any(a is audio for a in self.audios) else None

        # Dateipfad statt Daten übergeben: große Aufnahmen frieren sonst das ganze Fenster sekundenlang ein
        # (gemessen: etwa 0,2 s pro MB). Nur ein Browser kommt nicht an die Datei heran.
        if self.page.web and not src.startswith("http"):
            src = Path(src).read_bytes()
        audio = fa.Audio(src=src, autoplay=True, volume=1.0,
                         on_duration_change=event(self._on_duration), on_position_change=event(self._on_position))
        self.audios.append(audio)
        if self.audio is None:
            self.audio = audio

    # ------------------------------------------------------ Audio-Anzeige
    @staticmethod
    def _fmt(ms: int) -> str:
        sec = max(0, int(ms // 1000))
        return f"{sec // 60}:{sec % 60:02d}"

    def _reset_audio_bar(self):
        self.audio_durations, self.audio_positions = {}, {}
        self.audio_duration_ms = 0
        self.audio_bar.value = 0
        self.audio_time.value = "0:00 / 0:00"

    def _offset_ms(self, i: int) -> int:
        return int(self.audio_sources[i][1] * 1000) if i < len(self.audio_sources) else 0

    def _show_audio_loading(self, pending: set[int]):
        """Kleiner Ladekreis statt der Zeit, solange der Player noch lädt (leere Menge: ausblenden)."""
        if self.audio_timeout is not None:
            self.audio_timeout.cancel()
            self.audio_timeout = None
        self.audio_pending = pending
        self.audio_ring.visible, self.audio_time.visible = bool(pending), not pending
        if pending:   # falls der Player sich nie meldet
            self.audio_timeout = asyncio.get_running_loop().call_later(AUDIO_WAIT, self._audio_gave_up)

    def _audio_gave_up(self):
        self._show_audio_loading(set())
        self.audio_status.update()

    def _audio_ready(self, i: int):
        if i in self.audio_pending:
            self._show_audio_loading(self.audio_pending - {i})
            self.audio_status.update()

    def _on_duration(self, e, i: int = 0):
        if not e.duration or not e.duration.in_milliseconds:
            return
        self._audio_ready(i)
        # Gesamtlänge = die Aufnahme, die (mit Verzögerung) am längsten läuft
        self.audio_durations[i] = e.duration.in_milliseconds + self._offset_ms(i)
        self.audio_duration_ms = max(self.audio_durations.values())
        self.audio_time.value = f"{self._fmt(max(self.audio_positions.values(), default=0))} / " \
                                f"{self._fmt(self.audio_duration_ms)}"
        self.audio_time.update()

    def _on_position(self, e, i: int = 0):
        if e.position > 0:          # 0 meldet der Player schon vor dem Start
            self._audio_ready(i)
        if not self.audio_duration_ms:
            return
        self.audio_positions[i] = e.position + self._offset_ms(i)
        position = max(self.audio_positions.values())
        self.audio_bar.value = min(1, position / self.audio_duration_ms)
        self.audio_time.value = f"{self._fmt(position)} / {self._fmt(self.audio_duration_ms)}"
        self.audio_bar.update()
        self.audio_time.update()

    async def repeat_audio(self, e=None):
        self.audio_bar.value = 0
        if self.audio is None or len(self.audio_sources) > 1:   # mehrere: alle neu (mit Verzögerung) starten
            await self.play_audio()
            return
        if self.audio_sources[0][0].startswith("http"):   # gestreamt: lädt beim Wiederholen noch einmal
            self._show_audio_loading({0})
            self.page.update()
        try:
            await self.audio.play()   # startet wieder bei 0
        except Exception:
            await self.play_audio()

    async def _release_audio(self):
        for task in self.audio_start_tasks:
            task.cancel()
        self.audio_start_tasks = []
        self._show_audio_loading(set())
        audios, self.audios, self.audio = self.audios, [], None
        for audio in audios:
            try:
                await audio.release()
            except Exception:
                pass

    async def stop(self):
        """Seite verlassen: Audio aus, Vorladen abbrechen, Tastenkürzel abmelden."""
        if self.page.on_keyboard_event == self._on_key:
            self.page.on_keyboard_event = None
        if self.prefetch_task is not None:
            self.prefetch_task.cancel()
        await self._release_audio()

    # ------------------------------------------------------------ Antworten
    async def check_answer(self, selected: str):
        if not self.correct_species or self.answer_locked:
            return
        if self.mix_mode:   # mehrere gleichzeitig: Klick/Taste kreuzt an, "Auswahl prüfen" wertet aus
            self._toggle_mix(selected)
            return
        self.answer_locked = True   # verhindert doppelte Antwort (Klick + Taste)
        await self._release_audio()
        is_correct = selected == self.correct_species

        for btn in self.species_buttons:
            btn.disabled = True
            self._mark(btn, selected)

        db.save_result(self.session_id, self.correct_species, selected, is_correct)
        self._remember_recording(selected)
        self.answer_submitted = True
        self.answered_count += 1
        self.correct_count += int(is_correct)
        self.score_label.value = t("game.score", correct=self.correct_count, total=self.answered_count)

        correct_display = self.species_mapping.get(self.correct_species, self.correct_species)
        if is_correct:
            self.feedback_text.value, self.feedback_text.color = t("game.correct"), ui.RIGHT_TEXT
        else:
            self.feedback_text.value, self.feedback_text.color = t("game.wrong", name=correct_display), ui.WRONG_TEXT

        self._show_bird_image()
        self._show_details()
        self._update_note(revealed=True)
        self.skip_button.disabled = True
        self.next_button.disabled = False
        if not is_correct:
            self._lose_life()
        if self.ramp_mode:
            self._ramp_answer(is_correct)
        self.page.update()
        if self.game_over:
            await self._finish_after_game_over()

    def _remember_recording(self, selected: str | None):
        """Aufnahme für „Verwechslungen“ auf der Ergebnisseite merken (nur was zum Abspielen nötig ist)."""
        if self.recording:
            self.state.extra["played"].append({
                "species": self.correct_species, "selected": selected,
                "recording": {k: self.recording[k] for k in ("id", "audio_url", "time_expand", "copyright_info")}})

    # ------------------------------------------------------------ Schwierigkeit steigern
    def _ramp_answer(self, is_correct: bool):
        """Serie zählen; nach RAMP_STREAK richtigen in Folge kommt die nächste Art dazu."""
        if self.correct_species == self.ramp_intro:
            self.ramp_intro = None                  # Kennenlern-Runde: Serie bleibt, wie sie war
        else:
            self.streak = self.streak + 1 if is_correct else 0
        if self.streak >= RAMP_STREAK and self.ramp_level < len(self.ramp_order):
            new = self.ramp_order[self.ramp_level]
            self.ramp_level += 1
            self.streak = 0
            self.ramp_intro = new
            self.species_buttons[self.ramp_level - 1].visible = True
            name = self.species_mapping[new]
            done = self.ramp_level == len(self.ramp_order)
            self.feedback_text.value += "  " + (t("game.ramp_all", n=self.ramp_level, name=name) if done
                                                else t("game.ramp_new", name=name))
            # Die nächste Aufnahme ist die neue Art. Die schon vorgeladene bleibt ungenutzt (ihre Datei im Cache).
            if self.prefetch_task is not None:
                self._background(self._discard(self.prefetch_task))
            self.prefetch_task = asyncio.create_task(self._load_recording(force=new))
            if self.settings.show_images:
                self._background(asyncio.to_thread(cache_bird_image, new))
        self._update_ramp()

    @staticmethod
    async def _discard(task: asyncio.Task):
        try:
            await task
        except Exception:
            pass

    def _update_ramp(self):
        self.ramp_label.value = t("game.ramp_species", n=self.ramp_level, total=len(self.ramp_order))
        for i, dot in enumerate(self.streak_dots):
            dot.icon = ft.Icons.CIRCLE if i < self.streak else ft.Icons.CIRCLE_OUTLINED
            dot.color = ui.ACCENT_LINE if i < self.streak else ui.TEXT_MUTED
        # alle Arten dabei: keine Serie mehr nötig
        self.streak_row.visible = self.ramp_level < len(self.ramp_order)
        self.state.extra["ramp"] = {"level": self.ramp_level, "total": len(self.ramp_order),
                                    "species": self.ramp_order[:self.ramp_level]}

    # ------------------------------------------------------------ 3 Leben
    def _lose_life(self):
        if not self.lives_mode:
            return
        self.lives -= 1
        for i, heart in enumerate(self.hearts):
            alive = i < self.lives
            heart.icon = ft.Icons.FAVORITE if alive else ft.Icons.FAVORITE_BORDER
            heart.color = ui.WRONG_TEXT if alive else ui.TEXT_MUTED
        if self.lives <= 0:
            self.game_over = True
            self.next_button.disabled = True
            self.skip_button.disabled = True
            self.feedback_text.value = f"{self.feedback_text.value}  {t('game.game_over')}"

    async def _finish_after_game_over(self):
        """Kurz die Auflösung zeigen, dann automatisch zu den Ergebnissen."""
        await asyncio.sleep(GAME_OVER_DELAY)
        if self.state.current_game is self:   # Spieler hat die Seite nicht inzwischen verlassen
            await self.page.push_route("/results")

    def _mark(self, btn: ft.Button, selected: str | None):
        """Richtig = grün mit Haken, falsch gewählt = rot mit Kreuz, Rest wird blass."""
        if btn.data == self.correct_species:
            btn.bgcolor, btn.opacity, btn.color = ui.RIGHT, 1, ui.ON_COLOR
            self._set_icon(btn, ft.Icons.CHECK_CIRCLE)
        elif btn.data == selected:
            btn.bgcolor, btn.opacity, btn.color = ui.WRONG, 1, ui.ON_COLOR
            self._set_icon(btn, ft.Icons.CANCEL)
        else:
            btn.opacity = DIMMED

    def _zoom(self, e=None):
        if not self.zoom_src or self.media_image.src == ui.TRANSPARENT_PIXEL:
            return
        self.page.show_dialog(ui.info_dialog(self.page, "", ft.Container(
            width=1100, height=560, content=ft.Image(src=self.zoom_src, fit=ft.BoxFit.CONTAIN))))

    def _reset_bird_image(self):
        self.bird_loading = self.bird_shown = False
        self.media_msg.visible = False

    def _show_bird_image(self):
        if not self.settings.show_images:
            return
        if not is_cached(self.correct_species):
            # Noch nicht im Cache: diese Art jetzt gezielt (vor allen anderen) laden, so lange Ladekreis
            self.bird_loading = self.media_ring.visible = True
            self._background(self._load_and_show(self.correct_species, self.recording))
            return
        self._apply_bird_image(self.correct_species)

    async def _load_and_show(self, species: str, recording):
        ok = await asyncio.to_thread(cache_bird_image, species, True)
        if self.recording is not recording or self.state.current_game is not self:
            return                                   # inzwischen nächste Aufnahme oder Seite verlassen
        self.bird_loading = False
        if ok:
            self._apply_bird_image(species)
        sonogram = (recording or {}).get("sonogram_task")
        self.media_ring.visible = bool(sonogram) and not sonogram.done() and not self.bird_shown
        if not self.bird_shown and self.media_image.src == ui.TRANSPARENT_PIXEL and not self.media_ring.visible:
            self.media_msg.visible = True            # nichts im Bildfeld: sagen, warum
        self.page.update()

    def _apply_bird_image(self, species: str):
        image = load_bird_image(species)
        if image:
            self.bird_shown = True
            self.media_msg.visible = False
            self.media_ring.visible = False
            self.media_image.src = image
            self.zoom_src = image
            meta = load_image_metadata(species)
            # Angaben zur Aufnahme behalten, Bildnachweis darunter
            audio_info = (getattr(self, "recording", None) or {}).get("copyright_info", "")
            picture = t("game.picture_by", author=meta.get("author"), license=meta.get("license"))
            self.copyright_info.tooltip = f"{audio_info}\n\n{picture}" if audio_info else picture

    async def skip_round(self, e=None):
        if self.answer_locked:
            return
        self.answer_locked = True
        await self._release_audio()
        self._set_buttons_enabled(False)
        if self.mix_mode:   # Auflösung zeigen, ohne zu werten
            self.mix_selected = set()
            self._reveal_mix()
            self.feedback_text.value = t("game.mix_skipped", names=", ".join(
                self.species_mapping.get(s, display_name(s)) for s in self.mix_present))
            self.feedback_text.color = ui.SKIPPED_TEXT
            self.page.update()
            return
        self._remember_recording(None)
        if self.ramp_mode and self.correct_species == self.ramp_intro:
            self.ramp_intro = None
        correct_display = self.species_mapping.get(self.correct_species, self.correct_species)
        self.feedback_text.value = t("game.skipped", name=correct_display)
        self.feedback_text.color = ui.SKIPPED_TEXT
        for btn in self.species_buttons:
            self._mark(btn, None)
        self._show_bird_image()
        self._show_details()
        self._update_note(revealed=True)
        self.skip_button.disabled = True
        self.next_button.disabled = False
        self.page.update()   # Überspringen kostet kein Leben und zählt nicht als Runde

    async def next_round(self, e=None):
        if self.game_over:
            return
        if self.ramp_mode and self.correct_species == self.ramp_intro:
            self.ramp_intro = None          # neue Art nur angehört, ohne zu antworten
        await self._release_audio()
        self.recording = None
        self.media_ring.visible = False
        self._reset_bird_image()
        self.media_image.src = ui.TRANSPARENT_PIXEL
        self.zoom_src = None
        self.feedback_text.value = ""
        self.details_text.visible = False
        self.correct_species = None
        self._update_note(revealed=False, new_round=True)
        for btn in self.species_buttons:
            btn.bgcolor, btn.opacity, btn.color = ui.NEUTRAL_BG, 1, ui.TEXT
            self._set_icon(btn)
            btn.style = self._button_style(False)
        self.mix_selected, self.mix_present = set(), []
        self.confirm_button.disabled = True
        # Runde = beantwortete Runden + 1, übersprungene zählen also nicht mit
        self.round = self.answered_count + 1
        self.round_label.value = t("game.round", n=self.round)
        self.correct_species = None
        await self.start_new_round()

    async def end_game(self, e=None):
        if not self.answer_submitted:
            await self._release_audio()
            self.page.update()
            self.page.show_dialog(self.no_answer_dialog)
            return
        await self.page.push_route("/results")
