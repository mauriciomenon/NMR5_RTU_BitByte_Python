#!/usr/bin/env -S uv run python

import html
import json
import os
import re
import sys
from datetime import date
from functools import partial
from pathlib import Path
from typing import TypeIs, cast

from PyQt6.QtCore import (
    PYQT_VERSION_STR,
    QT_VERSION_STR,
    QCoreApplication,
    QRectF,
    QSettings,
    Qt,
    QUrl,
)
from PyQt6.QtGui import (
    QAction,
    QActionGroup,
    QClipboard,
    QColor,
    QDesktopServices,
    QFont,
    QFontMetrics,
    QImage,
    QKeySequence,
    QPalette,
    QTextDocument,
)
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMenuBar,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionHeader,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

import bitbyte_logic
import display_mode
import table_copy
from analog_chart import ChartWidget, ChartWindow
from analog_logic import FIELD_LABELS, TRANSDUCERS, Calc, table_rows
from bitbyte_data import (
    CABLE_COLOR_COLUMNS,
    CABLE_COLOR_DATA,
    CABLE_GROUP_RINGS,
    CABLE_HEADERS,
    CABLE_TITLE,
    COLOR_SWATCH,
    RTU_CHANNEL_DATA,
    RTU_CHANNEL_HEADERS,
    RTU_CHANNEL_NOTES,
    RTU_CHANNEL_SHOWN,
    RTU_DATA,
    RTU_HEADERS,
    cable_group_rows,
    channel_tip,
    check_cable_rows,
    load_rows,
)
from bitbyte_logic import bitbyte_from_ptno, ptno_from_bitbyte

# APP_NAME is the Qt application name (settings/data paths): it must not change. APP_TITLE is what the user sees.
APP_NAME = "NMR5 RTU"
APP_TITLE = "NMR5 RTU BitByte (Python)"
APP_SLUG = "nmr5-rtu-bitbyte-python"
APP_VERSION = "2.0.0"
# First cell of a cable group row (Laranja/Violeta): closed and open marks.
CABLE_GROUP_CLOSED = "▸ "
CABLE_GROUP_OPEN = "▾ "
# The expand arrow is shown on the number: the Par cell of the group row (e.g. "37-40").
CABLE_PAIR_COLUMN = 2
CABLE_GROUP_TOOLTIP = "Clique (ou Enter/Espaço) para abrir ou fechar os 9 condutores do grupo"
APP_AUTHOR = "Mauricio Menon"
# SPDX GPL-2.0-or-later, as in pyproject.toml; full text in LICENSE (shipped in every product).
APP_LICENSE = "GPL v2 ou posterior"
APP_URL = "https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python"
APP_GITLAB_URL = "https://gitlab.com/mauricio.menon/nmr5_rtu_bitbyte_python"
# Short window title, same pattern in every NMR5 RTU BitByte app; the details are in Ajuda > Sobre.
APP_LANGUAGE = "Python"
APP_WINDOW_TITLE = f"NMR5 RTU BitByte {APP_VERSION} - {APP_LANGUAGE}"
APP_FUNCTION = "Conversão BITBYTE/PNTNO, calculadora analógica, UTRs e cabos do SCADA NMR5."
# Written next to this file by the official build (scripts/python); absent in a source run ("dev").
BUILD_INFO_PATH = Path(__file__).with_name("build_info.json")
# Guia NMR5 (same generated content in the 5 apps), next to this file in the source tree and in every build.
GUIDE_DIR = Path(__file__).with_name("guia")
GUIDE_TITLE = "Guia NMR5"
SETTINGS_ORG = "NMR5"
# Tab names, in order (Exibir menu, Ctrl+1 to Ctrl+5).
TAB_NAMES = ("Pontos Analógicos", bitbyte_logic.TAB, "Localização das UTRs", "Canais e Protocolos", "Cabos")
ANALOG_HEADERS = ("Ponto", "Valor de ENG", "Corrente (mA)", "INT16", "HEX16", "SCADA")
# Legend under the calculator table, two entries two tabs apart.
ANALOG_NOTE = ("Legenda: valor de ENG: Valor de Engenharia", "SCADA: SCADA (INT16 → ENG)")
# Hover text of every "ENG" (engineering units) label.
ENG_TIP = "Unidades de Engenharia"
IN_SCALE = "Dentro da escala"
# One tab of a legend line; widest content of a tab (a maximized window keeps the layout, the rest stays empty) and
# the height where the Pontos Digitais tab, which spreads its blocks over the height, stops growing.
TAB_W = 32
# Room before and after the text of a table cell, the same as "QTableWidget::item" in style.qss.
CELL_PADDING = 12
MAX_W = 1240
MAX_TAB_H = 680
FIELD_W = 140
# Menu order and names: the same six themes, with the same names, in the Java and C++ versions, then the theme of
# the Rust app.
THEME_NAMES = {
    "gruvbox": "Gruvbox",
    "dark": "Escuro",
    "light": "Claro",
    "gray": "Cinza",
    "blue": "Azul",
    "dracula": "Dracula",
    "rust": "Rust",
}
AVAILABLE_THEMES = tuple(THEME_NAMES)
THEME_ACCENTS = {
    "gruvbox": ("#fe8019", "#fabd2f"),
    "dark": ("#7aa2f7", "#9cc1ff"),
    "light": ("#2563eb", "#3b82f6"),
    "gray": ("#4b6f8f", "#5f86aa"),
    "blue": ("#1d64b7", "#2f7ed3"),
    "dracula": ("#bd93f9", "#ff79c6"),
    "rust": ("#2563eb", "#3b82f6"),
}
# Per theme: primary (Converter, chosen option, chosen tab, chart line) and its text, table and section lines,
# secondary text, the "inside the scale" / "outside the scale" pair, error text and the chart's table points.
# "rust" is the Rust app's palette.
THEME_COLORS = {
    "gruvbox": {
        "primary": "#458588", "on_primary": "#fbf1c7", "line": "#665c54", "muted": "#bdae93",
        "ok": "#b8bb26", "bad": "#fb5a45", "error": "#fb5a45", "point": "#83a598",
    },
    "dark": {
        "primary": "#3d6fd1", "on_primary": "#ffffff", "line": "#4c535a", "muted": "#b8c0c7",
        "ok": "#8fcf9f", "bad": "#f08a8a", "error": "#f08a8a", "point": "#9cc1ff",
    },
    "light": {
        "primary": "#2563eb", "on_primary": "#ffffff", "line": "#a9b2bd", "muted": "#5b6773",
        "ok": "#2e6b3f", "bad": "#8f2d2d", "error": "#b91c1c", "point": "#1e3a8a",
    },
    "gray": {
        "primary": "#4b6f8f", "on_primary": "#ffffff", "line": "#8f969f", "muted": "#4a535c",
        "ok": "#2e6b3f", "bad": "#8f2d2d", "error": "#b91c1c", "point": "#2d4a63",
    },
    "blue": {
        "primary": "#3e84ad", "on_primary": "#ffffff", "line": "#4d7190", "muted": "#c3d7ea",
        "ok": "#9fdcae", "bad": "#ffb0a8", "error": "#ffb0a8", "point": "#cfe6ff",
    },
    "dracula": {
        "primary": "#6272a4", "on_primary": "#f8f8f2", "line": "#6272a4", "muted": "#c0c4d6",
        "ok": "#50fa7b", "bad": "#ff5555", "error": "#ff5555", "point": "#8be9fd",
    },
    "rust": {
        "primary": "#2563eb", "on_primary": "#ffffff", "line": "#a9b2bd", "muted": "#5b6773",
        "ok": "#2e6b3f", "bad": "#8f2d2d", "error": "#b91c1c", "point": "#1e3a8a",
    },
}  # fmt: skip


def theme_style(name):
    """Style rules that only change color with the theme, on top of style.qss and THEME_STYLE_OVERRIDES."""
    c = THEME_COLORS[name]
    return f"""
QTabWidget::pane {{ border-top: 1px solid {c["line"]}; }}
QTabBar::tab:selected {{ border-bottom: 2px solid {c["primary"]}; }}
QFrame#sectionLine {{ background: {c["line"]}; }}
QLabel#fieldLabel, QLabel#noteMuted {{ color: {c["muted"]}; }}
QLabel#statusOk {{ color: {c["ok"]}; }}
QLabel#statusBad {{ color: {c["bad"]}; }}
QLabel#converterError {{ color: {c["error"]}; }}
QPushButton#segment:checked, QPushButton#primaryButton {{
    background: {c["primary"]}; color: {c["on_primary"]}; border-color: {c["primary"]};
}}
QTableWidget {{ border: 1px solid {c["line"]}; }}
QTableWidget::item {{ border-bottom: 1px solid {c["line"]}; }}
"""


def build_label(path=BUILD_INFO_PATH):
    """'commit <full hash> - AAAA-MM-DD' from the file the official build writes, else 'dev'."""
    try:
        info = json.loads(path.read_text(encoding="utf-8"))
        commit = str(info["commit"])
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            return "dev"
        return f"commit {commit} - {date.fromisoformat(info['date']).isoformat()}"
    except (OSError, ValueError, KeyError, TypeError):
        return "dev"


def make_selectable(label):
    """Text that can be selected with the mouse or keyboard and copied (Ctrl+C or right click)."""
    label.setTextInteractionFlags(
        Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard
    )


def math_html(text):
    """Rich text of the math of the ranges table: S_F (TeX notation) as S with a subscript F and the variable d
    (not the d of "mod") in italics; a run of two spaces stays two spaces."""
    text = re.sub(r"\bd\b", "<i>d</i>", html.escape(text).replace("  ", "&nbsp; "))
    return text.replace("S_F", "S<sub>F</sub>")


def draw_html(painter, rect, text, font, color, centered=False):
    """One line of rich text in `rect`, vertically centered."""
    document = QTextDocument()
    document.setDefaultFont(font)
    document.setDocumentMargin(0)
    document.setHtml(f'<span style="color: {color.name()};">{text}</span>')
    size = document.size()
    left = rect.left() + ((rect.width() - size.width()) / 2 if centered else 0)
    painter.save()
    painter.setClipRect(rect)
    painter.translate(left, rect.top() + (rect.height() - size.height()) / 2)
    document.drawContents(painter)
    painter.restore()


def section(title):
    """Title of a block: bold, with a line under it."""
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 4, 0, 0)
    layout.setSpacing(2)
    label = QLabel(title)
    label.setObjectName("sectionTitle")
    line = QFrame()
    line.setObjectName("sectionLine")
    line.setFixedHeight(1)
    layout.addWidget(label)
    layout.addWidget(line)
    return box


def note_line(left="", right="", muted=False):
    """One note line under a block: `left` at the left edge, `right` on the same line ending at the right edge (it
    wraps inside its own space when the window is too narrow). No texts: one empty line, which keeps a table off
    the bottom edge of the window."""
    box = QWidget()
    layout = QHBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(16)
    name = "noteMuted" if muted else "note"
    first = QLabel(left or " ")
    first.setObjectName(name)
    second = QLabel(right)
    second.setObjectName(name)
    second.setWordWrap(True)
    second.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
    layout.addWidget(first, 0, Qt.AlignmentFlag.AlignTop)
    layout.addWidget(second, 1)
    return box


def segment(text, checkable=True):
    """Option button: the chosen one of a group is filled with the theme's primary color."""
    button = QPushButton(text)
    button.setObjectName("segment")
    button.setCheckable(checkable)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def capped(widget, horizontal):
    """`widget` inside a container: it grows up to its maximum size and the rest of the room stays empty (centered
    when horizontal, below it when vertical)."""
    box = QWidget()
    layout = QHBoxLayout(box) if horizontal else QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    if horizontal:
        layout.addStretch(1)
    layout.addWidget(widget, 1000)
    layout.addStretch(1)
    return box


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
        self.setWindowTitle(GUIDE_TITLE)
        # Closing the main window still ends the app while the guide is open.
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.browser = GuideBrowser()
        self.browser.setObjectName("guideBrowser")
        self.browser.setSearchPaths([str(GUIDE_DIR)])
        # The guide is a fixed light page (scroll bars included), also under a dark app or Windows theme.
        self.setStyleSheet(
            "QMainWindow, QTextBrowser { background: #ffffff; color: #1d232b; border: 0; }"
            "QScrollBar:vertical, QScrollBar:horizontal { background: #eef1f5; width: 12px; height: 12px; }"
            "QScrollBar::handle { background: #b4bcc6; border-radius: 4px; min-height: 24px; min-width: 24px; }"
            "QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }"
        )
        self.browser.setSource(QUrl.fromLocalFile(str(GUIDE_DIR / "guia.html")))
        self.setCentralWidget(self.browser)
        self.resize(900, 760)


THEME_STYLE_OVERRIDES = {
    "dark": "",
    "light": """
QMainWindow, QDialog, QWidget { background: #f2f3f7; color: #1f2a32; }
QLabel { color: #1f2a32; }
QLineEdit { background: #ffffff; color: #1f2a32; border-color: #9ca6b2; }
QPushButton { background: #edf2f7; border-color: #9ca6b2; }
QPushButton:hover { background: #e3e9f0; }
QTableWidget { background: #f7f8fa; alternate-background-color: #eceff4; selection-background-color: #a0b7d6; selection-color: #1f2a32; }
QHeaderView::section { background: #e5eaf2; color: #1f2a32; border-color: #c9d1db; }
QScrollBar:vertical, QScrollBar:horizontal { background: #e5eaf2; }
""",
    # Colors of the Rust app (main.rs): white fields, buttons and tables on a light gray window.
    "rust": """
QMainWindow, QDialog, QWidget { background: #f2f3f7; color: #1f2a32; }
QLabel { color: #1f2a32; }
QLineEdit { background: #ffffff; color: #1f2a32; border-color: #9ca6b2; }
QPushButton { background: #ffffff; border-color: #a9b2bd; }
QPushButton:hover { background: #e8edf3; }
QTableWidget { background: #ffffff; alternate-background-color: #ffffff; selection-background-color: #dbe4f0; selection-color: #1f2a32; }
QHeaderView::section { background: #e8edf3; color: #1f2a32; border-color: #a9b2bd; }
QScrollBar:vertical, QScrollBar:horizontal { background: #e5eaf2; }
""",
    "gray": """
QMainWindow, QDialog, QWidget { background: #d8dce0; color: #242c33; }
QLabel { color: #20252b; }
QLineEdit { background: #ffffff; color: #20252b; border-color: #8f969f; }
QPushButton { background: #f0f2f5; border-color: #8f969f; }
QPushButton:hover { background: #dfe3e8; }
QTableWidget { background: #f5f6f8; alternate-background-color: #edf0f3; selection-background-color: #8d99aa; }
QHeaderView::section { background: #d2d8de; color: #20252b; border-color: #a0a7b0; }
QScrollBar:vertical, QScrollBar:horizontal { background: #d2d8de; }
""",
    "blue": """
QMainWindow, QDialog, QWidget { background: #12324f; color: #ecf4ff; }
QLabel { color: #ecf4ff; }
QLineEdit { background: #163f5f; color: #ecf4ff; border-color: #86aeca; }
QPushButton { background: #2f6891; border-color: #4e7ca4; }
QPushButton:hover { background: #3e84ad; }
QTableWidget { background: #163f5f; alternate-background-color: #194b75; gridline-color: #3f6688; selection-background-color: #2f6891; selection-color: #ecf4ff; }
QHeaderView::section { background: #275f87; color: #ecf4ff; border-color: #4d7190; }
""",
    "gruvbox": """
QMainWindow, QDialog, QWidget { background: #282828; color: #fbf1c7; }
QLabel { color: #fbf1c7; }
QLineEdit { background: #1d2021; color: #fbf1c7; border-color: #928374; }
QPushButton { background: #3c3836; border-color: #665c54; }
QPushButton:hover { background: #504945; }
QTableWidget { background: #1d2021; alternate-background-color: #282828; gridline-color: #504945; selection-background-color: #665c54; selection-color: #fabd2f; }
QHeaderView::section { background: #3c3836; color: #fbf1c7; border-color: #665c54; }
""",
    # Colors of the C++ Dracula theme (qml/Theme.qml).
    "dracula": """
QMainWindow, QDialog, QWidget { background: #282a36; color: #f8f8f2; }
QLabel { color: #f8f8f2; }
QLineEdit { background: #191a21; color: #f8f8f2; border-color: #6272a4; }
QPushButton { background: #44475a; border-color: #6272a4; }
QPushButton:hover { background: #6272a4; }
QTableWidget { background: #191a21; alternate-background-color: #21222c; gridline-color: #44475a; selection-background-color: #44475a; selection-color: #f1fa8c; }
QHeaderView::section { background: #343746; color: #f8f8f2; border-color: #6272a4; }
""",
}


def fit_widths(need, total):
    """Widths of the columns of a table `total` px wide. Columns are spaced by their centers, so they are equal; a
    column whose text needs more than its share keeps what it needs and the others split the rest equally. In a
    table too narrow for every text, each column gives back in proportion."""
    if sum(need) >= total:
        return [n * total / sum(need) for n in need]
    share = total / len(need)
    # Each pass fixes the columns wider than the share; len(need) passes reach the end.
    for _ in need:
        wide = [n for n in need if n > share]
        share = (total - sum(wide)) / (len(need) - len(wide))
    return [max(n, share) for n in need]


# REGRA_VISUAL (same rule as the Rust app): a column takes the highest kind of its cells; numbers, ranges and short
# codes (0-2047, 0x4ccc, IP) centered, text left. "", "-" and "--" do not decide the column.
EMPTY_CELL, NUMBER_CELL, CODE_CELL, TEXT_CELL = range(4)
CODE_PATTERN = re.compile(r"[0-9]+-[0-9]+|0x[0-9a-fA-F]+|[0-9]+(?:\.[0-9]+){3}")
NUMBER_PATTERN = re.compile(r"[+-]?(?:[0-9]+[.,]?[0-9]*|[.,][0-9]+)(?:e[+-]?[0-9]+)?")


def cell_kind(text):
    text = text.strip()
    if text in ("", "-", "--"):
        return EMPTY_CELL
    if CODE_PATTERN.fullmatch(text):
        return CODE_CELL
    return NUMBER_CELL if NUMBER_PATTERN.fullmatch(text) else TEXT_CELL


def sort_key(text):
    """Numbers (decimal comma or point) before text; text case-insensitive."""
    try:
        return (0, float(text.strip().replace(",", ".")), "")
    except ValueError:
        return (1, 0.0, text.strip().lower())


class SortableItem(QTableWidgetItem):
    """Table cell with numeric sorting.

    A cable group and its conductor rows share `family` and `sort_text`, so sorting by any column keeps
    the conductor rows (`child` 1..9) right below their group row (`child` 0).
    """

    def __init__(self, text, family=0, child=0, sort_text=None):
        super().__init__(text)
        self.family = family
        self.child = child
        self.sort_text = sort_text

    def _key(self):
        return sort_key(self.text() if self.sort_text is None else self.sort_text)

    def __lt__(self, other):
        own, theirs = self._key(), other._key()
        if own != theirs:
            return own < theirs
        if self.family != other.family:
            return self.family < other.family
        table = self.tableWidget()
        header = table.horizontalHeader() if table is not None else None
        if header is not None and header.sortIndicatorOrder() == Qt.SortOrder.DescendingOrder:
            # Qt reverses the comparison for a descending sort; the conductor rows still go below.
            return self.child > other.child
        return self.child < other.child


def is_group_head(item: object) -> TypeIs["SortableItem"]:
    """True for a cell of a Laranja/Violeta group row (not of its conductor rows)."""
    return isinstance(item, SortableItem) and item.family != 0 and not item.child


class MathHeader(QHeaderView):
    """Header that writes "S_F" as S with a subscript F."""

    def paintSection(self, painter, rect, logicalIndex):
        model = self.model()
        text = "" if model is None else str(model.headerData(logicalIndex, Qt.Orientation.Horizontal))
        style = self.style()
        if painter is None or style is None or "S_F" not in text:
            super().paintSection(painter, rect, logicalIndex)
            return
        option = QStyleOptionHeader()
        self.initStyleOption(option)
        option.rect = rect
        option.section = logicalIndex
        style.drawControl(QStyle.ControlElement.CE_Header, option, painter, self)
        color = self.palette().color(QPalette.ColorRole.ButtonText)
        font = QFont(self.font())
        font.setBold(True)
        draw_html(painter, QRectF(rect), math_html(text), font, color, centered=True)


class EquationDelegate(QStyledItemDelegate):
    """A rule of the ranges table typeset as an equation: the variable d in italics."""

    def paint(self, painter, option, index):
        style = option.widget.style() if option.widget is not None else None
        if painter is None or style is None:
            return
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        text, opt.text = opt.text, ""
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, option.widget)
        selected = bool(opt.state & QStyle.StateFlag.State_Selected)
        role = QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text
        rect = QRectF(option.rect).adjusted(CELL_PADDING, 0, -CELL_PADDING, 0)
        draw_html(painter, rect, math_html(text), opt.font, opt.palette.color(role))


class SwatchDelegate(QStyledItemDelegate):
    """Cable color name after a small square of its (sober) color. Square and name form one block as wide as the
    longest color name of the table, left aligned inside and centered in the cell, so the squares line up."""

    SWATCH = 10
    GAP = 8

    def block_width(self, metrics):
        return self.SWATCH + self.GAP + max(metrics.horizontalAdvance(name) for name in COLOR_SWATCH)

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setWidth(self.block_width(option.fontMetrics) + 24)
        return size

    def paint(self, painter, option, index):
        style = option.widget.style() if option.widget is not None else None
        if painter is None or style is None:
            return
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        name = opt.text.strip()
        swatch = COLOR_SWATCH.get(name)
        if swatch is None:
            super().paint(painter, option, index)
            return
        opt.text = ""
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, option.widget)
        selected = bool(opt.state & QStyle.StateFlag.State_Selected)
        role = QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text
        text_color = opt.palette.color(role)
        cell = QRectF(option.rect)
        left = cell.left() + (cell.width() - self.block_width(opt.fontMetrics)) / 2
        square = QRectF(left, cell.center().y() - self.SWATCH / 2, self.SWATCH, self.SWATCH)
        painter.save()
        painter.setClipRect(cell)
        painter.fillRect(square, QColor(swatch))
        border = QColor(text_color)
        border.setAlpha(110)
        painter.setPen(border)
        painter.drawRect(square)
        painter.setPen(text_color)
        painter.setFont(opt.font)
        text_rect = QRectF(square.right() + self.GAP, cell.top(), cell.right() - square.right(), cell.height())
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, name)
        painter.restore()


class DataTable(QTableWidget):
    """Read-only table with the copy menu. Columns are spaced by their centers (fit_widths) and measured again
    whenever the size, the rows or the font change. `scroll`: the table fills the height left and scrolls; else it
    takes the height of its rows."""

    def __init__(self, headers, scroll=True, row_numbers=False):
        super().__init__()
        self.scrolls = scroll
        self.setColumnCount(len(headers))
        self.setHorizontalHeader(MathHeader(Qt.Orientation.Horizontal, self))
        self.setHorizontalHeaderLabels(list(headers))
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header = cast(QHeaderView, self.horizontalHeader())
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionsClickable(True)
        header.setHighlightSections(False)
        for column, text in enumerate(headers):
            if "ENG" in text:
                cast(QTableWidgetItem, self.horizontalHeaderItem(column)).setToolTip(ENG_TIP)
        vertical = cast(QHeaderView, self.verticalHeader())
        vertical.setDefaultSectionSize(28)
        vertical.setVisible(row_numbers)
        if row_numbers:
            vertical.setFixedWidth(28)
        if not scroll:
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_rows(self, rows, alignment="kind", bold_row=None):
        """Fill the table. `alignment`: "kind" (REGRA_VISUAL), "center" or "label" (first column left, values
        centered). `bold_row`: index of a row shown in bold."""
        sorting = self.isSortingEnabled()
        self.setSortingEnabled(False)
        self.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column, text in enumerate(row[: self.columnCount()]):
                # Text is shown exactly as in the data (e.g. "127,6"); sorting is numeric.
                item = SortableItem(str(text))
                if row_index == bold_row:
                    font = QFont(item.font())
                    font.setBold(True)
                    item.setFont(font)
                self.setItem(row_index, column, item)
        self.align(rows, alignment)
        self.setSortingEnabled(sorting)
        self.fit()

    def align(self, rows, alignment):
        for column in range(self.columnCount()):
            kind = max((cell_kind(str(row[column])) for row in rows), default=EMPTY_CELL)
            centered = {
                "center": True,
                "label": column > 0,
                "kind": kind in (NUMBER_CELL, CODE_CELL),
            }[alignment]
            flag = Qt.AlignmentFlag.AlignHCenter if centered else Qt.AlignmentFlag.AlignLeft
            header = self.horizontalHeaderItem(column)
            if header is not None:
                header.setTextAlignment(flag | Qt.AlignmentFlag.AlignVCenter)
        self.apply_alignment()

    def apply_alignment(self):
        """Every cell as its header (also the rows a cable group opens later)."""
        for column in range(self.columnCount()):
            header = self.horizontalHeaderItem(column)
            if header is None:
                continue
            for row in range(self.rowCount()):
                item = self.item(row, column)
                if item is not None:
                    item.setTextAlignment(header.textAlignment())

    def fit(self):
        header = cast(QHeaderView, self.horizontalHeader())
        vertical = cast(QHeaderView, self.verticalHeader())
        if not self.scrolls:
            self.setFixedHeight(header.height() + vertical.length() + 2 * self.frameWidth())
        viewport = self.viewport()
        if viewport is None or not self.columnCount():
            return
        # Measured here, in bold (headers and the "Atual" row), with the cell padding of style.qss on each side and
        # room for the sort arrow: the view's own size hints miss the padding and cut the longest texts.
        bold = QFont(self.font())
        bold.setBold(True)
        metrics = QFontMetrics(bold)
        extra = 2 * CELL_PADDING + (16 if self.isSortingEnabled() else 4)
        need = []
        for column in range(self.columnCount()):
            texts = [cast(QTableWidgetItem, self.horizontalHeaderItem(column)).text()]
            texts += [item.text() for row in range(self.rowCount()) if (item := self.item(row, column)) is not None]
            width = max(metrics.horizontalAdvance(text) for text in texts)
            delegate = self.itemDelegateForColumn(column)
            if isinstance(delegate, SwatchDelegate):
                width = max(width, delegate.block_width(metrics))
            need.append(width + extra)
        widths = [int(w) for w in fit_widths(need, viewport.width())]
        # The rounding leftovers go to the last column, so the columns end at the border.
        widths[-1] += max(viewport.width() - sum(widths), 0)
        for column, width in enumerate(widths):
            self.setColumnWidth(column, width)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()

    def showEvent(self, e):
        # style.qss is applied when the window is shown: measure again with its font.
        super().showEvent(e)
        self.fit()


class CableTable(DataTable):
    """Enter and Space on the current row act like a click (open or close a cable group).

    The mouse pointer is a hand over a group row: a click there opens or closes it.
    """

    def __init__(self, headers):
        super().__init__(headers, row_numbers=True)
        self.setMouseTracking(True)

    def mouseMoveEvent(self, e):
        viewport = self.viewport()
        if e is not None and viewport is not None:
            if is_group_head(self.itemAt(e.position().toPoint())):
                viewport.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                viewport.unsetCursor()
        super().mouseMoveEvent(e)

    def keyPressEvent(self, e):
        keys = (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space)
        if e is not None and e.key() in keys and self.currentRow() >= 0:
            self.cellClicked.emit(self.currentRow(), self.currentColumn())
            return
        super().keyPressEvent(e)


class SearchRow(QWidget):
    """Search field of one table: typing filters its rows; "Ir" also selects the matching cells."""

    def __init__(self, table):
        super().__init__()
        self.table = table
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.input = QLineEdit()
        self.input.setPlaceholderText("Buscar na tabela")
        self.input.setObjectName("searchInput")
        self.input.setAccessibleName("Pesquisar")
        self.input.setClearButtonEnabled(True)
        self.input.textChanged.connect(self.apply)
        self.input.returnPressed.connect(self.select)
        self.active = QLabel("Filtro ativo")
        self.active.setObjectName("filterActive")
        # Kept in the layout while hidden: the label coming or going never moves the field.
        policy = self.active.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.active.setSizePolicy(policy)
        self.active.setVisible(False)
        self.go = QPushButton("Ir")
        self.go.setFixedWidth(42)
        self.go.clicked.connect(self.select)
        layout.addWidget(self.input, 1)
        layout.addWidget(self.active)
        layout.addWidget(self.go)

    def apply(self):
        text = self.input.text()
        self.active.setVisible(bool(text.strip()))
        table_copy.filter_rows(self.table, text)

    def select(self):
        needle = table_copy.fold(self.input.text().strip())
        table = self.table
        table.clearSelection()
        if not needle:
            return
        first = None
        for row in range(table.rowCount()):
            for column in range(table.columnCount()):
                item = table.item(row, column)
                if item is not None and not table.isRowHidden(row) and needle in table_copy.fold(item.text()):
                    item.setSelected(True)
                    first = first or item
        if first is not None:
            table.scrollToItem(first)


class AnalogTab(QWidget):
    """Pontos Analógicos: transducer and range choice, the 8 fields of the scale and of the value (any of them
    recalculates the others), the small chart that follows them and the table."""

    def __init__(self):
        super().__init__()
        self.calc = Calc()
        self.chart_window = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 24, 0, 0)
        # Escala and Valor are closer to each other (16 px) than to the blocks around them (24 px).
        layout.setSpacing(24)

        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(QLabel("Transdutor"))
        self.transducer_buttons = {}
        group = QButtonGroup(self)
        for name in TRANSDUCERS:
            button = self.transducer_buttons[name] = segment(name)
            button.clicked.connect(partial(self.choose, "set_transducer", name))
            group.addButton(button)
            top.addWidget(button)
        top.addSpacing(16)
        top.addWidget(QLabel("Faixa"))
        self.polarity_buttons = {}
        group = QButtonGroup(self)
        for name, bipolar in (("Unipolar", False), ("Bipolar", True)):
            button = self.polarity_buttons[bipolar] = segment(name)
            button.clicked.connect(partial(self.choose, "set_bipolar", bipolar))
            group.addButton(button)
            top.addWidget(button)
        top.addStretch(1)
        # Right edge of the row, aligned with the table below; opens the chart in its own window.
        self.chart_button = segment("Gráfico", checkable=False)
        self.chart_button.clicked.connect(self.show_chart)
        top.addWidget(self.chart_button)
        layout.addLayout(top)

        self.fields = {}
        left = QWidget()
        left.setFixedWidth(4 * FIELD_W + 3 * 12)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        left_layout.addWidget(section("Escala (UTR → SCADA)"))
        left_layout.addLayout(self.field_row(("min", "max", "bias", "scale")))
        left_layout.addSpacing(8)
        left_layout.addWidget(section("Valor"))
        left_layout.addLayout(self.field_row(("eng", "ma", "int16", "hex16")))
        # One line of fixed height: a message coming or going never moves the rest of the tab.
        self.status = QLabel()
        self.status.setFixedHeight(20)
        make_selectable(self.status)
        left_layout.addWidget(self.status)
        left_layout.addStretch(1)
        self.chart = ChartWidget(self.calc)
        middle = QHBoxLayout()
        middle.setSpacing(24)
        middle.addWidget(left)
        middle.addStretch(1)
        middle.addWidget(self.chart, 1000, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(middle)

        self.table = DataTable(ANALOG_HEADERS, scroll=False)
        table_copy.install(self.table)
        legend = QHBoxLayout()
        legend.setSpacing(2 * TAB_W)
        for text in ANALOG_NOTE:
            note = QLabel(text)
            note.setObjectName("note")
            legend.addWidget(note)
        legend.addStretch(1)
        block = QVBoxLayout()
        block.setSpacing(8)
        block.addWidget(section("Tabela"))
        block.addWidget(self.table)
        block.addLayout(legend)
        layout.addLayout(block)
        layout.addStretch(1)
        self.chart.dragged.connect(lambda raw: self.edit("int16", str(raw)))
        self.sync()

    def field_row(self, names):
        row = QHBoxLayout()
        row.setSpacing(12)
        for name in names:
            label = QLabel(FIELD_LABELS[name])
            label.setObjectName("fieldLabel")
            if "ENG" in FIELD_LABELS[name]:
                label.setToolTip(ENG_TIP)
            field = self.fields[name] = QLineEdit(self.calc.text[name])
            field.setAccessibleName(FIELD_LABELS[name])
            field.setFixedWidth(FIELD_W)
            # BIAS and SCALE are the result of the scale (what goes to the database): result box.
            if name in ("bias", "scale"):
                field.setObjectName("resultField")
            field.textEdited.connect(partial(self.edit, name))
            label.setBuddy(field)
            column = QVBoxLayout()
            column.setSpacing(4)
            column.addWidget(label)
            column.addWidget(field)
            row.addLayout(column)
        return row

    def edit(self, name, text):
        self.calc.edit(name, text)
        self.sync()

    def choose(self, setter, value, _checked=False):
        getattr(self.calc, setter)(value)
        self.sync()

    def reset(self):
        self.calc.__init__()
        self.sync()

    def sync(self):
        """Show the computed texts; the field being typed already holds its own text."""
        calc = self.calc
        for name, field in self.fields.items():
            if field.text() != calc.text[name]:
                field.setText(calc.text[name])
        for name, button in self.transducer_buttons.items():
            button.setChecked(name == calc.transducer)
        for bipolar, button in self.polarity_buttons.items():
            button.setChecked(bipolar == calc.bipolar)
        self.status.setText(calc.status or IN_SCALE)
        self.status.setObjectName("statusBad" if calc.status else "statusOk")
        style = self.status.style()
        if style is not None:
            style.unpolish(self.status)
            style.polish(self.status)
        rows = table_rows(calc)
        current = next((index for index, row in enumerate(rows) if row[0].startswith("Atual")), None)
        self.table.set_rows(rows, "label", bold_row=current)
        self.chart.update()
        if self.chart_window is not None:
            self.chart_window.refresh()

    def set_colors(self, colors):
        self.chart_colors = (colors["primary"], colors["point"], colors["error"])
        self.chart.set_colors(*self.chart_colors)
        if self.chart_window is not None:
            self.chart_window.chart.set_colors(*self.chart_colors)
            self.chart_window.refresh()

    def show_chart(self):
        if self.chart_window is None:
            window = self.chart_window = ChartWindow(self.window(), self.calc)
            window.chart.set_colors(*self.chart_colors)
            window.chart.dragged.connect(lambda raw: self.edit("int16", str(raw)))
        self.chart_window.refresh()
        self.chart_window.show()
        self.chart_window.raise_()
        self.chart_window.activateWindow()


class DigitalTab(QWidget):
    """Pontos Digitais: one converter line per direction, the ranges of the rule and its reference."""

    def __init__(self):
        super().__init__()
        self.setMaximumHeight(MAX_TAB_H)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 24, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(section(bitbyte_logic.TITLE))
        # (input, output, message) of BITBYTE → PNTNO and of PNTNO → BITBYTE.
        self.converters = []
        for label, function in (
            (bitbyte_logic.TO_PNTNO, bitbyte_from_ptno),
            (bitbyte_logic.TO_BITBYT, ptno_from_bitbyte),
        ):
            layout.addLayout(self.converter_line(label, function))
        # The ranges sit halfway between the converter and the reference, which is at the bottom.
        layout.addStretch(1)
        layout.addWidget(section(bitbyte_logic.RANGE_TITLE))
        self.table = DataTable(bitbyte_logic.RANGE_HEADERS, scroll=False)
        self.table.setObjectName("rangesTable")
        self.table.setItemDelegateForColumn(len(bitbyte_logic.RANGE_HEADERS) - 1, EquationDelegate(self.table))
        table_copy.install(self.table)
        self.table.set_rows(bitbyte_logic.RANGES)
        layout.addWidget(self.table)
        legend = QHBoxLayout()
        legend.setSpacing(5 * TAB_W)
        self.legend = []
        for text in bitbyte_logic.RANGE_NOTE:
            note = QLabel(math_html(text))
            note.setTextFormat(Qt.TextFormat.RichText)
            note.setObjectName("note")
            legend.addWidget(note)
            self.legend.append(note)
        legend.addStretch(1)
        layout.addLayout(legend)
        layout.addStretch(1)
        layout.addWidget(section(bitbyte_logic.REFERENCE_TITLE))
        self.reference = note_line(bitbyte_logic.SCOPE_LINE, bitbyte_logic.EXCEPTIONS)
        layout.addWidget(self.reference)

    def converter_line(self, label, function):
        line = QHBoxLayout()
        line.setSpacing(12)
        name = QLabel(label)
        name.setObjectName("converterLabel")
        name.setFixedWidth(150)
        entry = QLineEdit()
        entry.setAccessibleName(label)
        entry.setFixedWidth(170)
        button = QPushButton(bitbyte_logic.CONVERT)
        button.setObjectName("primaryButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        result = QLineEdit()
        result.setObjectName("converterResult")
        result.setAccessibleName(f"{label}: resultado")
        result.setReadOnly(True)
        result.setFixedWidth(170)
        # Right of the result, after a comfortable gap, in a box of fixed height: the message coming or going never
        # moves nor widens the rest of the tab.
        message = QLabel()
        message.setObjectName("converterError")
        message.setFixedHeight(30)
        message.setMinimumWidth(120)
        message.setWordWrap(True)
        convert = partial(self.convert, len(self.converters), function)
        entry.returnPressed.connect(convert)
        button.clicked.connect(convert)
        name.setBuddy(entry)
        self.converters.append((entry, result, message))
        line.addWidget(name)
        line.addWidget(entry)
        line.addWidget(button)
        line.addWidget(result)
        line.addSpacing(12)
        line.addWidget(message, 1)
        return line

    def convert(self, index, function, _checked=False):
        entry, result, message = self.converters[index]
        value = function(entry.text())
        result.setText(bitbyte_logic.NO_NUMBER if value < 0 else str(value))
        message.setText(bitbyte_logic.INVALID_INPUT if value < 0 else "")

    def reset(self):
        for entry, result, message in self.converters:
            entry.clear()
            result.clear()
            message.clear()


class TableTab(QWidget):
    """A tab with one table: optional title, optional search field of the table, the table and one note line."""

    def __init__(self, table, title=None, notes=(), search=True):
        super().__init__()
        self.table = table
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 24, 0, 0)
        layout.setSpacing(8)
        if title:
            layout.addWidget(section(title))
        self.search = SearchRow(table) if search else None
        if self.search is not None:
            layout.addWidget(self.search)
        layout.addWidget(table, 1)
        self.note = note_line(*notes, muted=True)
        layout.addWidget(self.note)


class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_WINDOW_TITLE)
        self.about_versions = {
            "python": sys.version.split()[0],
            "pyqt6": PYQT_VERSION_STR,
            "qt": QT_VERSION_STR,
        }

        # A valid data/<name>.csv next to the app (or in the current folder) replaces a built-in table, like C++.
        app_dir = Path(QCoreApplication.applicationDirPath())
        data_dirs = [
            app_dir / "data",
            app_dir.parent / "data",
            app_dir.parent / "share" / "nmr5-rtu" / "data",
            Path.cwd() / "data",
        ]
        self.rtu_rows = load_rows("rtu_rows.csv", data_dirs, RTU_DATA)
        self.cable_rows = load_rows("cable_rows.csv", data_dirs, CABLE_COLOR_DATA, check_cable_rows)
        self.channel_rows = load_rows("rtu_channel_rows.csv", data_dirs, RTU_CHANNEL_DATA)

        style_path = Path(__file__).with_name("style.qss")
        self.base_style = style_path.read_text(encoding="utf-8")
        # Chosen theme, kept for the next run (ini file in the user's settings folder).
        self.settings = QSettings(
            QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, APP_SLUG
        )
        self.current_theme = str(self.settings.value("theme", "gruvbox"))
        self.theme_actions = {}
        self.guide_window = None

        self.analog_tab = AnalogTab()
        self.digital_tab = DigitalTab()
        self.rtu_table = DataTable(RTU_HEADERS, row_numbers=True)
        self.channel_table = DataTable(RTU_CHANNEL_HEADERS[:RTU_CHANNEL_SHOWN], row_numbers=True)
        self.cable_table = CableTable(CABLE_HEADERS)
        for table in (self.rtu_table, self.cable_table):
            table_copy.install(table)
        table_copy.install(self.channel_table, self.channel_menu_extra)
        self.rtu_table.set_rows(self.rtu_rows, "center")
        self.populate_channel_table()
        self.populate_cable_table()
        self.cable_table.cellClicked.connect(self.toggle_cable_group)
        for column in CABLE_COLOR_COLUMNS:
            self.cable_table.setItemDelegateForColumn(column, SwatchDelegate(self.cable_table))
        for table in (self.rtu_table, self.channel_table, self.cable_table):
            # The rows stay in the order of the data until a header is clicked.
            cast(QHeaderView, table.horizontalHeader()).setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
            table.setSortingEnabled(True)
        self.rtu_tab = TableTab(self.rtu_table)
        self.channel_tab = TableTab(self.channel_table, notes=RTU_CHANNEL_NOTES)
        self.cable_tab = TableTab(self.cable_table, CABLE_TITLE, search=False)
        # Table of each tab, in tab order: the Editar menu copies from the one on screen.
        self.tables = (
            self.analog_tab.table,
            self.digital_tab.table,
            self.rtu_table,
            self.channel_table,
            self.cable_table,
        )

        self.tabs = QTabWidget()
        pages = (
            self.analog_tab,
            capped(self.digital_tab, horizontal=False),
            self.rtu_tab,
            self.channel_tab,
            self.cable_tab,
        )
        for name, page in zip(TAB_NAMES, pages, strict=True):
            self.tabs.addTab(page, name)
        theme_button = QPushButton("")
        theme_button.setObjectName("themeCycleButton")
        theme_button.setToolTip("tema")
        theme_button.setFixedSize(14, 14)
        theme_button.clicked.connect(self.cycle_theme)
        self.theme_button = theme_button
        corner = QWidget()
        corner_layout = QHBoxLayout(corner)
        corner_layout.setContentsMargins(8, 0, 4, 6)
        corner_layout.addWidget(theme_button)
        self.tabs.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        self.tabs.setMaximumWidth(MAX_W)
        central = capped(self.tabs, horizontal=True)
        cast(QHBoxLayout, central.layout()).setContentsMargins(16, 16, 16, 16)
        self.setCentralWidget(central)

        self._setup_menus()
        self.apply_theme(self.current_theme)
        self.resize(1060, 760)

    def _setup_menus(self):
        menu_bar = cast(QMenuBar, self.menuBar())
        file_menu = cast(QMenu, menu_bar.addMenu("Arquivo"))
        file_menu.addAction("Limpar filtros/cálculos", self.reset_all)
        file_menu.addAction("Sair", QKeySequence("Ctrl+Q"), self.close)

        # Same actions as the right-click menu of the tables, for keyboard and screen-reader users.
        # No shortcut here: a window shortcut would take Ctrl+C away from the text fields.
        edit_menu = cast(QMenu, menu_bar.addMenu("Editar"))
        table_copy.fill_menu(edit_menu, self.current_table, show_shortcuts=False)

        view_menu = cast(QMenu, menu_bar.addMenu("Exibir"))
        for index, name in enumerate(TAB_NAMES):
            view_menu.addAction(name, QKeySequence(f"Ctrl+{index + 1}"), partial(self.tabs.setCurrentIndex, index))
        view_menu.addSeparator()
        view_menu.addAction("Gráfico da escala", QKeySequence("Ctrl+G"), self.analog_tab.show_chart)

        settings_menu = cast(QMenu, menu_bar.addMenu("Configurações"))
        theme_menu = cast(QMenu, settings_menu.addMenu("Tema"))
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        for name, label in THEME_NAMES.items():
            action = QAction(label, self)
            action.setCheckable(True)
            action.setChecked(name == self.current_theme)
            action.triggered.connect(partial(self.apply_theme, name))
            theme_group.addAction(action)
            theme_menu.addAction(action)
            self.theme_actions[name] = action

        help_menu = cast(QMenu, menu_bar.addMenu("Ajuda"))
        help_menu.addAction(GUIDE_TITLE, QKeySequence("F1"), self.show_guide)
        help_menu.addAction("Guia no navegador", self.show_guide_in_browser)
        help_menu.addAction("Sobre", self.show_about)

    def current_table(self):
        """Table the Editar menu copies from: the one of the tab on screen."""
        return self.tables[self.tabs.currentIndex()]

    def apply_theme(self, theme_name, _checked=False):
        theme_name = theme_name.lower()
        if theme_name not in THEME_STYLE_OVERRIDES:
            theme_name = "gruvbox"
        self.current_theme = theme_name
        self.settings.setValue("theme", theme_name)
        self.setStyleSheet(self.base_style + THEME_STYLE_OVERRIDES[theme_name] + theme_style(theme_name))
        accent, hover = THEME_ACCENTS[theme_name]
        self.theme_button.setStyleSheet(
            f"""
QPushButton#themeCycleButton {{
    background: {accent};
    border: 0;
    border-radius: 7px;
    padding: 0;
    min-width: 14px;
    max-width: 14px;
    min-height: 14px;
    max-height: 14px;
}}
QPushButton#themeCycleButton:hover {{
    background: {hover};
}}
"""
        )
        self.analog_tab.set_colors(THEME_COLORS[theme_name])
        for name, action in self.theme_actions.items():
            action.setChecked(name == theme_name)
        # The new font metrics and borders change what each column needs.
        for table in self.tables:
            table.fit()

    def cycle_theme(self):
        current_index = AVAILABLE_THEMES.index(self.current_theme)
        self.apply_theme(AVAILABLE_THEMES[(current_index + 1) % len(AVAILABLE_THEMES)])

    def about_text(self):
        versions = self.about_versions
        lines = [
            APP_TITLE,
            f"Versão {APP_VERSION} - {build_label()}",
            APP_FUNCTION,
            f"Python {versions['python']}, PyQt6 {versions['pyqt6']} (Qt {versions['qt']})",
            f"Autor: {APP_AUTHOR}",
            f"Licença: {APP_LICENSE}",
            f"GitHub: {APP_URL}",
            f"GitLab: {APP_GITLAB_URL}",
        ]
        return "\n".join(lines)

    def about_html(self):
        versions = self.about_versions
        accent = THEME_ACCENTS[self.current_theme][0]
        link = f'style="color: {accent}; text-decoration: none;"'
        rows = (
            ("Versão", f"{APP_VERSION} - {build_label()}"),
            ("Linguagem", f"Python {versions['python']}"),
            ("Interface", f"PyQt6 {versions['pyqt6']}, Qt {versions['qt']}"),
            ("Autor", APP_AUTHOR),
            ("Licença", APP_LICENSE),
            ("GitHub", f'<a {link} href="{APP_URL}">{APP_URL.removeprefix("https://")}</a>'),
            ("GitLab", f'<a {link} href="{APP_GITLAB_URL}">{APP_GITLAB_URL.removeprefix("https://")}</a>'),
        )
        table = "".join(
            f'<tr><td style="padding: 3px 14px 3px 0;"><b>{name}</b></td><td style="padding: 3px 0;">{value}</td></tr>'
            for name, value in rows
        )
        return (
            f'<p style="font-size: 17pt; font-weight: 600; margin: 0;">NMR5 RTU BitByte</p>'
            f'<p style="font-size: 11pt; margin: 2px 0 10px 0; color: {accent};">{APP_TITLE}</p>'
            f'<p style="margin: 0 0 10px 0;">{APP_FUNCTION}</p>'
            f"<table>{table}</table>"
        )

    def show_guide(self):
        """One guide window: opening it again brings it back (also from minimized) to the front."""
        guide = self.guide_window
        if guide is None:
            guide = self.guide_window = GuideWindow()
            guide.move(self.frameGeometry().center() - guide.rect().center())
            # Inside the screen (moved left or up when the main window is near an edge).
            keep_on_screen(guide)
        guide.setWindowState(guide.windowState() & ~Qt.WindowState.WindowMinimized)
        guide.show()
        guide.raise_()
        guide.activateWindow()

    def show_guide_in_browser(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(GUIDE_DIR / "guia.html")))

    def show_about(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Sobre")
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(22, 18, 22, 14)
        text = QLabel(self.about_html())
        text.setObjectName("aboutText")
        text.setTextFormat(Qt.TextFormat.RichText)
        # Links open in the browser; the rest can be selected and copied.
        text.setOpenExternalLinks(True)
        text.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        layout.addWidget(text)
        close = QPushButton("Fechar")
        close.clicked.connect(dialog.accept)
        close_row = QHBoxLayout()
        close_row.addStretch(1)
        close_row.addWidget(close)
        layout.addLayout(close_row)
        self.about_dialog = dialog
        # Window-modal without a nested event loop: the main window stays responsive to automation.
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.open()

    def reset_all(self):
        self.digital_tab.reset()
        self.analog_tab.reset()
        for tab in (self.rtu_tab, self.channel_tab, self.cable_tab):
            if tab.search is not None:
                tab.search.input.clear()
            tab.table.clearSelection()

    def populate_channel_table(self):
        table = self.channel_table
        table.set_rows(self.channel_rows, "center")
        for row, row_data in enumerate(self.channel_rows):
            tip = channel_tip(row_data)
            if tip is None:
                continue
            # "*" on the IEC 104 UTRs, explained by the note under the table (screen only, never copied).
            name = cast(QTableWidgetItem, table.item(row, 0))
            name.setText(row_data[0] + table_copy.NOTE_MARK)
            for column in range(table.columnCount()):
                item = cast(QTableWidgetItem, table.item(row, column))
                item.setToolTip(tip)
                item.setData(Qt.ItemDataRole.UserRole, f"{row_data[8]}:{row_data[9]}")

    def channel_menu_extra(self, menu, item):
        """IP and Porta are not columns: the rows that have them get a copy entry."""
        address = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        if address:
            menu.addSeparator()
            entry = menu.addAction("Copiar IP e porta")
            entry.triggered.connect(lambda _checked=False: cast(QClipboard, QApplication.clipboard()).setText(address))

    def populate_cable_table(self):
        table = self.cable_table
        table.set_rows(self.cable_rows, "center")
        # Laranja/Violeta rows are groups: one row that opens its 9 conductor rows on click.
        for row, row_data in enumerate(self.cable_rows):
            if row_data[5] not in CABLE_GROUP_RINGS:
                continue
            for column, text in enumerate(row_data):
                item = SortableItem(text, family=row + 1, sort_text=text)
                item.setToolTip(CABLE_GROUP_TOOLTIP)
                table.setItem(row, column, item)
            cast(SortableItem, table.item(row, CABLE_PAIR_COLUMN)).setText(
                CABLE_GROUP_CLOSED + row_data[CABLE_PAIR_COLUMN]
            )
        table.apply_alignment()

    def toggle_cable_group(self, row, _column=0):
        table = self.cable_table
        head = table.item(row, 0)
        if not is_group_head(head):
            return
        family = head.family
        group = self.cable_rows[family - 1]
        # A sorted table moves a row as soon as one cell is set; no sorting while the rows change.
        table.setSortingEnabled(False)
        pair = cast(SortableItem, table.item(row, CABLE_PAIR_COLUMN))
        if pair.text().startswith(CABLE_GROUP_OPEN):
            for index in reversed(range(table.rowCount())):
                item = cast(SortableItem, table.item(index, 0))
                if item.family == family and item.child:
                    table.removeRow(index)
            pair.setText(CABLE_GROUP_CLOSED + group[CABLE_PAIR_COLUMN])
        else:
            for child, row_data in enumerate(cable_group_rows(group), start=1):
                table.insertRow(row + child)
                for column, text in enumerate(row_data):
                    # The row sorts with its group (sort_text).
                    item = SortableItem(text, family=family, child=child, sort_text=group[column])
                    table.setItem(row + child, column, item)
            pair.setText(CABLE_GROUP_OPEN + group[CABLE_PAIR_COLUMN])
        table.apply_alignment()
        table.setSortingEnabled(True)


def keep_on_screen(window):
    """Move the window left or up if it ends past the right or bottom edge of its screen."""
    screen = window.screen()
    if screen is None:
        return
    available = screen.availableGeometry()
    right = window.frameGeometry().right() - available.right()
    bottom = window.frameGeometry().bottom() - available.bottom()
    if right > 0 or bottom > 0:
        window.move(max(available.left(), window.x() - max(right, 0)), max(available.top(), window.y() - max(bottom, 0)))


class DisplayWarningDialog(QDialog):
    """Linux, Wayland used as fallback: 3 short lines, the command selectable with Copiar, a clickable Ajuda, OK."""

    def __init__(self, parent, warning, accent):
        super().__init__(parent)
        self.setWindowTitle(display_mode.TITLE)
        # Room for the usual command (xwayland); a long package list scrolls inside its field.
        self.setMinimumWidth(620)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(10)
        first = QLabel(display_mode.FIRST_LINE)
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
            self.command.setReadOnly(True)
            self.command.setCursorPosition(0)
            row.addWidget(self.command, 1)
            copy = QPushButton("Copiar")
            copy.clicked.connect(lambda: cast(QClipboard, QApplication.clipboard()).setText(command))
            row.addWidget(copy)
            layout.addLayout(row)
        bottom = QHBoxLayout()
        # Link in the theme accent (Qt's default link blue is unreadable on the dark themes).
        self.help_link = QLabel(f'<a style="color: {accent};" href="{display_mode.HELP_URL}">Ajuda</a>')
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


def show_display_warning(window, warning):
    # Terminal (the app's log) and the dialog: the same text, repeated at every start while the cause stays.
    print(warning.text(), file=sys.stderr)
    window.display_warning = DisplayWarningDialog(window, warning, THEME_ACCENTS[window.current_theme][0])
    window.display_warning.open()


def argument(name):
    """Value after `name` on the command line, or None. Capture scripts: "--tab N" opens tab N (0-4) and
    "--theme NAME" a theme for this run; "--chart" opens the chart window."""
    args = sys.argv
    return args[args.index(name) + 1] if name in args[:-1] else None


def main():
    choice = None
    if sys.platform.startswith("linux"):
        choice = display_mode.choose()
        if choice.error:
            print(choice.error, file=sys.stderr)
            sys.exit(2)
    # Exact scale factors (125%, 150%): Qt draws text and widgets at the real DPI, no rounding nor bitmap stretch.
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    # Qt appends the display name to a window title that does not end with it, so it carries the version too.
    app.setApplicationDisplayName(APP_WINDOW_TITLE)
    window = App()
    saved_theme = window.current_theme
    if argument("--theme") in THEME_NAMES:
        window.apply_theme(argument("--theme"))
        # A theme asked for one run is not the user's choice.
        window.settings.setValue("theme", saved_theme)
    tab = argument("--tab") or ""
    if tab.isdigit() and int(tab) < len(TAB_NAMES):
        window.tabs.setCurrentIndex(int(tab))
    window.show()
    if "--chart" in sys.argv:
        window.analog_tab.show_chart()
    warning = None
    if os.environ.get(display_mode.PREVIEW_VAR) == "1":
        warning = display_mode.preview_warning()
    elif choice is not None and choice.backend is not None and app.platformName() != "xcb":
        warning = choice.warning
    if warning is not None:
        show_display_warning(window, warning)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
