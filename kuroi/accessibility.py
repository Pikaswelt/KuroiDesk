"""Use standard Windows UI Automation patterns on the chosen Task View desktop."""
import json
import subprocess as sp
import ctypes
from ctypes import wintypes as w
import win32gui
import win32con
import win32process
from . import spaces

# Fixed script. App-provided names and user text are passed as JSON on stdin.
SCRIPT = r"""
$ErrorActionPreference='Stop'
[Console]::InputEncoding=[Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$request = [Console]::In.ReadToEnd() | ConvertFrom-Json
$root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr][long]$request.hwnd)
if (!$root) { throw 'Window not available' }
$elements = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                         [System.Windows.Automation.Condition]::TrueCondition)
$rows = @()
foreach ($e in $elements) {
    $info = $e.Current
    if ($info.IsPassword -or !$info.IsEnabled) { continue }
    $id = $e.GetRuntimeId() -join '.'
    if ($request.action -ne 'list' -and $id -ne $request.control) { continue }
    $inv = $null
    $val = $null
    $press = $e.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern,[ref]$inv)
    $edit = $e.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$val) -and !$val.Current.IsReadOnly
    if ($request.action -eq 'press' -and $press) {
        $inv.Invoke()
        '{"ok":true}'
        exit
    }
    if ($request.action -eq 'set' -and $edit) {
        $val.SetValue([string]$request.text)
        '{"ok":true}'
        exit
    }
    if ($press -or $edit) {
        $name = [string]$info.Name
        $rows += @{control=$id;name=$name.Substring(0,[Math]::Min(100,$name.Length));
                   kind=$info.ControlType.ProgrammaticName;press=$press;edit=$edit}
        if ($rows.Count -ge 120) { break }
    }
}
if ($request.action -ne 'list') {throw 'Control changed or pattern unavailable'}
ConvertTo-Json -Compress -Depth 4 -InputObject @{controls=$rows}
"""


def classic(hwnd):
    """Native Edit and push-button controls can remain active on a cloaked desktop."""
    controls = {}
    owner = win32process.GetWindowThreadProcessId(hwnd)[1]

    def child(handle,_):
        if not win32gui.IsWindowEnabled(handle) or not win32gui.IsWindowVisible(handle):
            return
        if win32process.GetWindowThreadProcessId(handle)[1]!=owner:
            return
        style = win32gui.GetWindowLong(handle,win32con.GWL_STYLE)
        name = win32gui.GetClassName(handle).lower()
        if name.startswith("windowsforms10."):
            name = name.split(".")[1]
        edit = name=="edit" and not style & (win32con.ES_PASSWORD|win32con.ES_READONLY)
        press = name=="button" and (style & 0xF) in (0,1,11)
        if edit or press:
            cid = f"win:{owner}:{handle}"
            controls[cid] = dict(control=cid,kind=name,press=press,edit=edit,
                                 name=button_text(handle) if press else "")

    win32gui.EnumChildWindows(hwnd,child,None)
    return controls


def message(hwnd,code,wp,lp):
    send = ctypes.windll.user32.SendMessageTimeoutW
    send.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM,w.UINT,w.UINT,ctypes.POINTER(ctypes.c_size_t)]
    result = ctypes.c_size_t()
    if not send(hwnd,code,wp,lp,2,1000,ctypes.byref(result)):
        raise RuntimeError("Windows-Steuerelement antwortet nicht.")
    return result.value


def button_text(handle):
    buf = ctypes.create_unicode_buffer(128)
    message(handle,win32con.WM_GETTEXT,128,ctypes.addressof(buf))
    return buf.value


def ui(target,hwnd,action="list",control="",text=""):
    if action not in ("list","press","set") or len(text)>4096:
        raise ValueError("Invalid UI Automation action")
    if target!=spaces.saved() or target not in spaces.desktop_list():
        raise ValueError("Der KI-Desktop ist nicht mehr verfügbar.")
    with spaces.manager() as manager:
        if manager.owner(hwnd)!=target:
            raise ValueError("Fenster gehört nicht zum KI-Desktop.")
    controls = classic(hwnd)
    if action=="list" and controls:
        return {"controls":list(controls.values())[:120]}
    if action!="list" and control.startswith("win:"):
        entry = controls.get(control)
        if entry is None:
            raise ValueError("Steuerelement nicht mehr verfügbar")
        handle = int(control.split(":")[-1])
        if action=="set" and entry["edit"]:
            buf = ctypes.create_unicode_buffer(text)
            if not message(handle,win32con.WM_SETTEXT,0,ctypes.addressof(buf)):
                raise RuntimeError("Text nicht angenommen")
        elif action=="press" and entry["press"]:
            message(handle,win32con.BM_CLICK,0,0)
        else:
            raise ValueError("Aktion wird nicht unterstützt")
        return {"ok":True}
    data = json.dumps(dict(hwnd=hwnd,action=action,control=control,text=text)).encode()
    result = sp.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",SCRIPT],
                    input=data,capture_output=True,timeout=10,creationflags=sp.CREATE_NO_WINDOW)
    if result.returncode:
        raise RuntimeError("Das Fenster unterstützt die angeforderte Aktion nicht mehr.")
    return json.loads(result.stdout)
