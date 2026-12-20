"""Gemeinsame Farben und Bausteine, damit alle Seiten gleich aussehen.

Farben hier ändern -> ändert sich überall.
"""
import flet as ft

from .config import get_pref
from .i18n import t

APP_NAME = "EcoSoundQuiz"      # Fenstertitel und Kopfzeile

# Zwei Farbsets: dunkel (Standard) und hell. Umschalten in den Grundeinstellungen.
# Die Seiten lesen die Farben immer als ui.BG, ui.TEXT ... und bekommen so das aktuelle Set.
THEMES = {
    # Ruhige, fast neutrale Grautöne mit einem Hauch Grün (Stil wie shadcn/ui): Flächen heben sich
    # durch dünne Ränder ab statt durch kräftige Farben.
    "dark": {
        "BG": "#465049",                # helles Moosgrau
        "BG_LIGHT": "#525D56",          # Karten
        "BORDER": "#68746C",            # Rand von Karten
        "PANEL": "#36403A",             # Kopfzeile und Kennzahl-Kacheln: dunkler als der Rest
        "ACCENT": "#37854F",            # gedecktes Waldgrün: die EINZIGE Akzentfarbe
        "ACCENT_LINE": "#93D3A4",       # Akzent für Balken, Linien und Rahmen: heller, damit er auf Grau auffällt
        "TEXT": "#F7FAF8",
        "TEXT_MUTED": "#D3DCD6",
        # Neutrale Knöpfe (Antworten im Quiz, Menü): ruhig, Farbe kommt erst durch das Ergebnis
        "NEUTRAL_BG": "#5A665E",
        "NEUTRAL_HOVER": "#65726A",
        "NEUTRAL_BORDER": "#808D85",
        "SELECTED_BG": "#3F6E50",       # angekreuzt (Modus "mehrere gleichzeitig")
        "RIGHT_TEXT": "#B5E0B7",        # für Text auf dem Hintergrund
        "WRONG_TEXT": "#FFC2BA",
        "SKIPPED_TEXT": ft.Colors.AMBER_300,
        "DANGER": "#FFC2BA",
        "DIVIDER": "#68746C",
        "PLOT_BG": "#525D56",
    },
    "light": {
        "BG": "#F7F8F7",
        "BG_LIGHT": "#FFFFFF",
        "BORDER": "#E2E6E3",
        "PANEL": "#E1EDE5",             # Kopfzeile und Kennzahl-Kacheln: zartes Grün
        "ACCENT": "#357A4C",            # etwas dunkler, damit weiße Schrift auf hellem Grund gut lesbar bleibt
        "ACCENT_LINE": "#357A4C",
        "TEXT": "#18201C",
        "TEXT_MUTED": "#5F6B64",
        "NEUTRAL_BG": "#F0F3F1",
        "NEUTRAL_HOVER": "#E5EAE7",
        "NEUTRAL_BORDER": "#CDD5D0",
        "SELECTED_BG": "#D3EADB",
        "RIGHT_TEXT": "#2E7D32",
        "WRONG_TEXT": "#C62828",
        "SKIPPED_TEXT": "#9A6200",
        "DANGER": "#C62828",
        "DIVIDER": "#E2E6E3",
        "PLOT_BG": "white",
    },
}
THEME_KEYS = tuple(THEMES)

# Ergebnisfarben: in beiden Sets gleich, dunkel genug für weiße Schrift (Kontrast > 4.5:1)
RIGHT = "#2E7D32"
WRONG = "#C62828"
MISSED = "#8D6E1B"            # war zu hören, wurde aber nicht angekreuzt
ON_COLOR = ft.Colors.WHITE    # Schrift auf RIGHT/WRONG/MISSED/ACCENT

THEME = "dark"
BG = BG_LIGHT = BORDER = PANEL = ACCENT = ACCENT_LINE = TEXT = TEXT_MUTED = None
NEUTRAL_BG = NEUTRAL_HOVER = NEUTRAL_BORDER = SELECTED_BG = None
RIGHT_TEXT = WRONG_TEXT = SKIPPED_TEXT = DANGER = DIVIDER = PLOT_BG = None


def apply_theme(name: str | None = None) -> str:
    """Farbset setzen (None = gespeicherte Grundeinstellung). Gibt den Namen zurück."""
    global THEME
    if name is None:
        name = get_pref("theme", "dark")
    THEME = name if name in THEMES else "dark"
    globals().update(THEMES[THEME])
    return THEME


def dark_theme() -> ft.Theme:
    """Fenster, Menüs und Feldbeschriftungen von Flet im selben Grau wie der Rest (sonst fast schwarz)."""
    c = THEMES["dark"]
    return ft.Theme(color_scheme_seed=c["ACCENT"], color_scheme=ft.ColorScheme(
        surface=c["BG"], surface_container_low=c["BG_LIGHT"], surface_container=c["BG_LIGHT"],
        surface_container_high=c["BG_LIGHT"], surface_container_highest=c["NEUTRAL_BG"],
        on_surface=c["TEXT"], on_surface_variant=c["TEXT_MUTED"], outline=c["TEXT_MUTED"],
        outline_variant=c["BORDER"]))


def theme_mode() -> ft.ThemeMode:
    return ft.ThemeMode.LIGHT if THEME == "light" else ft.ThemeMode.DARK


apply_theme()

TRANSPARENT_PIXEL = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADElEQVR42mP8/5+hHgAHggJ/PFC2GAAAAABJRU5ErkJggg=="
)


def nav(page: ft.Page, route: str):
    """Event-Handler, der zu einer anderen Seite wechselt (page.go gibt es nicht mehr)."""
    async def handler(e=None):
        await page.push_route(route)
    return handler


def outlined_button(text, icon, on_click, **kwargs) -> ft.OutlinedButton:
    return ft.OutlinedButton(
        content=text,
        icon=icon,
        icon_color=TEXT,
        style=ft.ButtonStyle(color={ft.ControlState.DEFAULT: TEXT, ft.ControlState.DISABLED: ft.Colors.GREY}),
        on_click=on_click,
        **kwargs,
    )


def primary_button(text, icon, on_click, **kwargs) -> ft.Button:
    return ft.Button(
        content=text,
        icon=icon,
        style=ft.ButtonStyle(
            bgcolor={ft.ControlState.DEFAULT: ACCENT, ft.ControlState.DISABLED: ft.Colors.GREY_700},
            color={ft.ControlState.DEFAULT: ON_COLOR, ft.ControlState.DISABLED: ft.Colors.GREY_400},
            icon_color={ft.ControlState.DEFAULT: ON_COLOR, ft.ControlState.DISABLED: ft.Colors.GREY_400},
        ),
        on_click=on_click,
        **kwargs,
    )


def secondary_button(text, icon, on_click, **kwargs) -> ft.Button:
    """Ruhiger Knopf (dunkelgrau mit Rand), z.B. im Startmenü."""
    return ft.Button(
        content=text,
        icon=icon,
        style=ft.ButtonStyle(
            bgcolor={ft.ControlState.DEFAULT: NEUTRAL_BG, ft.ControlState.HOVERED: NEUTRAL_HOVER},
            color=TEXT,
            icon_color=TEXT,
            side=ft.BorderSide(1, NEUTRAL_BORDER),
            shape=ft.RoundedRectangleBorder(radius=10),
            elevation=0,
            text_style=ft.TextStyle(size=14, weight=ft.FontWeight.W_500),
        ),
        on_click=on_click,
        **kwargs,
    )


def menu_style() -> ft.MenuStyle:
    return ft.MenuStyle(bgcolor=NEUTRAL_BG, side=ft.BorderSide(1, NEUTRAL_BORDER),
                        shape=ft.RoundedRectangleBorder(radius=10), elevation=0)


def menu_label(text, icon):
    """Text + Icon im gleichen Stil für Menü-Knöpfe."""
    return (ft.Text(text, size=14, weight=ft.FontWeight.W_500, color=TEXT), ft.Icon(icon, size=18, color=TEXT))


def menu_button(text, icon, on_click) -> ft.MenuBar:
    """Knopf, der genauso aussieht wie ein Ausklapp-Menü ("Liste auswählen"): gleiches Bauteil, kein Schatten."""
    label, leading = menu_label(text, icon)
    return ft.MenuBar(style=menu_style(), controls=[
        ft.MenuItemButton(content=label, leading=leading, on_click=on_click)])


def flat_button(text, icon, on_click, tooltip=None) -> ft.Container:
    """Sieht aus wie ein grüner Knopf (primary_button), kann aber keinen Tastatur-Fokus bekommen.

    Im Quiz wichtig: sonst springt Flutter mit den Pfeiltasten auf diese Knöpfe und Enter löst sie aus.
    """
    return ft.Container(
        content=ft.Row([ft.Icon(icon, size=18, color=ON_COLOR),
                        ft.Text(text, size=14, weight=ft.FontWeight.W_500, color=ON_COLOR)], spacing=8, tight=True),
        padding=ft.Padding.symmetric(horizontal=16, vertical=7), border_radius=999,
        bgcolor=ACCENT, on_click=on_click, tooltip=tooltip, ink=False)


def danger_button(text, icon, on_click, **kwargs) -> ft.OutlinedButton:
    """Für Aktionen, die etwas löschen: rot statt grün."""
    return ft.OutlinedButton(
        content=text,
        icon=icon,
        icon_color=DANGER,
        style=ft.ButtonStyle(color=DANGER, side=ft.BorderSide(1, DANGER)),
        on_click=on_click,
        **kwargs,
    )


def divider() -> ft.Divider:
    return ft.Divider(height=24, thickness=1, color=DIVIDER)


def title(text, style=ft.TextThemeStyle.HEADLINE_MEDIUM) -> ft.Text:
    return ft.Text(text, theme_style=style, color=TEXT, weight=ft.FontWeight.BOLD)


def logo(size) -> ft.Image:
    """Logo passend zum Farbschema (erzeugt mit tools/make_logos.py)."""
    return ft.Image(src=f"images/logo/logo_{THEME}.png", width=size, height=size, fit=ft.BoxFit.CONTAIN)


def header(page: ft.Page, center=None, right=(), focusable=True) -> ft.Container:
    """Kopfzeile aller Unterseiten, farbig über die ganze Breite (die Seite selbst braucht dafür padding=0).

    Logo/Name (Klick führt ins Startmenü) und Menü links, center genau in der Mitte, right ganz rechts.

    focusable=False: Menü ohne Tastatur-Fokus (im Quiz, siehe flat_button).
    """
    to_menu = nav(page, "/")
    label = ft.Row([ft.Icon(ft.Icons.MENU, size=20, color=TEXT_MUTED),
                    ft.Text(t("menu"), size=15, weight=ft.FontWeight.W_600, color=TEXT_MUTED)], spacing=8, tight=True)
    if focusable:
        menu = ft.TextButton(content=label, on_click=to_menu, tooltip=t("back_to_menu"),
                             style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=12, vertical=8)))
    else:
        menu = ft.Container(content=label, on_click=to_menu, tooltip=t("back_to_menu"),
                            padding=ft.Padding.symmetric(horizontal=12, vertical=8))
    brand = ft.Container(on_click=to_menu, tooltip=t("back_to_menu"), content=ft.Row(
        [logo(40), ft.Text(APP_NAME, size=20, weight=ft.FontWeight.BOLD, color=TEXT)], spacing=12, tight=True))
    left = [brand,
            ft.Container(width=1, height=28, bgcolor=NEUTRAL_BORDER, margin=ft.Margin.only(left=16, right=4)), menu]
    # mit center: links und rechts gleich breit, damit es in der Mitte steht
    row = [ft.Row(left, spacing=0, expand=True), *([center] if center else []),
           ft.Row(list(right), spacing=10, expand=bool(center), tight=not center, alignment=ft.MainAxisAlignment.END)]
    return ft.Container(content=ft.Row(row, height=44), bgcolor=PANEL, border=ft.Border.only(
        bottom=ft.BorderSide(1, BORDER)), padding=ft.Padding.symmetric(horizontal=20, vertical=10))


def info_dialog(page: ft.Page, heading: str, content) -> ft.AlertDialog:
    if isinstance(content, str):
        content = ft.Text(content)
    return ft.AlertDialog(
        title=ft.Text(heading),
        content=content,
        actions=[ft.TextButton(t("close"), on_click=lambda e: page.pop_dialog())],
        actions_alignment=ft.MainAxisAlignment.END,
    )


def snack(page: ft.Page, text: str) -> None:
    page.show_dialog(ft.SnackBar(ft.Text(text)))


# ------------------------------------------------------------ Karten & Kacheln
def card(content, padding=20, **kwargs) -> ft.Container:
    """Karte im shadcn-Stil: leicht abgesetzte Fläche, dünner Rand, runde Ecken."""
    return ft.Container(content=content, padding=padding, bgcolor=BG_LIGHT, border_radius=12,
                        border=ft.Border.all(1, BORDER), **kwargs)


def card_title(text, subtitle=None) -> ft.Column:
    controls = [ft.Text(text, size=16, weight=ft.FontWeight.W_600, color=TEXT)]
    if subtitle:
        controls.append(ft.Text(subtitle, size=13, color=TEXT_MUTED))
    return ft.Column(controls, spacing=2, tight=True)


def animal_icon(name, size=18, color=None) -> ft.Image:
    """Eigenes Tiersymbol aus assets/images/icons (bird, frog, grasshopper), bei den Material-Icons fehlen sie."""
    return ft.Image(src=f"images/icons/{name}.svg", width=size, height=size, color=color or TEXT_MUTED)


def badge(text, icon=None, color=None) -> ft.Container:
    """Kleines Etikett mit Rand, z.B. für Spielmodus oder Seed."""
    row = [ft.Text(text, size=12, weight=ft.FontWeight.W_500, color=color or TEXT)]
    if icon:
        row.insert(0, icon if isinstance(icon, ft.Control) else ft.Icon(icon, size=14, color=color or TEXT_MUTED))
    return ft.Container(content=ft.Row(row, spacing=4, tight=True), border=ft.Border.all(1, BORDER),
                        border_radius=999, padding=ft.Padding.symmetric(horizontal=10, vertical=3))


def stat_tile(label, value, sub=None, icon=None, value_color=None, progress=None, col=None) -> ft.Container:
    """Kennzahl-Kachel: kleine Überschrift, große Zahl, Zusatzzeile, optional Fortschrittsbalken."""
    head = [ft.Text(label, size=13, weight=ft.FontWeight.W_500, color=TEXT_MUTED, expand=True)]
    if icon:
        head.append(ft.Icon(icon, size=16, color=TEXT_MUTED))
    controls = [ft.Row(head), ft.Text(str(value), size=30, weight=ft.FontWeight.BOLD, color=value_color or TEXT)]
    if progress is not None:
        controls.append(ft.ProgressBar(value=max(0, min(1, progress)), color=value_color or ACCENT_LINE,
                                       bgcolor=NEUTRAL_BG, border_radius=4, bar_height=6))
    if sub:
        controls.append(ft.Text(sub, size=12, color=TEXT_MUTED))
    # feste Höhe, damit alle Kacheln einer Reihe gleich hoch sind
    tile = card(ft.Column(controls, spacing=6, tight=True), padding=18, height=132, col=col or {"xs": 6, "md": 3})
    tile.bgcolor = PANEL
    return tile
