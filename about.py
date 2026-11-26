"""Ajuda > Sobre: own window, as in the Rust app (about.rs), so the GitHub and GitLab links can be clicked."""

import sys

from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR, Qt
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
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
from ui import LINE_14, accent_link, make_selectable

# Name of the window and of its Ajuda entry.
NAME = "Sobre"


class AboutWindow(QDialog):
    """Laid out as about.rs: name, version, function, versions, author, license, the code links and OK, which closes
    it. Not modal, as the Rust window: the main window goes on working while it is open."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(sub_window_title(NAME))
        self.setFixedSize(560, 412)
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
        line(f"Versão {APP_VERSION} - {build_label()}", "aboutVersion")
        line(APP_FUNCTION, "aboutMuted")
        line(f"Python {sys.version.split()[0]}, PyQt6 {PYQT_VERSION_STR} (Qt {QT_VERSION_STR})", top=8)
        line(f"Autor: {APP_AUTHOR}")
        line(f"Licença: {APP_LICENSE}")
        layout.addSpacing(8)
        rule = QFrame()
        rule.setObjectName("sectionLine")
        rule.setFixedHeight(1)
        layout.addWidget(rule)
        line("Código")
        for name, url in (("GitHub", APP_URL), ("GitLab", APP_GITLAB_URL)):
            row = QHBoxLayout()
            row.setSpacing(8)
            label = QLabel(name)
            label.setObjectName("aboutMuted")
            label.setFixedWidth(60)
            label.setMinimumHeight(LINE_14)
            link = QLabel(accent_link(url))
            link.setObjectName("aboutLink")
            link.setProperty("url", url)
            link.setTextFormat(Qt.TextFormat.RichText)
            link.setOpenExternalLinks(True)
            link.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
            row.addWidget(label)
            row.addWidget(link, 1)
            layout.addLayout(row)
        # OK 12 px under the links (about.rs mt_3), not pushed to the bottom.
        layout.addSpacing(4)
        ok = QPushButton("OK")
        ok.setObjectName("primaryButton")
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        ok_row = QHBoxLayout()
        ok_row.addStretch(1)
        ok_row.addWidget(ok)
        layout.addLayout(ok_row)
        layout.addStretch(1)
