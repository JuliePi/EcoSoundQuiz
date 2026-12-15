# Sound-BirdQuiz 3.12: Technische Notizen und Änderungen (für Entwickler)

## Ordnerstruktur

```
Vogelquiz/
├── main.py                    ← starten: python main.py
├── requirements.txt           ← alle Pakete mit festen Flet-Versionen
├── README.md
│
├── assets/                    ← alles, was die Oberfläche direkt anzeigt
│   ├── images/
│   │   └── menu/              ← HIER deine Startmenü-Bilder rein (puffin.jpg, vogel3.jpg …)
│   │   └── results/level_1 … level_5/  ← GIFs für die Ergebnisseite (z.B. gull.gif, flamingos.gif)
│   └── sounds/                ← Platz für eigene Sounds (z.B. richtig/falsch-Effekte)
│
├── data/
│   ├── Europ_Species_4.csv    ← HIER deine Artenliste rein (Spalten: Deutsch, Wissenschaftlich, Englisch,
│   │                            Italienisch, Spanisch, Französisch, Portugiesisch)
│   ├── species_lists.json     ← Habitat-/Artengruppen-Listen (früher fest im Code)
│   └── user/                  ← legt das Programm selbst an
│       ├── settings.json      ← letzte Quiz-Einstellungen
│       ├── game_results.db    ← alle Ergebnisse (SQLite)
│       └── config.json        ← dein Xeno-Canto API-Key
│
├── cache/                     ← legt das Programm selbst an, darf jederzeit gelöscht werden
│   ├── bird_images/<art>/     ← Wikipedia-Bilder + metadata.json je Art
│   └── audio/                 ← komplett geladene Aufnahmen (max. 300, ältere werden gelöscht)
│
└── vogelquiz/                 ← der Programmcode
    ├── app.py                 ← Routing zwischen den Seiten
    ├── config.py              ← alle Pfade an einer Stelle
    ├── ui.py                  ← Farben + gemeinsame Buttons (Design hier ändern)
    ├── state.py               ← Einstellungen laden/speichern
    ├── species.py             ← CSV, Namens-Übersetzung, Listen
    ├── db.py                  ← SQLite-Abfragen
    ├── xenocanto.py           ← Aufnahmen holen (API v3)
    ├── wiki_images.py         ← Vogelbilder holen
    ├── plots.py               ← Matplotlib-Grafiken
    └── views/                 ← eine Datei pro Seite
        ├── menu.py  settings.py  game.py  results.py  overall.py
```

## Einrichten (Windows)

```bat
cd Vogelquiz
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Dann:

1. `Europ_Species_4.csv` nach `data/` kopieren (eine alte `Europ_Species_3.csv` funktioniert weiterhin, die _4 wird bevorzugt).
2. Deine Menübilder nach `assets/images/menu/` kopieren. Es werden automatisch alle .jpg/.png angezeigt, Dateinamen sind egal.
3. Alte Ergebnisse übernehmen (optional): deine alte `game_results.db` nach `data/user/` kopieren, ebenso die alte `settings.json`.
4. **Xeno-Canto API-Key** holen: auf xeno-canto.org einloggen → Account → API-Key kopieren. In der App: Zahnrad unten links im Startmenü → Key eintragen → Speichern.
5. Die alten Dateien `matrix_plot.png`, `cumulative_accuracy.png` und der Ordner `bird_cache` werden nicht mehr gebraucht.

VLC muss nicht mehr installiert sein. Audio läuft jetzt über `flet-audio`.

## Neu in 3.12: Aufnahme-Einstellungen in den Grundeinstellungen

- **Mindestqualität** und **Größe von Spektrogramm/Bild** stehen jetzt in den **Grundeinstellungen** (Zahnrad im Startmenü) unter „Aufnahmen & Anzeige“ und gelten für jedes Quiz. Gespeichert wird sofort beim Auswählen (in `data/user/config.json`).
- Neu dort: **Maximale Länge der Aufnahmen** (beliebig / bis 15 s / bis 30 s / bis 1 min). Das Quiz hat schon immer die ganze Aufnahme geladen und abgespielt, und manche Xeno-Canto-Aufnahmen dauern mehrere Minuten. Kürzere Aufnahmen laden schneller. Gibt es für eine Art keine passend kurze, nimmt das Quiz eine der drei kürzesten.

## Neu in 3.11: Einstellungen für Qualität und Größe, Rekorde verwalten

- **Herkunft, Datum und Qualität** der Aufnahme stehen jetzt im **©-Tooltip** (Maus über das ©) statt als Text unter dem Spektrogramm. Wird ein Vogelbild gezeigt, steht der Bildnachweis darunter.
- **Mindestqualität der Aufnahmen** (statt des Schalters aus 3.10, seit 3.12 in den Grundeinstellungen): Alle / ab C / ab B / nur A. Gibt es für eine Art keine passende Aufnahme, nimmt das Quiz die beste vorhandene.
- **Größe von Spektrogramm/Bild:** Klein (480 × 200), Mittel (720 × 280) oder Groß (960 × 380). Die Werte stehen in `vogelquiz/views/game.py` unter `MEDIA_SIZES`.
- **Rekordlisten zeigen alle Einträge** (lange Listen scrollen). Jedes Spiel ist ein eigener Eintrag, auch wenn der Name schon vorkommt.
- **Rekorde löschen:** In „Neue Einstellungen“ unter der Rekordliste „Rekorde dieser Liste löschen“, in „Grundeinstellungen“ „Alle Rekordlisten löschen“. „Alle Ergebnisse löschen“ lässt die Rekorde stehen. Beides fragt vorher nach.

## Neu in 3.10: Fehlerliste, Rekorde, Audio-Anzeige, Herkunft

- **Überspringen** kostet im Modus „3 Leben“ kein Leben mehr und zählt auch nicht als Runde.
- **Nur gute Aufnahmen:** Schalter in „Neue Einstellungen“. Xeno-Canto bewertet Aufnahmen von A (sehr gut) bis E. Mit dem Schalter kommen nur A/B-Aufnahmen. Hat eine Art keine, nimmt das Quiz die beste vorhandene Stufe.
- **Herkunft:** Nach der Antwort steht neben dem ©, wo und wann die Aufnahme gemacht wurde und welche Qualität sie hat.
- **Audio-Anzeige:** Ein Balken mit „0:12 / 0:35“ zeigt, wie weit die Aufnahme ist.
- **Größeres Spektrogramm/Bild** (720 × 280 statt 480 × 200). Ein Klick darauf öffnet es groß, das Spektrogramm dann in der höheren Auflösung von Xeno-Canto.
- **Meine Fehlerarten:** „Liste auswählen“ → „Meine Fehlerarten“ → Top 5 oder Top 10. Lädt die Arten mit der schlechtesten Quote (mind. 3 Antworten, mind. 1 Fehler) **plus** die Art, mit der jede am häufigsten verwechselt wurde. Darunter steht eine kurze Übersicht („Singdrossel: 0 % richtig, oft verwechselt mit Buchfink“).
- **Rekordliste** (nur Modus „3 Leben“): wird automatisch pro Artenkombination geführt (Reihenfolge egal). Auf der Ergebnisseite trägst du deinen Namen ein, er wird für das nächste Mal gemerkt. In „Neue Einstellungen“ stehen unter dem Spielmodus die Top 5 der gerade eingetragenen Liste. Gezählt werden die richtigen Antworten. Löschen kannst du sie seit 3.11 separat (siehe unten).

## Neu in 3.9: mehr Tastenkürzel, Spielmodus „3 Leben“, Level-Rückmeldung

- **Tastenkürzel für beliebig viele Arten:** 1–9 und 0 für die ersten zehn Arten, danach A–Z (zusammen 36). Jeder Knopf zeigt klein seine Taste. Zusätzlich wandert mit den **Pfeiltasten** ein grüner Rahmen über die Knöpfe, **Enter** wählt die markierte Art. Das geht auch bei mehr als 36 Arten.
- **Spielmodus „3 Leben“** (unter „Neue Einstellungen“ → Spielmodus): Oben stehen drei Herzen. Jede falsche Antwort und jedes Überspringen kostet ein Herz. Nach dem dritten Fehler wird kurz die Lösung gezeigt, dann geht es automatisch zu den Ergebnissen. Dort steht auch, wie viele Runden du geschafft hast.
- **Level-Rückmeldung auf der Ergebnisseite:** Neben dem Kreis steht je nach % richtig ein kurzer Spruch und ein kleiner Text, optional mit GIF.

| Level | % richtig | Spruch |
|---|---|---|
| 1 | unter 30 | Da waren wohl deine Ohren verstopft! |
| 2 | 30–49 | Ein paar Töne sind schon angekommen. |
| 3 | 50–69 | Solide! Die Vögel werden langsam zu Bekannten. |
| 4 | 70–89 | Starke Ohren! |
| 5 | ab 90 | Du bist ein echter Vogelflüsterer! |

GIFs legst du in `assets/images/results/level_1/` bis `level_5/` (Dateiname egal, mehrere pro Ordner werden zufällig gewählt). Ist ein Ordner leer, erscheint nur der Text. Sprüche und Texte stehen in `vogelquiz/i18n.py` unter `results.level1_title` bis `results.level5_text`, die Prozentgrenzen in `vogelquiz/views/results.py` (`LEVELS`).

## Neu in 3.8: ruhigere Farben und bessere Bedienung

- Antwortknöpfe sind neutral (dunkelgrau mit Rand). Erst nach der Antwort wird die richtige Art **grün mit ✓**, eine falsche Wahl **rot mit ✗** markiert, alle anderen werden blass.
- Nur noch eine Akzentfarbe (gedecktes Waldgrün `#3F8F5A`) statt Neongrün. Alle Farben stehen zentral in `vogelquiz/ui.py`.
- Tastenkürzel im Quiz: **1–9** wählt eine Antwort (die Nummer steht klein im Knopf), **Leertaste** spielt das Audio nochmal, **Enter** geht weiter.
- Laufender Punktestand neben der Runde („3 von 4 richtig“).
- Größere Antwortknöpfe, Menüknöpfe im gleichen Stil, dünne Trennlinien in den Einstellungen.
- Ergebnisse ohne beantwortete Runde zeigen einen Hinweis statt eines roten 100-%-Kreises.
- „Call / Song / Other“ und die Unter-Soundtypen werden in der eingestellten Sprache angezeigt.
- „Alle Ergebnisse löschen“ ist rot statt grün.

## Was war kaputt und was ist geändert

| Alt (Flet 0.2x) | Neu (Flet 1.x) |
|---|---|
| `class MainMenu(ft.View)` mit `self.page = page` | Views werden von Funktionen gebaut; `page` ist jetzt schreibgeschützt |
| `page.go("/game")` | `await page.push_route("/game")` |
| `page.open(dlg)` / `page.close(dlg)` / `page.dialog` | `page.show_dialog(dlg)` / `page.pop_dialog()` |
| `page.snack_bar = …` | `page.show_dialog(ft.SnackBar(…))` |
| `page.session.set(…)` | einfaches Python-Objekt `AppState` |
| `ft.ElevatedButton(text=…)` | `ft.Button(content=…)` (gilt auch für Outlined-/TextButton) |
| `ft.ImageFit.COVER` | `ft.BoxFit.COVER` |
| `ft.alignment.center` | `ft.Alignment.CENTER` |
| `ft.border.only(… ft.border.BorderSide)` | `ft.Border.only(… ft.BorderSide)` |
| `ft.dropdown.Option` | `ft.DropdownOption` |
| `ft.Text(style="headlineLarge")` | `ft.Text(theme_style=ft.TextThemeStyle.HEADLINE_LARGE)` |
| `ft.colors.GREEN` | `ft.Colors.GREEN` |
| `ft.PieChart`, `ft.BarChart`, `ft.LineChart` | eigenes Paket: `import flet_charts as fch` |
| `bar_groups=`, `bar_rods=`, `data_points=`, `labels_size=`, `on_chart_event=` | `groups=`, `rods=`, `points=`, `label_size=`, `on_event=` |
| `label_content=` bei NavigationRail | entfernt |
| VLC (`python-vlc`) | `flet_audio.Audio` |
| eigener HTTP-Server auf Port 8000 für Bilder | `ft.Image(src=bytes)` direkt |
| Xeno-Canto API v2 | API v3 mit Key und `sp:"…"`-Suche |

Außerdem behobene Fehler aus der alten Version:

- Die Datenbank wurde in AppData angelegt, aber `game_results.db` im aktuellen Ordner gelesen. Jetzt gibt es nur noch `data/user/game_results.db`.
- Die Ergebnis-Seite stürzte ab, wenn die Session leer war.
- „Übergeordnete Einstellungen“ benutzte eine falsche Datenbank (`results.db`, Spalte `game_id`). Jetzt: API-Key, Statistik, Daten löschen.
- Wikipedia-Bilder wurden beim Spielstart synchron geladen, das Fenster fror ein. Jetzt im Hintergrund.
- Die Artensuche (`lookup_species`) lief bei jedem Aufruf über die ganze CSV. Jetzt ein Dictionary.
- Bei falscher Antwort wird jetzt zusätzlich die richtige Art grün markiert.

## Neue Listen hinzufügen

In `data/species_lists.json` einfach einen Eintrag ergänzen, das Menü baut sich automatisch:

```json
"Artengruppe": {
  "Finken": { "arten": "Buchfink, Bergfink, Grünfink, Stieglitz" }
},
"Leicht verwechselbar": {
  "Sumpf-/Weidenmeise (Call)": { "arten": "Sumpfmeise, Weidenmeise", "soundtyp": "Call" }
}
```

## Als .exe für andere Windows-Laptops

1. `Europ_Species_4.csv` liegt in `data\`, Menübilder in `assets\images\menu\`, optional ein Icon als `assets\icon.ico`.
2. `build_exe.bat` doppelklicken. Das legt eine eigene Build-Umgebung `.venv-build` an, installiert `requirements.txt` und `requirements-build.txt` (PyInstaller 6.22.3 und `flet-cli` 1.1.2) und ruft `tools\build_exe.py` auf. Das Skript behebt den bekannten Fehler in flet-cli 1.1.2 und startet `flet pack`.
3. Ergebnis: `dist\SoundBirdQuiz.exe`. Diese eine Datei kann auf jeden Windows-10/11-Laptop kopiert werden, dort ist kein Python nötig.

Dieselbe `.exe` und eine macOS-App baut GitHub unter **Actions → Release builds**, sobald ein Release veröffentlicht wird, und hängt beide an diesen Release. `flet pack` baut immer nur für das System des Runners, deshalb laufen ein Windows- und ein macOS-Job. Die Download-Links der neuesten Version bleiben gleich:

- Windows: `https://github.com/JuliePi/SoundBirdQuiz/releases/latest/download/SoundBirdQuiz.exe`
- macOS (Apple Silicon): `https://github.com/JuliePi/SoundBirdQuiz/releases/latest/download/SoundBirdQuiz-macOS.zip`

Die macOS-Datei ist ein Zip mit `SoundBirdQuiz.app`. Sie ist nicht bei Apple notarisiert; Nutzer entfernen beim ersten Start die Quarantäne (siehe README). `tools/fix_flet_pack.py` lässt auf dem Mac die Berechtigungen des Flet-Clients stehen, sonst kann das gepackte Quiz kein Netz und keinen Ton benutzen.

In der gepackten App liegen Ergebnisse, Einstellungen, API-Key und Bild-Cache im Benutzerprofil (der Programmordner ist nur temporär): unter Windows in `C:\Users\<Name>\AppData\Local\SoundBirdQuiz\`, unter macOS in `~/Library/Application Support/SoundBirdQuiz/`.
Jede Person trägt beim ersten Start ihren eigenen Xeno-Canto API-Key über das Zahnrad ein.

Hinweise:
- Die .exe ist groß (ca. 150–250 MB), weil Python, pandas, matplotlib und der Flet-Client enthalten sind. Der erste Start dauert ein paar Sekunden.
- Windows zeigt bei unsignierten Programmen „Der Computer wurde durch Windows geschützt“: auf „Weitere Informationen“ → „Trotzdem ausführen“ klicken.
- Meckert ein Virenscanner, statt einer Einzeldatei einen Ordner bauen: in `tools/build_exe.py` beim `flet pack`-Aufruf `--onedir` ergänzen und dann den ganzen Ordner `dist\SoundBirdQuiz\` weitergeben.
- Offizielle Alternative mit Installer-Ordner: `flet build windows` (braucht Visual Studio 2022 mit „Desktopentwicklung mit C++“; Einstellungen stehen in `pyproject.toml`).

## Sprache

In den Grundeinstellungen (Zahnrad im Startmenü) stellst du ein:
- **Sprache des Spiels:** Deutsch, English, Italiano, Español, Français oder Português. Alle Texte der Oberfläche wechseln sofort.
- **Artnamen anzeigen:** in der Spielsprache (passende Spalte der CSV) oder wissenschaftlich.

Arten eintippen kannst du in jeder Sprache der CSV, gemischt ist auch erlaubt (z.B. `Amsel, Merle noir, Parus major`).

| Spielsprache | CSV-Spalte |
|---|---|
| Deutsch | `Deutsch` |
| English | `Englisch` |
| Italiano | `Italienisch` |
| Español | `Spanisch` |
| Français | `Französisch` |
| Português | `Portugiesisch` |

Fehlt eine Spalte (z.B. mit der alten `Europ_Species_3.csv`), werden die englischen Namen gezeigt.

Die Texte stehen in `vogelquiz/i18n.py`. Für eine weitere Sprache:
1. in `LANGUAGES` einen Eintrag ergänzen (z.B. `"nl": "Nederlands"`),
2. in `TEXTS` einen Block mit denselben Schlüsseln anlegen (fehlende Texte fallen auf Deutsch zurück),
3. in `vogelquiz/species.py` bei `LANGUAGE_COLUMNS` den Spaltennamen eintragen (z.B. `"nl": ("Niederländisch",)`),
4. in `data/species_lists.json` optional `name_nl` für die Listennamen ergänzen.

## Audio bricht nach ~1 Sekunde ab

Früher wurde die Aufnahme direkt von xeno-canto gestreamt. Liefert der Server zu langsam nach
(xeno-canto ist oft überlastet), hört der Windows-Player einfach auf. Jetzt wird jede Aufnahme erst
komplett heruntergeladen und dann abgespielt (Cache in `cache/audio/`). Klappt der Download nicht,
wird wie früher gestreamt. Manche Aufnahmen sind außerdem nach dem ersten Ruf wirklich sehr leise,
das sieht man dann nur als blassen Streifen im Spektrogramm.
