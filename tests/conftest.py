"""Shared test setup: offscreen Qt with the system fonts and one QApplication whose settings go to a test folder."""

import os
import sys
from pathlib import Path

import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
if sys.platform == "win32":
    # The offscreen platform finds no fonts on Windows by itself; without them every text measures as boxes.
    os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"))

from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication

from SCADA_NMR5_tool import MenuBarStyle


@pytest.fixture(scope="session")
def qapp(tmp_path_factory):
    # The saved theme goes to a test folder, never to the user's settings.
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path_factory.mktemp("settings")))
    app = QApplication.instance() or QApplication([])
    # The style main() gives the app.
    QApplication.setStyle(MenuBarStyle())
    return app
