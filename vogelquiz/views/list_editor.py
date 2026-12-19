"""Artenlisten in den Grundeinstellungen: Ordner und Listen anlegen, ändern, verschieben, löschen."""
import flet as ft

from .. import ui
from ..i18n import t
from ..species import (MY_LISTS, convert_species_list, display_list, folder_title, list_title, lists_changed,
                       load_lists, restore_standard_lists, save_lists)
from .settings import CATEGORY_ICONS, OTHER_TYPES
from .species_picker import open_species_picker


def _taken(name: str, titles) -> bool:
    return name.casefold() in {str(x).casefold() for x in titles}


def build_list_editor(page: ft.Page) -> ft.Column:
    tiles = ft.Column(spacing=0)
    open_folders: set[str] = set()      # aufgeklappte Ordner bleiben nach dem Speichern offen

    def done(message: str | None = None):
        """Dialog schließen und Ordner neu anzeigen."""
        page.pop_dialog()
        fill()
        if message:
            ui.snack(page, message)
        page.update()

    def confirm(title: str, text: str, button: str, action, danger: bool = True):
        page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(title), content=ft.Text(text),
            actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(button, on_click=action,
                                   style=ft.ButtonStyle(color=ui.DANGER) if danger else None)]))

    # ------------------------------------------------------------ Ordner
    def edit_folder(folder: str | None = None):
        """Ordner umbenennen, ohne folder einen neuen anlegen."""
        title = folder_title(folder) if folder else ""
        field = ft.TextField(label=t("lists.folder_name"), value=title, autofocus=True, width=360)

        def save(e):
            name = (field.value or "").strip()
            folders = load_lists()
            others = [x for f in folders if f != folder for x in (f, folder_title(f))]
            field.error = (t("lists.need_name") if not name else t("lists.exists") if _taken(name, others) else None)
            if field.error:
                page.update()
                return
            if folder is None:
                folders[name] = {}
                open_folders.add(name)
            elif name != title:         # an derselben Stelle umbenennen
                folders = {name if f == folder else f: lists for f, lists in folders.items()}
                if folder in open_folders:
                    open_folders.add(name)
            save_lists(folders)
            done()

        field.on_submit = save
        page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(t("lists.rename_folder") if folder else t("lists.new_folder")), content=field,
            actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(t("save"), on_click=save)]))

    def ask_delete_folder(folder: str, n: int):
        def action(e):
            folders = load_lists()
            folders.pop(folder, None)
            save_lists(folders)
            done()
        confirm(t("lists.delete_folder"), t("lists.delete_folder_text", name=folder_title(folder), n=n),
                t("overall.delete"), action)

    # ------------------------------------------------------------ Listen
    def edit_list(folder: str, name: str | None = None, entry: dict | None = None):
        """Liste bearbeiten, ohne name eine neue im Ordner anlegen."""
        entry = entry or {}
        title = list_title(name, entry) if name else ""
        species_text = display_list(entry.get("arten", ""))
        sound = (entry.get("other") if entry.get("soundtyp") == "Other" else entry.get("soundtyp")) or "keep"
        name_field = ft.TextField(label=t("lists.name"), value=title)
        folder_dropdown = ft.Dropdown(label=t("lists.folder"), value=folder, width=265, options=[
            ft.DropdownOption(key=f, text=folder_title(f)) for f in load_lists()])
        sound_dropdown = ft.Dropdown(label=t("lists.sound"), value=sound, width=265, options=[
            ft.DropdownOption(key="keep", text=t("lists.sound_keep")),
            ft.DropdownOption(key="All", text=t("settings.all_sounds")),
            ft.DropdownOption(key="Call", text=t("settings.call")),
            ft.DropdownOption(key="Song", text=t("settings.song")),
            *[ft.DropdownOption(key=o, text=t(f"sound:{o}", default=o)) for o in OTHER_TYPES]])
        species_field = ft.TextField(label=t("lists.species"), helper=t("settings.comma_separated"),
                                     value=species_text, multiline=True, min_lines=3, max_lines=8)

        def save(e):
            new_name, target = (name_field.value or "").strip(), folder_dropdown.value or folder
            folders = load_lists()
            others = [x for n, en in folders.get(target, {}).items() if (target, n) != (folder, name)
                      for x in (n, list_title(n, en))]
            key = new_name if new_name != title else name   # unverändert: gespeicherten (deutschen) Namen behalten
            name_field.error = (t("lists.need_name") if not new_name else t("lists.exists")
                                if _taken(new_name, others) or _taken(key, others) else None)
            mapping, unknown = convert_species_list(species_field.value)
            species_field.error = None if mapping else t("settings.none_found")
            if name_field.error or species_field.error:
                page.update()
                return

            new = dict(entry)
            if species_field.value != species_text or not name:
                # wissenschaftliche Namen speichern, damit die Liste in jeder Sprache funktioniert
                new["arten"] = ", ".join(s.replace("+", " ") for s in mapping)
            new.pop("soundtyp", None)
            new.pop("other", None)
            choice = sound_dropdown.value or "keep"
            if choice in OTHER_TYPES:
                new.update(soundtyp="Other", other=choice)
            elif choice != "keep":
                new["soundtyp"] = choice
            if new_name != title:       # selbst vergebener Name gilt in allen Sprachen
                new = {k: v for k, v in new.items() if not k.startswith("name_")}

            if name and target == folder:
                folders[folder] = {key if n == name else n: new if n == name else en
                                   for n, en in folders[folder].items()}
            else:
                if name:
                    folders[folder].pop(name, None)
                folders[target] = {**folders.get(target, {}), key: new}
            save_lists(folders)
            open_folders.add(target)
            done(t("settings.ignored", names=", ".join(unknown)) if unknown else t("lists.saved", name=new_name))

        page.show_dialog(ft.AlertDialog(
            modal=True, scrollable=True, title=ft.Text(t("lists.edit") if name else t("lists.new")),
            content=ft.Container(width=540, content=ft.Column(
                tight=True, spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                    ft.Container(name_field, padding=ft.Padding.only(top=6)),
                    ft.Row([folder_dropdown, sound_dropdown], wrap=True, spacing=10, run_spacing=14),
                    species_field,
                    ft.Row([ui.outlined_button(t("settings.show_species"), ft.Icons.MENU_BOOK,
                                               lambda e: open_species_picker(page, species_field))])])),
            actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(t("lists.save"), on_click=save)]))

    def ask_delete_list(folder: str, name: str, title: str):
        def action(e):
            folders = load_lists()
            folders.get(folder, {}).pop(name, None)
            save_lists(folders)
            done()
        confirm(t("lists.delete_title"), t("lists.delete_text", name=title), t("overall.delete"), action)

    # ------------------------------------------------------------ Anzeige
    def list_row(folder, name, entry):
        title = list_title(name, entry)
        return ft.ListTile(
            dense=True, content_padding=ft.Padding.only(left=16),
            title=ft.Text(title, weight=ft.FontWeight.BOLD),
            subtitle=ft.Text(display_list(entry["arten"]), size=12, color=ui.TEXT_MUTED, max_lines=2,
                             overflow=ft.TextOverflow.ELLIPSIS),
            trailing=ft.Row(tight=True, spacing=0, controls=[
                ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, tooltip=t("lists.edit"),
                              on_click=lambda e: edit_list(folder, name, entry)),
                ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=ui.DANGER, tooltip=t("overall.delete"),
                              on_click=lambda e: ask_delete_list(folder, name, title))]))

    def folder_tile(folder, lists):
        actions = [ft.TextButton(t("lists.new"), icon=ft.Icons.ADD, on_click=lambda e: edit_list(folder))]
        if folder != MY_LISTS:          # der Ordner „Eigene Listen“ ist immer da
            actions += [ft.TextButton(t("lists.rename_folder"), icon=ft.Icons.EDIT_OUTLINED,
                                      on_click=lambda e: edit_folder(folder)),
                        ft.TextButton(t("lists.delete_folder"), icon=ft.Icons.DELETE_OUTLINE,
                                      style=ft.ButtonStyle(color=ui.DANGER, icon_color=ui.DANGER),
                                      on_click=lambda e: ask_delete_folder(folder, len(lists)))]

        def toggled(e):
            (open_folders.add if e.data else open_folders.discard)(folder)

        rows = [list_row(folder, n, en) for n, en in lists.items()] or [
            ft.Container(ft.Text(t("lists.none"), italic=True, color=ui.TEXT_MUTED), padding=ft.Padding.only(left=16))]
        return ft.ExpansionTile(
            key=folder, title=ft.Text(folder_title(folder), weight=ft.FontWeight.W_600),
            subtitle=ft.Text(t("lists.count", n=len(lists)), size=12, color=ui.TEXT_MUTED),
            leading=ft.Icon(CATEGORY_ICONS.get(folder, ft.Icons.FOLDER_OUTLINED), color=ui.TEXT_MUTED),
            expanded=folder in open_folders, on_change=toggled,
            expanded_cross_axis_alignment=ft.CrossAxisAlignment.START,
            controls=[*rows, ft.Row(actions, wrap=True, spacing=4, run_spacing=0)])

    def restore(e):
        restore_standard_lists()
        done(t("lists.restored"))

    restore_button = ui.outlined_button(
        t("lists.restore"), ft.Icons.SETTINGS_BACKUP_RESTORE,
        lambda e: confirm(t("lists.restore"), t("lists.restore_text"), t("lists.restore"), restore, danger=False))

    def fill():
        tiles.controls = [folder_tile(folder, lists) for folder, lists in load_lists().items()]
        restore_button.visible = lists_changed()

    fill()
    return ft.Column(spacing=12, controls=[
        tiles,
        ft.Row([ui.primary_button(t("lists.new_folder"), ft.Icons.CREATE_NEW_FOLDER_OUTLINED,
                                  lambda e: edit_folder()), restore_button], wrap=True, spacing=12)])
