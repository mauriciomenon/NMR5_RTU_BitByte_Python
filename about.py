"""Ajuda > Sobre: own window, as in the Rust app (about.rs), so the GitHub and GitLab links can be clicked."""

import sys

from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR, Qt
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
)

from app_info import (
    APP_AUTHOR,
    APP_FUNCTION,
    APP_GITLAB_URL,
    APP_LICENSE,
    APP_TITLE,
    APP_URL,
    APP_VERSION,
    build_label,
    sub_window_title,
)
from ui import LINE_14, link, make_selectable, ok_box, rule

# Name of the window and of its Ajuda entry.
NAME = "Sobre"


class AboutWindow(QDialog):
    """Laid out as about.rs: name, version, function, versions, author, license, the code links and OK, which closes
    it. Not modal, as the Rust window: the main window goes on working while it is open."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(sub_window_title(NAME))
        # 600 px as about.rs: the official build line fits the 560 px inside on one line.
        self.setFixedSize(600, 412)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(8)

        def line(text, name="", top=0):
            label = QLabel(text)
            label.setObjectName(name)
            label.setMinimumHeight(LINE_14)
            # Every text can be selected and copied.
            make_selectable(label)
            if top:
                layout.addSpacing(top)
            layout.addWidget(label)
            return label

        # 20 px title: a GPUI line of 1.618 x 20 = 32 px, as about.rs.
        line(APP_TITLE, "aboutTitle").setMinimumHeight(32)
        # A hash of only wide digits would not fit: the line wraps instead of cutting the date.
        line(f"Versão {APP_VERSION} - {build_label()}", "aboutVersion").setWordWrap(True)
        line(APP_FUNCTION, "aboutMuted")
        line(f"Python {sys.version.split()[0]}, PyQt6 {PYQT_VERSION_STR} (Qt {QT_VERSION_STR})", top=8)
        line(f"Autor: {APP_AUTHOR}")
        line(f"Licença: {APP_LICENSE}")
        layout.addSpacing(8)
        layout.addWidget(rule())
        line("Código")
        for name, url in (("GitHub", APP_URL), ("GitLab", APP_GITLAB_URL)):
            row = QHBoxLayout()
            row.setSpacing(8)
            label = QLabel(name)
            label.setObjectName("aboutMuted")
            label.setFixedWidth(60)
            label.setMinimumHeight(LINE_14)
            row.addWidget(label)
            row.addWidget(link(url), 1)
            layout.addLayout(row)
        # OK 12 px under the links (about.rs mt_3), not pushed to the bottom.
        layout.addSpacing(4)
        layout.addWidget(ok_box(self))
        layout.addStretch(1)
