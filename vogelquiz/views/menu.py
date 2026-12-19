"""Startmenü."""
import flet as ft

from .. import ui
from ..config import MENU_IMAGES_DIR
from ..i18n import t
from ..species import bird_species_df
from ..state import QuizSettings

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def _menu_images() -> list[str]:
    """Alle Bilder aus assets/images/menu – einfach Dateien reinlegen, fertig."""
    if not MENU_IMAGES_DIR.is_dir():
        return []
    files = sorted(p for p in MENU_IMAGES_DIR.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)
    # Pfad relativ zum assets-Ordner, so findet Flet die Datei
    return [f"images/menu/{p.name}" for p in files]


def build_menu(page: ft.Page) -> ft.View:
    about = ui.info_dialog(page, t("menu.about_title"), t("menu.about_text"))

    async def random_quiz(e):
        birds = bird_species_df()   # Zufallsquiz nur mit Vögeln, ohne Fledermäuse/Heuschrecken
        n = min(10, len(birds))
        settings = QuizSettings(
            species_list=", ".join(birds.sample(n=n)["Deutsch"].tolist()),
            show_images=True,
            show_spectrogram=True,
        )
        settings.save()
        await page.push_route("/game")

    def menu_button(text, icon, on_click):
        return ui.secondary_button(text, icon, on_click, width=380, height=48)

    footer = ft.Row(
        spacing=5,
        wrap=True,
        controls=[
            ft.IconButton(icon=ft.Icons.HELP_OUTLINE, icon_color=ui.TEXT, tooltip=t("menu.about_tooltip"),
                          on_click=lambda e: page.show_dialog(about)),
            ft.IconButton(icon=ft.Icons.SETTINGS_OUTLINED, icon_color=ui.TEXT,
                          tooltip=t("menu.settings_tooltip"), on_click=ui.nav(page, "/overall_setting")),
            ft.Text(t("menu.footer"), italic=True, size=11, color=ui.TEXT_MUTED),
        ],
    )

    left = ft.Container(
        width=460,   # feste Breite, die Bilder rechts nehmen den Rest
        padding=20,
        content=ft.Column(
            expand=True,
            controls=[
                # Menü mittig, scrollt bei sehr kleinem Fenster statt abgeschnitten zu werden
                ft.Column(
                    expand=True,
                    spacing=26,
                    scroll=ft.ScrollMode.AUTO,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ui.title(t("menu.welcome"), ft.TextThemeStyle.HEADLINE_LARGE),
                        ft.Text(t("menu.subtitle"), text_align=ft.TextAlign.CENTER,
                                theme_style=ft.TextThemeStyle.TITLE_MEDIUM, color=ui.TEXT),
                        menu_button(t("menu.new_settings"), ft.Icons.TUNE, ui.nav(page, "/settings")),
                        menu_button(t("menu.previous_settings"), ft.Icons.REPLAY, ui.nav(page, "/game")),
                        menu_button(t("menu.random"), ft.Icons.SHUFFLE, random_quiz),
                    ],
                ),
                footer,
            ],
        ),
    )

    # Rechte Seite: festes 3x3-Raster, das immer die ganze Fläche füllt
    images = _menu_images()
    if images:
        tiles = [images[i % len(images)] for i in range(9)]
        background = ft.Column(
            expand=True, spacing=0,
            controls=[
                ft.Row(expand=True, spacing=0, controls=[
                    # cache_width: Bild wird verkleinert dekodiert -> weniger Speicher, bleibt im Bild-Cache
                    ft.Container(expand=True, clip_behavior=ft.ClipBehavior.HARD_EDGE,
                                 content=ft.Image(src=src, fit=ft.BoxFit.COVER, expand=True, width=float("inf"),
                                                  height=float("inf"), cache_width=900, gapless_playback=True))
                    for src in tiles[r * 3:(r + 1) * 3]
                ])
                for r in range(3)
            ],
        )
    else:
        background = ft.Container(expand=True, bgcolor=ui.BG_LIGHT)

    overlay = ft.Text("SOUND\nBIRD\nQUIZ", size=130, weight=ft.FontWeight.BOLD,
                      text_align=ft.TextAlign.CENTER,
                      # auf Fotos weiß, ohne Bilder in der Schriftfarbe des Farbschemas
                      color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE) if images else
                      ft.Colors.with_opacity(0.25, ui.TEXT))

    def resize_overlay(e):
        # Schrift wächst und schrumpft mit dem Bildbereich
        overlay.size = max(24, min(e.width / 5.5, e.height / 5))
        overlay.update()

    right = ft.Container(
        expand=True,
        on_size_change=resize_overlay,
        size_change_interval=0,   # jede Größenänderung melden, sonst geht die letzte evtl. verloren
        content=ft.Stack(
            expand=True,
            fit=ft.StackFit.EXPAND,
            controls=[background, ft.Container(alignment=ft.Alignment.CENTER, content=overlay)],
        ),
    )

    return ft.View(
        route="/",
        bgcolor=ui.BG,
        padding=0,
        controls=[ft.Row(expand=True, spacing=0, controls=[left, right])],
    )
