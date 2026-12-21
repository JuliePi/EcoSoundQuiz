# EcoSoundQuiz 1.0.0: Technische Notizen und Änderungen (für Entwickler)

## Ordnerstruktur

```
EcoSoundQuiz/
├── main.py                    ← starten: python main.py
├── requirements.txt           ← alle Pakete mit festen Flet-Versionen
├── README.md
│
├── assets/                    ← alles, was die Oberfläche direkt anzeigt
│   └── images/
│       ├── logo/              ← Logo für helle und dunkle Oberfläche (aus assets/logo_rm.png mit tools/make_logos.py)
│       ├── menu/              ← HIER deine Startmenü-Bilder rein (puffin.jpg, vogel3.jpg …)
│       └── results/level_1 … level_5/  ← GIFs für die Ergebnisseite (z.B. gull.gif, flamingos.gif)
│
├── data/
│   ├── Europ_Species_4.csv    ← HIER deine Artenliste rein (Spalten: Deutsch, Wissenschaftlich, Englisch,
│   │                            Italienisch, Spanisch, Französisch, Portugiesisch, Gruppe, Kontinente)
│   ├── species_lists.json     ← Habitat-/Artengruppen-Listen für Europa (früher fest im Code)
│   ├── species_lists_north_america.json  ← dasselbe für Nordamerika
│   ├── species_lists_south_america.json  ← dasselbe für Südamerika
│   ├── species_notes.json     ← mitgelieferte Notizen je Art (Merksprüche, Hinweise)
│   └── user/                  ← legt das Programm selbst an
│       ├── settings.json      ← letzte Quiz-Einstellungen
│       ├── game_results.db    ← alle Ergebnisse (SQLite)
│       ├── species_notes.json ← eigene Notizen (gehen vor die mitgelieferten)
│       ├── custom_lists.json  ← eigene Artenlisten (ab der ersten eigenen Liste)
│       └── config.json        ← dein Xeno-Canto API-Key
│
├── cache/                     ← legt das Programm selbst an, darf jederzeit gelöscht werden
│   ├── bird_images/<art>/     ← Wikipedia-Bilder + metadata.json je Art
│   └── audio/                 ← komplett geladene Aufnahmen (max. 300, ältere werden gelöscht)
│
└── ecosoundquiz/                 ← der Programmcode
    ├── app.py                 ← Routing zwischen den Seiten
    ├── config.py              ← alle Pfade an einer Stelle
    ├── ui.py                  ← Farben + gemeinsame Buttons (Design hier ändern)
    ├── state.py               ← Einstellungen laden/speichern
    ├── species.py             ← CSV, Namens-Übersetzung, Listen
    ├── db.py                  ← SQLite-Abfragen
    ├── xenocanto.py           ← Aufnahmen holen (API v3)
    ├── wiki_images.py         ← Tierbilder holen
    ├── notes.py               ← Notizen je Art (mitgeliefert + eigene)
    ├── ramp.py                ← Spielmodus „Schwierigkeit steigern“: Reihenfolge der Arten
    ├── plots.py               ← Matplotlib-Grafiken
    └── views/                 ← eine Datei pro Seite
        ├── menu.py  settings.py  game.py  results.py  mixups.py  overall.py
```

## Einrichten (Windows)

```bat
cd EcoSoundQuiz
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

## Schwierigkeit steigern

- **Spielmodus „Schwierigkeit steigern“** (`game_mode = "ramp"`): Start mit 2 Arten (`RAMP_START` in `game.py`),
  nach 5 richtigen Antworten hintereinander (`RAMP_STREAK`) kommt die nächste dazu. Ein Fehler setzt die Serie auf 0,
  Überspringen ändert nichts. Oben stehen „3 von 36 Arten“ und 5 Punkte für die Serie. Keine Leben, endlos;
  höchstens 36 Arten, weil es nur so viele Tasten gibt (1–9, 0, A–Z).
- **Reihenfolge der Arten** (`ecosoundquiz/ramp.py`, `species_order`): erst die ausgewählten bzw. eingetippten Arten,
  in jedem Spiel neu gemischt (aus dem Seed, gleicher Seed = gleiche Reihenfolge). Dann Arten aus Listen der Region, die Arten mit den bisherigen
  teilen (Arten aus mehreren solchen Listen und häufige zuerst), dann deren Nachbarlisten usw. Reicht das nicht:
  übrige Arten derselben Tiergruppe aus allen Listen der Region, zuletzt die häufigsten Arten der Tiergruppe auf dem
  Kontinent der Auswahl. Stammt die Auswahl von einem anderen Kontinent als der Region, kommen dort Arten zuerst, die
  es in der Region nicht gibt.
- **Neue Art:** Die nächste Aufnahme ist immer die neue Art (`_load_recording(force=...)`, die schon vorgeladene
  Aufnahme wird verworfen). Ihr Knopf ist grün umrandet, ihr Name steht da („Neu dabei: …“), diese Runde zählt nicht
  für die Serie. „Weiter“ geht dabei sofort, auch ohne Antwort (dann wird nichts gespeichert). Gespeicherte Seed-Runden werden nur genutzt, wenn ihre Art gerade dabei ist.
- **Ergebnisseite:** „Du bist bis N Arten gekommen.“ neben der Level-Rückmeldung; Verwechslungen und Artenzahl
  beziehen sich auf alle dazugekommenen Arten (`state.extra["ramp"]`).

## Mehrere gleichzeitig, eigene Listen, Arten anzeigen, Seeds

- **Spielmodus „Mehrere gleichzeitig“** (`game_mode = "mix"`): pro Runde werden 2–5 Arten aus der Liste ausgelost
  (oder zufällig 1–5, dann bleibt die Anzahl geheim) und ihre Aufnahmen laufen überlagert. Optional startet jede
  Aufnahme 0–3 s versetzt (`MIX_MAX_OFFSET` in `views/game.py`). Die Antwortknöpfe sind Ankreuzfelder,
  „Auswahl prüfen“ (oder Enter) wertet aus: grün = erkannt, gelb mit Ohr = übersehen, rot = falsch angekreuzt.
  In der Datenbank steht pro gehörter Art eine Zeile (erkannt oder übersehen, dann ist `selected_species` leer).
  Falsch angekreuzte Arten stehen in der neuen Tabelle `false_alarms`. Statistik, Fehlerarten und Ergebnisseite
  kommen damit klar (Übersehen zählt nicht als Verwechslung in der Matrix). Spektrogramm/Bild gibt es in diesem
  Modus nicht. Der ©-Tooltip zeigt beim Hören die Angaben aller Aufnahmen ohne Artnamen, nach dem Auflösen mit.
- **Arten anzeigen:** Knopf neben „Liste auswählen“ (und bei den eigenen Listen). Zeigt alle Arten der CSV mit
  Suche in allen Sprachen und Filtern für Tiergruppe und Kontinent, ein Klick hängt die Art an das Feld an.
  Code: `views/species_picker.py`.
- **Hinweis bei wenigen Aufnahmen:** Startet man ein Quiz aus „Neue Einstellungen“ mit Arten unter 10 Aufnahmen (Spalte
  `Aufnahmen` der CSV, Grenze `FEW_RECORDINGS` in `views/settings.py`), werden sie vor dem Start aufgelistet.
- **Artenlisten bearbeiten** in den Grundeinstellungen: alle Ordner („Habitate“, „Leicht verwechselbar“ …) und Listen
  lassen sich ändern, löschen und neu anlegen, Listen auch in einen anderen Ordner verschieben. Code:
  `views/list_editor.py`, Speichern in `species.py`. Gespeichert werden die wissenschaftlichen Namen, so funktionieren
  die Listen in jeder Sprache. „Eigene Listen“ liegen in `data/user/custom_lists.json`, geänderte Standardlisten in
  `data/user/species_lists.json` (ersetzt dann `data/species_lists.json`). Wer Standardlisten geändert hat, bekommt
  neue Listen aus einem Update über „Standardlisten wiederherstellen“; Selbstangelegtes bleibt dabei erhalten.
- **Seed:** jedes Spiel hat einen Seed (6 Ziffern, oben im Quiz, mit Kopierknopf). Aus Seed + Rundennummer wird
  ausgelost, welche Art(en) und welche Aufnahme kommen (`ecosoundquiz/seeds.py`). Zusätzlich merkt sich das Quiz in
  `data/user/seeds.json`, welche Aufnahme (Xeno-Canto-Nummer) in welcher Runde lief. Mit denselben Einstellungen
  kommen beim Wiederholen genau diese Aufnahmen, auch wenn auf Xeno-Canto inzwischen neue dazugekommen sind.
  Seed eintragen: „Neue Einstellungen“ → „Seed“ (Uhr-Symbol = zuletzt gespielte Seeds, „Einstellungen dieses
  Seeds übernehmen“ setzt Arten, Soundtyp und Modus wie damals). „Runde wiederholen“ auf der Ergebnisseite nimmt
  dagegen einen neuen Seed: gleiche Arten und Einstellungen, andere Aufnahmen. „Arten ändern“ öffnet die
  Spieleinstellungen.
  Ein fremder Seed (z.B. von Freunden) funktioniert auch, solange Artenliste und Einstellungen gleich sind.
- **Neues Design (Stil wie shadcn/ui):** ruhigere, fast neutrale Grautöne, Karten mit dünnem Rand (`ui.card`,
  `ui.badge`, `ui.stat_tile` in `ui.py`). Die **Ergebnisseite** hat jetzt einen Kopf mit Etiketten (Modus, Artenzahl,
  Seed), vier Kennzahl-Kacheln, Reiter als „Segmented Control“ statt der Seitenleiste, pro Art einen
  Balken (schwierigste zuerst) statt des Säulendiagramms. Die Übersicht zeigt die Level-Rückmeldung, bei
  „3 Leben“ rechts daneben die geschafften Runden und die Rekordliste. Im Reiter „Verwechslungen“ stehen
  links die Matrix und rechts die bis zu 5 häufigsten Verwechslungen (`views/mixups.py`): beide Arten lassen sich
  anhören und ihre Notizen bearbeiten. Für die gehörte Art läuft genau die verwechselte Aufnahme (`GameView` merkt sie
  in `state.extra["played"]`), für die andere eine aus der Runde oder, wenn sie nicht vorkam, eine neue zum Vergleich.
- **Art-Verlauf:** Auswahlliste mit Tippfilter, sie enthält nur Arten mit mindestens 5 Aufnahmen in einer Session.
- **Arten-Feld startet leer:** Nach dem Programmstart steht in „Neue Einstellungen“ keine Art. Sobald gespielt wurde,
  ist das letzte Quiz vorausgefüllt. „Quiz mit vorherigen Einstellungen“ merkt sich die Arten weiterhin.
- **Kopfzeile:** Alle Seiten außer dem Startmenü nutzen `ui.header`: Logo und Name (`ui.APP_NAME`,
  Klick führt ins Startmenü) und „Menü“ links, der Seed in der Mitte, weitere Knöpfe rechts. Hintergrund: `ui.PANEL`.
- **Feste Kopfzeile:** Im Quiz, auf der Ergebnisseite und in den Grundeinstellungen scrollt nur der Inhalt darunter.
- **Notizen je Art:** `ecosoundquiz/notes.py`. Mitgeliefert in `data/species_notes.json` (Schlüssel: Artname in
  einer Sprache der CSV oder wissenschaftlich), eigene in `data/user/species_notes.json`; die eigene gilt, ein leerer
  Text dort löscht eine mitgelieferte. Im Quiz ist die Glühbirne immer da (sonst verriete sie, ob es eine Notiz gibt)
  und zeigt die Notiz ohne Artnamen oder eine Aufforderung, selbst eine zu schreiben. Der Stift erscheint erst nach dem
  Auflösen, weil das Fenster den Namen zeigt; bei „Mehrere gleichzeitig“ zeigt die Glühbirne vorher nur einen Hinweis.
  Bearbeiten auch in den Grundeinstellungen (`views/notes_editor.py`). Glühbirne und Stift sind im Quiz standardmäßig
  aus und lassen sich dort einschalten (`show_notes` in `config.json`, Standard in `get_show_notes` in `config.py`).
- **Ladeanzeigen:** Großer Ladekreis = die nächste Aufnahme ist noch nicht da. Kleiner Kreis im Bildfeld = Sonogramm
  oder Tierbild lädt noch, kleiner Kreis neben dem Balken (statt der Zeit) = der Player lädt den Ton noch. Klappt das
  Tierbild nicht und ist sonst nichts im Bildfeld, steht dort „Bild konnte nicht geladen werden“.
- **Tierbilder:** Beim Start lädt `cache_bird_images` die Bilder aller Arten nacheinander vor. Wird ein Bild nach der
  Antwort gebraucht und ist noch nicht da, lädt `cache_bird_image(..., urgent=True)` es sofort; das Vorabladen wartet
  so lange. Gescheiterte Bilder versucht nur so eine gezielte Anfrage erneut.
- **Antwortknöpfe gleich breit:** Haken und Kreuz stehen nach der Antwort in einem festen Platz vor dem Namen (dort
  steht vorher die Tastenzahl, bei „Mehrere gleichzeitig“ das Kästchen). So wird kein Knopf breiter und die Reihen
  springen nicht um.
- **Pfeiltasten entfernt:** Im Quiz gibt es keine Auswahl per Pfeiltaste mehr. Die Knöpfe oben im Quiz
  (`ui.flat_button`, `ui.header(focusable=False)`) können keinen Tastatur-Fokus bekommen, damit Enter nicht
  versehentlich „Menü“ oder „Beenden“ auslöst.
- **Startmenü bleibt geladen:** `app.py` lässt das Startmenü als unterste Seite liegen und baut es nur bei Wechsel von
  Sprache oder Farbschema neu. Die Menübilder werden außerdem verkleinert dekodiert (`cache_width=900`). Dadurch
  laden sie bei der Rückkehr ins Menü nicht jedes Mal neu.
- **Farbschema** steht in den Grundeinstellungen bei der Sprache („Sprache & Farbschema“).
- **Dunkles Farbschema** ist ein helles Moosgrau statt fast Schwarz (`THEMES["dark"]` in `ui.py`). `ui.dark_theme()`
  gibt dieselben Farben an die Fenster und Menüs von Flet weiter.
- **„Arten anzeigen“** ist dasselbe Bauteil wie „Liste auswählen“ (`ui.menu_button`), damit beide gleich aussehen.
- **Ergebnis-Reiter in zwei Gruppen:** „Diese Runde“ (Übersicht, Pro Art, Verwechslungen) und „Gesamt“ (Top 3,
  Analyse, Art-Verlauf, Tagesleistung). **Top 3** zeigt über alle Runden: am häufigsten gehört, am besten und am
  schlechtesten erkannt. Für beste/schlechteste zählen nur Arten mit mindestens 5 Antworten (`TOP3_MIN_COUNT`
  in `views/results.py`).
- **Scrollleisten** in „Neue Einstellungen“ und „Grundeinstellungen“ sind immer sichtbar (`ScrollMode.ALWAYS`).
- **Erster Start auf Englisch:** Bei einer ganz neuen Installation startet das Quiz auf Englisch (wird sofort in
  `config.json` gespeichert). Danach gilt die Sprache aus den Grundeinstellungen, auch nach Neustart. Bestehende
  Installationen ohne gespeicherte Sprache bleiben auf Deutsch (`_first_language` in `i18n.py`).
- **Hell/Dunkel:** über Sonne/Mond ganz rechts in der Kopfzeile (`ui.theme_button`) oder in den Grundeinstellungen
  unter „Sprache & Farbschema“. Die offene Seite wird dabei umgefärbt statt neu gebaut (`ui.recolor`), damit laufende
  Runde und Eingaben bleiben. Das klappt, weil `ui.BG`, `ui.TEXT` … ihren Namen kennen (`ui.Themed`). Für
  durchscheinende Farben deshalb `ui.with_opacity` statt `ft.Colors.with_opacity` nehmen; fertige Bilder wie die Matrix
  zeichnet `_themed_image` in `views/results.py` neu. Beide Farbsets stehen in `ecosoundquiz/ui.py` (`THEMES`). Seiten lesen Farben immer als `ui.BG`, `ui.TEXT` …, deshalb keine Farben als
  Modul-Konstanten in anderen Dateien ablegen. Schrift auf Grün/Rot ist immer `ui.ON_COLOR` (weiß).
- **Hinweise:** Vor dem Start im Modus „Mehrere gleichzeitig“ erklärt ein Fenster, dass in den Aufnahmen auch Arten im
  Hintergrund zu hören sein können (mit „Nicht mehr anzeigen“, gespeichert als `hide_mix_hint` in `config.json`).
  Beim Einschalten von „Bilder anzeigen“ kommt ein Hinweis, dass die Bilder von Wikimedia Commons stammen und nicht
  immer das richtige Tier zeigen.
- **Seed-Feld** in „Neue Einstellungen“ ist beim Öffnen immer leer (= neue zufällige Runde). Alte Seeds holst du
  über das Uhr-Symbol daneben zurück.
- **Neue Standardwerte:** Mindestqualität „ab B“ und maximale Länge „bis 2 Minuten“ (`DEFAULT_MIN_QUALITY`,
  `DEFAULT_MAX_LENGTH` in `config.py`). Wer in den Grundeinstellungen schon etwas gewählt hat, behält das.

## Aufnahme-Einstellungen in den Grundeinstellungen

- **Mindestqualität** und **Größe von Spektrogramm/Bild** stehen jetzt in den **Grundeinstellungen** (Zahnrad im Startmenü) unter „Aufnahmen & Anzeige“ und gelten für jedes Quiz. Gespeichert wird sofort beim Auswählen (in `data/user/config.json`).
- Neu dort: **Maximale Länge der Aufnahmen** (beliebig / bis 15 s / bis 30 s / bis 1 min). Das Quiz hat schon immer die ganze Aufnahme geladen und abgespielt, und manche Xeno-Canto-Aufnahmen dauern mehrere Minuten. Kürzere Aufnahmen laden schneller. Gibt es für eine Art keine passend kurze, nimmt das Quiz eine der drei kürzesten.

## Einstellungen für Qualität und Größe, Rekorde verwalten

- **Herkunft, Datum und Qualität** der Aufnahme stehen jetzt im **©-Tooltip** (Maus über das ©) statt als Text unter dem Spektrogramm. Wird ein Tierbild gezeigt, steht der Bildnachweis darunter.
- **Mindestqualität der Aufnahmen** (in den Grundeinstellungen, ersetzt den früheren Schalter „Nur gute Aufnahmen“): Alle / ab C / ab B / nur A. Gibt es für eine Art keine passende Aufnahme, nimmt das Quiz die beste vorhandene.
- **Größe von Spektrogramm/Bild:** Klein (480 × 200), Mittel (720 × 280) oder Groß (960 × 380). Die Werte stehen in `ecosoundquiz/views/game.py` unter `MEDIA_SIZES`.
- **Rekordlisten zeigen alle Einträge** (lange Listen scrollen). Jedes Spiel ist ein eigener Eintrag, auch wenn der Name schon vorkommt.
- **Rekorde löschen:** In „Neue Einstellungen“ unter der Rekordliste „Rekorde dieser Liste löschen“, in „Grundeinstellungen“ „Alle Rekordlisten löschen“. „Alle Ergebnisse löschen“ lässt die Rekorde stehen. Beides fragt vorher nach.

## Fehlerliste, Rekorde, Audio-Anzeige, Herkunft

- **Überspringen** kostet im Modus „3 Leben“ kein Leben mehr und zählt auch nicht als Runde.
- **Nur gute Aufnahmen:** Schalter in „Neue Einstellungen“. Xeno-Canto bewertet Aufnahmen von A (sehr gut) bis E. Mit dem Schalter kommen nur A/B-Aufnahmen. Hat eine Art keine, nimmt das Quiz die beste vorhandene Stufe.
- **Herkunft:** Nach der Antwort steht neben dem ©, wo und wann die Aufnahme gemacht wurde und welche Qualität sie hat.
- **Audio-Anzeige:** Ein Balken mit „0:12 / 0:35“ zeigt, wie weit die Aufnahme ist.
- **Größeres Spektrogramm/Bild** (720 × 280 statt 480 × 200). Ein Klick darauf öffnet es groß, das Spektrogramm dann in der höheren Auflösung von Xeno-Canto.
- **Meine Fehlerarten:** „Liste auswählen“ → „Meine Fehlerarten“ → Top 5 oder Top 10. Lädt die Arten mit der schlechtesten Quote (mind. 3 Antworten, mind. 1 Fehler) **plus** die Art, mit der jede am häufigsten verwechselt wurde. Darunter steht eine kurze Übersicht („Singdrossel: 0 % richtig, oft verwechselt mit Buchfink“).
- **Rekordliste** (nur Modus „3 Leben“): wird automatisch pro Artenkombination geführt (Reihenfolge egal). Auf der Ergebnisseite trägst du deinen Namen ein, er wird für das nächste Mal gemerkt. In „Neue Einstellungen“ stehen unter dem Spielmodus die Top 5 der gerade eingetragenen Liste. Gezählt werden die richtigen Antworten. Löschen kannst du sie separat (siehe oben).

## Mehr Tastenkürzel, Spielmodus „3 Leben“, Level-Rückmeldung

- **Tastenkürzel für beliebig viele Arten:** 1–9 und 0 für die ersten zehn Arten, danach A–Z (zusammen 36). Jeder Knopf zeigt klein seine Taste. (Die Auswahl per Pfeiltasten gibt es nicht mehr.)
- **Spielmodus „3 Leben“** (unter „Neue Einstellungen“ → Spielmodus): Oben stehen drei Herzen. Jede falsche Antwort und jedes Überspringen kostet ein Herz. Nach dem dritten Fehler wird kurz die Lösung gezeigt, dann geht es automatisch zu den Ergebnissen. Dort steht auch, wie viele Runden du geschafft hast.
- **Level-Rückmeldung auf der Ergebnisseite:** Neben dem Kreis steht je nach % richtig ein kurzer Spruch und ein kleiner Text, optional mit GIF.

| Level | % richtig | Spruch |
|---|---|---|
| 1 | unter 30 | Da waren wohl deine Ohren verstopft! |
| 2 | 30–49 | Ein paar Töne sind schon angekommen. |
| 3 | 50–69 | Solide! Die Arten werden langsam zu Bekannten. |
| 4 | 70–89 | Starke Ohren! |
| 5 | ab 90 | Du kennst dich richtig gut mit Arten aus! |

GIFs legst du in `assets/images/results/level_1/` bis `level_5/` (Dateiname egal, mehrere pro Ordner werden zufällig gewählt). Ist ein Ordner leer, erscheint nur der Text. Sprüche und Texte stehen in `ecosoundquiz/i18n.py` unter `results.level1_title` bis `results.level5_text`, die Prozentgrenzen in `ecosoundquiz/views/results.py` (`LEVELS`).

## Ruhigere Farben und bessere Bedienung

- Antwortknöpfe sind neutral (dunkelgrau mit Rand). Erst nach der Antwort wird die richtige Art **grün mit ✓**, eine falsche Wahl **rot mit ✗** markiert, alle anderen werden blass.
- Nur noch eine Akzentfarbe (gedecktes Waldgrün `#3F8F5A`) statt Neongrün. Alle Farben stehen zentral in `ecosoundquiz/ui.py`.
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

## Regionen der Artenlisten

In den Grundeinstellungen unter „Artenlisten“ wählt man eine Region (Europa, Nordamerika oder Südamerika, gespeichert als `region` in
`config.json`). Sie bestimmt, welche Standardlisten es unter „Liste auswählen“ gibt, und welcher Kontinent in „Arten
anzeigen“ voreingestellt ist (dort jederzeit umstellbar). „Eigene Listen“ und „Meine Fehlerarten“ gelten für alle Regionen,
das Zufallsquiz zieht weiterhin aus Arten der ganzen Welt. Änderungen an Standardlisten werden je Region gespeichert.

Neue Region: Datei `data/species_lists_<region>.json` anlegen, in `REGION_LISTS` (`ecosoundquiz/config.py`) eintragen (Schlüssel wie
in der Spalte `Kontinente`) und in `.github/workflows/release.yml` bei `--add-data` ergänzen.

## Neue Listen hinzufügen

Im Programm geht das über die Grundeinstellungen. Für alle (mit dem nächsten Release) in
`data/species_lists.json` einen Eintrag ergänzen (am besten 10 Arten je Liste, bei „Leicht verwechselbar“ nur die zwei Arten des Paars), das Menü baut sich automatisch:

```json
"Artengruppe": {
  "Finken": { "arten": "Buchfink, Bergfink, Grünfink, Stieglitz" }
},
"Leicht verwechselbar": {
  "Sumpf-/Weidenmeise (Call)": { "arten": "Sumpfmeise, Weidenmeise", "soundtyp": "Call" }
}
```

### Fledermäuse, Heuschrecken und andere Tiergruppen

Die Spalte `Gruppe` in der CSV sagt, in welcher Xeno-Canto-Gruppe eine Art liegt:
`birds` (Standard, auch wenn die Spalte leer ist oder fehlt), `bats`, `grasshoppers`, `frogs` oder `land mammals`.
Für Nicht-Vögel wird die Gruppe bei der Xeno-Canto-Suche mitgeschickt (`grp:"bats"`),
und die Wikipedia-Bildsuche sucht mit „bat“, „Orthoptera“, „frog“ bzw. „mammal“ statt „bird“.
Das Zufallsquiz im Menü zieht aus allen Tiergruppen, jede Art ist gleich wahrscheinlich.

### Kontinente

Die Spalte `Kontinente` in der CSV sagt, wo eine Art vorkommt, mehrere mit `|` getrennt (z.B. `europe|asia`). Möglich sind
`europe`, `asia`, `africa`, `north_america`, `south_america`, `oceania` und `antarctica`. Fehlt die Spalte, fehlt nur der Filter.

Gefüllt wird sie mit `python tools/add_continents.py` aus den Fundorten bei [GBIF](https://www.gbif.org). Nach neuen Arten in
der CSV einfach nochmal starten, vorhandene Einträge (auch von Hand geänderte) bleiben stehen. Einzelne Irrgäste werden
herausgefiltert (Grenzwerte oben im Skript), eingeführte Arten und regelmäßige Gäste zählen mit.

Fledermausrufe sind Ultraschall. WAV-Aufnahmen mit mindestens 96 kHz Abtastrate werden
deshalb 10-fach verlangsamt abgespielt (wie ein Zeitdehnungs-Detektor). Bereits gedehnte
oder hörbare Aufnahmen bleiben, wie sie sind. Bei Fledermäusen am besten das Sonogramm anlassen.

Für neue Fledermaus- oder Heuschreckenlisten den Soundtyp auf `"All"` setzen, weil es dort
kein „Song“/„Call“ wie bei Vögeln gibt (sondern z.B. „echolocation“ oder „calling song“).

## Programmdateien für Windows, macOS und Linux (Release)

Die fertigen Programme baut GitHub automatisch (`.github/workflows/release.yml`), lokal muss nichts gebaut werden:

1. Änderungen committen und pushen.
2. Auf GitHub: **Releases** → **Draft a new release** → neuen Tag eintragen (z.B. `v1.0.0`) → **Publish release**.
3. Der Workflow baut die Dateien für alle Systeme und hängt sie an das Release an. Den Fortschritt zeigt der Reiter **Actions**.

Ausprobieren ohne Release: **Actions** → „Programmdateien bauen“ → **Run workflow**. Die Dateien liegen dann unten
auf der Seite des Laufs unter „Artifacts“.

Optional ein Icon ablegen: `assets/icon.ico` (Windows), `assets/icon.icns` (macOS), `assets/icon.png` (Linux).
`tools/fix_flet_pack.py` behebt beim Bauen einen Fehler in flet-cli 1.1.2 und wird vom Workflow gebraucht.

Ergebnisse, Einstellungen, API-Key und Cache der fertigen Programme liegen unter Windows in
`C:\Users\<Name>\AppData\Local\EcoSoundQuiz\`, unter macOS und Linux in `~/EcoSoundQuiz/`.
Jede Person trägt beim ersten Start ihren eigenen Xeno-Canto API-Key über das Zahnrad ein.

Hinweise:
- Die Programme sind nicht signiert, deshalb warnen Windows und macOS beim ersten Start (siehe README).
- Meckert ein Virenscanner, hilft oft ein Ordner statt einer Einzeldatei: bei `flet pack` im Workflow `--onedir` ergänzen
  (dann muss auch der Schritt „Ergebnis verpacken“ angepasst werden).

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

Die Texte stehen in `ecosoundquiz/i18n.py`. Für eine weitere Sprache:
1. in `LANGUAGES` einen Eintrag ergänzen (z.B. `"nl": "Nederlands"`),
2. in `TEXTS` einen Block mit denselben Schlüsseln anlegen (fehlende Texte fallen auf Deutsch zurück),
3. in `ecosoundquiz/species.py` bei `LANGUAGE_COLUMNS` den Spaltennamen eintragen (z.B. `"nl": ("Niederländisch",)`),
4. in `data/species_lists.json` optional `name_nl` für die Listennamen ergänzen.

## Audio bricht nach ~1 Sekunde ab

Früher wurde die Aufnahme direkt von xeno-canto gestreamt. Liefert der Server zu langsam nach
(xeno-canto ist oft überlastet), hört der Windows-Player einfach auf. Jetzt wird jede Aufnahme erst
komplett heruntergeladen und dann abgespielt (Cache in `cache/audio/`). Klappt der Download nicht,
wird wie früher gestreamt. Manche Aufnahmen sind außerdem nach dem ersten Ruf wirklich sehr leise,
das sieht man dann nur als blassen Streifen im Spektrogramm.
