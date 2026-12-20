"""Optional local viewer for an MCP client. The transport stays on stdio."""
import threading
import time

from PySide6.QtCore import QTimer
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
from .ui import Bus, Screen, Escape, Overlay
from .desktop import WIN


def watch(desk, server):
    app = QApplication([])
    bus = Bus()
    esc = Escape()
    closed = threading.Event()
    screen = Screen()
    screen.setWindowTitle("KuroiDesk  ·  MCP  ·  2 × Esc zum Stoppen")
    screen.resize(1120,630)
    overlay = Overlay()
    app.setQuitOnLastWindowClosed(False)
    second = not WIN and desk.target=="second"
    started = False
    desk.visible = True
    desk.observe = bus.activity.emit

    def show(frame):
        screen.frame = QImage(frame.tobytes(),frame.width,frame.height,frame.width*3,
                              QImage.Format_RGB888).copy()
        screen.update()

    def activity(a):
        if second:
            screen.trail.record(a)
        else:
            overlay.record(a,(desk.width,desk.height))

    def poll():
        nonlocal started
        if closed.is_set():
            app.quit()
            return
        if desk.instance is None:
            return
        if not started:
            started = True
            if second:
                screen.show()
                threading.Thread(target=stream,daemon=True).start()
        if esc.poll() or (second and not screen.isVisible()):
            desk.stop.set()
            screen.setWindowTitle("KuroiDesk  ·  MCP gestoppt")
        if second and time.monotonic()-screen.trail.last < 1.3:
            screen.update()

    def serve():
        try:
            server.run(transport="stdio")
        finally:
            closed.set()

    def stream():
        while not closed.wait(.07) and not desk.stop.is_set():
            try:
                bus.frame.emit(desk.snapshot())
            except InterruptedError:
                return

    bus.frame.connect(show)
    bus.activity.connect(activity)
    timer = QTimer()
    timer.timeout.connect(poll)
    timer.start(25)
    threading.Thread(target=serve,daemon=True).start()
    app.exec()
