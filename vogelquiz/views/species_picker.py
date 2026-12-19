"""Dialog „Arten anzeigen“: alle Arten der Artenliste durchsuchen und per Klick übernehmen."""
import flet as ft

from .. import ui
from ..i18n import t
from ..species import all_species

OWN_ICONS = {"birds": "bird", "frogs": "frog", "grasshoppers": "grasshopper"}    # ui.animal_icon
GROUP_ICONS = {"bats": ft.Icons.NIGHTLIGHT_ROUND}                                # alle anderen: Pfote
MAX_SHOWN = 300     # mehr Zeilen auf einmal machen den Dialog träge; die Suche grenzt ein


def open_species_picker(page: ft.Page, target: ft.TextField, on_added=None) -> None:
    """Zeigt alle Arten. Ein Klick hängt die Art an das Textfeld target an (Komma getrennt)."""
    rows = all_species()
    search = ft.TextField(hint_text=t("picker.search"), prefix_icon=ft.Icons.SEARCH, autofocus=True, dense=True)
    count = ft.Text("", size=12, color=ui.TEXT_MUTED)
    listing = ft.ListView(height=420, spacing=0)

    def current_names() -> set[str]:
        return {p.strip().lower() for p in (target.value or "").split(",") if p.strip()}

    def add(row):
        def handler(e):
            if row["name"].lower() not in current_names():
                text = (target.value or "").strip().rstrip(",")
                target.value = f"{text}, {row['name']}" if text else row["name"]
                target.error = None
                target.update()
                if on_added:
                    on_added()
            e.control.trailing = ft.Icon(ft.Icons.CHECK, color=ui.RIGHT_TEXT)
            e.control.update()
        return handler

    def fill(e=None):
        query = (search.value or "").strip().lower()
        hits = [r for r in rows if not query or query in r["search"]]
        chosen = current_names()
        listing.controls = [
            ft.ListTile(
                dense=True,
                leading=ui.animal_icon(OWN_ICONS[r["group"]]) if r["group"] in OWN_ICONS
                else ft.Icon(GROUP_ICONS.get(r["group"], ft.Icons.PETS), color=ui.TEXT_MUTED, size=18),
                title=ft.Text(r["name"]),
                subtitle=ft.Text(r["scientific"], italic=True, size=12, color=ui.TEXT_MUTED),
                trailing=ft.Icon(ft.Icons.CHECK, color=ui.RIGHT_TEXT) if r["name"].lower() in chosen
                else ft.Icon(ft.Icons.ADD, color=ui.TEXT_MUTED),
                on_click=add(r),
            )
            for r in hits[:MAX_SHOWN]
        ]
        count.value = (t("picker.count", n=len(hits)) if len(hits) <= MAX_SHOWN
                       else t("picker.count_more", n=len(hits), shown=MAX_SHOWN))
        if e is not None:
            listing.update()
            count.update()

    search.on_change = fill
    fill()
    page.show_dialog(ft.AlertDialog(
        title=ft.Text(t("picker.title")),
        content=ft.Container(width=520, content=ft.Column(
            [ft.Text(t("picker.hint"), size=13, color=ui.TEXT_MUTED), search, count, listing],
            tight=True, spacing=8)),
        actions=[ft.TextButton(t("close"), on_click=lambda e: page.pop_dialog())],
    ))
