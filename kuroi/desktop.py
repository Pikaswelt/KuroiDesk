"""One immutable target per session. No fallback between displays."""
import base64
import io
import json

from pathlib import Path
import re
import subprocess as sp
import sys
import threading
import time


from PIL import Image

WIN = sys.platform == "win32"
HIDDEN = sp.CREATE_NO_WINDOW if WIN else 0
OPS = {"move", "click", "scroll", "drag", "open", "focus", "windows", "type", "key", "wait", "hold"}
XKEY = dict(ctrl="ctrl", alt="alt", shift="shift", super="Super_L", win="Super_L",
            esc="Escape", escape="Escape", enter="Return", backspace="BackSpace",
            pageup="Prior", pagedown="Next", space="space", delete="Delete",
            tab="Tab", left="Left", right="Right", up="Up", down="Down", home="Home",
            end="End", insert="Insert")


class XSession:
    def __init__(self, target):
        worker = Path(__file__).with_name("xworker.py").resolve()
        cmd = [sys.executable, "-u", str(worker), target]
        if WIN:
            raise RuntimeError("X11 ist nur unter Linux verfügbar.")
        self.proc = sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE, creationflags=HIDDEN)
        self.lock = threading.Lock()
        try:
            info = self.read()
            self.width, self.height, self.home = info["width"], info["height"], info["home"]
        except Exception:
            self.close()
            raise

    def read(self):
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("Linux-Desktop beendet. X11-Pakete prüfen.")
        reply = json.loads(line)
        if "error" in reply:
            raise RuntimeError(reply["error"])
        return reply["ok"]

    def execute(self, a, check):
        with self.lock:
            check()
            if a["op"] == "key":
                def key(k):
                    return XKEY.get(k, k.upper() if re.fullmatch("f[0-9]+", k) else k)
                a = dict(a, keys="+".join(key(k) for k in a["keys"].lower().split("+")))
            self.proc.stdin.write((json.dumps(a) + "\n").encode())
            self.proc.stdin.flush()
            return self.read()

    def screen(self):
        data = self.execute({"op":"screen"}, lambda: None)
        with Image.open(io.BytesIO(base64.b64decode(data))) as image:
            return image.convert("RGB")

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(4)
        except sp.TimeoutExpired:
            self.proc.terminate()
            self.proc.wait(3)
        self.proc.stdout.close()


class Desktop:
    def __init__(self, target):
        if target not in ("main", "second"):
            raise ValueError("Keine gültige Anzeige")
        self.target = target
        if WIN:
            from .windows import Windows
            self.driver = Windows(target)
        else:
            self.driver = XSession(target)
        self.width, self.height = self.driver.width, self.driver.height
        self.stop = threading.Event()
        self.observe = lambda action: None
        self.visible = False
        self.pointer = (self.width // 2, self.height // 2)

    def close(self):
        self.stop.set()
        self.driver.close()

    def check(self):
        if self.stop.is_set():
            raise InterruptedError("Gestoppt")
        if WIN and getattr(self.driver,"native",False) is True:
            self.driver.check()

    def validate(self, a):
        if WIN and isinstance(a,dict) and a.get("op")=="engine":
            from .engines import installed
            if a.get("name") not in installed() or not isinstance(a.get("project",""),str):
                raise ValueError("Unbekannte Engine oder ungültiger Projektpfad.")
            return
        if not isinstance(a, dict) or a.get("op") not in OPS:
            raise ValueError("Ungültige Aktion")
        op = a["op"]
        def integer(key, lo, hi, default=None):
            value = a.get(key, default)
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError(f"{key} außerhalb {lo}…{hi}")
        if op in ("move", "click", "scroll", "drag"):
            for prefix in (["", "to_"] if op == "drag" else [""]):
                integer(prefix + "x", 0, self.width-1)
                integer(prefix + "y", 0, self.height-1)
        if op == "click":
            integer("count", 1, 3, 1)
            if a.get("button", "left") not in ("left", "middle", "right"):
                raise ValueError("Ungültige Maustaste")
        if op == "scroll":
            integer("delta", -20, 20)
            if not a["delta"]:
                raise ValueError("delta darf nicht null sein")
        if op == "wait":
            integer("ms", 0, 5000)
        if op == "focus":
            integer("id", 1, 2**63-1)
        if op == "key" and not re.fullmatch(r"[a-zA-Z0-9_]{1,18}(\+[a-zA-Z0-9_]{1,18}){0,4}", a.get("keys","")):
            raise ValueError("Ungültige Tastenkombination")
        if op == "type" and (not isinstance(a.get("text"),str) or not 1 <= len(a["text"]) <= 4096
                             or "\0" in a["text"]):
            raise ValueError("Text muss 1 bis 4096 Zeichen umfassen.")
        if op == "hold":
            if not WIN:
                raise ValueError("hold ist nur unter Windows verfügbar")
            integer("ms",10,3000)
            if not re.fullmatch(r"[a-zA-Z0-9_]{1,18}(\+[a-zA-Z0-9_]{1,18}){0,3}",a.get("keys","")):
                raise ValueError("Ungültige Taste")
        if op == "open":
            argv = a.get("argv")
            if not isinstance(argv,list) or not 1 <= len(argv) <= 64 or not all(
                    isinstance(s,str) and 0 < len(s) <= 4096 and "\0" not in s for s in argv):
                raise ValueError("argv muss eine Liste von Programm und Argumenten sein.")

    def point(self, x, y):
        if self.visible:
            sx, sy = self.pointer
            distance = ((x-sx)**2+(y-sy)**2)**.5
            duration = min(.24, distance/2500)
            start = time.monotonic()
            while duration > .025:
                self.check()
                t = (time.monotonic()-start)/duration
                if t >= 1:
                    break
                t = t*t*(3-2*t)
                step = dict(op="move",x=round(sx+(x-sx)*t),y=round(sy+(y-sy)*t))
                self.driver.execute(step,self.check)
                self.observe(step)
                self.stop.wait(.012)
        self.pointer = (x,y)

    def batch(self, actions, log=lambda _: None):
        self.check()
        if not isinstance(actions,list) or not 1 <= len(actions) <= 24:
            raise ValueError("1 bis 24 Aktionen pro Paket")
        for a in actions:
            self.validate(a)
        results = []
        for a in actions:
            self.check()
            log(a["op"])
            if a["op"] in ("move","click","scroll","drag"):
                self.point(a["x"],a["y"])
            if a["op"] != "windows":
                self.observe(a)
            if a["op"] == "drag":
                self.pointer = a["to_x"],a["to_y"]
            if a["op"] == "wait":
                self.stop.wait(a["ms"] / 1000)
                result = True
            elif a["op"] == "type" and isinstance(self.driver, XSession):
                for i in range(0,len(a["text"]),80):
                    self.check()
                    result = self.driver.execute(dict(a, text=a["text"][i:i+80]), self.check)
            else:
                result = self.driver.execute(a, self.check)
            self.check()
            results.append(result)
        return results

    def snapshot(self):
        self.check()
        img = self.driver.screen()
        if img.size != (self.width, self.height):
            raise RuntimeError(f"Auflösung geändert: {self.width}×{self.height} → {img.size}. Sitzung neu starten.")
        return img
