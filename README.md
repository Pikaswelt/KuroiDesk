# KuroiDesk

Ein lokales Kontrollfenster für KI-Aufträge unter Windows und Linux. Wähle den Hauptdesktop oder starte eine zweite Linux-Arbeitsfläche mit eigenem Mauszeiger und Tastaturfokus.

**[Windows-Vorabversion](https://github.com/Pikaswelt/KuroiDesk/releases) · [MCP-Skill](skills/kuroi-desk/SKILL.md) · [Tests](https://github.com/Pikaswelt/KuroiDesk/actions)**

## Direkt loslegen

1. Starte unter Windows die EXE oder aus dem Quellcode `python -m kuroi`. Für den Hauptdesktop unter Windows brauchst du kein Linux.
2. Wähle **KI-Desktop → Desktop starten**. Für die eigene Ansicht klicke **Eigenes Fenster** oder unter Windows **Neuer Windows-Desktop**. Dieser Knopf sendet Win+Strg+D und öffnet anschließend den Viewer. Falls Windows das Fenster anders platziert, verschiebe es über [Win+Tab](https://support.microsoft.com/en-us/windows/experience/how-to-multitask-in-windows). Mit Win+Strg+Pfeil wechselst du zwischen den Arbeitsflächen.
3. Probiere Terminal und Code-Editor direkt aus. Im eigenen Fenster kannst du klicken, ziehen, scrollen und tippen. Eine manuelle Eingabe im Viewer stoppt den laufenden GUI-Auftrag.
4. Wähle ein Modell. Gib den Auftrag ein oder nutze unter Windows Win+H im Eingabefeld. Beispiel „Öffne Mousepad, schreibe ein kurzes Python-Beispiel und lasse es ungespeichert zur Ansicht offen.“
5. Bestätige das Ziel und prüfe die vorgeschlagenen Aktionen. **Stopp** oder **zweimal Esc** unter Windows und X11 bricht den Auftrag ab. Bereits gestartete Apps und ausgeführte Befehle können weiterlaufen.

| Ziel | Funktion | Grenze |
| --- | --- | --- |
| Windows-Hauptdesktop | Native Apps, Programmstarts, Fenster, Maus und Tastatur | Primärmonitor und aktuelle Benutzerrechte. Der Fokus wird geteilt. |
| KI-Desktop auf Windows | Eigene X11-Sitzung in WSL 2 mit Livebild, Terminal, Editor und optional Wine | Nur kompatible Windows-Programme. Keine zweite native Windows-Anmeldung. |
| Linux-Hauptdesktop | X11 mit xdotool und scrot | Wayland-Hauptdesktops werden abgelehnt. |
| KI-Desktop auf Linux | Separater Xvfb-Server mit Openbox, auch bei Wayland auf dem Host | Unter Wayland den Stoppknopf nutzen. |

## Modell und Datenschutz

- **Codex CLI** braucht eine aktuelle, angemeldete `codex`-Installation im PATH. Die GUI startet für jeden Planungsschritt einen kurzlebigen CLI-Prozess im Lesemodus. Auftrag, Bildschirmfoto, Fenstertitel und letzte Aktionen werden an den Anbieter übertragen. Das Bild und die Antwort liegen während der Anfrage in einem temporären Verzeichnis.
- **Ollama** spricht einen laufenden lokalen Dienst unter `127.0.0.1:11434` an. Installiere vorab ein geeignetes lokales Vision-Modell. Standard ist `qwen2.5vl:7b`. Über `KUROI_MODEL` lässt sich ein anderes Modell wählen. Keine automatischen Modell-Downloads.
- Die Oberfläche zeigt den Bildschirm fortlaufend an. Das Modell erhält ein Bild pro Planungsschritt. Bis zu zwölf Eingaben bilden einen Schritt. Nach 16 Schritten endet ein Auftrag. Der Schalter für Mauswege aktiviert lokale Bewegung, Klickring und Aktionsanzeige.
- [OpenAI beschreibt für Skydive](https://openai.com/index/meet-skydive/) einen kontinuierlichen Audio- und Videostrom zum Modell. KuroiDesk nutzt eine eigene Implementierung mit Einzelbildern und Aktionspaketen. Das Diktat kommt von Windows. Geschwindigkeit und Zuverlässigkeit hängen vom Modell und der Verbindung ab.

**Vertrauensgrenze** Jede freigegebene Steuerung kann Programme und Terminals mit den Rechten des Benutzers bedienen. Ein eigener X-Server trennt die Eingabe, bietet aber keine Sicherheitsisolierung für Dateien, Netzwerk oder vertrauliche Daten. WSL kann auf eingebundene Windows-Laufwerke zugreifen. Halte sensible Inhalte vom Bildschirm fern und prüfe insbesondere Programmstarts und Terminaleingaben. Automatik nur bei vertrauenswürdigen Aufträgen aktivieren. Verwende keine erhöhten Rechte.

## Installation der zweiten Arbeitsfläche

Unter Windows braucht der KI-Desktop eine funktionierende WSL-2-Distribution. Als Standard wird die aktive Standarddistribution verwendet. Setze bei Bedarf in PowerShell vor dem Start `$env:KUROI_DISTRO = "Ubuntu-24.04"`. In Ubuntu oder Debian werden die Pakete innerhalb der Distribution installiert.

```bash
sudo apt install python3 xvfb xauth xdotool scrot openbox xterm xfonts-base
# Optional für Code und kompatible Windows-Programme
sudo apt install mousepad wine wine64
```

Der Worker läuft ohne root. Bei einer WSL-Installation mit root als Standard verwendet er `nobody` und das gemeinsame Verzeichnis `/var/tmp/kuroi-home-65534`. Für persönliche Dateien wird ein eigener normaler WSL-Benutzer empfohlen. Wine verwendet `~/.kuroi-wine`. Der erste Start kann dauern. Programme und Windows-Installationen in Wine haben eigene Einstellungen. Eine bereits installierte Windows-App funktioniert dort unter Umständen nicht. Beende parallele Sitzungen mit demselben Wine-Präfix vor einem zweiten Wine-Start.

Unter **Arch Linux** mit Desktop kann die GUI direkt aus dem Repo laufen.

```bash
sudo pacman -S --needed python python-pillow pyside6 xorg-server-xvfb xorg-xauth xdotool scrot openbox xterm ttf-dejavu xorg-fonts-misc
# Optional
sudo pacman -S --needed mousepad wine
python -m kuroi
```

## Quellcode und MCP

Python ab 3.10 in einer virtuellen Umgebung nutzen. Im Projektstamm ausführen.

```bash
python -m pip install ".[mcp]"
python -m kuroi
```

Für lokale MCP-Clients startet `kuroi-mcp --target second --watch` eine eigene Sitzung beim ersten Werkzeugaufruf. Verwende den absoluten Programmpfad aus der Umgebung. Alternativ kann ein Client aus dem Projektstamm `python -m kuroi.mcp_server --target second --watch` starten. Der Transport ist ausschließlich stdio. Die EXE enthält die GUI. MCP läuft über das Python-Paket.

| Werkzeug | Einsatz |
| --- | --- |
| `inspect_desktop` | Ziel, Größe und Fenster-IDs vor der ersten Aktion prüfen |
| `act` | Bis zu 24 validierte Aktionen pro Aufruf, z. B. `[{"op":"open","argv":["mousepad","--disable-server"]}]` |
| `screenshot` | Ganzes Bild oder Ausschnitt mit x, y, width, height. Koordinaten zum Klicken auf den Ursprung des Gesamtbilds beziehen. |

MCP hat eine eigene Sitzung ohne die Einzelfreigaben der GUI. Nur mit vertrauenswürdigen Clients verwenden. Mit `--watch` erscheint die Vorschau des zweiten Desktops. Schließen oder zweimal Esc beendet dort die Steuerung bis zum nächsten Serverstart. Ohne Watch-Modus über den Client beenden. Nur bei ausdrücklichem Wunsch `--target main` verwenden. Der zugehörige [Skill](skills/kuroi-desk/SKILL.md) ist separat installierbar.

## Prüfen und bauen

```bash
python -m unittest discover -s tests -v
python tests/mcp_roundtrip.py
```

Mit `KUROI_INTEGRATION=1` prüft die Testsuite zusätzlich einen echten Xvfb-Desktop mit Terminal, Tastatureingabe und Screenshot. GitHub Actions prüft Windows und Arch. Die Windows-EXE lässt sich mit installiertem PyInstaller aus dem Projektstamm erzeugen.

```powershell
python -m PyInstaller --onefile --windowed --name KuroiDesk --add-data "kuroi/xworker.py:kuroi" launcher.py
```

Der Schalter `--self-test` der EXE testet einen separaten WSL-Desktop und beendet sich bei Erfolg mit Code 0. Die Vorabversion ist unsigniert.

## Komponenten

Die GUI verwendet [Qt for Python / PySide6 und Shiboken](https://www.qt.io/development/qt-framework/python-bindings), [Pillow](https://github.com/python-pillow/Pillow), [pywin32](https://github.com/mhammond/pywin32) und [CPython](https://www.python.org/). Die EXE wird mit [PyInstaller](https://pyinstaller.org/) erstellt. Das optionale MCP-Paket verwendet das [Python SDK](https://github.com/modelcontextprotocol/python-sdk). Linux-Pakete und Modelle werden getrennt installiert.
