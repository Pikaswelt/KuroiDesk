"""Create new source projects, optionally compiling C# with the local Windows compiler."""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile
import threading
import time

PROMPT = """Generate a new small Windows application. Return ONLY one JSON object:
{"name":"AppName","files":{"Program.cs":"complete source code"},"build":"winexe"}
You are a source generator. Do not execute commands or use tools. No markdown.
For Windows programs and games prefer classic .NET Framework WinForms, C# 5, System.Drawing.
Build is winexe (GUI), exe (console) or source (other languages). Files must have simple
ASCII filenames, no directories. Supply all required source, one entry point and no
external dependencies or downloads. Compatible with csc.exe v4.0.30319, no C# 6+ syntax.
Do not embed secrets. No automatic startup, system changes or invasive input handling.
If the request needs a framework not supported here, generate source only.
"""


class BuildTask:
    def __init__(self,root,target):
        self.target = target
        self.root = Path(root)
        self.stop = threading.Event()

    def check(self):
        if self.stop.is_set():
            raise InterruptedError("Build gestoppt")

    def close(self):
        self.stop.set()

    @staticmethod
    def validate(plan):
        if not isinstance(plan,dict) or plan.get("build") not in ("winexe","exe","source"):
            raise ValueError("Unbekanntes Build-Format")
        files = plan.get("files")
        if not isinstance(files,dict) or not 1<=len(files)<=24:
            raise ValueError("Keine gültigen Projektdateien erhalten")
        if len(set(f.lower() for f in files))!=len(files):
            raise ValueError("Doppelte Dateinamen")
        for name,source in files.items():
            if (not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,80}\.[a-zA-Z0-9]+",name)
                or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)",name.split(".")[0])
                or not isinstance(source,str) or len(source)>250000
                or name.lower().endswith((".exe",".dll",".lnk",".url"))):
                raise ValueError("Ungültige Projektdatei")
        if plan["build"]!="source" and not any(k.lower().endswith(".cs") for k in files):
            raise ValueError("C#-Quelltext fehlt")

    def run(self,goal,planner,log,approve):
        context = PROMPT+"\nGoal: "+goal
        for attempt in range(3):
            self.check()
            log("Quellcode wird erstellt …" if not attempt else "Compilerfehler korrigieren …")
            raw = planner(context,None,self).strip()
            if raw.startswith(chr(96)*3):
                raw = raw.split("\n",1)[1].removesuffix(chr(96)*3).strip()
            plan = json.loads(raw)
            self.validate(plan)
            self.check()
            if not approve([plan]):
                raise InterruptedError("Build abgebrochen")
            self.check()
            name = re.sub("[^A-Za-z0-9_-]","",str(plan.get("name","")))[:45] or "App"
            self.root.mkdir(parents=True,exist_ok=True)
            folder = Path(tempfile.mkdtemp(prefix=name+"-",dir=self.root))
            for filename,source in plan["files"].items():
                self.check()
                with (folder/filename).open("x",encoding="utf-8-sig" if filename.endswith(".cs") else "utf-8") as file:
                    file.write(source)
                log(filename+"\n"+source[:2400])
            log("Projekt gespeichert: "+str(folder))
            if plan["build"]=="source":
                return f"Quelltext erstellt. Kein Compilerlauf für diesen Projekttyp.\n{folder}"
            base = Path(os.environ["SystemRoot"])/"Microsoft.NET"
            compiler = next((base/arch/"v4.0.30319"/"csc.exe" for arch in ("Framework64","Framework")
                             if (base/arch/"v4.0.30319"/"csc.exe").is_file()),None)
            if compiler is None:
                return f"Quelltext erstellt. .NET-Framework-Compiler fehlt.\n{folder}"
            output = folder/(name+".exe")
            args = [str(compiler),"/nologo","/utf8output","/target:"+plan["build"],
                    "/out:"+output.name,"/r:System.Windows.Forms.dll","/r:System.Drawing.dll",
                    *[f for f in plan["files"] if f.lower().endswith(".cs")]]
            log("Windows-Compiler läuft …")
            self.check()
            with sp.Popen(args,cwd=folder,creationflags=sp.CREATE_NO_WINDOW,
                          stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT) as proc:
                deadline = time.monotonic()+60
                try:
                    while True:
                        self.check()
                        try:
                            data,_ = proc.communicate(timeout=.2)
                            break
                        except sp.TimeoutExpired:
                            if time.monotonic()>deadline:
                                raise TimeoutError("Compiler-Zeitlimit")
                finally:
                    if proc.poll() is None:
                        proc.terminate()
            if proc.returncode==0 and output.is_file():
                return "Windows-App gebaut:\n"+str(output)
            error = data.decode("utf-8",errors="replace")[:2000]
            log(error)
            context = PROMPT+"\nGoal: "+goal+"\nFix this response:\n"+raw+"\nCompiler:\n"+error
        return "Kompilierung fehlgeschlagen. Die Quelltexte liegen im Projektordner."
