"""Exercise the UI with synthetic metadata. No program launch, screenshots or input on the host."""
import sys
import unittest
from unittest.mock import patch


@unittest.skipUnless(sys.platform=="win32","Windows dashboard")
class Dashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from kuroi.ui import QApplication,STYLE
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(STYLE)

    def setUp(self):
        from kuroi.ui import Qt
        from kuroi.winpanel import WindowsPanel
        self.info = dict(current=1,desktops=2,ai=2,apps=[],project="Projects/"+"A"*170)
        fake = patch("kuroi.spaces.inventory",side_effect=lambda: dict(self.info))
        fake.start()
        self.addCleanup(fake.stop)
        self.w = WindowsPanel()
        self.w.setAttribute(Qt.WA_DontShowOnScreen)
        self.w.show()
        self.app.processEvents()
        self.addCleanup(self.w.close)

    def test_modes_and_controls(self):
        w = self.w
        self.assertTrue(w.ai.isChecked() and w.confirm.isChecked() and w.follow.isChecked())
        w.primary.click()
        self.assertTrue(w.primary.isChecked())
        w.method.setCurrentIndex(2)
        self.assertTrue(w.ai.isChecked())
        self.assertFalse(w.primary.isEnabled())
        self.assertFalse(w.follow.isVisible())
        w.method.setCurrentIndex(1)
        self.assertTrue(w.primary.isEnabled())
        self.assertIn("Code",w.confirm.text())
        w.method.setCurrentIndex(0)
        self.assertTrue(w.follow.isVisible())
        w.follow.click()
        self.assertFalse(w.follow.isChecked())
        w.controls(True)
        self.assertTrue(w.stop_btn.isEnabled())
        self.assertFalse(w.go.isEnabled())
        w.controls(False)
        self.assertTrue(w.go.isEnabled())

    def test_long_path_and_compact_window(self):
        w = self.w
        w.resize(760,640)
        self.app.processEvents()
        self.assertGreater(w.goal.width(),250)
        self.assertLess(w.project.width(),320)
        self.assertEqual(w.project.toolTip(),self.info["project"])
        self.assertTrue(w.activity_log.isReadOnly())
        w.status("click")
        self.assertIn("Klicken",w.activity_log.toPlainText())
        self.info.update(ai=None,desktops=1)
        w.refresh()
        self.assertEqual(w.switch.text().strip(),"Einrichten")
        self.info.update(ai=2,current=2,desktops=2)
        w.refresh()
        self.assertIn("Zurück",w.switch.text())
