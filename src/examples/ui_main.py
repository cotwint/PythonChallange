"""Entry point for launching the PyQt communication UI."""
from __future__ import annotations

import os
import sys

from PyQt5.QtGui import QFontDatabase  # noqa: F401 - ensures Qt fonts registered before theme load
from PyQt5.QtWidgets import QApplication
import qt_material

CURRENT_DIR = os.path.dirname(__file__)
SRC_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if SRC_ROOT not in sys.path:
    sys.path.insert(0, SRC_ROOT)

from ui.main_window import MainWindow
from ui.qt_controller import QtController


def main() -> None:
    app = QApplication(sys.argv)
    qt_material.apply_stylesheet(app, theme="dark_amber.xml")

    controller = QtController()
    window = MainWindow(controller)
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
