"""Einstiegspunkt der Oberfläche: Routing zwischen den Seiten."""
import flet as ft

from . import db, ui
from .i18n import get_language, get_name_mode
from .state import AppState
from .views.game import GameView
from .views.menu import build_menu
from .views.overall import build_overall
from .views.results import build_results
from .views.settings import build_settings


def main(page: ft.Page):
    page.title = ui.APP_NAME
    ui.apply_theme()                 # hell oder dunkel, aus den Grundeinstellungen
    page.bgcolor = ui.BG
    page.theme_mode = ui.theme_mode()
    page.theme = ft.Theme(color_scheme_seed=ui.THEMES["light"]["ACCENT"])
    page.dark_theme = ui.dark_theme()
    # Mindestgröße: kleiner lässt sich das Fenster nicht ziehen, damit nichts verschwindet
    page.window.min_width = 1000
    page.window.min_height = 680
    if (page.window.width or 0) < 1000 or (page.window.height or 0) < 680:
        page.window.width, page.window.height = 1280, 800

    db.init_db()
    state = AppState()

    def route_change(e=None):
        # Laufendes Spiel verlassen -> Audio stoppen
        if state.current_game is not None and page.route != "/game":
            page.run_task(state.current_game.stop)
            state.current_game = None
        # Ergebnisseite verlassen -> dort laufende Aufnahme stoppen
        if state.extra.get("player") is not None:
            page.run_task(state.extra.pop("player").stop)

        # Das Startmenü bleibt immer als unterste Seite liegen und wird nur neu gebaut, wenn sich Sprache
        # oder Farbschema ändern. So müssen die Menübilder nicht bei jeder Rückkehr neu geladen werden.
        menu_key = (get_language(), get_name_mode(), ui.THEME)
        if state.extra.get("menu_key") != menu_key:
            state.extra["menu_key"], state.extra["menu_view"] = menu_key, build_menu(page)
        page.views.clear()
        page.views.append(state.extra["menu_view"])
        if page.route == "/settings":
            page.views.append(build_settings(page))
        elif page.route == "/game":
            game = GameView(page, state)
            state.current_game = game
            page.views.append(game.view)
        elif page.route == "/results":
            page.views.append(build_results(page, state))
        elif page.route == "/overall_setting":
            page.views.append(build_overall(page, refresh=route_change))
        page.update()

        if page.route == "/game":
            page.run_task(state.current_game.start)

    page.on_route_change = route_change
    route_change()
