"""Baut das Quiz mit flet pack (PyInstaller) für das System, auf dem es läuft.

Unter Windows entsteht dist/SoundBirdQuiz.exe, unter macOS dist/SoundBirdQuiz.app.
Voraussetzung: requirements.txt und requirements-build.txt sind installiert.
build_exe.bat richtet dafür unter Windows die Umgebung .venv-build ein.
Die GitHub-Action „Release builds“ ruft dieses Skript auf einem Windows-
und einem macOS-Runner auf. flet pack kann nicht für ein anderes System bauen.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _quoted(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def project_meta() -> dict[str, str]:
    """version, product, company und copyright aus pyproject.toml."""
    meta = {
        "version": "3.12.0",
        "product": "Sound-BirdQuiz",
        "company": "L. Griem & J. Pieper",
        "copyright": "© 2025 Sound-BirdQuiz",
        "description": "Vogelstimmen-Quiz",
    }
    section = ""
    wanted = {
        ("project", "version"): "version",
        ("project", "description"): "description",
        ("tool.flet", "product"): "product",
        ("tool.flet", "company"): "company",
        ("tool.flet", "copyright"): "copyright",
    }
    for raw in (ROOT / "pyproject.toml").read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            continue
        if "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        dest = wanted.get((section, key))
        if dest:
            meta[dest] = _quoted(value)
    return meta


def species_csv() -> Path:
    """Neueste Artenliste: Europ_Species_4.csv vor Europ_Species_3.csv."""
    data = ROOT / "data"
    for name in ("Europ_Species_4.csv", "Europ_Species_3.csv"):
        path = data / name
        if path.is_file():
            return path
    raise SystemExit(
        "FEHLER: data/Europ_Species_4.csv fehlt. Bitte zuerst dorthin kopieren."
    )


def flet_command() -> str:
    scripts = Path(sys.executable).parent
    for name in ("flet.exe", "flet"):
        candidate = scripts / name
        if candidate.is_file():
            return str(candidate)
    found = shutil.which("flet")
    if found:
        return found
    raise SystemExit(
        "FEHLER: Der Befehl flet wurde nicht gefunden.\n"
        "Bitte requirements-build.txt installieren (darin steht flet-cli)."
    )


def run(cmd: list[str]) -> None:
    try:
        subprocess.run(cmd, cwd=ROOT, check=True)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode) from None


def main() -> None:
    if sys.platform not in ("win32", "darwin"):
        raise SystemExit(
            "flet pack baut nur für das System, auf dem es läuft:\n"
            "Windows ergibt SoundBirdQuiz.exe, macOS ergibt SoundBirdQuiz.app.\n"
            "Auf GitHub: Actions → Release builds."
        )

    lists = ROOT / "data" / "species_lists.json"
    if not lists.is_file():
        raise SystemExit(f"FEHLER: {lists.relative_to(ROOT)} fehlt.")
    csv = species_csv()
    meta = project_meta()

    run([sys.executable, str(ROOT / "tools" / "fix_flet_pack.py")])

    cmd = [
        flet_command(),
        "pack",
        "main.py",
        "--name",
        "SoundBirdQuiz",
        "--product-name",
        meta["product"],
        "--product-version",
        meta["version"],
        "--copyright",
        meta["copyright"],
    ]
    if sys.platform == "win32":
        icon = ROOT / "assets" / "icon.ico"
        if icon.is_file():
            cmd.extend(["--icon", "assets/icon.ico"])
        cmd.extend([
            "--file-version",
            meta["version"],
            "--file-description",
            meta["description"],
            "--company-name",
            meta["company"],
        ])
    else:
        icon = ROOT / "assets" / "icon.icns"
        if icon.is_file():
            cmd.extend(["--icon", "assets/icon.icns"])
        cmd.extend(["--bundle-id", "org.soundbirdquiz.app"])
    cmd.extend([
        "--add-data",
        "assets:assets",
        "--add-data",
        f"{csv.relative_to(ROOT).as_posix()}:data",
        "--add-data",
        "data/species_lists.json:data",
        "--yes",
    ])

    print("Running:", subprocess.list2cmdline(cmd))
    run(cmd)

    if sys.platform == "win32":
        built = ROOT / "dist" / "SoundBirdQuiz.exe"
        missing = "FEHLER: dist/SoundBirdQuiz.exe wurde nicht erzeugt."
    else:
        built = ROOT / "dist" / "SoundBirdQuiz.app"
        missing = "FEHLER: dist/SoundBirdQuiz.app wurde nicht erzeugt."
    if not built.exists():
        raise SystemExit(missing)
    size = built.stat().st_size if built.is_file() else sum(
        path.stat().st_size for path in built.rglob("*") if path.is_file()
    )
    print(f"Fertig: {built} ({size / (1024 * 1024):.1f} MB)")


if __name__ == "__main__":
    main()
