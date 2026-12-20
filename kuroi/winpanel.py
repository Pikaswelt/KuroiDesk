"""Native Windows Task View dashboard. No nested display."""

from pathlib import Path
import threading
import time

from PySide6.QtCore import Qt, QTimer

from PySide6.QtWidgets import (QMainWindow,QVBoxLayout,QHBoxLayout,
    QComboBox,QMessageBox,QFileDialog,QDialog,QListWidget,QLineEdit)
import win32api

from . import agent, spaces, engines
from .desktop import Desktop
from .background import ControlTask
from .builder import BuildTask
from .ui import Overlay,Bus,Escape,Panel,label,button
from .dashboard import dashboard

ACTIONS = {"windows":"Fenster prüfen","click":"Klicken","move":"Maus bewegen",
           "scroll":"Scrollen","type":"Text eingeben","hold":"Taste halten",
           "focus":"Fenster auswählen","key":"Tastenkürzel verwenden","wait":"Warten",
           "open":"Programm öffnen","engine":"Editor starten","drag":"Ziehen"}


class WindowsPanel(QMainWindow):
    ask = Panel.ask
    review = Panel.review

    def __init__(self):
        super().__init__()
        self.setWindowTitle("KuroiDesk  ·  Windows")
        self.resize(1080,698)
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


        dashboard(self)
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
        self.hint.setText("Der Build läuft im Hintergrund. C# wird kompiliert, andere Sprachen liefern Quelltext."
                          if coding else "Maus und Tastatur steuern den sichtbaren Desktop. Ein Wechsel stoppt den Auftrag.")
        self.goal.setPlaceholderText("Welche App möchtest du entwickeln?" if coding
                                     else "Was soll die KI für dich erledigen?")
        self.follow.setVisible(not (coding or elements))
        self.confirm.setText("Code vor dem Build prüfen" if coding else "Aktionen vorab prüfen")
        if elements:
            self.hint.setText("Die KI bedient unterstützte Textfelder und Schaltflächen im Hintergrund.")
            self.goal.setPlaceholderText("Welche geöffnete App soll die KI bedienen?")
        self.aurora.slide(self.primary.isChecked())

    def refresh(self):
        try:
            info = spaces.inventory()
            if info==self.last:
                return
            self.last = info
            number = info["ai"]
            on_ai = info["current"]==number
            self.current.setText(f"Desktop {info['current']} von {info['desktops']} aktiv")
            self.ident.setText(f"KI-Desktop {number}" if number else "KI-Desktop")
            self.switch.setText("Zurück wechseln  " if on_ai else ("Öffnen  " if number else "Einrichten  "))
            self.project.set_detail(Path(info["project"]).name or info["project"])
            self.project.setToolTip(info["project"])
            self.startup.set_detail(str(len(info["apps"])) if info["apps"] else "Keine")
        except Exception as exc:
            self.state.setText(str(exc))

    def status(self,text):
        self.activity_log.appendPlainText(time.strftime("%H:%M:%S")+"   "+ACTIONS.get(str(text),str(text))[:2500])

    def controls(self,busy):
        self.busy = busy
        self.dot.setStyleSheet("border-radius:4px;background:"+("#0b78ff" if busy else "#30be74"))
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
