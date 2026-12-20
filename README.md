# KuroiDesk 0.2 für Windows

Ein eigener **Windows-Desktop in Win+Tab** für deine KI. KuroiDesk legt ihn einmal an, erkennt ihn an seiner Windows-ID wieder und kann dort installierte Windows-Programme öffnen. Auf Windows wird weder WSL noch Wine gestartet.

[Windows-EXE und SHA256](https://github.com/Pikaswelt/KuroiDesk/releases/tag/v0.2.0-alpha.1) · [MCP-Skill](skills/kuroi-desk/SKILL.md) · [Tests](https://github.com/Pikaswelt/KuroiDesk/actions)

## Schnellstart

1. Starte die unsignierte Windows-x64-Vorabversion. **KI-Desktop öffnen** legt einen virtuellen Desktop an oder wechselt zum gespeicherten Desktop. Mit `KuroiDesk-Windows.exe --desktop` öffnet ihn auch ein lokaler Agent direkt.
2. Nutze **Engine …** für einen Editor oder **App öffnen …** für andere Windows-Programme. Warte vor dem Zurückwechseln auf die Fensterbestätigung. Wechsle über **Win+Tab** oder Win+Strg+Pfeil. Die Schaltfläche **Zurück wechseln** bringt dich zum Ausgangsdesktop.
3. **Startprogramme** merkt sich ausgewählte EXE-Pfade. Sie starten beim Öffnen des KI-Desktops über KuroiDesk, sofern dort kein zugehöriges Fenster gefunden wird. **Projekt wählen** speichert den Zielordner für Builds. Die letzte Engine- und Projektauswahl bleibt im Engine-Dialog erhalten. Windows-Autostart wird nicht geändert.
4. Wähle den Modus, gib den Auftrag ein und prüfe die Freigabe. Unter Windows kannst du im Textfeld mit **Win+H** diktieren. **Stopp** oder zweimal **Esc** unterbricht einen laufenden GUI-Auftrag.

| Modus | Was läuft auf Desktop 2? | Auf Desktop 1 weiterarbeiten? |
| --- | --- | --- |
| Apps und Spiele | Primärmonitor sehen, Programme öffnen, Mauswege, Klicks, Drag, Scrollen, Text, Tastenkürzel, Tasten bis drei Sekunden halten | Freie Eingabe braucht den aktiven Desktop. Ein Desktopwechsel stoppt den Auftrag. |
| Windows-Elemente | Zugängliche Textfelder setzen und Schaltflächen auslösen. Fenster- und Elementnamen liefern den Kontext. | Ja, bei unterstützten Windows-Controls. Ein Programm kann Dialoge öffnen. |
| Code und Builds | Neue Projekte erstellen, Quelltext anzeigen, C# mit dem lokalen .NET-Framework-Compiler bauen | Ja. Die App startet fertige Builds nicht automatisch. Andere Sprachen liefern hier Quelltext. |
| MCP | Skripte und vorhandene Projekte über lokale Tools bauen, Editor starten, verfügbare Fenster und Controls ermitteln | Builds und passende Controls funktionieren im Hintergrund. |

**Windows teilt die Eingabe zwischen virtuellen Desktops.** Win+Tab erzeugt keine zweite Windows-Anmeldung, keinen zweiten unabhängigen Mauszeiger und keine Sicherheitsgrenze. Vollbild, Raw Input, geschützte Spiele, erhöhte Rechte und UAC können die Automation verhindern. Keine Garantie für Spielsteuerung oder Echtzeit. Der Arbeitsplatz behält seine ID, solange Windows ihn erhält. Wird er geschlossen, legt KuroiDesk beim nächsten Öffnen einen neuen an. Offene Dialoge, nicht gespeicherte Dokumente und Spielstände werden nicht rekonstruiert.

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
