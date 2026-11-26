"""Warning at start (Linux, Wayland used as fallback), as the Rust app (notice.rs): 3 short lines, the install command
in a selectable field with "Copiar", a clickable "Ajuda" (opens the browser) and OK."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

import display
import table_copy
from app_info import log_error, sub_window_title
from ui import accent_link, make_selectable


class NoticeDialog(QDialog):
    def __init__(self, parent, warning):
        super().__init__(parent)
        self.setWindowTitle(sub_window_title(display.TITLE))
        # Room for the usual command (xwayland); a long package list scrolls inside its field.
        self.setMinimumWidth(620)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(10)
        first = QLabel(display.FIRST_LINE)
        # The theme's "outside the scale" color, flush with the lines below.
        first.setObjectName("statusBad")
        first.setStyleSheet("padding: 0; font-weight: 700;")
        cause = QLabel(warning.cause)
        make_selectable(cause)
        layout.addWidget(first)
        layout.addWidget(cause)
        self.command = None
        if warning.install:
            name, command = warning.install
            row = QHBoxLayout()
            row.addWidget(QLabel(f"{name}:"))
            self.command = QLineEdit(command)
            # No right-click menu, as the Rust notice: the "Copiar" button copies it.
            self.command.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
            self.command.setReadOnly(True)
            self.command.setCursorPosition(0)
            row.addWidget(self.command, 1)
            copy = QPushButton(table_copy.COPY)
            copy.clicked.connect(lambda: table_copy.copy_text(command))
            row.addWidget(copy)
            layout.addLayout(row)
        bottom = QHBoxLayout()
        self.help_link = QLabel(accent_link(display.HELP_URL, "Ajuda"))
        self.help_link.setTextFormat(Qt.TextFormat.RichText)
        self.help_link.setOpenExternalLinks(True)
        bottom.addWidget(self.help_link)
        bottom.addStretch(1)
        ok = QPushButton("OK")
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        bottom.addWidget(ok)
        layout.addSpacing(4)
        layout.addLayout(bottom)


def show(window, warning):
    """Terminal, log file and the dialog: the same text, repeated at every start while the cause stays."""
    log_error(warning.text())
    window.display_warning = NoticeDialog(window, warning)
    window.display_warning.open()
