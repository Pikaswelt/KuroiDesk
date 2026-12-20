"""Windows-only tools registered on the explicit second-desktop MCP endpoint."""
import subprocess as sp
from . import spaces
from .accessibility import ui


def register(server,desk):
    @server.tool()
    def workspace_status() -> dict[str,object]:
        """Check saved Windows desktop and project without switching or creating a desktop."""
        result = spaces.inventory()
        if result["ai"]:
            result["windows"] = spaces.windows(spaces.saved())
        return result

    @server.tool()
    def start_workspace(restore_apps: bool=True) -> dict[str,object]:
        """Create or reactivate the saved Windows desktop via Task View. Switches foreground.
        Restore only apps chosen by the user in the KuroiDesk Startprogramme dialog.
        """
        if desk.stop.is_set():
            raise InterruptedError("Stopped")
        if desk.instance is None:
            _ = desk.width
        else:
            if spaces.saved()!=desk.driver.id or desk.driver.id not in spaces.desktop_list():
                desk.instance = None
                _ = desk.width
            else:
                spaces.ensure()
        restored = spaces.restore(desk.driver.id) if restore_apps else []
        return dict(**spaces.inventory(),restored=restored)

    @server.tool()
    def return_to_user() -> dict[str,object]:
        """Return to the desktop active before start_workspace. Foreground actions will stop."""
        if desk.stop.is_set() or not desk.instance:
            raise InterruptedError("No current session")
        spaces.require(desk.driver.id)
        spaces.back()
        return spaces.inventory()

    @server.tool()
    def window_controls(hwnd: int,action: str="list",control: str="",text: str="") -> dict[str,object]:
        """Use UI Automation in an AI desktop window without moving the mouse.
        List first. Then press or set by control ID. Set replaces field contents.
        Use only for an authorized action. A program may display its own dialogs.
        """
        if desk.stop.is_set():
            raise InterruptedError("Stopped")
        return ui(spaces.saved(),hwnd,action,control,text)

    @server.tool()
    def list_engines() -> dict[str,object]:
        """Installed native editors and the user's last selected editor/project. No switch."""
        from . import engines
        return dict(installed=engines.installed(),saved=engines.remembered())

    @server.tool()
    def launch_engine(name: str="",project: str="") -> dict[str,object]:
        """Switch to the AI desktop and launch an installed engine. Use exact list_engines name.
        Unity and Godot take a project directory. Blender and Unreal take a project file.
        Empty name reuses the GUI selection. A null window means launch is unverified.
        """
        from . import engines
        if name:
            path = engines.installed()[name]
        else:
            profile = engines.remembered()
            if not profile:
                raise ValueError("Zuerst einen Editor auswählen.")
            name,path,previous = profile
            project = project or previous
        args = engines.command(name,path,project)
        start_workspace(restore_apps=False)
        pid = engines.launch(args,desk.driver.id)
        def check():
            if desk.stop.is_set():
                raise InterruptedError("Stopped")
        return dict(pid=pid,window=engines.check_window(pid,desk.driver.id,
                    unity=name.lower().startswith("unity"),check=check))

    @server.tool()
    def run_build(argv: list[str],timeout: int=120) -> dict[str,object]:
        """Run an authorized noninteractive build/test in the saved project without switching.
        Uses normal Windows user rights, not a sandbox. Never put secrets in arguments.
        Avoid commands with sensitive output. Use act(open) for graphical applications.
        """
        if desk.stop.is_set() or not 1<=timeout<=600 or not argv or not all(isinstance(s,str) for s in argv):
            raise ValueError("Stopped or invalid command")
        root = spaces.project()
        if not root.is_dir():
            raise ValueError("Projektordner zuerst in KuroiDesk wählen.")
        p = sp.run(argv,cwd=root,stdin=sp.DEVNULL,capture_output=True,timeout=timeout,
                   creationflags=sp.CREATE_NO_WINDOW)
        return dict(exit_code=p.returncode,stdout=p.stdout[-4096:].decode(errors="replace"),
                    stderr=p.stderr[-2048:].decode(errors="replace"))
