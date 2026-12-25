"""Ajuda > Guia NMR5: own window (not modal, single instance) with the guide's HTML, as the Rust app (guide_window.rs),
and Ajuda > Guia no navegador."""

from pathlib import Path
from string import Template

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QImage, QTextDocument
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

import theme
from app_info import log_error, sub_window_title

# Name of the window and of its Ajuda entry.
NAME = "Guia NMR5"
# Same generated content in the 5 apps, next to this file in the source tree and in every build.
GUIDE_DIR = Path(__file__).with_name("guia")


class GuideBrowser(QTextBrowser):
    def loadResource(self, kind, url):
        # Sharp figures on HiDPI screens: the <img> tags give the logical size, the @2x file has twice the pixels.
        if kind == QTextDocument.ResourceType.ImageResource.value and self.devicePixelRatioF() > 1:
            hidpi = GUIDE_DIR / "img" / url.fileName().replace(".png", "@2x.png")
            if hidpi.is_file():
                return QImage(str(hidpi))
        return super().loadResource(kind, url)


class GuideWindow(QMainWindow):
    """Guia NMR5 in its own non-modal window (minimize, maximize, close); the main window stays usable."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(sub_window_title(NAME))
        # Closing the main window still ends the app while the guide is open.
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.browser = GuideBrowser()
        self.browser.setObjectName("guideBrowser")
        self.browser.setSearchPaths([str(GUIDE_DIR)])
        # The guide is a light page in every theme, in the colors of the default theme (Rust guide_window.rs
        # THEMES[DEFAULT]), also its scroll bars (the Rust guide draws none).
        self.setStyleSheet(
            Template(
                "QMainWindow, QWidget, QTextBrowser { background: $dialog; color: $text; border: 0; font-size: 14px; }"
                "QPushButton { border: 1px solid $button_border; border-radius: 4px; padding: 6px 12px; }"
                "QPushButton:hover { background: $hover; }"
                "QScrollBar:vertical, QScrollBar:horizontal { background: $bg; width: 12px; height: 12px; }"
                "QScrollBar::handle { background: $field_border; border-radius: 4px; min-height: 24px; min-width: 24px; }"
                "QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }"
                "QScrollBar::add-page, QScrollBar::sub-page { background: none; }"
            ).substitute(theme.THEMES[theme.DEFAULT][1])
        )
        self.browser.setSource(QUrl.fromLocalFile(str(GUIDE_DIR / "guia.html")))
        # As the Rust app: "Abrir no navegador" at the top right of the guide.
        self.browser_button = QPushButton("Abrir no navegador")
        self.browser_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.browser_button.clicked.connect(open_in_browser)
        bar = QHBoxLayout()
        bar.setContentsMargins(24, 16, 24, 0)
        bar.addStretch(1)
        bar.addWidget(self.browser_button)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(bar)
        layout.addWidget(self.browser, 1)
        self.setCentralWidget(page)
        self.resize(840, 760)


def open_in_browser():
    """The same guide in the default browser (Ajuda > Guia no navegador and the button of the guide window)."""
    page = GUIDE_DIR / "guia.html"
    if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(page))):
        log_error(f"guia no navegador: {page}: nenhum navegador abriu")
