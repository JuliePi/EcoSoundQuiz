"""Eco Sound Quiz – Start mit:  python main.py   (oder: flet run main.py)"""
import flet as ft

from ecosoundquiz.app import main
from ecosoundquiz.config import ASSETS_DIR

if __name__ == "__main__":
    from ecosoundquiz import flet_client
    flet_client.prepare()        # erster Start: Flet-Fenster herunterladen/entpacken, mit Wiederholung
    ft.run(main, assets_dir=str(ASSETS_DIR))
