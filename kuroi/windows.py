"""Control the visible Windows input desktop at the current integrity level."""
import ctypes as c
from ctypes import wintypes as w
import subprocess
import time

from PIL import ImageGrab
import win32api as api
import win32con as con
import win32gui as gui
from . import spaces

user = c.windll.user32
user.SetProcessDPIAware()


class KeyInput(c.Structure):
    _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD),
                ("time", w.DWORD), ("extra", c.c_size_t)]


class Input(c.Structure):
    _fields_ = [("kind", w.DWORD), ("key", KeyInput),
                ("pad", c.c_byte * 8)]  # MOUSEINPUT is 8 bytes larger on x86/x64


def inject(events):
    if user.SendInput(len(events), (Input * len(events))(*events), c.sizeof(Input)) != len(events):
        raise RuntimeError("Windows hat die Eingabe abgewiesen. Berechtigungen prüfen.")


def key_event(vk=0, unit=0, up=False):
    extended = 1 if vk in (33,34,35,36,37,38,39,40,45,46,91,92) else 0
    return Input(1, KeyInput(vk, unit, (4 if unit else extended) | (2 if up else 0), 0, 0))


def write(text, check):
    raw = text.replace("\r\n", "\n").replace("\n", "\r").encode("utf-16-le")
    for pos in range(0, len(raw), 128):
        check()
        events = []
        for i in range(pos, min(pos + 128, len(raw)), 2):
            unit = int.from_bytes(raw[i:i+2], "little")
            events.extend([key_event(unit=unit), key_event(unit=unit, up=True)])
        inject(events)


def shortcut(combo, hold_ms=0, check=lambda: None):
    aliases = {"ctrl": "CONTROL", "alt": "MENU", "super": "LWIN", "win": "LWIN",
               "esc": "ESCAPE", "enter": "RETURN", "backspace": "BACK",
               "pageup": "PRIOR", "pagedown": "NEXT"}
    keys = []
    for name in combo.lower().split("+"):
        code = (ord(name.upper()) if len(name) == 1 and name.isalnum()
                else getattr(con, "VK_" + aliases.get(name, name.upper()), None))
        if not code:
            raise ValueError(f"Unbekannte Taste: {name}")
        keys.append(code)
    down = [key_event(k) for k in keys]
    up = [key_event(k, up=True) for k in reversed(keys)]
    check()
    if not hold_ms:
        inject(down+up)
        return
    try:
        inject(down)
        end = time.monotonic()+hold_ms/1000
        while time.monotonic()<end:
            check()
            time.sleep(.012)
    finally:
        inject(up)


class Windows:
    native = True

    def __init__(self,target="main"):
        self.target = target
        self.id = spaces.ensure() if target=="second" else spaces.current()
        if target=="main" and self.id==spaces.saved():
            raise RuntimeError("Zuerst zum gewünschten Hauptdesktop wechseln.")
        self.width, self.height = api.GetSystemMetrics(0), api.GetSystemMetrics(1)
        self.home = ""

    def check(self):
        spaces.require(self.id)

    def screen(self):
        self.check()
        image = ImageGrab.grab(bbox=(0, 0, self.width, self.height)).convert("RGB")
        self.check()
        return image

    def execute(self, a, check):
        op = a["op"]
        self.check()
        if op == "windows":
            return spaces.windows(self.id)
        if op == "focus":
            hwnd = a["id"]
            with spaces.manager() as manager:
                if manager.owner(hwnd)!=self.id:
                    raise RuntimeError("Fenster gehört nicht zum gewählten Desktop.")
            if gui.IsIconic(hwnd):
                gui.ShowWindow(hwnd, con.SW_RESTORE)
            gui.SetForegroundWindow(hwnd)
            if gui.GetForegroundWindow() != hwnd:
                raise RuntimeError("Windows blockiert den Fokuswechsel.")
        elif op=="engine":
            from . import engines
            name = a["name"]
            path = engines.installed()[name]
            args = engines.command(name,path,a.get("project",""))
            pid = engines.launch(args,self.id)
            win = engines.check_window(pid,self.id,unity=name.lower().startswith("unity"),check=check)
            if not win:
                raise RuntimeError("Editorfenster noch nicht bestätigt. Bitte Startdialog prüfen.")
            return win
        elif op == "open":
            return subprocess.Popen(a["argv"], close_fds=True, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid
        elif op == "type":
            write(a["text"], check)
        elif op in ("key","hold"):
            keys = a["keys"].lower().split("+")
            if ("win" in keys or "super" in keys) and "ctrl" in keys:
                raise ValueError("Desktopwechsel sind eigene Aktionen.")
            shortcut(a["keys"],a["ms"] if op=="hold" else 0,check)
        else:
            x, y = a["x"], a["y"]
            api.SetCursorPos((x, y))
            if op == "move":
                return True
            if op == "scroll":
                api.mouse_event(con.MOUSEEVENTF_WHEEL, 0, 0, a["delta"] * 120)
                return True
            button = a.get("button", "left").upper() if op == "click" else "LEFT"
            for _ in range(a.get("count", 1) if op == "click" else 1):
                check()
                api.mouse_event(getattr(con, f"MOUSEEVENTF_{button}DOWN"), 0, 0)
                try:
                    if op == "drag":
                        for i in range(1, 21):
                            check()
                            api.SetCursorPos((x + (a["to_x"] - x)*i//20, y + (a["to_y"] - y)*i//20))
                            time.sleep(.009)
                finally:
                    api.mouse_event(getattr(con, f"MOUSEEVENTF_{button}UP"), 0, 0)
        return True

    def close(self):
        pass
