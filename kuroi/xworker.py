"""Persistent Linux worker. Only Python's standard library is needed in WSL."""
import base64
import ctypes

import json
import os
import pathlib
import secrets
import select
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import time

children = []
private = False


def command(*args, timeout=5):
    p = sp.run(args, stdin=sp.DEVNULL, capture_output=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors="replace").strip()[:300] or f"{args[0]} failed")
    return p.stdout


def bind_server_to_worker():
    # Linux PR_SET_PDEATHSIG. Drop the display if the WSL pipe owner is killed.
    if ctypes.CDLL(None).prctl(1, signal.SIGTERM, 0, 0, 0) != 0 or os.getppid() == 1:
        os._exit(1)


def launch(*args):
    p = sp.Popen(args, stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL,
                 start_new_session=True,
                 preexec_fn=bind_server_to_worker if args[0]=="Xvfb" else None)
    if private:
        children.append(p)
    return p


def start(second):
    global private
    private = second
    required = ["xdotool", "scrot"]
    if second:
        required += ["Xvfb", "openbox", "xterm", "xauth"]
    if missing := [name for name in required if not shutil.which(name)]:
        raise RuntimeError("Fehlende Pakete: " + ", ".join(missing))
    if not second:
        if os.getenv("XDG_SESSION_TYPE") == "wayland" or os.getenv("WAYLAND_DISPLAY"):
            raise RuntimeError("Für den Hauptdesktop bitte in einer X11-Sitzung anmelden.")
        if not os.getenv("DISPLAY"):
            raise RuntimeError("Keine X11-Anzeige gefunden.")
    else:
        if os.getuid() == 0:
            raise RuntimeError("KI-Desktop bitte als normaler Benutzer starten.")
        for name in ("WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS", "SESSION_MANAGER",
                     "WSL_INTEROP", "PULSE_SERVER", "DESKTOP_STARTUP_ID"):
            os.environ.pop(name, None)
        if os.getuid() == 65534:
            home = pathlib.Path("/var/tmp/kuroi-home-65534")
            home.mkdir(mode=0o700, exist_ok=True)
            meta = home.lstat()
            if home.is_symlink() or meta.st_uid != os.getuid() or meta.st_mode & 0o077:
                raise RuntimeError("Unsicheres Kuroi-Home. Bitte normalen WSL-Benutzer verwenden.")
            os.environ["HOME"] = str(home)
            os.environ["SHELL"] = "/bin/bash"
            os.environ["PATH"] = "/usr/local/bin:/usr/bin:/bin"
        os.chdir(os.path.expanduser("~"))
        os.environ["XDG_SESSION_TYPE"] = "x11"
        os.environ["WINEPREFIX"] = os.path.join(os.environ["HOME"],".kuroi-wine")
        os.environ["WINEDLLOVERRIDES"] = "mscoree,mshtml="
        os.environ["WINEDEBUG"] = "-all"
        os.environ["WINEARCH"] = "win64"
        os.environ["GDK_BACKEND"] = "x11"
        os.environ["QT_QPA_PLATFORM"] = "xcb"
        os.environ["XDG_RUNTIME_DIR"] = session
        os.environ["XAUTHORITY"] = str(pathlib.Path(session) / "Xauthority")
        # Choose a fresh local display. Never attach if another server wins the race.
        number = next(i for i in range(90, 490) if not os.path.exists(f"/tmp/.X{i}-lock")
                      and not os.path.exists(f"/tmp/.X11-unix/X{i}"))
        os.environ["DISPLAY"] = f":{number}"
        sp.run(["xauth", "-q"], input=f"add :{number} . {secrets.token_hex(16)}\n",
               text=True, check=True, stderr=sp.DEVNULL)
        server = launch("Xvfb", f":{number}", "-screen", "0", "1280x720x24",
                        "-nolisten", "tcp", "-auth", os.environ["XAUTHORITY"], "-noreset")
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Xvfb konnte nicht starten.")
            try:
                command("xdotool", "getdisplaygeometry")
                break
            except RuntimeError:
                time.sleep(.04)
        else:
            raise RuntimeError("Timeout beim Start von Xvfb")
        if shutil.which("xsetroot"):
            command("xsetroot", "-solid", "#182537")
        wm = launch("openbox", "--sm-disable")
        time.sleep(.16)
        if wm.poll() is not None:
            raise RuntimeError("Openbox konnte nicht starten.")
        shell = ["/bin/bash","--noprofile","--norc","-i"] if os.path.exists("/bin/bash") else ["/bin/sh"]
        terminal = launch("xterm", "-title", "KuroiDesk", "-geometry", "88x24+120+90",
               "-bg", "#10161f", "-fg", "#ccf4ef", "-fa", "monospace", "-fs", "12",
               "-e", *shell)
        time.sleep(.15)
        if terminal.poll() is not None:
            raise RuntimeError(f"xterm beendet (Code {terminal.returncode}). Fonts und PTY prüfen.")
    # Keep the private viewport stable even if a distro advertises a larger
    # virtual framebuffer while the window manager is negotiating RandR.
    width, height = (1280,720) if second else command("xdotool", "getdisplaygeometry").split()
    return dict(width=int(width), height=int(height), home=os.path.expanduser("~"))


def action(a):
    op = a["op"]
    x, y = str(a.get("x", 0)), str(a.get("y", 0))
    def xd(*args):
        return command("xdotool", *args).decode(errors="replace").strip()
    if op == "screen":
        area = ["-a","0,0,1280,720"] if private else []
        data = command("scrot", "-p", "-z", *area, "-")
        return base64.b64encode(data).decode("ascii")
    if op == "windows":
        try:
            ids = xd("search", "--onlyvisible", "--name", ".+").splitlines()
        except RuntimeError:
            return []
        rows = []
        for wid in ids[:80]:
            try:
                title = xd("getwindowname", wid)
                if title:
                    rows.append({"id": int(wid), "title": title[:180]})
            except RuntimeError:
                pass
        return rows
    if op == "focus":
        xd("windowactivate", str(a["id"]))
    elif op == "open":
        args = a["argv"]
        if private and args[0].lower().endswith(".exe"):
            args = ["wine", *args]
        return launch(*args).pid
    elif op == "type":
        xd("type", "--delay", "1", "--", a["text"])
    elif op == "key":
        xd("key", "--delay", "12", a["keys"])
    elif op == "move":
        xd("mousemove", x, y)
    elif op == "click":
        button = {"left":"1","middle":"2","right":"3"}[a.get("button","left")]
        xd("mousemove", x, y, "click", "--repeat", str(a.get("count",1)), button)
    elif op == "scroll":
        xd("mousemove", x, y, "click", "--repeat", str(abs(a["delta"])),
           "4" if a["delta"] > 0 else "5")
    elif op == "drag":
        try:
            xd("mousemove", x, y, "mousedown", "1", "sleep", "0.05",
               "mousemove", str(a["to_x"]), str(a["to_y"]), "sleep", "0.07")
        finally:
            xd("mouseup", "1")
    else:
        raise ValueError(op)
    return True


def send(data):
    print(json.dumps(data, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    def stop(*_):
        raise SystemExit
    signal.signal(signal.SIGTERM, stop)
    with tempfile.TemporaryDirectory(prefix="kuroi-x-") as session:
        try:
            send({"ok": start(sys.argv[1] == "second")})
            for line in sys.stdin:
                try:
                    send({"ok": action(json.loads(line))})
                except Exception as exc:
                    send({"error": str(exc)[:400]})
        except Exception as exc:
            send({"error": str(exc)[:400]})
        finally:
            for child in reversed(children):
                if child.poll() is None:
                    child.terminate()
            for child in children:
                try:
                    child.wait(timeout=1)
                except sp.TimeoutExpired:
                    child.kill()
