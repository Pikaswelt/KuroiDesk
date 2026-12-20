"""Windows 11 Task View. No external service, hooks or undocumented COM vtables."""
import ctypes as c
from ctypes import wintypes as w
from contextlib import contextmanager
import json
import subprocess
import win32process
from pathlib import Path
import threading
import time
import uuid
import winreg

import win32api
import win32event
import win32gui

EXPLORER = r"Software\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops"
PROFILE = r"Software\KuroiDesk\Windows"
_gate = threading.Lock()


def read(key, name, default=None):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
            return winreg.QueryValueEx(handle, name)[0]
    except FileNotFoundError:
        return default


def save(name, value):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, PROFILE, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)


def desktop_list():
    raw = read(EXPLORER, "VirtualDesktopIDs", b"")
    if not raw or len(raw) % 16:
        raise RuntimeError("Windows meldet keine gültigen virtuellen Desktops.")
    return [str(uuid.UUID(bytes_le=raw[i:i+16])) for i in range(0,len(raw),16)]


def current():
    data = read(EXPLORER, "CurrentVirtualDesktop", b"")
    if len(data) != 16:
        raise RuntimeError("Aktiver Windows-Desktop nicht ermittelbar.")
    return str(uuid.UUID(bytes_le=data))


def saved():
    return read(PROFILE, "DesktopId")


def project():
    return Path(read(PROFILE,"Project",str(Path.home()/"Documents"/"KuroiDesk Projects")))


def apps():
    return json.loads(read(PROFILE,"Apps","[]"))


def set_apps(paths):
    if len(paths)>16 or any(not Path(p).is_absolute() or not p.lower().endswith(".exe")
                            or not Path(p).is_file() for p in paths):
        raise ValueError("Bitte bis zu 16 vorhandene Windows-Programme wählen.")
    save("Apps",json.dumps(list(dict.fromkeys(paths))))


def inventory():
    ids = desktop_list()
    ai = saved()
    return {"desktops":len(ids), "current":ids.index(current())+1,
            "ai":ids.index(ai)+1 if ai in ids else None, "project":str(project()),
            "apps":apps()}


@contextmanager
def serial():
    # Coordinates a simultaneous launch from the GUI and an MCP client.
    with _gate:
        handle = win32event.CreateMutex(None,False,r"Local\KuroiDesk.Workspace")
        acquired = win32event.WaitForSingleObject(handle,10000) in (0,128)
        try:
            if not acquired:
                raise RuntimeError("Ein anderer Desktopwechsel läuft.")
            yield
        finally:
            if acquired:
                win32event.ReleaseMutex(handle)
            win32api.CloseHandle(handle)


def switch_once(key, old):
    from .windows import shortcut
    if current()!=old:
        raise InterruptedError("Desktop wurde manuell gewechselt.")
    if any(win32api.GetAsyncKeyState(vk)&0x8000 for vk in (16,17,18,91,92)):
        raise InterruptedError("Bitte Umschalt-, Strg-, Alt- und Windows-Tasten loslassen.")
    shortcut("win+ctrl+"+key)
    limit = time.monotonic()+3.5
    while time.monotonic()<limit:
        time.sleep(.045)
        active = current()
        if active != old and active in desktop_list():
            time.sleep(.45)
            if current()!=active:
                raise InterruptedError("Desktop wechselte erneut.")
            return active
    raise RuntimeError("Windows hat den Desktopwechsel nicht bestätigt. Win+Tab prüfen.")


def activate(target):
    ids = desktop_list()
    source = current()
    if target not in ids or source not in ids:
        raise RuntimeError("Desktop wurde geschlossen.")
    pos, dest = ids.index(source), ids.index(target)
    while pos != dest:
        direction = 1 if pos < dest else -1
        new = switch_once("right" if direction>0 else "left",ids[pos])
        pos += direction
        if new!=ids[pos] or desktop_list()!=ids:
            raise InterruptedError("Reihenfolge der Desktops hat sich geändert.")
    return target


def ensure():
    """Create once, reuse by GUID after reorder and relaunch. Never adopt a stranger."""
    with serial():
        ids, ai, old = desktop_list(), saved(), current()
        if ai != old:
            save("ReturnId",old)
        if ai in ids:
            return activate(ai)
        new = switch_once("d",old)
        if set(desktop_list())-set(ids)!={new} or new in ids:
            raise RuntimeError("Neuen Windows-Desktop nicht eindeutig erkannt.")
        save("DesktopId",new)
        try:
            label_ai()
        except Exception:
            pass  # The OS may not support naming. GUID binding still works.
        return new


def back():
    with serial():
        dest = read(PROFILE,"ReturnId")
        if not dest or dest==saved() or dest not in desktop_list():
            raise RuntimeError("Ursprünglicher Desktop fehlt. Bitte Win+Tab nutzen.")
        if current()!=saved():
            raise RuntimeError("KI-Desktop ist nicht aktiv.")
        return activate(dest)


def guid(value):
    return (c.c_ubyte * 16).from_buffer_copy(uuid.UUID(value).bytes_le)


@contextmanager
def manager():
    """Public IVirtualDesktopManager, initialized on the calling thread."""
    ole = c.windll.ole32
    init = ole.CoInitializeEx(None,2)
    ptr = c.c_void_p()
    cls = guid("aa509086-5ca9-4c25-8f95-589d3c07b48a")
    iid = guid("a5cd92ff-29be-454c-8d04-d82879fb3f1b")
    try:
        hr = ole.CoCreateInstance(c.byref(cls), None, 1, c.byref(iid), c.byref(ptr))
        if hr < 0:
            raise OSError("IVirtualDesktopManager ist nicht verfügbar.")
        table = c.cast(ptr,c.POINTER(c.POINTER(c.c_void_p))).contents
        get_id = c.WINFUNCTYPE(c.c_long,c.c_void_p,w.HWND,c.c_void_p)(table[4])
        move = c.WINFUNCTYPE(c.c_long,c.c_void_p,w.HWND,c.c_void_p)(table[5])

        class Manager:
            def owner(self, hwnd):
                value = (c.c_ubyte*16)()
                if get_id(ptr,hwnd,c.byref(value)) < 0:
                    return None
                return str(uuid.UUID(bytes_le=bytes(value)))

            def move_own(self,hwnd,target):
                if move(ptr,hwnd,c.byref(guid(target))) < 0:
                    raise OSError("Windows konnte das KuroiDesk-Fenster nicht verschieben.")

        yield Manager()
    finally:
        if ptr:
            c.WINFUNCTYPE(c.c_ulong,c.c_void_p)(table[2])(ptr)
        if init in (0,1):
            ole.CoUninitialize()


def virtual(target):
    from pyvda import VirtualDesktop
    v = VirtualDesktop(desktop_list().index(target)+1)
    if str(v.id).strip("{}").lower()!=target:
        raise InterruptedError("Desktop-Reihenfolge geändert")
    return v


def label_ai():
    with manager():
        v = virtual(saved())
        if not v.name:
            v.rename("KuroiDesk AI")


def move_started_window(hwnd,pid,target):
    """Move only a window belonging to the exact process just launched."""
    if target!=saved() or target not in desktop_list():
        raise InterruptedError("KI-Desktop geschlossen")
    with manager() as m:
        from pyvda import AppView
        desktop = virtual(target)
        if win32process.GetWindowThreadProcessId(hwnd)[1]!=pid:
            raise RuntimeError("Das Fenster wurde ersetzt.")
        AppView(hwnd=hwnd).move(desktop)
        return m.owner(hwnd)==target


def windows(target):
    result = []
    with manager() as m:
        def add(hwnd,_):
            if win32gui.IsWindowVisible(hwnd) and m.owner(hwnd)==target:
                title = win32gui.GetWindowText(hwnd)
                if title and win32gui.GetClassName(hwnd) not in ("Progman","Shell_TrayWnd","WorkerW"):
                    result.append({"title":title[:180], "id":hwnd})
        win32gui.EnumWindows(add,None)
    return result[:100]


def restore(target):
    """Only reopen EXEs the user placed on the KuroiDesk list."""
    require(target)
    configured = apps()
    if not configured:
        return []
    running = set()
    for window in windows(target):
        try:
            _,pid = win32process.GetWindowThreadProcessId(window["id"])
            handle = win32api.OpenProcess(0x1000,False,pid)
            try:
                size = w.DWORD(32768)
                buf = c.create_unicode_buffer(size.value)
                if c.windll.kernel32.QueryFullProcessImageNameW(w.HANDLE(int(handle)),0,buf,c.byref(size)):
                    running.add(Path(buf.value))
            finally:
                win32api.CloseHandle(handle)
        except Exception:
            continue
    results = []
    for app in configured:
        require(target)
        path = Path(app)
        if path in running:
            continue
        if not path.is_file() or path.suffix.lower()!=".exe" or not path.is_absolute():
            results.append("Nicht gefunden: "+path.name)
            continue
        try:
            subprocess.Popen([str(path)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,cwd=str(path.parent))
            results.append("Gestartet: "+path.name)
        except OSError as exc:
            results.append(str(exc))
    return results


def require(target):
    if current()!=target:
        raise InterruptedError("Windows-Desktop gewechselt. Eingabe und Aufnahme gestoppt.")
