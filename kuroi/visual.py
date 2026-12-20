"""Local paint-only feedback. No extra inference calls or input injection."""
import time
from PySide6.QtCore import QPointF, Qt, QTimer, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QPolygonF
from PySide6.QtWidgets import QWidget


class Trail:
    def __init__(self):
        self.points = []
        self.pulse = None
        self.caption = ""
        self.last = 0

    def record(self, action):
        now = time.monotonic()
        op = action["op"]
        if op in ("move","drag","click","scroll"):
            pos = QPointF(action["x"],action["y"])
            self.points.append((now,pos))
            self.points = self.points[-32:]
            if op in ("click","drag","scroll"):
                self.pulse = now,pos
            if op == "drag":
                self.points.append((now,QPointF(action["to_x"],action["to_y"])))
        self.last = now
        self.caption = {"move":"Maus", "click":"Klick", "drag":"Ziehen", "type":"Tippen",
                        "scroll":"Scrollen","key":"Tastatur","open":"App starten",
                        "focus":"Fenster wechseln","wait":"Warten"}.get(op,"")

    def paint(self,p,area,size):
        now = time.monotonic()
        if now-self.last > 1.15:
            return False
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setClipRect(area)
        def local(v):
            return area.topLeft()+QPointF(v.x()*area.width()/size[0],v.y()*area.height()/size[1])
        points = [(t,local(pt)) for t,pt in self.points if now-t<.36]
        for (t,a),(_,b) in zip(points,points[1:]):
            p.setPen(QPen(QColor(91,241,207,int(185*(1-(now-t)/.36))),4,Qt.SolidLine,Qt.RoundCap))
            p.drawLine(a,b)
        if self.pulse and now-self.pulse[0]<.65:
            k = (now-self.pulse[0])/.65
            p.setPen(QPen(QColor(112,250,209,int(255*(1-k))),3))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(local(self.pulse[1]),9+30*k,9+30*k)
        if self.points and now-self.points[-1][0]<.8:
            tip = local(self.points[-1][1])
            p.setPen(QPen(QColor("#09231e"),1.5))
            p.setBrush(QColor("#76fed2"))
            p.drawPolygon(QPolygonF([tip+QPointF(x,y) for x,y in
                           [(0,0),(3,21),(8,15),(13,24),(17,22),(12,13),(20,13)]]))
        if self.caption:
            chip = QRectF(area.left()+14,area.bottom()-45,160,31)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(12,28,33,226))
            p.drawRoundedRect(chip,12,12)
            p.setPen(QColor("#8df5d9"))
            p.drawText(chip,Qt.AlignCenter,"KI  ·  "+self.caption)
        p.restore()
        return True


class Overlay(QWidget):
    def __init__(self):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|
                         Qt.WindowTransparentForInput|Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.trail = Trail()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)

    def record(self,a,size):
        self.size_px = size
        self.trail.record(a)
        if not self.isVisible():
            self.setGeometry(self.screen().geometry())
            self.show()
            self.timer.start(16)
        self.update()

    def refresh(self):
        if time.monotonic()-self.trail.last>1.16:
            self.timer.stop()
            self.hide()
        else:
            self.update()

    def paintEvent(self,event):
        p = QPainter(self)
        self.trail.paint(p,QRectF(self.rect()),self.size_px)
        p.end()
