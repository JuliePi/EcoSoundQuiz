"""Grundeinstellungen: Sprache, API-Key, Gesamtstatistik, Daten zurücksetzen."""
import flet as ft

from .. import db, ui
from ..config import (get_max_length, get_media_size, get_min_quality, get_xc_api_key, save_xc_api_key,
                      set_pref)
from ..i18n import LANGUAGES, get_language, get_name_mode, set_language, set_name_mode, t
from ..species import delete_custom_list, display_list, load_custom_lists, save_custom_list
from .species_picker import open_species_picker


def build_overall(page: ft.Page, refresh=None) -> ft.View:
    sessions, rounds = db.overall_counts()
    stats_text = ft.Text(t("overall.stats_text", sessions=sessions, rounds=rounds), size=16, color=ui.TEXT)

    # --- Sprache ---
    def language_changed(e):
        set_language(language_dropdown.value)
        if refresh:
            refresh()            # Seite in der neuen Sprache neu aufbauen
        ui.snack(page, t("overall.language_saved"))

    def name_mode_changed(e):
        set_name_mode(name_mode_radio.value)
        ui.snack(page, t("overall.language_saved"))

    language_dropdown = ft.Dropdown(
        label=t("overall.ui_language"), value=get_language(), width=260,
        options=[ft.DropdownOption(key=code, text=name) for code, name in LANGUAGES.items()],
        on_select=language_changed,
    )
    name_mode_radio = ft.RadioGroup(
        value=get_name_mode(),
        on_change=name_mode_changed,
        content=ft.Row(wrap=True, controls=[
            ft.Radio(value="language", label=t("overall.names_language")),
            ft.Radio(value="scientific", label=t("overall.names_scientific")),
        ]),
    )

    # --- Xeno-Canto ---
    key_field = ft.TextField(label="Xeno-Canto API-Key", value=get_xc_api_key(), password=True,
                             can_reveal_password=True, expand=True)

    def save_key(e):
        save_xc_api_key(key_field.value or "")
        ui.snack(page, t("overall.key_saved"))

    # --- Statistik zurücksetzen ---
    def confirm_reset(e):
        db.reset_all()
        stats_text.value = t("overall.stats_text", sessions=0, rounds=0)
        page.pop_dialog()
        ui.snack(page, t("overall.reset_done"))
        page.update()

    reset_dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text(t("overall.reset_title")),
        content=ft.Text(t("overall.reset_text")),
        actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                 ft.TextButton(t("overall.delete"), on_click=confirm_reset,
                               style=ft.ButtonStyle(color=ui.DANGER))],
    )

    # --- Aufnahmen & Anzeige: gelten für jedes Quiz ---
    def save_pref(key, convert=str):
        def handler(e):
            set_pref(key, convert(e.control.value))
            ui.snack(page, t("overall.saved"))
        return handler

    quality_dropdown = ft.Dropdown(
        label=t("settings.quality_label"), value=get_min_quality() or "all", width=280,
        options=[ft.DropdownOption(key="all", text=t("settings.quality_all")),
                 ft.DropdownOption(key="C", text=t("settings.quality_C")),
                 ft.DropdownOption(key="B", text=t("settings.quality_B")),
                 ft.DropdownOption(key="A", text=t("settings.quality_A"))],
        on_select=save_pref("min_quality", lambda v: "" if v == "all" else v),
    )
    length_dropdown = ft.Dropdown(
        label=t("settings.length_label"), value=str(get_max_length()), width=280,
        options=[ft.DropdownOption(key="0", text=t("settings.length_all")),
                 ft.DropdownOption(key="15", text=t("settings.length_15")),
                 ft.DropdownOption(key="30", text=t("settings.length_30")),
                 *[ft.DropdownOption(key=str(sec), text=t(f"settings.length_{sec}"))
                   for sec in (60, 120, 180, 240, 300)]],
        on_select=save_pref("max_audio_seconds", int),
    )
    def theme_changed(e):
        set_pref("theme", theme_dropdown.value)
        ui.apply_theme(theme_dropdown.value)
        page.theme_mode = ui.theme_mode()
        page.bgcolor = ui.BG
        if refresh:
            refresh()            # Seite in den neuen Farben neu aufbauen
        ui.snack(page, t("overall.saved"))

    theme_dropdown = ft.Dropdown(
        label=t("overall.theme_label"), value=ui.THEME, width=260,
        options=[ft.DropdownOption(key=k, text=t(f"overall.theme_{k}")) for k in ui.THEME_KEYS],
        on_select=theme_changed,
    )
    size_dropdown = ft.Dropdown(
        label=t("settings.size_label"), value=get_media_size(), width=280,
        options=[ft.DropdownOption(key=k, text=t(f"settings.size_{k}")) for k in ("small", "medium", "large")],
        on_select=save_pref("media_size"),
    )

    # --- Rekordlisten löschen ---
    lists, entries = db.highscore_counts()
    records_text = ft.Text(t("overall.records_text", lists=lists, entries=entries), size=16, color=ui.TEXT)

    def confirm_records_reset(e):
        db.delete_highscores()
        records_text.value = t("overall.records_text", lists=0, entries=0)
        page.pop_dialog()
        ui.snack(page, t("records.deleted"))
        page.update()

    records_dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text(t("records.delete_title")),
        content=ft.Text(t("records.delete_all_text")),
        actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                 ft.TextButton(t("overall.delete"), on_click=confirm_records_reset,
                               style=ft.ButtonStyle(color=ui.DANGER))],
    )

    # --- Eigene Artenlisten: erscheinen in "Neue Einstellungen" unter "Liste auswählen" ---
    list_name_field = ft.TextField(label=t("lists.name"), width=240, dense=True)
    list_species_field = ft.TextField(label=t("lists.species"), helper=t("settings.comma_separated"),
                                      multiline=True, min_lines=1, max_lines=4, expand=True)
    lists_column = ft.Column(spacing=2)

    def edit_list(name, entry):
        def handler(e):
            list_name_field.value = name
            list_species_field.value = display_list(entry["arten"])
            list_name_field.error = list_species_field.error = None
            page.update()
        return handler

    def ask_delete_list(name):
        def confirm(e):
            delete_custom_list(name)
            page.pop_dialog()
            fill_lists()
            page.update()

        def handler(e):
            page.show_dialog(ft.AlertDialog(
                modal=True, title=ft.Text(t("lists.delete_title")),
                content=ft.Text(t("lists.delete_text", name=name)),
                actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                         ft.TextButton(t("overall.delete"), on_click=confirm, style=ft.ButtonStyle(color=ui.DANGER))]))
        return handler

    def fill_lists():
        custom = load_custom_lists()
        lists_column.controls = [
            ft.ListTile(
                dense=True, content_padding=ft.Padding.only(left=4),
                title=ft.Text(name, weight=ft.FontWeight.BOLD),
                subtitle=ft.Text(display_list(entry["arten"]), size=12, color=ui.TEXT_MUTED),
                trailing=ft.Row(tight=True, spacing=0, controls=[
                    ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, tooltip=t("lists.edit"), on_click=edit_list(name, entry)),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=ui.DANGER, tooltip=t("overall.delete"),
                                  on_click=ask_delete_list(name))]),
            )
            for name, entry in sorted(custom.items(), key=lambda kv: kv[0].lower())
        ] or [ft.Text(t("lists.none"), italic=True, color=ui.TEXT_MUTED)]

    def save_list(e):
        name = (list_name_field.value or "").strip()
        list_name_field.error = None if name else t("lists.need_name")
        list_species_field.error = None
        if not name:
            page.update()
            return
        unknown = save_custom_list(name, list_species_field.value or "")
        if unknown and len(unknown) == len([p for p in (list_species_field.value or "").split(",") if p.strip()]):
            list_species_field.error = t("settings.none_found")   # gar nichts erkannt: nicht gespeichert
            page.update()
            return
        if unknown:
            ui.snack(page, t("settings.ignored", names=", ".join(unknown)))
        else:
            ui.snack(page, t("lists.saved", name=name))
        list_name_field.value = list_species_field.value = ""
        fill_lists()
        page.update()

    fill_lists()

    def card(*controls):
        return ft.Container(width=640, padding=20, bgcolor=ui.BG_LIGHT, border_radius=12, border=ft.Border.all(1, ui.BORDER),
                            content=ft.Column(list(controls), spacing=12))

    def heading(text):
        return ft.Text(text, weight=ft.FontWeight.BOLD, color=ui.TEXT)

    return ft.View(
        route="/overall_setting", bgcolor=ui.BG, padding=20,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            # Kopfzeile und Titel bleiben stehen, nur die Karten darunter scrollen (Leiste immer sichtbar)
            ft.Row([ui.back_to_menu(page)]),
            ft.Row([ui.title(t("overall.title"))], alignment=ft.MainAxisAlignment.CENTER),
            ft.Column(expand=True, scroll=ft.ScrollMode.ALWAYS, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                card(heading(t("overall.language_theme")),
                     ft.Row([language_dropdown, theme_dropdown], wrap=True, spacing=20, run_spacing=20),
                     ft.Text(t("overall.species_names"), color=ui.TEXT),
                     name_mode_radio),
                card(heading(t("overall.recordings")),
                     ft.Row(wrap=True, spacing=20, run_spacing=20,
                            controls=[quality_dropdown, length_dropdown, size_dropdown])),
                card(heading(t("lists.title")),
                     ft.Text(t("lists.text"), color=ui.TEXT_MUTED, size=13),
                     lists_column,
                     ft.Row([list_name_field,
                             ui.menu_button(t("settings.show_species"), ft.Icons.MENU_BOOK,
                                            lambda e: open_species_picker(page, list_species_field))],
                            wrap=True, spacing=12),
                     list_species_field,
                     ft.Row([ui.primary_button(t("lists.save"), ft.Icons.SAVE, save_list)])),
                card(heading("Xeno-Canto"),
                     ft.Text(t("overall.xc_text"), color=ui.TEXT),
                     ft.Row([key_field, ui.primary_button(t("save"), ft.Icons.SAVE, save_key)])),
                card(heading(t("overall.stats")), stats_text,
                     ui.danger_button(t("overall.reset"), ft.Icons.DELETE_FOREVER,
                                      lambda e: page.show_dialog(reset_dialog))),
                card(heading(t("overall.records")), records_text,
                     ui.danger_button(t("overall.records_reset"), ft.Icons.DELETE_FOREVER,
                                      lambda e: page.show_dialog(records_dialog))),
            ]),
        ],
    )
