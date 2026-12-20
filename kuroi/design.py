"""Shared light appearance, scalable glyphs and small native Qt interactions."""
from PySide6.QtCore import Qt, QRectF, QSize, QVariantAnimation, QEasingCurve, QEvent
from PySide6.QtGui import QPixmap,QIcon,QPainter,QColor,QFont
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QCheckBox,QComboBox,QWidget,QLabel,QFrame,
    QPushButton,QGraphicsDropShadowEffect,QSizePolicy)

STYLE = """
QMainWindow, QDialog, QMessageBox {background:#f3f5fa;}
QWidget {color:#171a24;font-family:"Segoe UI Variable Text","Segoe UI","DejaVu Sans";
 font-size:14px; selection-background-color:#1574fa;selection-color:white;}
QWidget#root {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #f7f9fc,stop:0.6 #eff3fb,stop:1 #f1f0fa);}
QFrame#card {background:rgba(255,255,255,249);border:1px solid #ffffff;border-radius:25px;}
QFrame#well {background:#f6f7fa;border-radius:18px;border:1px solid #e8ebf2;}
QFrame#well[focused=true] {border:1px solid #599aff;background:#fbfdff;}
QWidget#segments {background:#eef0f5;border-radius:13px;}
QLabel {background:transparent;}
QLabel#brand {font-size:23px;font-weight:700;letter-spacing:-.8px;}
QLabel#title {font-size:25px;font-weight:700;letter-spacing:-.8px;}
QLabel#heading {font-size:18px;font-weight:650;letter-spacing:-.4px;}
QLabel#sub {color:#626b7e;font-size:13px;}
QLabel#label {color:#6b7487;font-weight:600;font-size:12px;letter-spacing:.6px;}
QLabel#status {color:#217253;font-weight:600;font-size:13px;}
QLabel#white {color:white;font-weight:650;font-size:25px;letter-spacing:-.7px;}
QLabel#ice {color:#f8fbff;font-weight:500;font-size:13px;}
QLabel#pill {color:#1752b6;background:#e7f1ff;border-radius:10px;padding:5px 8px;font-size:12px;font-weight:600;}
QPlainTextEdit,QListWidget,QLineEdit {border:1px solid #e0e5ee;background:white;
 border-radius:12px;padding:9px;color:#1b2233;}
QPlainTextEdit:focus,QLineEdit:focus {border:1px solid #2280ff;}
QPlainTextEdit#goal {border:0;background:transparent;padding:0px;font-size:17px;}
QPlainTextEdit#history {border:0;background:transparent;padding:0;color:#505a70;font-size:13px;}
QPushButton, QComboBox {border:1px solid #e5e9f1;border-radius:12px;
 background:#fff;padding:9px 13px;font-weight:600;}
QPushButton:hover, QComboBox:hover {background:#eff4fe;}
QPushButton:pressed {background:#deebfd;}
QPushButton:checked {background:#e8f2ff;color:#0060d8;border-color:#bcdaff;}
QPushButton#segment {background:transparent;text-align:center;border:0;border-radius:10px;
 color:#616779;padding:8px;font-size:14px;}
QPushButton#segment:checked {background:white;color:#1066df;}
QPushButton#segment:hover:!checked {background:rgba(255,255,255,115);}
QPushButton#go {color:white;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,
 stop:0 #0a83ff,stop:1 #2466f1);border:0;border-radius:16px;font-weight:650;padding:13px;font-size:16px;}
QPushButton#go:hover {background:#096afb;}
QPushButton#go:pressed {background:#064fd7;}
QPushButton#stop {background:#ffebe9;border:0;border-radius:16px;color:#c02e27;padding:8px 16px;}
QPushButton#stop:disabled {background:#e9ecf2;color:#868da0;}
QPushButton#glass {background:rgba(255,255,255,218);border:1px solid rgba(255,255,255,216);
 color:#1249ae;border-radius:15px;padding:6px 15px;font-size:13px;}
QPushButton#glass:hover {background:white;}
QPushButton#flat {border:0;color:#006de0;padding:5px;background:transparent;font-size:13px;}
QPushButton#flat:hover {background:#eaf3ff;}
QPushButton#entry {background:transparent;border:0;padding:0;border-radius:10px;}
QPushButton#entry:hover {background:#f1f6fc;}
QPushButton#entry:pressed {background:#e6effc;}
QComboBox#menu {border:0;background:#eef3fb;color:#195fc0;padding:8px 28px 8px 12px;font-size:13px;}
QComboBox#model {border:1px solid #e5e9f2;background:#fff;padding:6px 28px 6px 10px;font-size:13px;}
QComboBox#menu::drop-down,QComboBox#model::drop-down {width:0;border:0;}
QComboBox QAbstractItemView {background:white;color:#162037;border:1px solid #e4e6ed;
 outline:0;selection-background-color:#e7f1ff;selection-color:#165db6;padding:6px;}
QComboBox QAbstractItemView::item {min-height:32px;}
QCheckBox {spacing:8px;color:#252b36;}
QPushButton:disabled,QPushButton#go:disabled,QPushButton#segment:disabled,QPushButton#glass:disabled
 {background:#edf0f5;color:#939bad;border:0;}
QPushButton:focus,QComboBox:focus {border:1px solid #529dff;}
QScrollBar:vertical {background:transparent;width:8px;margin:2px;}
QScrollBar::handle:vertical {background:#c9d0df;border-radius:4px;min-height:20px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QToolTip {color:#232a38;background:white;border:1px solid #e1e6f1;padding:5px;}
"""

PATHS = {
    "monitor":"M5 4H19Q21 4 21 6V15Q21 17 19 17H5Q3 17 3 15V6Q3 4 5 4ZM12 17V21M8 21H16",
    "layers":"M12 3L22 8L12 13L2 8ZM2 12L12 17L22 12M2 16L12 21L22 16",
    "box":"M12 2L21 7V17L12 22L3 17V7ZM3 7L12 12L21 7M12 12V22M8 5L17 10",
    "grid":"M4 3H9V9H3V4Q3 3 4 3ZM15 3H20Q21 3 21 4V9H15ZM3 15H9V21H4Q3 21 3 20ZM15 15H21V20Q21 21 20 21H15Z",
    "power":"M12 2V11M6.5 5A9 9 0 1 0 17.5 5",
    "folder":"M2 7Q2 5 4 5H9L11 7H20Q22 7 22 9V17Q22 20 19 20H5Q2 20 2 17ZM3 10H21",
    "arrow":"M6 17L17 6M6 6H17V17",
    "up":"M12 20V4M5 11L12 4L19 11",
    "right":"M9 5L16 12L9 19",
    "down":"M6 9L12 15L18 9",
    "mic":"M9 5A3 3 0 0 1 15 5V11A3 3 0 0 1 9 11ZM5 10V11A7 7 0 0 0 19 11V10M12 18V22",
    "cursor":"M4 3L20 12L13 13L11 21Z",
    "check":"M12 2L20 5V11Q20 18 12 22Q4 18 4 11V5ZM8.5 11.5L11 14L16 9",
    "clock":"M12 3A9 9 0 1 1 11.99 3M12 7V12L16 14",
    "cloud":"M7 18H18A4 4 0 0 0 18 10A6.5 6.5 0 0 0 5 10A4.1 4.1 0 0 0 7 18Z",
    "local":"M6 4H18Q20 4 20 6V18Q20 20 18 20H6Q4 20 4 18V6Q4 4 6 4ZM9 9H15V15H9ZM9 2V4M15 2V4M9 20V22M15 20V22",
    "play":"M7 4L20 12L7 20Z",
    "code":"M7 7L2 12L7 17M17 7L22 12L17 17M14 4L10 20",
    "controls":"M3 7H12M18 7H21M3 17H7M13 17H21M15 4A3 3 0 1 1 14.99 4M10 14A3 3 0 1 1 9.99 14",
}


def svg(body,side=24,size=24):
    data = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {side} {side}">{body}</svg>'
    pm = QPixmap(size*2,size*2)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    QSvgRenderer(data.encode()).render(painter)
    painter.end()
    pm.setDevicePixelRatio(2)
    return pm


def glyph(name,color="#126ce7",size=20):
    return svg(f'<path d="{PATHS[name]}" stroke="{color}" stroke-width="1.85" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',size=size)


def mark(size=44):
    return svg("""<defs>
    <linearGradient id="a" x1="0" x2=".8" y1="0" y2="1">
    <stop stop-color="#35cdfb"/><stop offset=".52" stop-color="#187dfa"/><stop offset="1" stop-color="#5141ec"/></linearGradient>
    <linearGradient id="b" x1="0" y1="0" x2=".5" y2="1">
    <stop stop-color="#fff"/><stop offset="1" stop-color="#c5f8ff"/></linearGradient>
    </defs><rect x="1" y="1" width="98" height="98" rx="26" fill="url(#a)"/>
    <path d="M17 54 Q14 58 20 62 L44 77 Q50 81 56 77 L80 62 Q86 58 83 54 L50 34Z" fill="#9befff"/>
    <path d="M17 45 Q14 49 20 53 L44 68 Q50 72 56 68 L80 53 Q86 49 83 45 L50 25Z" fill="#3275f5"/>
    <path d="M19 36 L44 21 Q50 17 56 21 L81 36 Q88 41 81 45 L56 60 Q50 64 44 60 L19 45 Q12 41 19 36" fill="url(#b)"/>""",100,size)


def shadow(widget,blur=29,y=7,strength=18):
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0,y)
    effect.setColor(QColor(41,63,110,strength))
    widget.setGraphicsEffect(effect)


def icon_label(name,color,size):
    label = QLabel()
    label.setPixmap(glyph(name,color,size))
    return label


class Switch(QCheckBox):
    """The entire row responds to keyboard and pointer input."""
    def __init__(self,text,symbol):
        super().__init__(text)
        self.symbol = glyph(symbol,"#57657d",20)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(39)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        self.value = 0.
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(155)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self._step)
        self.toggled.connect(self._slide)

    def hitButton(self,point):
        return self.rect().contains(point)

    def _slide(self,checked):
        self.anim.stop()
        if not self.isVisible():
            self._step(float(checked))
            return
        self.anim.setStartValue(self.value)
        self.anim.setEndValue(float(checked))
        self.anim.start()

    def _step(self,v):
        self.value = v
        self.update()

    def paintEvent(self,_):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(.55)
        y = self.height()/2
        p.drawPixmap(1,int(y-10),self.symbol)
        p.setPen(QColor("#1b2230"))
        p.drawText(31,0,self.width()-86,self.height(),Qt.AlignVCenter|Qt.AlignLeft,self.text())
        v = self.value
        x = self.width()-46
        p.setPen(Qt.NoPen)
        if self.hasFocus() and self.testAttribute(Qt.WA_KeyboardFocusChange):
            p.setBrush(QColor("#b5d5ff"))
            p.drawRoundedRect(QRectF(x-3,y-15,49,30),15,15)
        p.setBrush(QColor.fromRgbF(.85-.65*v,.86-.08*v,.89-.55*v))
        p.drawRoundedRect(QRectF(x,y-12,43,24),12,12)
        p.setBrush(QColor(0,0,0,32))
        p.drawEllipse(QRectF(x+2+19*v,y-9,20,20))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(x+2+19*v,y-10,20,20))
        p.end()


class Menu(QComboBox):
    def __init__(self,choices,model=False):
        super().__init__()
        self.setObjectName("model" if model else "menu")
        self.setCursor(Qt.PointingHandCursor)
        self.chevron = glyph("down","#526784",15)
        for text,kind in choices:
            self.addItem(QIcon(glyph(kind,"#2573e7",17)),text)
        self.setIconSize(QSize(17,17))
        self.setMinimumWidth(max(self.fontMetrics().horizontalAdvance(t) for t,_ in choices)+88)
        self.setFixedHeight(36 if model else 38)

    def paintEvent(self,event):
        super().paintEvent(event)
        p = QPainter(self)
        p.drawPixmap(self.width()-24,(self.height()-15)//2,self.chevron)
        p.end()


class Entry(QPushButton):
    def __init__(self,name,kind,color,slot):
        super().__init__()
        self.setObjectName("entry")
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(slot)
        self.setFixedHeight(48)
        self.setAccessibleName(name)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        self.name,self.detail = name,""
        self.icon_image = glyph(kind,"#ffffff",19)
        self.tint = QColor(color)
        self.arrow = glyph("right","#abb2c1",15)

    def set_detail(self,s):
        self.setToolTip(s)
        self.detail = s
        self.update()

    def paintEvent(self,event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(.52)
        p.setPen(Qt.NoPen)
        p.setBrush(self.tint)
        p.drawRoundedRect(5,9,30,30,9,9)
        p.drawPixmap(11,14,self.icon_image)
        p.setPen(QColor("#202536"))
        f = self.font()
        f.setWeight(QFont.Medium)
        p.setFont(f)
        p.drawText(47,0,self.width()-75,48,Qt.AlignVCenter,self.name)
        right = self.width()-27
        room = max(0,right-60-p.fontMetrics().horizontalAdvance(self.name))
        p.setPen(QColor("#6b7486"))
        p.drawText(right-room,0,room,48,Qt.AlignVCenter|Qt.AlignRight,
                   p.fontMetrics().elidedText(self.detail,Qt.ElideMiddle,room))
        p.drawPixmap(self.width()-20,16,self.arrow)
        p.end()


class Well(QFrame):
    def __init__(self,editor):
        super().__init__()
        self.setObjectName("well")
        editor.installEventFilter(self)

    def eventFilter(self,obj,event):
        if event.type() in (QEvent.FocusIn,QEvent.FocusOut):
            self.setProperty("focused",event.type()==QEvent.FocusIn)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()
        return False


class Aurora(QWidget):
    """A clipped, resolution-independent ribbon behind the desktop information."""
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(147)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred)
        self.shift = 0.
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(440)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self.move_wave)

    def slide(self,on):
        self.anim.stop()
        self.anim.setStartValue(self.shift)
        self.anim.setEndValue(float(on))
        self.anim.start()

    def move_wave(self,value):
        self.shift = value
        self.update()

    def paintEvent(self,event):
        from PySide6.QtGui import QLinearGradient,QPainterPath
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        mask = QPainterPath()
        mask.addRoundedRect(QRectF(self.rect()),20,20)
        p.setClipPath(mask)
        p.scale(self.width()/436,self.height()/160)
        def fill(x,y,xx,yy,colors):
            g = QLinearGradient(x,y,xx,yy)
            for i,c in enumerate(colors):
                g.setColorAt(i/(len(colors)-1),QColor(c))
            return g
        p.fillRect(0,0,436,160,fill(0,140,418,10,["#1d46b6","#225edb","#268dff","#86effa"]))
        p.translate(-25*self.shift,0)
        def wave(start,segments,gradient):
            path = QPainterPath()
            path.moveTo(*start)
            for segment in segments:
                path.cubicTo(*segment)
            p.fillPath(path,gradient)
        wave((70,180),[(240,148,280,45,375,-4),(427,-36,460,-28,510,-10),
                       (530,65,521,124,489,180)],fill(281,17,332,135,["#c5fcff","#44d9ff","#0086fb","#3052ef"]))
        wave((60,180),[(220,147,244,89,355,72),(414,63,448,22,510,-9),
                       (515,67,500,118,510,180)],fill(260,50,335,163,["#e2feff","#69d4ff","#3283fe","#1a43c6"]))
        wave((184,185),[(286,105,347,191,397,85),(412,47,471,48,518,42),
                        (510,79,510,116,510,185)],fill(340,92,432,174,["#f2f1ff","#b0baff","#825fff","#4c3ed9"]))
        wave((302,190),[(381,152,356,83,446,64),(487,53,506,17,522,6),
                        (533,88,500,135,490,190)],fill(381,73,468,144,["#f3cfff","#b388ff","#7660f1"]))
        p.end()
