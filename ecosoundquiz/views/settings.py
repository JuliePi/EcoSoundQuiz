"""Seite 'Neue Einstellungen'."""
import flet as ft

from .. import db, seeds, ui
from ..i18n import t
from ..species import (MY_LISTS, convert_species_list, display_list, display_name, folder_title, list_title,
                       load_lists, recording_count)
from ..state import QuizSettings
from .species_picker import open_species_picker

OTHER_TYPES = ["Alarm call", "Begging call", "Drumming", "Female song", "Flight call", "Imitation", "Subsong"]
CATEGORY_ICONS = {MY_LISTS: ft.Icons.BOOKMARK_BORDER, "Habitate": ft.Icons.FOREST,
                  "Artengruppe": ft.Icons.GROUPS, "Leicht verwechselbar": ft.Icons.COMPARE_ARROWS,
                  "Andere Tiergruppen": ft.Icons.PETS}
FEW_RECORDINGS = 10             # Arten mit weniger Aufnahmen: Hinweis vor dem Start
MIX_COUNTS = (2, 3, 4, 5)       # Modus "Mehrere gleichzeitig": Auswahl; 0 = zufällig 1–5


def build_settings(page: ft.Page) -> ft.View:
    old = QuizSettings.load()

    # Nach dem Programmstart leer (nur der Eingabehinweis), danach die Arten des letzten Quiz
    species_field = ft.TextField(
        value=display_list(old.species_list) if QuizSettings.played_this_run else "",
        helper=t("settings.comma_separated"),
        hint_text=t("settings.species_placeholder"),
        multiline=True, min_lines=1, max_lines=4,
    )

    # Soundtyp: "All" / "Call" / "Song" / "Other" (+ Dropdown für Other)
    if old.sound_type in ("", "Call", "Song"):
        radio_value, other_value = old.sound_type or "All", None
    else:
        radio_value, other_value = "Other", old.sound_type

    other_dropdown = ft.Dropdown(
        width=180, value=other_value, visible=radio_value == "Other",
        options=[ft.DropdownOption(key=o, text=t(f"sound:{o}", default=o)) for o in OTHER_TYPES],
    )

    def sound_type_changed(e):
        other_dropdown.visible = sound_radio.value == "Other"
        page.update()

    sound_radio = ft.RadioGroup(
        value=radio_value,
        on_change=sound_type_changed,
        content=ft.Row(spacing=20, controls=[
            ft.Radio(value="All", label=t("settings.all_sounds")),
            ft.Radio(value="Call", label=t("settings.call")),
            ft.Radio(value="Song", label=t("settings.song")),
            ft.Radio(value="Other", label=t("settings.other")),
        ]),
    )

    sex_dropdown = ft.Dropdown(
        label=t("settings.sex"), value=old.Geschlecht or "All sex", expand=True,
        options=[ft.DropdownOption(key="All sex", text=t("settings.all_sex")),
                 ft.DropdownOption(key="Male", text=t("settings.male")),
                 ft.DropdownOption(key="Female", text=t("settings.female"))],
    )
    stage_dropdown = ft.Dropdown(
        label=t("settings.stage"), value=old.Lifestage or "All lifestage", expand=True,
        options=[ft.DropdownOption(key="All lifestage", text=t("settings.all_stages")),
                 ft.DropdownOption(key="Adult", text=t("settings.adult")),
                 ft.DropdownOption(key="Juvenile", text=t("settings.juvenile")),
                 ft.DropdownOption(key="Nestling", text=t("settings.nestling"))],
    )
    spectrogram_switch = ft.Switch(label=t("settings.show_spectrogram"), value=old.show_spectrogram)
    def images_changed(e):
        # Beim Einschalten kurz erklären, woher die Bilder kommen
        if images_switch.value:
            page.show_dialog(ui.info_dialog(page, t("settings.images_hint_title"), ft.Container(
                width=520, content=ft.Text(t("settings.images_hint_text")))))

    images_switch = ft.Switch(label=t("settings.show_images"), value=old.show_images, on_change=images_changed)
    # --- Modus "Mehrere gleichzeitig": Anzahl + versetzter Start ---
    mix_count_dropdown = ft.Dropdown(
        label=t("settings.mix_count"), width=260,
        value=str(old.mix_count if old.mix_count in (0, *MIX_COUNTS) else 3),
        options=[ft.DropdownOption(key=str(n), text=t("settings.mix_n", n=n)) for n in MIX_COUNTS]
        + [ft.DropdownOption(key="0", text=t("settings.mix_random"))],
    )
    mix_offset_switch = ft.Switch(label=t("settings.mix_offset"), value=old.mix_offset)
    mix_options = ft.Container(
        padding=ft.Padding.only(left=32), visible=old.game_mode == "mix",
        content=ft.Row(wrap=True, spacing=20, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                       controls=[mix_count_dropdown, mix_offset_switch]))

    def mode_changed(e):
        mix_options.visible = mode_radio.value == "mix"
        page.update()

    mode_radio = ft.RadioGroup(
        value=old.game_mode if old.game_mode in ("free", "lives", "ramp", "mix") else "free",
        on_change=mode_changed,
        content=ft.Column(spacing=4, controls=[
            ft.Radio(value="free", label=t("settings.mode_free")),
            ft.Radio(value="lives", label=t("settings.mode_lives")),
            ft.Radio(value="ramp", label=t("settings.mode_ramp")),
            ft.Radio(value="mix", label=t("settings.mode_mix")),
        ]),
    )

    # --- Seed: leer = neue zufällige Runde, sonst wird genau diese Runde wiederholt ---
    # Seed startet immer leer (= neue zufällige Runde); ein alter Seed lässt sich über die Uhr wieder holen
    seed_field = ft.TextField(label=t("settings.seed_label"), value="", width=220, dense=True,
                              hint_text=t("settings.seed_hint"))
    seed_info = ft.Text("", size=13, color=ui.TEXT_MUTED, visible=False)

    def apply_seed_entry(entry: dict):
        """Einstellungen eines gespeicherten Seeds in das Formular übernehmen."""
        st = entry.get("settings", {})
        seed_field.value = entry["seed"]
        species_field.value = display_list(st.get("species_list", ""))
        species_field.error = None
        stype = st.get("sound_type", "")
        if stype in ("", "Call", "Song"):
            sound_radio.value, other_dropdown.visible = stype or "All", False
        else:
            sound_radio.value, other_dropdown.value, other_dropdown.visible = "Other", stype, True
        sex_dropdown.value = st.get("Geschlecht") or "All sex"
        stage_dropdown.value = st.get("Lifestage") or "All lifestage"
        mode_radio.value = st.get("game_mode", "free")
        mix_count_dropdown.value = str(st.get("mix_count", 3))
        mix_offset_switch.value = bool(st.get("mix_offset", True))
        mix_options.visible = mode_radio.value == "mix"
        mistakes_info.visible = False
        update_seed_info()
        update_records()

    def update_seed_info(e=None):
        entry = seeds.find(seed_field.value or "")
        if entry:
            seed_info.value = t("settings.seed_known", date=entry.get("date", ""), rounds=entry["rounds"],
                                species=display_list(entry["settings"].get("species_list", "")))
            use_seed_button.visible = True
        else:
            seed_info.value = t("settings.seed_new") if (seed_field.value or "").strip() else ""
            use_seed_button.visible = False
        seed_info.visible = bool(seed_info.value)
        if e is not None:
            page.update()

    use_seed_button = ft.TextButton(t("settings.seed_use"), icon=ft.Icons.DOWNLOAD, visible=False,
                                    on_click=lambda e: (apply_seed_entry(seeds.find(seed_field.value)),
                                                        page.update()))

    def recent_seed_items():
        items = []
        for entry in seeds.recent():
            species = display_list(entry["settings"].get("species_list", ""))
            short = species if len(species) <= 50 else species[:47] + "…"
            items.append(ft.PopupMenuItem(
                content=ft.Text(f"{entry['seed']}  ·  {entry.get('date', '')}  ·  {short}"),
                on_click=lambda e, en=entry: (apply_seed_entry(en), page.update())))
        return items or [ft.PopupMenuItem(content=ft.Text(t("settings.seed_none")), disabled=True)]

    seed_menu = ft.PopupMenuButton(icon=ft.Icons.HISTORY, tooltip=t("settings.seed_recent"),
                                   items=recent_seed_items())

    def clear_seed(e):
        seed_field.value = ""
        update_seed_info(e)

    seed_field.on_blur = update_seed_info
    seed_field.on_submit = update_seed_info
    seed_field.suffix = ft.IconButton(icon=ft.Icons.CLEAR, icon_size=16, tooltip=t("settings.seed_clear"),
                                      on_click=clear_seed)

    # --- Artenlisten: das Menü wird automatisch aus den Ordnern und Listen gebaut (siehe species.py) ---
    def choose_list(entry: dict):
        def handler(e):
            species_field.value = display_list(entry["arten"])
            mistakes_info.visible = False
            update_records()
            if entry.get("soundtyp"):
                sound_radio.value = entry["soundtyp"]
                other_dropdown.visible = entry["soundtyp"] == "Other"
                if entry.get("other"):
                    other_dropdown.value = entry["other"]
            page.update()
        return handler

    # --- Meine Fehlerarten: Top 5/10 aus der Datenbank, plus die Arten, mit denen sie verwechselt werden ---
    mistakes_info = ft.Column(spacing=2, visible=False)

    def choose_mistakes(n: int):
        def handler(e):
            df = db.worst_species(n)
            if df.empty:
                mistakes_info.visible = False
                ui.snack(page, t("settings.mistakes_none"))
                page.update()
                return
            names, lines = [], []
            for row in df.itertuples():
                names.append(row.correct_species)
                line = t("settings.mistakes_item", name=display_name(row.correct_species),
                         acc=round(row.accuracy), count=row.total_count)
                if isinstance(row.confused_with, str) and row.confused_with:
                    names.append(row.confused_with)
                    line += t("settings.mistakes_confused", other=display_name(row.confused_with))
                lines.append(line)
            species_field.value = display_list(", ".join(dict.fromkeys(names)))
            mistakes_info.controls = [ft.Text(t("settings.mistakes_title"), size=13, weight=ft.FontWeight.BOLD)] + \
                [ft.Text(f"• {line}", size=13, color=ui.TEXT_MUTED) for line in lines]
            mistakes_info.visible = True
            update_records()
            page.update()
        return handler

    # --- Rekorde (Modus 3 Leben) für die gerade eingetragene Artenkombination ---
    records_box = ft.Column(spacing=6)
    current_key = {"key": None}

    def delete_list_records(e):
        db.delete_highscores(current_key["key"])
        page.pop_dialog()
        ui.snack(page, t("records.deleted"))
        update_records()
        page.update()

    def ask_delete_records(e):      # erst beim Klick bauen, damit die Farben zum Farbschema passen
        page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text(t("records.delete_title")),
            content=ft.Text(t("records.delete_list_text")),
            actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(t("overall.delete"), on_click=delete_list_records,
                                   style=ft.ButtonStyle(color=ui.DANGER))]))

    def update_records(e=None):
        mapping, _ = convert_species_list(species_field.value)
        current_key["key"] = db.list_key(mapping) if mapping else None
        records_box.controls = [ft.Text(t("settings.records_title"), size=13, weight=ft.FontWeight.BOLD)]
        df = db.top_highscores(current_key["key"]) if mapping else None   # alle Einträge
        if df is None or df.empty:
            records_box.controls.append(ft.Text(t("settings.records_none"), size=13, color=ui.TEXT_MUTED,
                                                italic=True))
        else:
            entries = [ft.Text(t("records.item", rank=i, name=r.name, score=r.score, day=r.day), size=13,
                               color=ui.TEXT if i == 1 else ui.TEXT_MUTED,
                               weight=ft.FontWeight.BOLD if i == 1 else None)
                       for i, r in enumerate(df.itertuples(), start=1)]
            # Lange Listen scrollen in einem eigenen Kasten
            records_box.controls.append(ft.Container(
                height=min(len(entries), 8) * 22,
                content=ft.Column(entries, spacing=4, scroll=ft.ScrollMode.AUTO)))
            records_box.controls.append(ft.Row([ui.danger_button(
                t("settings.records_delete"), ft.Icons.DELETE_OUTLINE, ask_delete_records)]))
        if e is not None:
            records_box.update()

    species_field.on_blur = update_records
    update_records()
    update_seed_info()

    submenus = [ft.SubmenuButton(
        content=ft.Text(folder_title(folder)),
        leading=ft.Icon(CATEGORY_ICONS.get(folder, ft.Icons.FOLDER_OUTLINED)),
        controls=[ft.MenuItemButton(content=ft.Text(list_title(name, entry)), on_click=choose_list(entry))
                  for name, entry in lists.items()],
    ) for folder, lists in load_lists().items() if lists]
    submenus.append(ft.SubmenuButton(
        content=ft.Text(t("settings.my_mistakes")),
        leading=ft.Icon(ft.Icons.REPORT_PROBLEM_OUTLINED),
        controls=[ft.MenuItemButton(content=ft.Text(t("settings.mistakes_top", n=n)), on_click=choose_mistakes(n))
                  for n in (5, 10)],
    ))
    list_label, list_icon = ui.menu_label(t("settings.choose_list"), ft.Icons.WYSIWYG)
    list_menu = ft.MenuBar(style=ui.menu_style(), controls=[
        ft.SubmenuButton(content=list_label, leading=list_icon, controls=submenus)])

    divider = ui.divider

    form = ft.Container(
        width=820,
        expand=True,
        padding=ft.Padding.only(left=30, top=30, bottom=30, right=10),
        bgcolor=ui.BG_LIGHT, border=ft.Border.all(1, ui.BORDER),
        border_radius=12,
        # Scrollleiste immer sichtbar, damit man sieht, dass weiter unten noch Einstellungen kommen.
        # Der Inhalt hat rechts etwas Abstand, damit die Leiste nicht über den Feldern liegt.
        content=ft.Column(scroll=ft.ScrollMode.ALWAYS, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                          controls=[ft.Container(padding=ft.Padding.only(right=20), content=ft.Column(
            spacing=15, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text(t("settings.which_species"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        weight=ft.FontWeight.BOLD),
                ft.Text(t("settings.which_species_hint"), theme_style=ft.TextThemeStyle.BODY_SMALL),
                species_field,
                ft.Row(spacing=12, wrap=True, controls=[
                    list_menu,
                    ui.menu_button(t("settings.show_species"), ft.Icons.MENU_BOOK,
                                   lambda e: open_species_picker(page, species_field, update_records))]),
                mistakes_info,
                divider(),
                ft.Text(t("settings.sound_type"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        weight=ft.FontWeight.BOLD),
                ft.Row(spacing=20, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                       controls=[sound_radio, other_dropdown]),
                ft.Row(spacing=20, controls=[sex_dropdown, stage_dropdown]),
                divider(),
                spectrogram_switch,
                images_switch,
                divider(),
                ft.Text(t("settings.game_mode"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        weight=ft.FontWeight.BOLD),
                mode_radio,
                mix_options,
                records_box,
                divider(),
                ft.Text(t("settings.seed_title"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        weight=ft.FontWeight.BOLD),
                ft.Text(t("settings.seed_text"), theme_style=ft.TextThemeStyle.BODY_SMALL),
                ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                       controls=[seed_field, seed_menu, use_seed_button]),
                seed_info,
            ],
        ))]),
    )

    # --- Speichern ---
    async def save_and_start(e):
        mapping, unknown = convert_species_list(species_field.value)
        if not mapping:
            species_field.error = t("settings.none_found")
            page.update()
            return
        few = [(n, name) for sci, name in mapping.items()
               if (n := recording_count(sci)) is not None and n < FEW_RECORDINGS]
        if few:
            ask_few_recordings(sorted(few), unknown)
        else:
            await start(unknown)

    def ask_few_recordings(few: list, unknown: list):
        """Arten mit sehr wenigen Aufnahmen auflisten, erst nach „Trotzdem starten“ geht es los."""
        async def start_anyway(e):
            page.pop_dialog()
            await start(unknown)

        page.show_dialog(ft.AlertDialog(
            modal=True, scrollable=True, title=ft.Text(t("settings.few_title")),
            content=ft.Container(width=520, content=ft.Column(tight=True, spacing=12, controls=[
                ft.Text(t("settings.few_text", min=FEW_RECORDINGS)),
                ft.Text("\n".join(f"• {t('settings.few_item', name=name, n=n)}" for n, name in few))])),
            actions=[ft.TextButton(t("cancel"), on_click=lambda e: page.pop_dialog()),
                     ft.TextButton(t("settings.few_start"), on_click=start_anyway)]))

    async def start(unknown: list):
        if unknown:
            ui.snack(page, t("settings.ignored", names=", ".join(unknown)))

        sound_type = sound_radio.value
        if sound_type == "Other":
            sound_type = other_dropdown.value or ""
        elif sound_type == "All":
            sound_type = ""

        QuizSettings(
            species_list=species_field.value,
            sound_type=sound_type,
            show_images=images_switch.value,
            show_spectrogram=spectrogram_switch.value,
            game_mode=mode_radio.value or "free",
            mix_count=int(mix_count_dropdown.value or 3),
            mix_offset=bool(mix_offset_switch.value),
            seed=seeds.clean(seed_field.value),
            Lifestage="" if stage_dropdown.value == "All lifestage" else stage_dropdown.value,
            Geschlecht="" if sex_dropdown.value == "All sex" else sex_dropdown.value,
        ).save()
        await page.push_route("/game")

    # --- Hilfe-Dialog ---
    help_dialog = ft.AlertDialog(
        title=ft.Text(t("settings.help_title")),
        content=ft.Text(t("settings.help_text")),
        actions=[ft.TextButton(t("close"), on_click=lambda e: page.pop_dialog())],
    )

    return ft.View(
        route="/settings",
        bgcolor=ui.BG,
        padding=0, spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ui.header(page, right=[ft.IconButton(icon=ft.Icons.HELP_OUTLINE, icon_color=ui.TEXT_MUTED,
                                                 tooltip=t("settings.help_tooltip"),
                                                 on_click=lambda e: page.show_dialog(help_dialog))]),
            ft.Container(expand=True, padding=ft.Padding.only(left=20, right=20, top=12, bottom=20), content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ui.title(t("settings.title")),
                    form,
                    ui.primary_button(t("settings.save_and_start"), ft.Icons.PLAY_ARROW, save_and_start, height=44)])),
        ],
    )
