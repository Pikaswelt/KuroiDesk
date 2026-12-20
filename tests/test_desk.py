import json
import os
import threading
import sys
import time
import unittest
from unittest.mock import Mock
from PIL import Image

from kuroi import agent
from kuroi.desktop import Desktop


class Actions(unittest.TestCase):
    def setUp(self):
        desk = self.desk = Desktop.__new__(Desktop)
        desk.driver = Mock()
        desk.driver.screen.return_value = Image.new("RGB",(640,360))
        desk.driver.execute.return_value = []
        desk.width,desk.height = 640,360
        desk.target = "second"
        desk.stop = threading.Event()
        desk.visible = False
        desk.observe = Mock()

    def test_validate_entire_batch(self):
        for bad in (dict(op="scroll",x=0,y=0,delta=0),dict(op="click",x=640,y=20),
                    dict(op="open",argv="broken"),dict(op="focus",id=False),
                    dict(op="drag",x=2,y=2,to_x=-1,to_y=20),dict(op="key",keys="--help")):
            with self.assertRaises(ValueError):
                self.desk.batch([dict(op="click",x=1,y=5),bad])
        self.desk.driver.execute.assert_not_called()

    def test_stop_during_wait(self):
        threading.Timer(.05,self.desk.stop.set).start()
        with self.assertRaises(InterruptedError):
            self.desk.batch([dict(op="wait",ms=2000),dict(op="type",text="no")])
        self.desk.driver.execute.assert_not_called()

    def test_visual_plan(self):
        plan = dict(actions=[dict(op="click",x=42,y=42)])
        answers = Mock(side_effect=[json.dumps(plan),'{"done":"OK"}'])
        self.assertEqual(agent.run(self.desk,"test",answers,lambda _:None,lambda _:True),"OK")
        self.desk.observe.assert_called_once_with(plan["actions"][0])
        self.assertEqual(answers.call_count,2)

    def test_denial(self):
        plan = dict(actions=[dict(op="type",text="no")])
        with self.assertRaises(InterruptedError):
            agent.run(self.desk,"test",lambda *_:json.dumps(plan),print,lambda _:False)
        self.desk.observe.assert_not_called()

    def test_invalid_reply(self):
        for raw in ('{}','[]','{"done":"ok","actions":[]}',"not json"):
            with self.assertRaises(ValueError):
                agent.parse_reply(raw)

    def test_target(self):
        with self.assertRaises(ValueError):
            Desktop("auto")


@unittest.skipUnless(sys.platform!="win32" and os.getenv("KUROI_INTEGRATION"),"requires Xvfb")
class Live(unittest.TestCase):
    def test_live_terminal(self):
        desk = Desktop("second")
        self.addCleanup(desk.close)
        for _ in range(50):
            titles = desk.batch([dict(op="windows")])[0]
            if any(row["title"]=="KuroiDesk" for row in titles):
                break
            time.sleep(.1)
        else:
            self.fail(f"Terminal missing from private test desktop: {titles}")
        desk.batch([dict(op="wait",ms=250),dict(op="type",text="printf '\\033]0;KuroiVerified\\007'"),
                    dict(op="key",keys="enter"),dict(op="wait",ms=250)])
        self.assertIn("KuroiVerified",[r["title"] for r in desk.batch([dict(op="windows")])[0]])
        self.assertEqual(desk.snapshot().size,(1280,720))
