"""Opt-in Windows integration check. Exercise only an owned scratch window."""
import time
from PySide6.QtWidgets import QApplication,QLineEdit
from PySide6.QtCore import Qt
from .desktop import Desktop
from . import spaces
import win32api
import win32gui


def run():
    app = QApplication.instance() or QApplication([])
    origin, cursor = spaces.current(),win32api.GetCursorPos()
    desk = Desktop("second")
    target = desk.driver.id
    box = QLineEdit()
    box.setWindowTitle("KuroiDesk · Windows-Selbsttest")
    box.resize(460,72)
    box.setPlaceholderText("Windows-Eingabe prüfen …")
    box.setWindowFlag(Qt.WindowStaysOnTopHint)
    last = None

    def pump(seconds):
        end = time.monotonic()+seconds
        while time.monotonic()<end:
            app.processEvents()
            time.sleep(.01)
    try:
        box.show()
        box.raise_()
        box.activateWindow()
        pump(.4)
        handle = int(box.winId())
        with spaces.manager() as manager:
            if manager.owner(handle)!=target:
                raise RuntimeError("Testfenster auf falschem Desktop")
        if not any(w["id"]==handle for w in desk.batch([{"op":"windows"}])[0]):
            raise RuntimeError("Fenster fehlt")
        factor = box.devicePixelRatioF()
        center = box.mapToGlobal(box.rect().center())
        last = round(center.x()*factor),round(center.y()*factor)
        if win32gui.WindowFromPoint(last)!=handle:
            raise RuntimeError("Testfenster verdeckt")
        desk.batch([dict(op="click",x=last[0],y=last[1])])
        pump(.15)
        if win32gui.GetForegroundWindow()!=handle:
            raise RuntimeError("Test hat keinen Fokus")
        desk.batch([dict(op="type",text="Kuroi 42"),dict(op="hold",keys="shift",ms=50)])
        pump(.15)
        if box.text()!="Kuroi 42":
            raise RuntimeError("Falscher Eingabetext")
        desk.snapshot()
        box.close()
        if spaces.current()==target and origin!=target:
            spaces.back()
            try:
                desk.check()
            except InterruptedError:
                return 0
            raise RuntimeError("Desktopwechsel wurde nicht erkannt.")
        return 0
    finally:
        box.close()
        desk.close()
        if last and win32api.GetCursorPos()==last:
            win32api.SetCursorPos(cursor)
        if spaces.current()==target and origin!=target:
            spaces.back()
