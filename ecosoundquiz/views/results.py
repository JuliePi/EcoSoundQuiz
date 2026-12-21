"""Ergebnis-Seite mit Diagrammen (Diagramme kommen jetzt aus dem Paket flet-charts)."""
import json
import random

import flet as ft
import flet_charts as fch
import numpy as np
import pandas as pd

from .. import db, plots, ui
from ..config import RESULT_GIFS_DIR, get_pref, set_pref
from ..i18n import get_language, t
from ..species import convert_species_list, display_name
from ..state import AppState, QuizSettings
from .mixups import RecordingPlayer, build_mixups_card

def _text_style():
    return ft.TextStyle(color=ui.TEXT)   # als Funktion, damit hell/dunkel stimmt


def _axis_border():
    return ft.Border.only(bottom=ft.BorderSide(1, ui.TEXT), left=ft.BorderSide(1, ui.TEXT))


def _heading(text):
    return ft.Text(text, size=18, weight=ft.FontWeight.W_600, color=ui.TEXT)


def _label(value, text):
    return fch.ChartAxisLabel(value=value, label=ft.Text(str(text), style=_text_style(), size=11))


def _empty(text=None):
    return ft.Text(text or t("results.not_enough"), color=ui.TEXT_MUTED, italic=True)


# ----------------------------------------------------------- Aktuelle Runde
# Ab wie viel % richtig welches Level gilt: (Untergrenze, Level). Level 1 = schlechtestes.
LEVELS = [(90, 5), (70, 4), (50, 3), (30, 2), (0, 1)]
GIF_SUFFIXES = {".gif", ".webp", ".png", ".jpg", ".jpeg"}


def _level(correct_pct: int) -> int:
    return next(level for limit, level in LEVELS if correct_pct >= limit)


def _level_gif(level: int) -> str | None:
    """Zufälliges Bild aus assets/images/results/level_<n>/ (Pfad relativ zu assets, wie bei den Menübildern)."""
    folder = RESULT_GIFS_DIR / f"level_{level}"
    if not folder.is_dir():
        return None
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in GIF_SUFFIXES)
    return f"images/results/level_{level}/{random.choice(files).name}" if files else None


def _credit_icon(level: int):
    """©-Zeichen unter dem Levelbild, Bildnachweis beim Drüberfahren (aus assets/images/results/credits.json)."""
    try:
        credit = json.loads((RESULT_GIFS_DIR / "credits.json").read_text(encoding="utf-8"))[f"level_{level}"]
        bird = credit["bird"]   # Artname (wird übersetzt) oder {"de": "...", "en": "..."}
        bird = (bird.get(get_language()) or bird["de"]) if isinstance(bird, dict) else display_name(bird)
        text = t("results.credit_text", bird=bird, author=credit["author"], source=credit["source"],
                 license=credit["license"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return ft.Container(ft.Icon(ft.Icons.COPYRIGHT_OUTLINED, size=18, color=ui.TEXT_MUTED), padding=8, tooltip=text)


def _feedback_card(correct_pct: int, gif: str | None, col=None, compact: bool = False):
    """Levelbild links, Text rechts daneben (in sehr schmalen Fenstern darunter). compact: kleiner, für "3 Leben"."""
    level = _level(correct_pct)
    align = ft.TextAlign.LEFT if gif else ft.TextAlign.CENTER
    text = ft.Column([
        ui.badge(t("results.level_badge", level=level), ft.Icons.MILITARY_TECH_OUTLINED),
        ft.Text(t(f"results.level{level}_title"), size=18 if compact else 22, weight=ft.FontWeight.BOLD,
                color=ui.TEXT, text_align=align),
        ft.Text(t(f"results.level{level}_text"), size=14, color=ui.TEXT_MUTED, text_align=align),
    ], spacing=10, tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.START if gif else ft.CrossAxisAlignment.CENTER)
    if gif:
        picture = [ft.Image(src=gif, height=160 if compact else 240, fit=ft.BoxFit.CONTAIN, border_radius=8)]
        credit = _credit_icon(level)
        text = ft.Row([
            ft.Column(picture + ([credit] if credit else []), spacing=0, tight=True,
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            ft.Container(text, width=210 if compact else 320),
        ], wrap=True, spacing=24, run_spacing=12, alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER)
    return ui.card(text, padding=24, col=col, alignment=ft.Alignment.CENTER)


def _records_card(page: ft.Page, key: str, score: int, rounds: int, session_id: int, saved: dict):
    """Rekordliste dieser Artenkombination + Feld zum Eintragen des eigenen Namens."""
    list_col = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO)
    list_box = ft.Container(content=list_col)

    def fill_list():
        df = db.top_highscores(key)   # alle Einträge, die Liste scrollt
        list_col.controls = [
            ft.Text(t("records.item", rank=i, name=r.name, score=r.score, day=r.day), size=14,
                    color=ui.RIGHT_TEXT if r.session_id == session_id else ui.TEXT,
                    weight=ft.FontWeight.BOLD if r.session_id == session_id else None)
            for i, r in enumerate(df.itertuples(), start=1)
        ] or [ft.Text(t("settings.records_none"), size=14, color=ui.TEXT_MUTED, italic=True)]
        list_box.height = 320 if len(df) > 12 else None   # lange Listen scrollen

    rank = db.highscore_rank(key, score) if not saved.get("done") else None
    name_field = ft.TextField(label=t("results.name_label"), value=get_pref("player_name", ""), width=170,
                              dense=True, disabled=bool(saved.get("done")))

    def submit(e):
        name = (name_field.value or "").strip()[:20] or "?"
        db.save_highscore(key, name, score, rounds, session_id)
        set_pref("player_name", name)
        saved["done"] = True
        name_field.disabled = submit_btn.disabled = True
        submit_btn.content = t("results.entered")
        fill_list()
        page.update()

    submit_btn = ui.primary_button(t("results.entered") if saved.get("done") else t("results.enter"),
                                   ft.Icons.EMOJI_EVENTS, submit, disabled=bool(saved.get("done")))
    name_field.on_submit = submit
    fill_list()

    header = [ui.card_title(t("results.records_title"))]
    if rank is not None:
        header.append(ft.Text(t("results.new_record") if rank == 1 else t("results.your_rank", rank=rank, score=score),
                              size=16, weight=ft.FontWeight.BOLD,
                              color=ui.SKIPPED_TEXT if rank == 1 else ui.TEXT))
    return ui.card(ft.Column(spacing=12, tight=True, controls=[
        *header,
        ft.Row([name_field, submit_btn], vertical_alignment=ft.CrossAxisAlignment.START, wrap=True),
        list_box,
    ]), padding=24)


def _survived_card(rounds: int):
    """Modus "3 Leben": wie viele Runden geschafft wurden."""
    return ui.card(ft.Row([ft.Icon(ft.Icons.FAVORITE, size=22, color=ui.WRONG_TEXT),
                           ft.Text(t("results.survived", n=rounds), size=18, weight=ft.FontWeight.W_600,
                                   color=ui.TEXT, expand=True)], spacing=12), padding=24)


def _ramp_card(level: int):
    """Modus "Schwierigkeit steigern": bis zu wie vielen Arten man kam."""
    return ui.card(ft.Row([ft.Icon(ft.Icons.TRENDING_UP, size=22, color=ui.ACCENT_LINE),
                           ft.Text(t("results.ramp_reached", n=level), size=18, weight=ft.FontWeight.W_600,
                                   color=ui.TEXT, expand=True)], spacing=12), padding=24)


def _overview(correct: int, wrong: int, gif_for_level, lives_mode: bool = False, records=None, ramp=None):
    """Level-Rückmeldung (immer ganz links), bei "3 Leben" rechts daneben geschaffte Runden und Rekordliste,
    bei "Schwierigkeit steigern" die erreichte Zahl der Arten."""
    total = correct + wrong
    if total == 0:
        return ui.card(ft.Column([ui.card_title(t("results.overview")), _empty(t("results.no_rounds"))]))
    correct_pct = round(correct / total * 100)
    gif = gif_for_level(_level(correct_pct))
    if not lives_mode and not ramp:
        return ft.ResponsiveRow([_feedback_card(correct_pct, gif, col=12)])
    right = [_ramp_card(ramp["level"])] if ramp else [_survived_card(total)] + ([records()] if records else [])
    return ft.ResponsiveRow([
        _feedback_card(correct_pct, gif, col={"xs": 12, "lg": 7}, compact=True),
        ft.Column(right, spacing=16, col={"xs": 12, "lg": 5}, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
    ], spacing=16, run_spacing=16)


def _accuracy_color(acc: float):
    return ui.ACCENT_LINE if acc >= 70 else (ui.SKIPPED_TEXT if acc >= 40 else ui.WRONG_TEXT)


def _species_list(session_id: int):
    """Pro Art eine Zeile mit Balken (statt Säulendiagramm), schlechteste zuerst."""
    df = db.species_accuracy_for_session(session_id)
    head = ui.card_title(t("results.per_species"), t("results.per_species_sub"))
    if df.empty:
        return ui.card(ft.Column([head, _empty()]), padding=24)
    rows = []
    for r in df.sort_values(["accuracy", "total_count"], ascending=[True, False]).itertuples():
        right = round(r.accuracy * r.total_count / 100)
        rows.append(ft.Column([
            ft.Row([ft.Text(display_name(r.correct_species), size=14, weight=ft.FontWeight.W_500, color=ui.TEXT,
                            expand=True),
                    ft.Text(f"{right}/{r.total_count}", size=13, color=ui.TEXT_MUTED),
                    ft.Container(ft.Text(f"{round(r.accuracy)}%", size=13, weight=ft.FontWeight.W_600,
                                         color=_accuracy_color(r.accuracy), text_align=ft.TextAlign.RIGHT),
                                 width=48)]),
            ft.ProgressBar(value=r.accuracy / 100, color=_accuracy_color(r.accuracy), bgcolor=ui.NEUTRAL_BG,
                           border_radius=4, bar_height=6),
        ], spacing=6, tight=True))
    return ui.card(ft.Column([head, ft.Column(rows, spacing=14)], spacing=18), padding=24)


def _themed_image(png: bytes, redraw, **kwargs) -> ft.Image:
    """Diagrammbild. Bei einem Wechsel von hell/dunkel zeichnet redraw es in den neuen Farben (siehe ui.recolor)."""
    image = ft.Image(src=png, fit=ft.BoxFit.CONTAIN, **kwargs)

    def theme_changed():
        image.src = redraw()
    image.data = theme_changed
    return image


def _confusions(page: ft.Page, state: AppState, raw: pd.DataFrame, df: pd.DataFrame, session_species: list[str],
                mix: bool = False):
    """Links die Matrix, rechts die häufigsten Verwechslungen zum Anhören. raw: wie df, aber wissenschaftliche Namen."""
    matrix = pd.DataFrame(np.zeros((len(session_species),) * 2), index=session_species, columns=session_species)
    df = df[df["selected_species"].astype(bool)] if not df.empty else df   # "übersehen" (Modus mix) ist keine Verwechslung
    if not df.empty:
        cross = pd.crosstab(df["correct_species"], df["selected_species"])
        matrix = matrix.add(cross, fill_value=0)

    def draw():
        return plots.confusion_matrix_png(matrix, t("results.matrix_x"), t("results.matrix_y"))

    png = draw()
    if png is None:
        return ui.card(ft.Column([_heading(t("results.nav_confusion")), _empty()]), padding=24)

    image = _themed_image(png, draw)

    def zoom(e):
        page.show_dialog(ui.info_dialog(page, "Confusion Matrix", ft.Container(
            width=1000, height=800, content=ft.Column([ft.Image(src=image.src, fit=ft.BoxFit.CONTAIN)],
                                                      scroll=ft.ScrollMode.AUTO))))

    col = {"xs": 12, "lg": 6}
    cards = [ui.card(ft.Column([
        ui.card_title(t("results.confusion_title"), t("results.confusion_text")), image,
        ft.Row([ui.secondary_button(t("results.zoom"), ft.Icons.ZOOM_IN, zoom)])], spacing=14), padding=24, col=col)]
    if not mix:     # Modus "mix": dort wird erkannt oder übersehen, Verwechslungen von Art zu Art gibt es nicht
        cards.append(build_mixups_card(page, state, raw, col=col))
    return ft.ResponsiveRow(cards, spacing=16, run_spacing=16, alignment=ft.MainAxisAlignment.CENTER)


# ------------------------------------------------------------ Gesamt-Analyse
def _analysis():
    df = db.accuracy_per_session(min_count=10)

    def draw():
        return plots.cumulative_accuracy_png(df, t("results.cum_title"), t("results.session"), t("results.cum_y"))

    png = draw()
    return ft.Column([_heading(t("results.nav_analysis")),   # Beste/schlechteste Arten stehen jetzt unter "Top 3"
                      _themed_image(png, draw, width=800) if png else _empty(t("results.no_session10"))])


TOP3_MIN_COUNT = 5     # so oft muss eine Art mindestens gehört worden sein, um bei "am besten/schlechtesten" mitzuzählen


def _top3_card(title, icon, rows, value_of, sub_of, color_of=None, empty_text=None, first_color=None):
    """Eine Top-3-Karte: Platz, Artname, Zusatzzeile, Wert rechts."""
    items = []
    for rank, r in enumerate(rows, start=1):
        items.append(ft.Row([
            ft.Container(ft.Text(str(rank), size=13, weight=ft.FontWeight.BOLD,
                                 color=ui.ON_COLOR if rank == 1 else ui.TEXT),
                         width=28, height=28, border_radius=14, alignment=ft.Alignment.CENTER,
                         bgcolor=(first_color or ui.ACCENT) if rank == 1 else ui.NEUTRAL_BG),
            ft.Column([ft.Text(display_name(r.correct_species), size=14, weight=ft.FontWeight.W_600, color=ui.TEXT),
                       ft.Text(sub_of(r), size=12, color=ui.TEXT_MUTED)], spacing=0, tight=True, expand=True),
            ft.Text(value_of(r), size=16, weight=ft.FontWeight.BOLD, color=(color_of(r) if color_of else ui.TEXT)),
        ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER))
    body = ft.Column(items, spacing=14) if items else _empty(empty_text)
    return ui.card(ft.Column([ft.Row([ft.Icon(icon, size=18, color=ui.TEXT_MUTED),
                                      ft.Text(title, size=15, weight=ft.FontWeight.W_600, color=ui.TEXT)], spacing=8),
                              body], spacing=18), padding=22, col={"xs": 12, "md": 4})


def _top3():
    """Top 3 über alle Runden: am häufigsten gehört, am besten und am schlechtesten erkannt."""
    df = db.species_stats_all()
    if df.empty:
        return ui.card(ft.Column([_heading(t("results.nav_top3")), _empty(t("results.top3_none"))]), padding=24)
    played = df.sort_values(["total_count", "accuracy"], ascending=[False, False]).head(3)
    rated = df[df["total_count"] >= TOP3_MIN_COUNT]
    best = rated.sort_values(["accuracy", "total_count"], ascending=[False, False]).head(3)
    worst = rated.sort_values(["accuracy", "total_count"], ascending=[True, False]).head(3)
    heard = lambda r: t("results.top3_heard", n=r.total_count)   # noqa: E731
    pct = lambda r: f"{round(r.accuracy)}%"                       # noqa: E731
    color = lambda r: _accuracy_color(r.accuracy)                  # noqa: E731
    too_few = t("results.top3_too_few", n=TOP3_MIN_COUNT)
    return ft.Column([
        ft.Column([_heading(t("results.top3_title")),
                   ft.Text(t("results.top3_sub", n=TOP3_MIN_COUNT), size=13, color=ui.TEXT_MUTED)], spacing=2),
        ft.ResponsiveRow([
            _top3_card(t("results.top3_played"), ft.Icons.HEADPHONES, list(played.itertuples()),
                       lambda r: f"{r.total_count}×", lambda r: t("results.top3_acc", acc=round(r.accuracy))),
            _top3_card(t("results.top3_best"), ft.Icons.EMOJI_EVENTS_OUTLINED, list(best.itertuples()),
                       pct, heard, color, too_few),
            _top3_card(t("results.top3_worst"), ft.Icons.TRENDING_DOWN, list(worst.itertuples()),
                       pct, heard, color, too_few, first_color=ui.WRONG),
        ], spacing=16, run_spacing=16),
    ], spacing=16)


def _line_chart(xs_labels, ys, y_title, x_title, color, max_y=100):
    return fch.LineChart(
        data_series=[fch.LineChartData(points=[fch.LineChartDataPoint(i, y) for i, y in enumerate(ys)],
                                       stroke_width=3, color=color, point=True)],
        min_y=0, max_y=max_y, min_x=0, max_x=max(len(ys) - 1, 1),
        border=_axis_border(),
        horizontal_grid_lines=fch.ChartGridLines(interval=max(max_y // 5, 1), color=ui.BORDER, width=1),
        vertical_grid_lines=fch.ChartGridLines(interval=1, color=ui.BORDER, width=1),
        left_axis=fch.ChartAxis(title=ft.Text(y_title, style=_text_style()), title_size=30, label_size=40,
                                labels=[_label(v, v) for v in range(0, int(max_y) + 1, max(int(max_y) // 5, 1))]),
        bottom_axis=fch.ChartAxis(title=ft.Text(x_title, style=_text_style()), title_size=30, label_size=40,
                                  labels=[_label(i, x) for i, x in enumerate(xs_labels)]),
        width=800, height=450,
    )


def _species_over_time():
    """Verlauf einer Art. Zur Auswahl stehen nur Arten, für die es genug Daten gibt (tippen filtert die Liste)."""
    head = ui.card_title(t("results.trend_title"), t("results.trend_sub"))
    df = db.species_valid_for_line_chart()
    if df.empty:
        return ft.Column([head, _empty(t("results.valid_none"))], spacing=16)
    holder = ft.Container(width=800, height=480)

    def show(species: str):
        data = db.species_accuracy_over_time(species)
        holder.content = _line_chart(data["session_id"].tolist(), data["accuracy"].tolist(),
                                     t("results.percent_correct"), t("results.session"), ui.ACCENT_LINE)

    def selected(e):
        if dropdown.value:
            show(dropdown.value)
            holder.update()

    names = {r.correct_species: display_name(r.correct_species) for r in df.itertuples()}
    dropdown = ft.Dropdown(
        label=t("results.trend_pick"), value=df["correct_species"].iloc[0], width=420, menu_height=360,
        editable=True, enable_filter=True, on_select=selected,
        options=[ft.DropdownOption(key=r.correct_species, text=names[r.correct_species], content=ft.Text(
            t("results.valid_item", name=names[r.correct_species], sessions=r.valid_sessions, audios=r.total_audios)))
            for r in sorted(df.itertuples(), key=lambda r: names[r.correct_species].casefold())])
    show(dropdown.value)
    return ft.Column([head, dropdown, holder], spacing=16)


def _daily():
    df = db.daily_stats()
    if df.empty:
        return ft.Column([_heading(t("results.daily_title")), _empty()])
    holder = ft.Container(padding=ft.Padding.only(right=24))     # Platz für das letzte Datum unter dem Diagramm
    labels = [ft.Text(t(key), size=13, weight=ft.FontWeight.W_500)
              for key in ("results.audio_count", "results.percent_correct")]

    def render():
        accuracy = switch.selected_index == 1
        for i, label in enumerate(labels):
            label.color = ui.ON_COLOR if i == switch.selected_index else ui.TEXT_MUTED
        col = "avg_accuracy" if accuracy else "total_audios"
        holder.content = _line_chart(
            df["day"].tolist(), df[col].tolist(), labels[switch.selected_index].value, t("results.date"),
            ui.ACCENT_LINE if accuracy else ft.Colors.LIGHT_BLUE_300,
            max_y=100 if accuracy else int(df[col].max() * 1.2) + 1)

    def changed(e):
        render()
        switch.update()
        holder.update()

    # Schiebeschalter: das Grüne gleitet zur gewählten Seite
    switch = ft.CupertinoSlidingSegmentedButton(
        selected_index=0, thumb_color=ui.ACCENT, bgcolor=ui.NEUTRAL_BG, on_change=changed,
        padding=ft.Padding.all(4),
        controls=[ft.Container(label, padding=ft.Padding.symmetric(horizontal=16, vertical=7)) for label in labels])
    render()
    return ft.Column([_heading(t("results.daily_title")), switch, holder], spacing=16)


# ------------------------------------------------------------------ Seite
def build_results(page: ft.Page, state: AppState) -> ft.View:
    player = state.extra["player"] = RecordingPlayer(page)     # app.py stoppt ihn beim Verlassen der Seite
    raw = db.session_results(state.session_id)
    df = raw.copy()
    df["correct_species"] = df["correct_species"].map(display_name)
    df["selected_species"] = df["selected_species"].map(display_name)
    correct = int(df["is_correct"].sum()) if not df.empty else 0
    wrong = len(df) - correct

    mapping, _ = convert_species_list(QuizSettings.load().species_list)
    # "Schwierigkeit steigern": alle Arten, die dazugekommen sind (nicht nur die ausgewählten)
    ramp = state.extra.get("ramp") if QuizSettings.load().game_mode == "ramp" else None
    if ramp:
        mapping = {s: display_name(s) for s in ramp["species"]}
    session_species = [display_name(s) for s in mapping] or sorted(set(df["correct_species"]))

    # (Label, Icon, Funktion die den Inhalt baut) – Inhalte werden erst beim Anklicken gebaut
    # GIF nur einmal pro Ergebnisseite auslosen, damit es beim Hin- und Herklicken gleich bleibt
    gif_cache: dict[int, str | None] = {}

    def gif_for_level(level: int):
        if level not in gif_cache:
            gif_cache[level] = _level_gif(level)
        return gif_cache[level]

    settings = QuizSettings.load()
    lives_mode = settings.game_mode == "lives"
    false_alarms = db.session_false_alarms(state.session_id) if settings.game_mode == "mix" else None
    seed = state.extra.get("seed")
    record_state: dict = {}

    def records():
        return _records_card(page, db.list_key(mapping), correct, correct + wrong, state.session_id, record_state)

    def in_card(build):
        # so breit wie der Inhalt, in der Mitte der Seite
        return lambda: ft.Row([ui.card(build(), padding=24)], alignment=ft.MainAxisAlignment.CENTER)

    # Reiter in zwei Gruppen: "Diese Runde" (nur das gerade gespielte Quiz) und "Gesamt" (alle Runden)
    pages = [
        (t("results.nav_overview"), ft.Icons.DASHBOARD_OUTLINED,
         lambda: _overview(correct, wrong, gif_for_level, lives_mode,
                           records if lives_mode and mapping else None, ramp)),
        (t("results.nav_species"), ft.Icons.BAR_CHART, lambda: _species_list(state.session_id)),
        (t("results.nav_confusion"), ft.Icons.GRID_ON,
         lambda: _confusions(page, state, raw, df, session_species, mix=false_alarms is not None)),
        (t("results.nav_top3"), ft.Icons.LEADERBOARD_OUTLINED, _top3),
        (t("results.nav_analysis"), ft.Icons.INSIGHTS, in_card(_analysis)),
        (t("results.nav_trend"), ft.Icons.SHOW_CHART, in_card(_species_over_time)),
        (t("results.nav_daily"), ft.Icons.CALENDAR_MONTH, in_card(_daily)),
    ]

    # --- Reiter als "Segmented Control" (wie bei shadcn/ui Tabs) ---
    content = ft.Container(content=pages[0][2]())
    tab_buttons: list[ft.Container] = []

    def tab_style(btn: ft.Container, active: bool):
        btn.bgcolor = ui.ACCENT if active else None
        for c in btn.content.controls:
            c.color = ui.ON_COLOR if active else ui.TEXT_MUTED

    def select(index):
        def handler(e):
            page.run_task(player.stop)
            for i, btn in enumerate(tab_buttons):
                tab_style(btn, i == index)
            content.content = pages[index][2]()
            page.update()
        return handler

    for i, (label, icon, _) in enumerate(pages):
        btn = ft.Container(
            content=ft.Row([ft.Icon(icon, size=16), ft.Text(label, size=13, weight=ft.FontWeight.W_500)],
                           spacing=6, tight=True),
            padding=ft.Padding.symmetric(horizontal=12, vertical=7), border_radius=8, on_click=select(i))
        tab_style(btn, i == 0)
        tab_buttons.append(btn)
    session_tabs = 3   # die ersten drei Reiter gehören zu "Diese Runde"

    def tab_group(label, icon, buttons):
        return ft.Column([
            ft.Row([ft.Icon(icon, size=14, color=ui.TEXT_MUTED),
                    ft.Text(label.upper(), size=11, weight=ft.FontWeight.W_600, color=ui.TEXT_MUTED)],
                   spacing=6, tight=True),
            ft.Container(content=ft.Row(buttons, spacing=2, tight=True), bgcolor=ui.NEUTRAL_BG,
                         border_radius=10, padding=4),
        ], spacing=6, tight=True)

    tabs = ft.Row([tab_group(t("results.group_session"), ft.Icons.PLAY_CIRCLE_OUTLINE, tab_buttons[:session_tabs]),
                   tab_group(t("results.group_all"), ft.Icons.ALL_INCLUSIVE, tab_buttons[session_tabs:])],
                  spacing=24, run_spacing=12, wrap=True, vertical_alignment=ft.CrossAxisAlignment.END)

    async def play_again(e):
        # neue zufällige Runde mit denselben Einstellungen (neuer Seed)
        s = QuizSettings.load()
        if s.seed:
            s.seed = ""
            s.save()
        await page.push_route("/game")

    # --- Kopf: Aktionen (fest), Titel, Etiketten ---
    actions = [ui.outlined_button(t("results.change_species"), ft.Icons.TUNE, ui.nav(page, "/settings"),
                                  tooltip=t("results.change_species_tooltip")),
               ui.primary_button(t("results.play_again"), ft.Icons.REPLAY, play_again,
                                 tooltip=t("results.play_again_tooltip"))]
    mode = settings.game_mode if settings.game_mode in ("free", "lives", "ramp", "mix") else "free"
    badges = [ui.badge(t(f"results.mode_{mode}"), {"free": ft.Icons.SCHOOL_OUTLINED, "lives": ft.Icons.FAVORITE_BORDER,
                                                    "ramp": ft.Icons.TRENDING_UP, "mix": ft.Icons.LAYERS_OUTLINED}[mode]),
              ui.badge(t("results.species_count", n=len(mapping)), ui.animal_icon("bird", 14))]
    if seed:
        badges.append(ui.badge(t("game.seed", seed=seed), ft.Icons.TAG))
    # feste Kopfzeile: bleibt beim Scrollen stehen
    top_bar = ui.header(page, right=actions)
    header = ft.Column([ft.Text(t("results.title"), size=30, weight=ft.FontWeight.BOLD, color=ui.TEXT),
                        ft.Text(t("results.subtitle"), size=14, color=ui.TEXT_MUTED),
                        ft.Row(badges, spacing=8, wrap=True)], spacing=6)

    # --- Kennzahlen ---
    total = correct + wrong
    pct = round(correct / total * 100) if total else 0
    rounds = len(df["is_correct"]) if false_alarms is None else None
    tiles = [ui.stat_tile(t("results.kpi_accuracy"), f"{pct}%", t("results.kpi_accuracy_sub", correct=correct,
                                                                  total=total), ft.Icons.TRACK_CHANGES,
                          progress=pct / 100 if total else 0),
             ui.stat_tile(t("results.kpi_correct_mix" if false_alarms is not None else "results.kpi_correct"),
                          correct, None, ft.Icons.CHECK_CIRCLE_OUTLINE, value_color=ui.RIGHT_TEXT),
             ui.stat_tile(t("results.kpi_missed" if false_alarms is not None else "results.kpi_wrong"),
                          wrong, None, ft.Icons.HIGHLIGHT_OFF, value_color=ui.WRONG_TEXT if wrong else None)]
    if false_alarms is not None:
        tiles.append(ui.stat_tile(t("results.kpi_false"), false_alarms, t("results.kpi_false_sub"),
                                  ft.Icons.REPORT_GMAILERRORRED, value_color=ui.WRONG_TEXT if false_alarms else None))
    else:
        tiles.append(ui.stat_tile(t("results.kpi_rounds"), rounds,
                                  t("results.survived", n=total) if lives_mode else
                                  t("results.ramp_reached", n=ramp["level"]) if ramp else None, ft.Icons.REPEAT))
    kpis = ft.ResponsiveRow(tiles, spacing=16, run_spacing=16)

    return ft.View(
        route="/results", bgcolor=ui.BG, padding=0, spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            top_bar,
            ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                      controls=[ft.Container(padding=ft.Padding.only(left=32, right=32, top=20, bottom=20),
                                             content=ft.Column(spacing=20, controls=[header, kpis, tabs, content]))]),
        ],
    )
