from __future__ import annotations

import logging
import sys

from PyQt6.QtWidgets import QApplication

from prosys.bootstrap.app_bootstrap import build_application_context
from prosys.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Prosys")
    app.setOrganizationName("Gecesars")

    context = build_application_context()
    logging.getLogger(__name__).info("Starting Prosys")

    window = MainWindow(context)
    window.resize(1520, 920)
    window.show()

    return app.exec()

