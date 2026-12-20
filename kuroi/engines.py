"""Launch installed Windows editors with an explicit project on the selected Task View desktop."""
import os
from pathlib import Path
import shutil
import subprocess as sp
import time
import win32process
import win32gui
from . import spaces


def installed():
    root = Path(os.environ["ProgramFiles"])
    paths = {}
    for pattern in ("Unity/Hub/Editor/*/Editor/Unity.exe",
                    "Epic Games/UE_*/Engine/Binaries/Win64/UnrealEditor.exe",
                    "Blender Foundation/Blender */blender.exe",
                    "Godot*/Godot*.exe"):
        for path in sorted(root.glob(pattern),reverse=True):
            if path.stem.lower().endswith("_console"):
                continue
            if path.stem=="Unity":
                label = "Unity "+path.parents[1].name
            elif path.stem=="UnrealEditor":
                label = "Unreal "+path.parents[3].name
            elif path.stem=="blender":
                label = path.parent.name
            else:
                label = path.stem
            paths[label] = str(path)
    for name in ("godot","godot4"):
        if exe:=shutil.which(name+".exe"):
            paths[name]=exe
    return paths


def command(label,exe,project=""):
    path = Path(exe)
    if not path.is_file() or path.suffix.lower()!=".exe":
        raise ValueError("Editor nicht gefunden")
    args = [str(path)]
    if not project:
        return args
    p = Path(project).resolve(strict=True)
    if path.stem.lower()=="unity":
        if not (p/"Assets").is_dir():
            raise ValueError("Unity-Projektordner mit Assets wählen")
        version = p/"ProjectSettings"/"ProjectVersion.txt"
        if version.is_file():
            line = version.read_text(encoding="utf-8-sig").splitlines()[0]
            if line.startswith("m_EditorVersion:") and line.split()[-1]!=path.parents[1].name:
                raise ValueError("Bitte die zu diesem Projekt passende Unity-Version wählen: "+line.split()[-1])
        return args+["-projectPath",str(p)]
    if path.stem.lower().startswith("godot"):
        if not (p/"project.godot").is_file():
            raise ValueError("Godot-Projektordner wählen")
        return args+["--editor","--path",str(p)]
    if not p.is_file():
        raise ValueError("Projektdatei auswählen")
    return args+[str(p)]


def launch(args,target):
    spaces.require(target)
    proc = sp.Popen(args,cwd=str(Path(args[0]).parent),stdin=sp.DEVNULL,
                    stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    return proc.pid


def check_window(pid,target,timeout=45,unity=False,check=lambda:None):
    until = time.monotonic()+timeout
    while time.monotonic()<until:
        check()
        candidates = []
        def find(hwnd,_):
            if win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1]==pid:
                title = win32gui.GetWindowText(hwnd)
                if title:
                    candidates.append({"id":hwnd,"title":title[:180]})
        win32gui.EnumWindows(find,None)
        for window in candidates:
            try:
                if win32process.GetWindowThreadProcessId(window["id"])[1]!=pid:
                    continue
                if unity and win32gui.GetClassName(window["id"])!="UnityContainerWndClass":
                    continue
                left,top,right,bottom = win32gui.GetWindowRect(window["id"])
                if right-left>400 and bottom-top>250:
                    time.sleep(.65)
                    check()
                    with spaces.manager() as m:
                        owner = m.owner(window["id"])
                    if owner==target:
                        return window
                    if owner and target==spaces.saved():
                        if spaces.move_started_window(window["id"],pid,target):
                            return window
            except Exception:
                continue
        time.sleep(.25)
    return None


def remember(label,exe,project):
    import json
    spaces.save("Editor",json.dumps([label,exe,project]))


def remembered():
    import json
    return json.loads(spaces.read(spaces.PROFILE,"Editor","null"))
