![KuroiDesk – Ein eigener Desktop für deine KI](docs/cover.svg)

<p align="center">
  <strong><a href="https://github.com/Pikaswelt/KuroiDesk/releases/tag/v0.3.0-alpha.1">Windows 11 herunterladen</a></strong>　·　<a href="#schnellstart">Schnellstart</a>　·　<a href="#vergleich-mit-skydive">Vergleich</a>　·　<a href="skills/kuroi-desk/SKILL.md">MCP-Skill</a>
</p>

KuroiDesk öffnet deine Windows-Apps auf einem eigenen **Win+Tab-Desktop**. Du kannst im Editor zuschauen oder auf deinem Hauptdesktop weiterarbeiten, während die KI ein C#-Projekt kompiliert.

![Animierte Vorschau der Desktop-Auswahl und eines Beispielauftrags in KuroiDesk](docs/preview.gif)

## Schnellstart

1. Starte die [unsignierte Windows-x64-Vorabversion](https://github.com/Pikaswelt/KuroiDesk/releases/tag/v0.3.0-alpha.1). Für KI-Aufträge brauchst du eine angemeldete Codex CLI oder Ollama mit einem passenden Modell.
2. Wähle **KI-Desktop → Einrichten**. Über **Win+Tab** wechselst du zwischen deinen Arbeitsflächen. Der Aufruf `KuroiDesk-0.3-Windows.exe --desktop` öffnet den gespeicherten Desktop direkt.
3. Starte unter **Game-Engine** den passenden Editor. Warte auf die Fensterbestätigung. **Projektordner** legt das Ziel für neue Builds fest. **Startprogramme** speichert deine App-Auswahl für das nächste Öffnen.
4. Wähle den Modus neben **Neuer Auftrag**. Prüfe die vorgeschlagenen Aktionen. **Stopp** oder zweimal **Esc** unterbricht einen laufenden GUI-Auftrag.

> [!IMPORTANT]
> Windows teilt Maus und Tastatur zwischen virtuellen Desktops. Bei **Apps und Spiele** stoppt ein Desktopwechsel den Auftrag. **Code und Builds** sowie unterstützte **Windows-Elemente** funktionieren im Hintergrund. Ein virtueller Desktop ist keine Sicherheitsgrenze.

## Vergleich mit Skydive

| Funktion | KuroiDesk 0.3 | ChatGPT Skydive |
| --- | --- | --- |
| Programme bedienen | Klicken, tippen, scrollen, ziehen, Tasten halten | Apps sichtbar bedienen und zwischen ihnen wechseln |
| Tempo | Einzelbilder und Aktionspakete, kein direkter Geschwindigkeitsvergleich | Laufender Bildstrom, einstellbares Aktionstempo |
| Sprache | Text und Windows-Diktat über Win+H | Live-Sprache und Text, Rückfragen während der Arbeit |
| Bildschirmhinweise | Mausspur und Klickring | Zeiger, Zeichnungen und Notizen |
| Eingreifen | Stopp, zweimal Esc, Desktopwechsel im Vordergrundmodus | Maus oder Tastatur können die Ausführung pausieren |
| Zweiter Desktop | Gespeicherter Win+Tab-Desktop, begrenzte Hintergrundsteuerung | Kein unabhängiger zweiter Windows-Eingabefokus dokumentiert |
| Entwicklung | Engine-Start, lokale C#-Builds und MCP-Werkzeuge | Allgemeine App-Steuerung, kein vergleichbarer Engine-Starter dokumentiert |
| Plattformen | Windows und Linux, optional lokales Ollama | ChatGPT für Windows und macOS |

Grundlage sind die [Skydive-Hilfe](https://help.openai.com/en/articles/20001745-using-skydive-on-mac-and-windows) und [OpenAIs technische Beschreibung](https://openai.com/index/meet-skydive/). Der Vergleich beschreibt Funktionen. Einen gemeinsamen Leistungstest gibt es hier nicht.

<details>
<summary><strong>Was bleibt nach dem Neustart erhalten?</strong></summary>

KuroiDesk merkt sich die Desktop-ID, den Projektordner, die letzte Engine-Auswahl und hinterlegte Startprogramme. Schließt du den Desktop, legt KuroiDesk beim nächsten Öffnen einen neuen an. Ungespeicherte Dokumente und Spielstände werden nicht rekonstruiert.

Bei neuen Projekten kompiliert KuroiDesk C# mit dem lokalen .NET-Framework-Compiler. Andere Sprachen liefern Quelltext. Spiele mit Raw Input, geschützte Oberflächen und erhöhte Rechte können die Steuerung verhindern.

</details>

## Game-Engines

KuroiDesk erkennt Standardinstallationen von Unity Hub-Editoren, Blender, Unreal und Godot. Andere EXE-Dateien lassen sich im Dialog auswählen. Wähle für Unity oder Godot den Projektordner, für Unreal oder Blender die Projektdatei. Bei einer abweichenden Unity-Projektversion wird der Start abgelehnt, damit kein unbeabsichtigtes Upgrade erfolgt.

Die Fensterprüfung wartet bei Unity auf das echte Editorfenster. Falls der Editor anderswo erscheint, versucht KuroiDesk ausschließlich das Fenster des neu gestarteten Prozesses über [pyvda](https://pypi.org/project/pyvda/) zuzuordnen. Apps mit nur einer Instanz, Launcher mit weitergereichten Prozessen und Anmeldedialoge können eine manuelle Prüfung erfordern. Unity ohne Projekt kann den Hub öffnen.

## KI, Rechte und Datenschutz

**Codex CLI** benötigt eine aktuelle angemeldete Installation im PATH. **Ollama** setzt ein lokales Modell und einen Dienst auf 127.0.0.1:11434 voraus. Standard ist `qwen2.5vl:7b`, konfigurierbar über `KUROI_MODEL`. Keine automatischen Modell- oder Engine-Downloads durch KuroiDesk.

Im Vordergrund erhält das Modell Auftrag, Screenshot, Fenstertitel und Aktionsverlauf. Im Modus Windows-Elemente erhält es Titel und Control-Namen. Beim Erzeugen neuer Projekte erhält es Auftrag und mögliche Compilerfehler. Cloud-Aufträge übertragen diese Daten an OpenAI. Die Codex-CLI verarbeitet temporäre Bilder und Antwortdateien. Sensible Informationen aus dem Arbeitsbereich entfernen. Aktionen vorab prüfen. Die KI kann Programme und Terminals mit normalen Benutzerrechten bedienen. Stopp macht ausgeführte Aktionen nicht rückgängig und beendet bereits gestartete Apps nicht.

[Skydive](https://openai.com/index/meet-skydive/) arbeitet mit laufender Video- und Audioverarbeitung. KuroiDesk plant im visuellen Modus aus einzelnen Bildern mit bis zu zwölf Aktionen pro Modellantwort. Mausspur und Klickring entstehen lokal. Die Programme nutzen unterschiedliche Modellanbindungen. Es gibt keinen Beleg für gleiche Geschwindigkeit oder Funktionsabdeckung.

## Python, Linux und MCP

Python ab 3.10 in einer virtuellen Umgebung im Projektstamm verwenden.

```bash
python -m pip install ".[mcp]"
python -m kuroi
```

Der Windows-Download enthält die GUI. MCP läuft über das Python-Paket, mit eigenem Prozess und ausschließlich über stdio. Beispiel für die optionale Registrierung in Codex mit aktivierter Umgebung:

```powershell
codex mcp add kuroi-desk -- (Get-Command kuroi-mcp).Source --target second --watch
```

Der Server erstellt erst bei Benutzung einen Desktop. `workspace_status` und `list_engines` schalten nicht um. `start_workspace` aktiviert den KI-Desktop. `launch_engine` nimmt den Namen aus der Liste und optional `project`. `return_to_user` wechselt zurück. `window_controls` arbeitet mit den aufgelisteten IDs, `run_build` führt freigegebene lokale Programme im Projektordner aus. `inspect_desktop`, `act` und `screenshot` arbeiten auf dem vorgesehenen Ziel. Ausschnitte sparen Bildkontext. Die GUI-Freigaben gelten nicht für MCP. Nur vertrauenswürdige Clients verbinden. Der Projektordner ist ein Arbeitsverzeichnis und keine Sandbox. Für den Hauptdesktop ist ein separater, bewusst mit `--target main` gestarteter Server erforderlich.

**Arch Linux** nutzt einen eigenen X11-Pfad. Für den Linux-Hauptdesktop ist X11 erforderlich. Der zweite Linux-Desktop läuft mit Xvfb und Openbox, auch unter einem Wayland-Host. In einer Wayland-Sitzung den Stoppknopf nutzen.

```bash
sudo pacman -S --needed python python-pillow pyside6 xorg-server-xvfb xorg-xauth xdotool scrot openbox xterm ttf-dejavu xorg-fonts-misc
python -m kuroi
```

## Tests und Windows-Build

```powershell
python -m unittest discover -s tests -v
python tests/mcp_roundtrip.py
python -m PyInstaller --onefile --windowed --collect-submodules pyvda --add-data "PYVDA-LICENSE.txt:." --name KuroiDesk-Windows launcher.py
```

Der MCP-Test und `--self-test` schalten unter Windows kurz den Desktop um. Der Selbsttest bedient ein eigenes Testfenster. Die GitHub-Tests prüfen die Windows-Imports und Logik. Auf Arch wird zusätzlich ein echtes Xvfb-Terminal mit `KUROI_INTEGRATION=1` geprüft. Der lokale Windows-Test mit grafischer Sitzung bleibt separat.

Verwendete Komponenten sind [Qt for Python](https://www.qt.io/development/qt-framework/python-bindings), [Pillow](https://github.com/python-pillow/Pillow), [pywin32](https://github.com/mhammond/pywin32), [pyvda](PYVDA-LICENSE.txt), [comtypes](https://github.com/enthought/comtypes), [CPython](https://www.python.org/), [PyInstaller](https://pyinstaller.org/) und optional das [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).
