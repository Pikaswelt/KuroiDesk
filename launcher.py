"""PyInstaller entry point for the Windows control panel."""
import sys
from kuroi.ui import main
from kuroi.native_test import run as self_test


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    main()
