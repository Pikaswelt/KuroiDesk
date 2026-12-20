"""Native Windows Task View dashboard. No nested display."""

from pathlib import Path

import threading
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QFont
from PySide6.QtWidgets import (QWidget,QMainWindow,QVBoxLayout,QHBoxLayout,QButtonGroup,
    QCheckBox,QComboBox,QLabel,QPlainTextEdit,QMessageBox,QFileDialog,QDialog,QListWidget,QLineEdit)
import win32api

from . import agent, spaces, engines
from .desktop import Desktop
from .background import ControlTask
from .builder import BuildTask
from .ui import Overlay,Bus,Escape,Panel,label,button,card,logo


class WindowsPanel(QMainWindow):
    ask = Panel.ask
    review = Panel.review

    def __init__(self):
        super().__init__()
        self.setWindowTitle("KuroiDesk  ·  Windows")
        self.setWindowIcon(QIcon(logo()))
        self.resize(1100,690)
        self.bus = Bus()
        self.bus.log.connect(self.status)
        self.bus.done.connect(self.finish)
        self.bus.review.connect(self.review)
        self.bus.activity.connect(self.activity)
        self.esc = Escape()
        self.overlay = Overlay()
        self.active = self.dialog = None
        self.busy = False
        self.last = None

        self.root = QWidget()
        self.setCentralWidget(self.root)
        outer = QVBoxLayout(self.root)
        outer.setContentsMargins(26,20,26,22)
        outer.setSpacing(18)
        header = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(logo().scaled(36,36,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        header.addWidget(icon)
        header.addWidget(label("KuroiDesk","brand"))
        header.addSpacing(15)
        header.addWidget(label("WINDOWS  /  0.2","label"))
        header.addStretch()
        header.addWidget(label("2 × Esc zum Stoppen"))
        self.stop_btn = button("Stopp",self.cancel,"stop")
        self.stop_btn.setEnabled(False)
        header.addSpacing(8)
        header.addWidget(self.stop_btn)
        outer.addLayout(header)
        row = QHBoxLayout()
        row.setSpacing(18)
        outer.addLayout(row,1)
        self.panel,left = card()
        self.panel.setFixedWidth(360)
        row.addWidget(self.panel)
        left.addWidget(label("ZIEL","label"))
        targets = QHBoxLayout()
        self.group = QButtonGroup(self)
        self.ai = button("KI-Desktop",self.mode)
        self.primary = button("Hauptdesktop",self.mode)
        for obj in (self.ai,self.primary):
            obj.setCheckable(True)
            self.group.addButton(obj)
            targets.addWidget(obj)
        self.ai.setChecked(True)
        left.addLayout(targets)
        self.method = QComboBox()
        self.method.addItems(["Apps und Spiele  ·  Vordergrund","Code und Builds  ·  Hintergrund",
                              "Windows-Elemente  ·  Hintergrund"])
        self.method.currentIndexChanged.connect(self.mode)
        left.addWidget(self.method)
        self.hint = label("")
        self.hint.setWordWrap(True)
        left.addWidget(self.hint)
        left.addWidget(label("AUFTRAG","label"))
        self.goal = QPlainTextEdit()
        self.goal.setMinimumHeight(98)
        left.addWidget(self.goal,1)
        left.addWidget(label("Im Textfeld mit Win + H diktieren"))
        self.model = QComboBox()
        self.model.addItems(["Codex CLI  ·  Cloud","Ollama  ·  Lokal"])
        left.addWidget(self.model)
        self.confirm = QCheckBox("Aktionspakete vorab prüfen")
        self.confirm.setChecked(True)
        self.follow = QCheckBox("Mauswege und Klicks zeigen")
        self.follow.setChecked(True)
        left.addWidget(self.confirm)
        left.addWidget(self.follow)
        self.go = button("Auftrag starten",self.start,"go")
        left.addWidget(self.go)

        workspace,right = card()
        row.addWidget(workspace,1)
        top = QHBoxLayout()
        top.addWidget(label("WINDOWS-DESKTOPS","label"))
        top.addStretch()
        self.switch = button("KI-Desktop öffnen",self.toggle)
        top.addWidget(self.switch)
        right.addLayout(top)
        tile = QWidget()
        tile.setStyleSheet("QWidget#space {background:#0e272b;border:1px solid #255055;border-radius:13px;}")
        tile.setObjectName("space")
        content = QVBoxLayout(tile)
        content.setContentsMargins(20,18,20,18)
        self.current = label("","status")
        self.ident = label("","brand")
        self.caption = label("")
        content.addWidget(self.current)
        content.addWidget(self.ident)
        content.addWidget(self.caption)
        right.addWidget(tile)
        self.quick = QWidget()
        self.quick.setStyleSheet("QWidget#quick {background:transparent;}")
        self.quick.setObjectName("quick")
        buttons = QHBoxLayout(self.quick)
        buttons.setContentsMargins(0,0,0,0)
        buttons.addWidget(button("Engine …",self.engine,"go"))
        buttons.addWidget(button("App öffnen …",self.open_app))
        buttons.addWidget(button("Startprogramme",self.configure))
        buttons.addWidget(button("Projekt wählen",self.choose))
        right.addWidget(self.quick)
        self.project = label("")
        self.project.setWordWrap(True)
        right.addWidget(self.project)
        right.addWidget(label("AKTIVITÄT","label"))
        self.activity_log = QPlainTextEdit()
        self.activity_log.setReadOnly(True)
        self.activity_log.setMaximumBlockCount(200)
        self.activity_log.setFont(QFont("Consolas",10))
        self.activity_log.setMinimumHeight(145)
        right.addWidget(self.activity_log,1)
        self.state = label("Bereit","status")
        right.addWidget(self.state)
        self.mode()
        self.refresh()
        self.status("Win + Tab zeigt alle Windows-Desktops.")
        self.poller = QTimer(self)
        self.poller.timeout.connect(self.tick)
        self.poller.start(25)
        self.monitor = QTimer(self)
        self.monitor.timeout.connect(self.refresh)
        self.monitor.start(900)

    def mode(self,*_):
        coding = self.method.currentIndex()==1
        elements = self.method.currentIndex()==2
        if elements:
            self.ai.setChecked(True)
        self.primary.setEnabled(not elements)
        self.hint.setText("Erstellt neue Projekte und kompiliert C# mit dem Windows-Compiler. Du kannst den Desktop wechseln."
            if coding else "Windows teilt Maus und Tastatur. Ein Desktopwechsel stoppt die Eingaben.")
        self.goal.setPlaceholderText("Baue eine Windows-App im Projektordner …" if coding
                                   else "Öffne den Editor und tippe einen Beispieltext …")
        self.follow.setVisible(not coding)
        self.confirm.setText("Quellcode vor dem Build prüfen" if coding else "Aktionspakete vorab prüfen")
        if elements:
            self.follow.hide()
            self.hint.setText("Bedient unterstützte Textfelder und Schaltflächen auf dem KI-Desktop ohne Maus.")
            self.goal.setPlaceholderText("Welche geöffnete App soll die KI bedienen?")

    def refresh(self):
        try:
            info = spaces.inventory()
            if info==self.last:
                return
            self.last = info
            number = info["ai"]
            on_ai = info["current"]==number
            self.current.setText(f"Aktiv   /   Desktop {info['current']} von {info['desktops']}")
            self.ident.setText(f"Desktop {number}   ·   KI" if number else "KI-Desktop einrichten")
            self.caption.setText(f"{len(info['apps'])} Startprogramme   ·   Eigene Windows-Fenster")
            self.switch.setText("Zurück wechseln" if on_ai else "KI-Desktop öffnen")
            self.project.setText("Projekt   /   "+info["project"])
        except Exception as exc:
            self.state.setText(str(exc))

    def status(self,text):
        self.activity_log.appendPlainText(time.strftime("%H:%M:%S")+"   "+str(text)[:2500])

    def controls(self,busy):
        self.busy = busy
        self.panel.setEnabled(not busy)
        self.quick.setEnabled(not busy)
        self.stop_btn.setEnabled(busy)
        self.switch.setEnabled(not busy or isinstance(self.active,(ControlTask,BuildTask)))

    def move_panel(self,desktop):
        with spaces.manager() as m:
            hwnd = int(self.winId())
            if m.owner(hwnd)!=desktop:
                m.move_own(hwnd,desktop)
        self.refresh()

    def enter(self):
        target = spaces.ensure()
        self.move_panel(target)
        for result in spaces.restore(target):
            self.status(result)
        return target

    def toggle(self):
        try:
            if spaces.current()==spaces.saved():
                returned = spaces.back()
                if not self.busy:
                    self.move_panel(returned)
            else:
                self.enter()
            self.refresh()
        except Exception as exc:
            self.status(exc)

    def engine(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Game-Engine starten")
        dlg.resize(600,250)
        layout = QVBoxLayout(dlg)
        combo = QComboBox()
        paths = engines.installed()
        project = QLineEdit()
        project.setPlaceholderText("Ohne Projekt öffnen")
        previous = engines.remembered()
        if previous:
            label0,path0,project0 = previous
            paths[label0] = path0
            project.setText(project0)
        combo.addItems(list(paths))
        if previous:
            combo.setCurrentText(label0)
        combo.currentIndexChanged.connect(lambda _:project.clear())
        def custom():
            exe,_ = QFileDialog.getOpenFileName(dlg,"Engine wählen","","Programme (*.exe)")
            if exe:
                name = Path(exe).stem
                paths[name] = exe
                combo.addItem(name)
                combo.setCurrentText(name)
        def select():
            name = Path(paths.get(combo.currentText(),"")).stem.lower()
            if name=="unity" or name.startswith("godot"):
                selected = QFileDialog.getExistingDirectory(dlg,"Projektordner")
            else:
                selected,_ = QFileDialog.getOpenFileName(dlg,"Projektdatei")
            if selected:
                project.setText(selected)
        layout.addWidget(label("INSTALLIERTER EDITOR","label"))
        row = QHBoxLayout()
        row.addWidget(combo,1)
        row.addWidget(button("Andere EXE …",custom))
        layout.addLayout(row)
        layout.addWidget(label("PROJEKT  /  OPTIONAL","label"))
        row = QHBoxLayout()
        row.addWidget(project,1)
        row.addWidget(button("Wählen",select))
        layout.addLayout(row)
        layout.addWidget(button("Auf KI-Desktop starten" if self.ai.isChecked() else "Hier starten",dlg.accept,"go"))
        if dlg.exec()!=QDialog.Accepted:
            return
        try:
            name = combo.currentText()
            exe = paths[name]
            path = project.text().strip()
            args = engines.command(name,exe,path)
            if self.primary.isChecked() and spaces.current()==spaces.saved():
                raise RuntimeError("Zuerst zum Hauptdesktop wechseln.")
            target = self.enter() if self.ai.isChecked() else spaces.current()
            pid = engines.launch(args,target)
            engines.remember(name,exe,path)
            self.status(f"{name} startet. Bitte bis zur Fensterbestätigung hier bleiben.")
            def verify():
                win = engines.check_window(pid,target,unity=Path(exe).stem.lower()=="unity")
                self.bus.log.emit("Editorfenster auf dem Ziel bestätigt." if win else
                                  "Fenster nicht bestätigt. Bestehende Instanz oder Startdialog prüfen.")
            threading.Thread(target=verify,daemon=True).start()
        except Exception as exc:
            self.status(exc)

    def open_app(self):
        filename,_ = QFileDialog.getOpenFileName(self,"Windows-App auswählen","","Programme (*.exe)")
        if not filename:
            return
        try:
            target = self.enter() if self.ai.isChecked() else spaces.current()
            target_app = Desktop("second" if self.ai.isChecked() else "main")
            try:
                spaces.require(target)
                target_app.batch([{"op":"open","argv":[filename]}])
                self.status("Gestartet: "+Path(filename).name)
            finally:
                target_app.close()
        except Exception as exc:
            self.status(exc)

    def configure(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Startprogramme für den KI-Desktop")
        dialog.resize(640,340)
        box = QVBoxLayout(dialog)
        note = label("Beim Öffnen des KI-Desktops starten. Die Auswahl gilt nur für KuroiDesk.")
        note.setWordWrap(True)
        box.addWidget(note)
        items = QListWidget()
        items.addItems(spaces.apps())
        box.addWidget(items)
        row = QHBoxLayout()
        def add():
            path,_ = QFileDialog.getOpenFileName(dialog,"Programm wählen","","Programme (*.exe)")
            if path:
                items.addItem(path)
        row.addWidget(button("Hinzufügen",add))
        row.addWidget(button("Aus Liste nehmen",lambda:items.takeItem(items.currentRow())))
        row.addWidget(button("Speichern",dialog.accept,"go"))
        box.addLayout(row)
        if dialog.exec()==QDialog.Accepted:
            try:
                spaces.set_apps([items.item(i).text() for i in range(items.count())])
                self.refresh()
            except Exception as exc:
                self.status(exc)

    def choose(self):
        path = QFileDialog.getExistingDirectory(self,"Projektordner wählen")
        if path:
            spaces.save("Project",str(Path(path)))
            self.refresh()

    def start(self):
        goal = self.goal.toPlainText().strip()
        if not goal:
            self.goal.setFocus()
            return
        code = self.method.currentIndex()==1
        elements = self.method.currentIndex()==2
        cloud = self.model.currentIndex()==0
        review = self.confirm.isChecked()
        ai = self.ai.isChecked()
        if code:
            note = ("Auftrag und etwaige Compilerfehler gehen an "+("Codex (Cloud)." if cloud else "Ollama (lokal).")
                    +" Neue Quelltexte und Builds werden in eigenen Unterordnern gespeichert. "
                    "Die fertige App startet nicht automatisch.\n\n"+str(spaces.project()))
            if not review:
                note += "\nAutomatisch speichern und kompilieren."
        else:
            note = ("Maus und Tastatur auf dem gewählten Windows-Desktop freigeben?\n\n"
                    "Bildschirm, Auftrag und Fenstertitel gehen an "+("Codex (Cloud)." if cloud else "Ollama (lokal)."))
            if elements:
                note = ("Fenstertitel und Namen der Steuerelemente gehen an "+
                        ("Codex (Cloud)." if cloud else "Ollama (lokal)."))
            if not review:
                note += "\nDie KI führt Aktionen ohne Einzelprüfung aus."
        if ai:
            note += "\nWindows wechselt zum KI-Desktop und startet die hinterlegten Apps."
        if QMessageBox.question(self,"Auftrag starten?",note,QMessageBox.Yes|QMessageBox.Cancel,
                                QMessageBox.Cancel)!=QMessageBox.Yes:
            return
        try:
            if ai:
                self.enter()
            elif spaces.current()==spaces.saved():
                raise RuntimeError("Wechsle zuerst zum gewünschten Hauptdesktop.")
            target = "second" if ai else "main"
            self.active = (BuildTask(spaces.project(),target) if code else
                           ControlTask() if elements else Desktop(target))
            self.active.visible = not (elements or code) and self.follow.isChecked()
            self.active.pointer = win32api.GetCursorPos()
            if self.active.visible:
                self.active.observe = self.bus.activity.emit
            self.controls(True)
            self.state.setText("KI arbeitet  ·  2 × Esc zum Stoppen")
            if not (elements or code):
                self.showMinimized()
            def execute():
                try:
                    self.active.stop.wait(.55)
                    args = (goal,agent.codex if cloud else agent.ollama,
                            self.bus.log.emit,self.ask if review else lambda _:True)
                    result = self.active.run(*args) if elements or code else agent.run(self.active,*args)
                except Exception as exc:
                    result = str(exc)
                self.bus.done.emit(result)
            threading.Thread(target=execute,daemon=True).start()
        except Exception as exc:
            self.status(exc)
            self.controls(False)



    def activity(self,a):
        if self.active and self.active.driver.id==spaces.current():
            self.overlay.record(a,(self.active.width,self.active.height))

    def tick(self):
        if self.busy and self.esc.poll():
            self.cancel()
        if self.active and not self.active.stop.is_set():
            try:
                self.active.check()
            except Exception:
                self.cancel()

    def cancel(self):

        if self.active:
            self.active.stop.set()
            if self.dialog:
                self.dialog.reject()
        self.state.setText("Stoppe …")

    def finish(self,text):
        self.overlay.hide()
        self.active.close()
        self.active = None
        self.controls(False)
        self.state.setText("Auftrag beendet")
        self.status(text)
        if spaces.current()==self.last_id():
            self.showNormal()

    def last_id(self):
        with spaces.manager() as m:
            return m.owner(int(self.winId()))

    def closeEvent(self,event):
        if self.busy:
            self.cancel()
            event.ignore()
        else:
            self.overlay.close()
            event.accept()
