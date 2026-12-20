import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
from kuroi.builder import BuildTask


class Projects(unittest.TestCase):
    def test_source_only_never_overwrites(self):
        plan = {"name":"demo","files":{"example.py":"print(42)"},"build":"source"}
        with tempfile.TemporaryDirectory() as root:
            task = BuildTask(root,"second")
            for _ in range(2):
                task.run("test",lambda *_:json.dumps(plan),lambda _:None,lambda _:True)
            self.assertEqual(len(list(Path(root).glob("*/example.py"))),2)

    def test_reject_outside_and_aliased_files(self):
        for name in ("../escape.cs","C:/other.cs","nul.cs","file.exe","foo:bar.cs","sub/f.py"):
            with self.assertRaises(ValueError):
                BuildTask.validate({"files":{name:"text"},"build":"source"})


@unittest.skipUnless(sys.platform=="win32","Windows")
class Native(unittest.TestCase):
    def test_editor_version_check(self):
        from kuroi.engines import command
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            exe = root/"6000.7.0f1"/"Editor"/"Unity.exe"
            exe.parent.mkdir(parents=True)
            exe.touch()
            (root/"Assets").mkdir()
            (root/"ProjectSettings").mkdir()
            version = root/"ProjectSettings"/"ProjectVersion.txt"
            version.write_text("m_EditorVersion: 6000.6.0f1")
            with self.assertRaises(ValueError):
                command("Unity",exe,str(root))

    def test_manual_switch_aborts_input(self):
        from kuroi.windows import Windows
        from kuroi import spaces
        with patch.object(spaces,"ensure",return_value="AI"):
            win = Windows("second")
        with patch.object(spaces,"current",return_value="other"),patch("kuroi.windows.inject") as send:
            with self.assertRaises(InterruptedError):
                win.execute({"op":"key","keys":"a"},lambda:None)
            send.assert_not_called()

    def test_existing_guid_reused(self):
        from kuroi import spaces
        from contextlib import nullcontext
        with patch.object(spaces,"serial",return_value=nullcontext()), \
             patch.object(spaces,"desktop_list",return_value=["AI","main"]), \
             patch.object(spaces,"current",return_value="main"), \
             patch.object(spaces,"saved",return_value="AI"), \
             patch.object(spaces,"save"), \
             patch.object(spaces,"activate",return_value="AI") as activate, \
             patch.object(spaces,"switch_once") as create:
            self.assertEqual(spaces.ensure(),"AI")
            activate.assert_called_once_with("AI")
            create.assert_not_called()
