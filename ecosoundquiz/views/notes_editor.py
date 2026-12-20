"""Notizen je Art bearbeiten: im Quiz (Stift-Knopf) und in den Grundeinstellungen."""
import flet as ft

from .. import notes, ui
from ..i18n import t
from ..species import display_name, lookup_species, scientific_key


def open_note_dialog(page: ft.Page, species: list[str], on_done=None):
    """Notiz(en) bearbeiten, ein Feld je Art. Leeres Feld = Notiz löschen. on_done läuft beim Schließen."""
    fields = [ft.TextField(label=display_name(s), value=notes.get(s), hint_text=t("notes.hint"), multiline=True,
                           min_lines=2, max_lines=6, autofocus=i == 0) for i, s in enumerate(species)]

    def close(message=None):
        page.pop_dialog()
        if message:
            ui.snack(page, message)
        if on_done:
            on_done()

    def save(e):
        for s, field in zip(species, fields):
            notes.save(s, field.value)
        close(t("notes.saved"))

    page.show_dialog(ft.AlertDialog(
        modal=True, scrollable=True, title=ft.Text(t("notes.edit")),
        on_dismiss=lambda e: on_done and on_done(),
        content=ft.Container(width=520, content=ft.Column(
            tight=True, spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            *fields, ft.Text(t("notes.empty_deletes"), size=12, color=ui.TEXT_MUTED)])),
        actions=[ft.TextButton(t("cancel"), on_click=lambda e: close()),
                 ft.TextButton(t("save"), on_click=save)]))


def build_notes_editor(page: ft.Page) -> ft.Column:
    """Liste aller Notizen für die Grundeinstellungen: hinzufügen, ändern, löschen."""
    rows = ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO)

    def refresh(message=None):
        fill()
        if message:
            ui.snack(page, message)
        page.update()

    def add(e=None):
        species_field = ft.TextField(label=t("notes.species"), hint_text=t("notes.species_hint"), autofocus=True)
        note_field = ft.TextField(label=t("notes.label"), hint_text=t("notes.hint"), multiline=True,
                                  min_lines=2, max_lines=6)

        def species_entered(e):
            info = lookup_species(species_field.value or "")
            species_field.error = None if info or not species_field.value else t("notes.not_found")
            if info and not note_field.value:       # vorhandene Notiz zum Weiterschreiben vorschlagen
                note_field.value = notes.get(scientific_key(info))
            page.update()

        def save(e):
            info = lookup_species(species_field.value or "")
            species_field.error = None if info else t("notes.not_found")
            note_field.error = None if (note_field.value or "").strip() else t("notes.need_text")
            if species_field.error or note_field.error:
                page.update()
                return
            notes.save(scientific_key(info), note_field.value)
            page.pop_dialog()
            refresh(t("notes.saved"))

        species_field.on_blur = species_field.on_submit = species_entered
        page.show_dialog(ft.AlertDialog(
            modal=True, scrollable=True, title=ft.Text(t("notes.add")),
            content=ft.Container(width=520, content=ft.Column([species_field, note_field], tight=True, spacing=12,
                                                              horizontal_alignment=ft.CrossAxisAlignment.STRETCH)),
            actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(t("save"), on_click=save)]))

    def ask_delete(key):
        def delete(e):
            notes.save(key, "")
            page.pop_dialog()
            refresh(t("notes.deleted"))
        page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(t("notes.delete_title")),
            content=ft.Text(t("notes.delete_text", name=display_name(key))),
            actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(t("overall.delete"), on_click=delete, style=ft.ButtonStyle(color=ui.DANGER))]))

    def ask_restore(e):
        def restore(e):
            notes.restore_defaults()
            page.pop_dialog()
            refresh(t("notes.restored"))
        page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(t("notes.restore")), content=ft.Text(t("notes.restore_text")),
            actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(t("notes.restore"), on_click=restore)]))

    def row(key, text):
        return ft.ListTile(
            dense=True, content_padding=ft.Padding.only(left=4),
            title=ft.Text(display_name(key), weight=ft.FontWeight.BOLD),
            subtitle=ft.Text(text, size=12, color=ui.TEXT_MUTED, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
            trailing=ft.Row(tight=True, spacing=0, controls=[
                ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, tooltip=t("notes.edit"),
                              on_click=lambda e: open_note_dialog(page, [key], refresh)),
                ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=ui.DANGER, tooltip=t("overall.delete"),
                              on_click=lambda e: ask_delete(key))]))

    restore_button = ui.outlined_button(t("notes.restore"), ft.Icons.SETTINGS_BACKUP_RESTORE, ask_restore)

    def fill():
        entries = sorted(notes.all_notes().items(), key=lambda kv: display_name(kv[0]).casefold())
        rows.controls = [row(k, v) for k, v in entries] or [
            ft.Text(t("notes.none"), italic=True, color=ui.TEXT_MUTED)]
        rows.height = 400 if len(entries) > 7 else None      # lange Listen scrollen in der Karte
        restore_button.visible = notes.defaults_changed()

    fill()
    return ft.Column(spacing=12, controls=[
        rows, ft.Row([ui.primary_button(t("notes.add"), ft.Icons.ADD, add), restore_button], wrap=True, spacing=12)])
