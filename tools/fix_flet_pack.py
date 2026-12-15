"""Behebt bekannte Fehler in flet-cli 1.1.2 vor dem Aufruf von flet pack.

Windows: flet pack bricht ab mit
    ValueError: binary mode doesn't take an encoding argument
weil eine Datei binär UND mit encoding geöffnet wird. Dieses Skript entfernt
das überflüssige encoding.

macOS: flet pack signiert den mitgelieferten Flet-Client neu und verliert dabei
dessen Berechtigungen (Netzwerk, Ton). Ohne sie kann das gepackte Quiz keine
Aufnahmen laden. Dieses Skript lässt die Berechtigungen beim Signieren stehen.

Mehrfach ausführen schadet nicht. Auf dem jeweils anderen System passiert nichts.
"""
import sys
from pathlib import Path

import flet_cli


def _cli_file(*parts: str) -> Path:
    # flet_cli ist ein Namespace-Paket (ohne __init__.py), daher __path__ statt __file__
    return Path(list(flet_cli.__path__)[0]).joinpath(*parts)


def fix_windows() -> None:
    path = _cli_file("__pyinstaller", "win_utils.py")
    if not path.is_file():
        print("flet-cli Windows-Datei nicht gefunden, nichts zu tun:", path)
        return
    text = path.read_text(encoding="utf-8")
    broken = 'open(exe_path, "ab", encoding="utf-8")'
    if broken in text:
        path.write_text(text.replace(broken, 'open(exe_path, "ab")'), encoding="utf-8")
        print("flet-cli repariert:", path)
    else:
        print("flet-cli ist bereits in Ordnung:", path)


def fix_macos() -> None:
    path = _cli_file("__pyinstaller", "macos_utils.py")
    if not path.is_file():
        print("flet-cli macOS-Datei nicht gefunden, nichts zu tun:", path)
        return
    text = path.read_text(encoding="utf-8")
    broken = '"--deep",\n        app_path,'
    fixed = '"--deep",\n        "--preserve-metadata=entitlements",\n        app_path,'
    if broken in text and "--preserve-metadata=entitlements" not in text:
        path.write_text(text.replace(broken, fixed, 1), encoding="utf-8")
        print("flet-cli repariert:", path)
    else:
        print("flet-cli ist bereits in Ordnung:", path)


def main() -> None:
    if sys.platform == "win32":
        fix_windows()
    elif sys.platform == "darwin":
        fix_macos()
    else:
        print("Kein flet-cli-Patch für dieses System.")


if __name__ == "__main__":
    main()
