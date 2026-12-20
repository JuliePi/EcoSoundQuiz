"""Dialog „Arten anzeigen“: alle Arten durchsuchen, nach Tiergruppe und Kontinent filtern, per Klick übernehmen."""
import flet as ft

from .. import ui
from ..config import get_region
from ..i18n import t
from ..species import CONTINENTS, all_species

OWN_ICONS = {"birds": "bird", "frogs": "frog", "grasshoppers": "grasshopper"}    # ui.animal_icon
GROUP_ICONS = {"bats": ft.Icons.NIGHTLIGHT_ROUND}                                # alle anderen: Pfote
GROUPS = ("birds", "bats", "frogs", "grasshoppers", "land mammals")              # Reihenfolge im Filter
ALL = "all"
MAX_SHOWN = 300     # mehr Zeilen auf einmal machen den Dialog träge; die Suche grenzt ein


def _filter(label: str, all_label: str, prefix: str, keys: list[str]) -> ft.Dropdown:
    return ft.Dropdown(
        label=t(label), value=ALL, expand=True, dense=True, visible=len(keys) > 1,
        options=[ft.DropdownOption(key=ALL, text=t(all_label))]
        + [ft.DropdownOption(key=k, text=t(f"{prefix}:{k}", default=k)) for k in keys],
    )


def open_species_picker(page: ft.Page, target: ft.TextField, on_added=None) -> None:
    """Zeigt alle Arten. Ein Klick hängt die Art an das Textfeld target an (Komma getrennt)."""
    rows = all_species()
    search = ft.TextField(hint_text=t("picker.search"), prefix_icon=ft.Icons.SEARCH, autofocus=True, dense=True)
    # Nur anbieten, was in der CSV vorkommt. Ohne Spalte "Kontinente" gibt es diesen Filter nicht.
    groups = {r["group"] for r in rows}
    groups = [g for g in GROUPS if g in groups] + sorted(groups - set(GROUPS))
    found = set().union(*(r["continents"] for r in rows))
    group_filter = _filter("picker.group", "picker.all_groups", "group", groups)
    continent_filter = _filter("picker.continent", "picker.all_continents", "continent",
                               [c for c in CONTINENTS if c in found])
    if get_region() in found:
        continent_filter.value = get_region()       # nur Vorauswahl, "Alle Kontinente" bleibt wählbar
    count = ft.Text("", size=12, color=ui.TEXT_MUTED)
    listing = ft.ListView(expand=True, spacing=0)     # füllt den Rest des Dialogs, schrumpft bei kleinem Fenster mit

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
        hits = [r for r in rows if (not query or query in r["search"])
                and group_filter.value in (ALL, r["group"])
                and (continent_filter.value == ALL or continent_filter.value in r["continents"])]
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
    group_filter.on_select = fill
    continent_filter.on_select = fill
    fill()
    page.show_dialog(ft.AlertDialog(
        title=ft.Text(t("picker.title")),
        content=ft.Container(width=520, height=600, content=ft.Column(
            [ft.Text(t("picker.hint"), size=13, color=ui.TEXT_MUTED), search,
             ft.Container(ft.Row([group_filter, continent_filter], spacing=8), padding=ft.Padding.only(top=6)), count, listing],
            spacing=8)),
        actions=[ft.TextButton(t("close"), on_click=lambda e: page.pop_dialog())],
    ))
