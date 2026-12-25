"""Widget helpers shared by the main window and the other windows (Sobre, Guia, the Linux notice, the chart): in the
Rust app they live in main.rs and the windows reach them through crate::; here a module of their own keeps the
window modules free of an import of the main module."""

from typing import cast

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QDialogButtonBox, QFrame, QLabel, QPushButton

import theme

# Heights of the Rust app (GPUI lays a line of text out 1.618 times its font size high: 22.65 px for 14 px text).
LINE_14, LINE_12 = 23, 19


def make_selectable(label):
    """Text that can be selected with the mouse or keyboard and copied (Ctrl+C or right click)."""
    label.setTextInteractionFlags(
        Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard
    )


def rule(parent=None):
    """The 1 px line in the theme's line color (under the menu bar and the block titles, in Sobre and the chart)."""
    line = QFrame(parent)
    line.setObjectName("sectionLine")
    line.setFixedHeight(1)
    return line


def ok_box(dialog):
    """Qt's own OK of a dialog (default button, Enter; Esc closes the dialog), at the right, in the primary color."""
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
    cast(QPushButton, box.button(QDialogButtonBox.StandardButton.Ok)).setObjectName("primaryButton")
    box.accepted.connect(dialog.accept)
    return box


def accent_link(url, text=None):
    """Rich text link in the theme accent (Qt's default link blue is unreadable on the dark themes)."""
    return f'<a style="color: {theme.palette()["accent"]};" href="{url}">{text or url}</a>'


def link(url, text=None):
    """A label with a clickable link to `url` (shown as `text`, else the address), opened in the browser."""
    label = QLabel(accent_link(url, text))
    label.setObjectName("link")
    label.setProperty("url", url)
    label.setProperty("linkText", text)
    label.setTextFormat(Qt.TextFormat.RichText)
    label.setOpenExternalLinks(True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
    return label


def relink():
    """Every open link in the accent of the theme on screen (Rust reads p() when drawing): Qt's link palette role does
    not reach a label already polished by the style sheet, so each link is written again."""
    for label in QApplication.allWidgets():
        if isinstance(label, QLabel) and label.objectName() == "link":
            label.setText(accent_link(label.property("url"), label.property("linkText")))


def bring_to_front(window):
    """Show `window`, also when minimized, in front of the other windows."""
    window.setWindowState(window.windowState() & ~Qt.WindowState.WindowMinimized)
    window.show()
    window.raise_()
    window.activateWindow()


def place(window, parent):
    """A new window centered on `parent` (REGRA_VISUAL), moved left or up if it ends past the right or bottom edge
    of its screen (a main window near an edge)."""
    window.move(parent.frameGeometry().center() - window.rect().center())
    screen = window.screen()
    if screen is None:
        return
    available = screen.availableGeometry()
    right = window.frameGeometry().right() - available.right()
    bottom = window.frameGeometry().bottom() - available.bottom()
    if right > 0 or bottom > 0:
        window.move(max(available.left(), window.x() - max(right, 0)), max(available.top(), window.y() - max(bottom, 0)))
