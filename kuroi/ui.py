"""KuroiDesk control panel and independent, movable desktop viewer."""
import ctypes
import json
import queue
import sys
import threading
import time

from PySide6.QtCore import Qt, QObject, Signal, QTimer, QRectF
from PySide6.QtGui import QImage, QPainter, QPen, QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox,
    QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QPlainTextEdit,
    QSizePolicy, QVBoxLayout, QWidget, QDialog, QDialogButtonBox, QFileDialog)

from . import agent
from .desktop import Desktop, WIN
from .visual import Trail, Overlay

STYLE = """
QWidget {background:#0e1117; color:#e7edf5; font:10.5pt "Segoe UI","DejaVu Sans";}
QLabel {background:transparent;}
QFrame#card {background:#161c25;border:1px solid #29313e;border-radius:16px;}
QLabel#brand {font-size:21px;font-weight:700;letter-spacing:-.7px;}
QLabel#sub {color:#93a3b6;font-size:13px;}
QLabel#label {font-size:12px;font-weight:700;letter-spacing:1px;color:#a6b6cb;}
QLabel#status {color:#77e4c6;font-weight:600;}
QPushButton, QComboBox {font-family:"Segoe UI","DejaVu Sans";
 border:1px solid #344051;border-radius:9px;padding:10px 12px;
 background:#202936;font-weight:600;}
QPushButton:hover, QComboBox:hover {background:#2c3949;}
QPushButton:checked {background:#193b38;border:1px solid #68dbb8;color:#8ceece;}
QPushButton#go {background:#76e3c2;color:#09241e;font-weight:700;border:0;padding:13px;}
QPushButton#go:hover {background:#9df4d7;}
QPushButton#stop {color:#ffa799;border-color:#703e40;background:#321f27;}
QPushButton:disabled,QPushButton#go:disabled,QPushButton#stop:disabled {
 color:#69778b;border:1px solid #27303c;background:#171d26;}
QPlainTextEdit {border:1px solid #394658;border-radius:10px;padding:9px;background:#10151d;}
QPlainTextEdit:focus {border:1px solid #76e3c2;}
QCheckBox {background:transparent;color:#bfccdb;spacing:8px;font-size:13px;}
QComboBox {padding-right:24px;}
QToolTip {color:white;background:#202936;}
"""


def label(s, name="sub"):
    obj = QLabel(s)
    obj.setObjectName(name)
    obj.setTextFormat(Qt.PlainText)
    return obj


def button(s, slot, name=""):
    obj = QPushButton(s)
    obj.setObjectName(name)
    obj.clicked.connect(slot)
    obj.setCursor(Qt.PointingHandCursor)
    return obj


def card():
    obj = QFrame()
    obj.setObjectName("card")
    box = QVBoxLayout(obj)
    box.setContentsMargins(21,21,21,21)
    box.setSpacing(13)
    return obj, box


def logo():
    pix = QPixmap(72,72)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    for x,y,col in [(4,22,"#4486bc"),(19,7,"#76e3c2")]:
        p.setBrush(QColor(col))
        p.drawRoundedRect(x,y,49,39,9,9)
        p.setBrush(QColor("#0e1117"))
        p.drawRoundedRect(x+6,y+6,37,27,5,5)
    p.end()
    return pix


class Screen(QWidget):
    submit = Signal(dict)
    def __init__(self, interactive=False):
        super().__init__()
        self.interactive = interactive
        self.trail = Trail()
        self.frame = None
        self.start = None
        self.message = "Desktop wird vorbereitet"
        self.setMinimumSize(360,215)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.CrossCursor if interactive else Qt.ArrowCursor)

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#0b1017"))
        if self.frame:
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(self.area(), self.frame)
            self.trail.paint(p,self.area(),(self.frame.width(),self.frame.height()))
        else:
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor("#253546"),2))
            for x in range(10,self.width(),22):
                for y in range(10,self.height(),22):
                    p.drawPoint(x,y)
            p.drawPixmap((self.width()-60)//2,self.height()//2-53,60,60,logo())
            p.setPen(QColor("#b7c8db"))
            p.drawText(self.rect().translated(0,39),Qt.AlignCenter,self.message)
        p.end()

    def area(self):
        size = self.frame.size().scaled(self.size(),Qt.KeepAspectRatio)
        return QRectF((self.width()-size.width())/2,(self.height()-size.height())/2,
                      size.width(),size.height())

    def pixel(self,event):
        if not (self.frame and self.interactive):
            return
        r = self.area()
        if r.contains(event.position()):
            return (min(self.frame.width()-1,int((event.position().x()-r.x())*self.frame.width()/r.width())),
                    min(self.frame.height()-1,int((event.position().y()-r.y())*self.frame.height()/r.height())))

    def mousePressEvent(self,event):
        self.start = self.pixel(event)

    mouseDoubleClickEvent = mousePressEvent

    def mouseReleaseEvent(self,event):
        end = self.pixel(event)
        if not self.start or not end:
            return
        x,y = self.start
        self.start = None
        if abs(end[0]-x)+abs(end[1]-y)>5:
            self.submit.emit(dict(op="drag",x=x,y=y,to_x=end[0],to_y=end[1]))
        else:
            key = {Qt.RightButton:"right",Qt.MiddleButton:"middle"}.get(event.button(),"left")
            self.submit.emit(dict(op="click",x=x,y=y,button=key))

    def wheelEvent(self,event):
        if xy := self.pixel(event):
            self.submit.emit(dict(op="scroll",x=xy[0],y=xy[1],delta=3 if event.angleDelta().y()>0 else -3))

    def keyPressEvent(self,event):
        if not self.interactive or not self.frame:
            return
        mods = event.modifiers()
        prefixes = [s for m,s in [(Qt.ControlModifier,"ctrl"),(Qt.AltModifier,"alt"),
                                  (Qt.MetaModifier,"super")] if mods & m]
        if not prefixes and event.text() and event.text().isprintable():
            self.submit.emit(dict(op="type",text=event.text()))
            return
        if mods & Qt.ShiftModifier:
            prefixes.append("shift")
        names = {Qt.Key_Return:"enter",Qt.Key_Enter:"enter",Qt.Key_Escape:"esc",
                 Qt.Key_Backspace:"backspace",Qt.Key_Tab:"tab",Qt.Key_Delete:"delete",
                 Qt.Key_Home:"home",Qt.Key_End:"end",Qt.Key_Up:"up",Qt.Key_Down:"down",
                 Qt.Key_Left:"left",Qt.Key_Right:"right",Qt.Key_Space:"space",
                 Qt.Key_PageUp:"pageup",Qt.Key_PageDown:"pagedown"}
        k = names.get(event.key())
        if 48 <= event.key() <= 57 or 65 <= event.key() <= 90:
            k = chr(event.key()).lower()
        if Qt.Key_F1 <= event.key() <= Qt.Key_F12:
            k = "f"+str(event.key()-int(Qt.Key_F1)+1)
        if k:
            self.submit.emit(dict(op="key",keys="+".join(prefixes+[k])))

    def focusNextPrevChild(self, _):
        return False


class Escape:
    """Poll only Escape while a job runs. X11 can query physical host keys."""
    def __init__(self):
        self.down = False
        self.last = 0
        self.x = None
        if not WIN and QApplication.platformName()=="xcb":
            self.lib = ctypes.CDLL("libX11.so.6")
            self.lib.XOpenDisplay.restype = ctypes.c_void_p
            self.x = ctypes.c_void_p(self.lib.XOpenDisplay(None))
            if self.x:
                self.code = self.lib.XKeysymToKeycode(self.x, 0xff1b)

    def poll(self):
        if WIN:
            down = bool(ctypes.windll.user32.GetAsyncKeyState(27)&0x8000)
        elif self.x:
            keys = ctypes.create_string_buffer(32)
            self.lib.XQueryKeymap(self.x, keys)
            down = bool(keys.raw[self.code//8] & (1 << (self.code%8)))
        else:
            return False
        hit = False
        if down and not self.down:
            now = time.monotonic()
            hit = now-self.last<1
            self.last = now
        self.down = down
        return hit


class Bus(QObject):
    ready = Signal(object)
    failed = Signal(str)
    frame = Signal(object)
    log = Signal(str)
    done = Signal(str)
    review = Signal(object)
    activity = Signal(object)


class Panel(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KuroiDesk")
        self.setWindowIcon(QIcon(logo()))
        self.resize(1060,640)
        self.bus = Bus()
        self.bus.ready.connect(self.ready)
        self.bus.failed.connect(self.failed)
        self.bus.log.connect(self.status)
        self.bus.frame.connect(self.show_frame)
        self.bus.done.connect(self.finish)
        self.bus.review.connect(self.review)
        self.bus.activity.connect(self.activity)
        self.overlay = Overlay()
        self.second = None
        self.active = None
        self.loading = False
        self.busy = False
        self.inputs = queue.Queue(80)
        self.closing = threading.Event()
        self.esc = Escape()
        self.dialog = None
        self.viewer = Screen(True)
        self.viewer.setWindowTitle("KuroiDesk  ·  KI-Desktop")
        self.viewer.setWindowIcon(self.windowIcon())
        self.viewer.resize(1152,648)
        self.viewer.submit.connect(self.manual)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(26,20,26,22)
        layout.setSpacing(18)
        header = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(logo().scaled(36,36,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        header.addWidget(icon)
        header.addWidget(label("KuroiDesk","brand"))
        header.addStretch()
        header.addWidget(label("2 × Esc zum Stoppen" if WIN or self.esc.x else "Stopp im Fenster"))
        self.stop_btn = button("Stopp",self.cancel,"stop")
        self.stop_btn.setEnabled(False)
        header.addSpacing(9)
        header.addWidget(self.stop_btn)
        layout.addLayout(header)
        row = QHBoxLayout()
        row.setSpacing(17)
        layout.addLayout(row,1)
        panel, left = card()
        panel.setFixedWidth(345)
        row.addWidget(panel)
        left.addWidget(label("ARBEITSBEREICH","label"))
        targets = QHBoxLayout()
        self.group = QButtonGroup(self)
        self.ai_btn = button("KI-Desktop",self.select)
        self.main_btn = button("Hauptdesktop",self.select)
        for btn in (self.ai_btn,self.main_btn):
            btn.setCheckable(True)
            self.group.addButton(btn)
            targets.addWidget(btn)
        self.ai_btn.setChecked(True)
        left.addLayout(targets)
        self.hint = label("")
        self.hint.setWordWrap(True)
        left.addWidget(self.hint)
        left.addSpacing(5)
        left.addWidget(label("AUFTRAG","label"))
        self.goal = QPlainTextEdit()
        self.goal.setPlaceholderText("Was soll die KI erledigen?")
        self.goal.setMinimumHeight(92)
        left.addWidget(self.goal,1)
        if WIN:
            left.addWidget(label("Im Textfeld mit Win + H diktieren"))
        self.model = QComboBox()
        self.model.addItems(["Codex CLI   ·   Cloud","Ollama   ·   Lokal"])
        left.addWidget(self.model)
        self.confirm = QCheckBox("Aktionspakete vorab prüfen")
        self.confirm.setChecked(True)
        left.addWidget(self.confirm)
        self.follow = QCheckBox("Mausbewegung und Klicks zeigen")
        self.follow.setChecked(True)
        left.addWidget(self.follow)
        self.go = button("Auftrag starten",self.start,"go")
        left.addWidget(self.go)

        monitor, right = card()
        row.addWidget(monitor,1)
        top = QHBoxLayout()
        self.name = label("KI-DESKTOP","label")
        top.addWidget(self.name)
        top.addStretch()
        self.new_btn = button("Neuer Windows-Desktop", self.new_workspace)
        top.addWidget(self.new_btn)
        self.open_btn = button("Eigenes Fenster",self.popout)
        top.addWidget(self.open_btn)
        right.addLayout(top)
        self.canvas = Screen()
        self.canvas.trail = self.viewer.trail
        right.addWidget(self.canvas,1)
        self.quick = QWidget()
        self.quick.setStyleSheet("background:transparent;")
        shortcuts = QHBoxLayout(self.quick)
        shortcuts.setContentsMargins(0,0,0,0)
        shortcuts.addWidget(button("Terminal",lambda:self.launch(["xterm"])))
        shortcuts.addWidget(button("Code-Editor",lambda:self.launch(["mousepad","--disable-server"])))
        shortcuts.addWidget(button("Windows-App …",self.windows_app))
        right.addWidget(self.quick)
        self.state = label("Bereit","status")
        self.detail = label("")
        self.detail.setWordWrap(True)
        self.detail.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.detail.setMaximumHeight(74)
        self.detail.setMinimumWidth(1)
        self.detail.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        right.addWidget(self.state)
        right.addWidget(self.detail)
        self.poller = QTimer(self)
        self.poller.timeout.connect(self.tick)
        self.poller.start(25)
        self.live = threading.Event()
        self.select()

    def status(self,text):
        self.detail.setText(text[:320])
        self.detail.setToolTip(text)

    def select(self):
        second = self.ai_btn.isChecked()
        self.open_btn.setVisible(second)
        self.quick.setVisible(bool(second and self.second))
        self.new_btn.setVisible(bool(WIN and second and self.second))
        self.canvas.frame = self.viewer.frame if second else None
        self.canvas.message = "Linux-Desktop" if second else "Hauptdesktop · keine Live-Vorschau"
        self.canvas.update()
        self.name.setText("KI-DESKTOP   /   LINUX" if second else "HAUPTDESKTOP")
        self.hint.setText(("Linux-Apps mit eigener Maus und Tastatur. Dein Hauptdesktop bleibt frei."
                           if second else "Die KI nutzt deine Maus und Tastatur auf dem aktuellen Bildschirm."))
        self.state.setText("Bereit")
        self.status("Das Fenster lässt sich über Win + Tab verschieben." if second and WIN else
                    "Die Steuerung beginnt erst nach dem Start.")
        if second and not self.second:
            self.state.setText("Desktop aus")
            self.open_btn.setText("Desktop starten")
            self.status("Starte die Linux-Sitzung, um das Livebild zu sehen.")
        elif second:
            self.open_btn.setText("Eigenes Fenster")
            self.state.setText("Live  ·  1280 × 720")

    def initialize(self):
        self.loading = True
        self.state.setText("Desktop startet …")
        self.controls(False)
        def boot():
            try:
                self.bus.ready.emit(Desktop("second"))
            except Exception as exc:
                self.bus.failed.emit(str(exc))
        threading.Thread(target=boot,daemon=True).start()

    def ready(self,desk):
        self.second = desk
        self.loading = False
        self.controls(True)
        self.select()
        self.status("Linux-Home: "+desk.driver.home+"   ·   Windows-Apps via Wine")
        self.worker = threading.Thread(target=self.stream,daemon=True)
        self.worker.start()
        if self.pending:
            self.start()

    def failed(self,msg):
        self.loading = False
        self.controls(True)
        self.state.setText("Start fehlgeschlagen")
        self.status(msg)

    def stream(self):
        last = 0
        while not self.closing.is_set():
            try:
                try:
                    a = self.inputs.get(timeout=.03)
                    if not self.busy:
                        self.second.batch([a])
                except queue.Empty:
                    pass
                if self.live.is_set() and time.monotonic()-last > (.055 if self.busy else .15):
                    last = time.monotonic()
                    self.bus.frame.emit(self.second.driver.screen())
            except Exception as exc:
                if not self.closing.is_set():
                    self.bus.log.emit(str(exc))
                self.closing.wait(.5)

    def show_frame(self,img):
        q = QImage(img.tobytes(),img.width,img.height,img.width*3,QImage.Format_RGB888).copy()
        self.viewer.frame = q
        self.viewer.update()
        if self.ai_btn.isChecked():
            self.canvas.frame = q
            self.canvas.update()

    def manual(self,a):
        if self.busy:
            self.cancel()
        elif not self.inputs.full():
            self.inputs.put_nowait(a)

    def launch(self,args):
        self.manual(dict(op="open",argv=args))
        self.status("Starte "+args[0])

    def windows_app(self):
        path,_ = QFileDialog.getOpenFileName(self,"Mit Wine öffnen","","Programme (*.exe *.EXE)")
        if path:
            if WIN:
                if len(path)<3 or path[1]!=":":
                    self.status("Bitte eine lokale EXE auf einem Laufwerk wählen.")
                    return
                path = "/mnt/"+path[0].lower()+path[2:]
            self.launch([path])

    def new_workspace(self):
        # Create the top-level HWND only after Windows switches workspaces.
        if self.viewer.isVisible():
            self.status("Das Fenster ist bereits geöffnet. Mit Win + Tab verschieben.")
            return
        from .windows import shortcut
        self.viewer.destroy()
        shortcut("win+ctrl+d")
        self.new_btn.setEnabled(False)
        QTimer.singleShot(900,self.open_on_workspace)

    def open_on_workspace(self):
        if not self.closing.is_set():
            self.viewer.showMaximized()
            self.viewer.activateWindow()
            self.new_btn.setEnabled(not self.busy)
            self.status("Mit Win + Tab wechseln oder das Fenster bei Bedarf verschieben.")

    def popout(self):
        if not self.second:
            self.pending = False
            self.initialize()
            return
        self.viewer.showNormal()
        self.viewer.raise_()
        self.viewer.activateWindow()

    def activity(self,action):
        if not self.active:
            return
        if self.active.target == "main":
            self.overlay.record(action,(self.active.width,self.active.height))
        else:
            self.viewer.trail.record(action)

    def tick(self):
        if time.monotonic()-self.viewer.trail.last < 1.25:
            self.canvas.update()
            self.viewer.update()
        if self.busy and self.esc.poll():
            self.cancel()
        if ((self.ai_btn.isChecked() and not self.isMinimized()) or
                (self.viewer.isVisible() and not self.viewer.isMinimized())):
            self.live.set()
        else:
            self.live.clear()

    def controls(self,enabled):
        for widget in (self.ai_btn,self.main_btn,self.go,self.goal,self.model,self.confirm,self.open_btn,self.new_btn):
            widget.setEnabled(enabled)
        self.quick.setEnabled(enabled)
        self.follow.setEnabled(enabled)
        self.stop_btn.setEnabled(self.busy)

    def start(self):
        goal = self.goal.toPlainText().strip()
        if not goal:
            self.goal.setFocus()
            self.status("Bitte zuerst einen Auftrag eingeben.")
            return
        main = self.main_btn.isChecked()
        if not main and not self.second:
            self.pending = True
            self.initialize()
            return
        cloud = self.model.currentIndex()==0
        review = self.confirm.isChecked()
        note = ("Hauptdesktop: Maus und Tastatur werden gemeinsam genutzt." if main
                else "KI-Desktop: Linux-Apps haben die Rechte des Linux-Benutzers.")
        note += ("\n\nCodex erhält Auftrag, Screenshots, Fenstertitel und letzte Aktionen."
                 if cloud else "\n\nScreenshots und Auftrag gehen an Ollama auf diesem PC.")
        if not review:
            note += "\n\nAutomatische Ausführung inklusive Programmstarts ohne Einzelprüfung."
        if QMessageBox.question(self,"Auftrag starten?",note,QMessageBox.Yes|QMessageBox.Cancel,
                                QMessageBox.Cancel) != QMessageBox.Yes:
            return
        try:
            self.active = Desktop("main") if main else self.second
        except Exception as exc:
            self.failed(str(exc))
            return
        self.active.stop.clear()
        self.active.visible = self.follow.isChecked()
        if main and WIN:
            import win32api
            self.active.pointer = win32api.GetCursorPos()
        self.active.observe = self.bus.activity.emit if self.active.visible else lambda _: None
        self.busy = True
        self.controls(False)
        self.state.setText("KI arbeitet")
        if main:
            self.showMinimized()
        def execute():
            try:
                if main:
                    self.active.stop.wait(.55)
                result = agent.run(self.active,goal,agent.codex if cloud else agent.ollama,
                                   self.bus.log.emit, self.ask if review else lambda _:True)
            except Exception as exc:
                result = str(exc)
            self.bus.done.emit(result)
        threading.Thread(target=execute,daemon=True).start()

    def ask(self,actions):
        event,answer = threading.Event(),[]
        self.bus.review.emit((actions,event,answer))
        while not event.wait(.1):
            self.active.check()
        if WIN or self.active.target=="main":
            self.active.stop.wait(.5)
        return answer[0]

    def review(self,request):
        actions,event,answer = request
        if not self.busy or self.active.stop.is_set():
            answer.append(False)
            event.set()
            return
        self.dialog = QDialog(self if not self.isMinimized() else None)
        self.dialog.setWindowTitle("Aktionen freigeben")
        self.dialog.resize(590,360)
        layout = QVBoxLayout(self.dialog)
        target = "Hauptdesktop" if self.active.target == "main" else "KI-Desktop"
        layout.addWidget(label(f"{target}  /  {len(actions)} Aktionen","status"))
        listing = QPlainTextEdit()
        listing.setReadOnly(True)
        if "files" in actions[0] and isinstance(actions[0]["files"],dict):
            listing.setPlainText("\n\n".join(f"── {name} ──\n{code}" for name,code in actions[0]["files"].items()))
        else:
            listing.setPlainText("\n\n".join(json.dumps(a,ensure_ascii=False) for a in actions))
        layout.addWidget(listing)
        buttons = QDialogButtonBox()
        buttons.addButton("Ausführen",QDialogButtonBox.AcceptRole)
        cancel = buttons.addButton("Abbrechen",QDialogButtonBox.RejectRole)
        cancel.setDefault(True)
        buttons.accepted.connect(self.dialog.accept)
        buttons.rejected.connect(self.dialog.reject)
        layout.addWidget(buttons)
        answer.append(self.dialog.exec()==QDialog.Accepted)
        self.dialog = None
        event.set()

    def cancel(self):
        if self.active:
            self.active.stop.set()
            self.state.setText("Stoppe …")
            if self.dialog:
                self.dialog.reject()

    def finish(self,text):
        self.overlay.hide()
        self.active.visible = False
        self.active.observe = lambda _: None
        self.active.stop.clear()
        if self.active.target=="main":
            self.active.close()
            self.showNormal()
        self.busy = False
        self.active = None
        self.controls(True)
        self.state.setText("Auftrag beendet")
        self.status(text)

    def closeEvent(self,event):
        if self.busy or self.loading:
            self.cancel()
            event.ignore()
            return
        if self.second:
            if QMessageBox.question(self,"Sitzung beenden?",
                    "Alle Apps auf dem KI-Desktop werden geschlossen. Ungespeicherte Arbeit kann verloren gehen.",
                    QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel) != QMessageBox.Yes:
                event.ignore()
                return
            self.closing.set()
            self.worker.join(2)
            self.viewer.close()
            self.second.close()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    if WIN:
        from .winpanel import WindowsPanel
        panel = WindowsPanel()
    else:
        panel = Panel()
    panel.show()
    if WIN and "--desktop" in sys.argv:
        def enter():
            try:
                panel.enter()
            except Exception as exc:
                panel.status(exc)
        QTimer.singleShot(150,enter)
    sys.exit(app.exec())
