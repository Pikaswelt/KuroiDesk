"""PyInstaller entry point for the Windows control panel."""
import sys
import time
from kuroi.ui import main, QApplication, Panel


def self_test():
    from kuroi.desktop import Desktop
    app = QApplication([])
    window = Panel()
    app.processEvents()
    if not window.ai_btn.isChecked():
        return 2
    desk = Desktop("second")
    try:
        for _ in range(50):
            if desk.batch([{"op":"windows"}])[0]:
                break
            time.sleep(.1)
        else:
            return 3
        desk.batch([{"op":"type","text":"echo KuroiDesk"},{"op":"key","keys":"enter"}])
        if desk.snapshot().size != (1280,720):
            return 4
    finally:
        desk.close()
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    main()
