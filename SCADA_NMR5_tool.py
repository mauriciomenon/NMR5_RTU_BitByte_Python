#!/usr/bin/env -S uv run python

import sys

import app_info

if __name__ == "__main__":
    # Before PyQt6 and the app modules: an import error on a clean machine (a Qt DLL missing) reaches the log too.
    sys.excepthook = app_info.log_exception

import html
import os
import re
from functools import partial
from pathlib import Path
from typing import cast

from PyQt6.QtCore import (
    QAbstractItemModel,
    QItemSelection,
    QItemSelectionModel,
    QRectF,
    QSettings,
    QSize,
    Qt,
    QTimer,
    QtMsgType,
    qInstallMessageHandler,
)
from PyQt6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QFont,
    QFontMetrics,
    QFontMetricsF,
    QIcon,
    QKeySequence,
    QPainter,
    QPalette,
    QScreen,
    QTextDocument,
)
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMenuBar,
    QProxyStyle,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionHeader,
    QStyleOptionMenuItem,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import about
import bitbyte
import display
import guide_window
import notice
import search
import table_copy
import theme
from analog import (
    ANALOG_HEADERS,
    CURRENT_ROW,
    FIELD_LABELS,
    IN_SCALE,
    POLARITIES,
    TRANSDUCERS,
    Calc,
    analog_rows,
)
from app_info import (
    APP_NAME,
    APP_SLUG,
    APP_WINDOW_TITLE,
    DESKTOP_FILE,
    SETTINGS_ORG,
    log_error,
    log_exception,
)
from chart import CHART_NAME, ChartWidget, ChartWindow
from data import (
    CABLE_COLOR_COLUMNS,
    CABLE_GROUP_CLOSED,
    CABLE_GROUP_OPEN,
    CABLE_GROUP_TIPS,
    CABLE_HEADERS,
    CABLE_PAIR,
    CABLE_TITLE,
    CODE_CELL,
    COLOR_SWATCH,
    EMPTY_CELL,
    NOTE_MARK,
    NUMBER_CELL,
    RTU_CHANNEL_HEADERS,
    RTU_CHANNEL_NOTES,
    RTU_CHANNEL_SHOWN,
    RTU_HEADERS,
    cable_rows,
    cable_shown,
    cell_kind,
    channel_address,
    channel_rows,
    channel_tip,
    rtu_rows,
    sorted_rows,
)
from ui import (
    LINE_12,
    LINE_14,
    bring_to_front,
    make_selectable,
    place,
    relink,
    rule,
)

# Icon of every window (16 to 256 px; 16-24 px only "NMR5"); the builds copy it to assets/ beside this file.
ICON_PATH = Path(__file__).parent / "assets" / "process-icon1.ico"
# Tab names, in order (Exibir menu, Ctrl+1 to Ctrl+5).
TAB_NAMES = ("Pontos Analógicos", bitbyte.TAB, "Localização das UTRs", "Canais e Protocolos", "Cabos")
# Legend under the calculator table, two entries two tabs apart.
ANALOG_NOTE = ("Legenda: Valor de ENG → Valor de Engenharia", "SCADA: SCADA (INT16 → ENG)")
# Hover text of every "ENG" (engineering units) label.
ENG_TIP = "Unidades de Engenharia"
# Room before and after the text of a table cell, the same as "QTableWidget::item" in style.qss.
CELL_PADDING = 12
# One tab of a legend line; widest content of a tab (a maximized window keeps the layout, the rest stays empty) and
# the height where the Pontos Digitais tab, which spreads its blocks over the height, stops growing.
TAB_W = 32
MAX_W = 1240
MAX_TAB_H = 680
FIELD_W = 140
# Calculator field of the Rust app: the text line, 4 px above and below it and the border.
FIELD_H = 33
# Table rows: the text line, 4 px above and below it and the line under the row (31.65 and 30 px in the Rust app).
ROW_14, ROW_13 = 32, 30
# Menu bar of the Rust app: 28 px and the line under it; every menu in an 80 px slot, its name 12 px in.
MENU_BAR_H = 28
MENU_SLOT = 80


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
    layout.setSpacing(0)
    label = QLabel(title)
    label.setObjectName("sectionTitle")
    label.setFixedHeight(LINE_14)
    layout.addWidget(label)
    layout.addWidget(rule())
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
    first.setMinimumHeight(LINE_12)
    second = QLabel(right)
    second.setObjectName(name)
    second.setMinimumHeight(LINE_12)
    second.setWordWrap(True)
    second.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
    layout.addWidget(first, 0, Qt.AlignmentFlag.AlignTop)
    layout.addWidget(second, 1)
    return box


def legend(texts, tabs, math=False):
    """One legend line under a table, 12 px: `texts` `tabs` tabs apart; `math`: rich text of math_html (S_F, d), else
    plain text (a rich text label measures a few pixels differently). Returns (layout, labels)."""
    row = QHBoxLayout()
    row.setSpacing(tabs * TAB_W)
    labels = [QLabel(math_html(text) if math else text) for text in texts]
    for label in labels:
        label.setTextFormat(Qt.TextFormat.RichText if math else Qt.TextFormat.PlainText)
        label.setObjectName("note")
        label.setMinimumHeight(LINE_12)
        row.addWidget(label)
    row.addStretch(1)
    return row, labels


def eng_tip(item, text):
    """Hover text of every label or header holding "ENG": what the abbreviation means."""
    if "ENG" in text:
        item.setToolTip(ENG_TIP)


def segment(text, checkable=True):
    """Option button: the chosen one of a group is filled with the theme's primary color."""
    button = QPushButton(text)
    button.setObjectName("segment")
    button.setCheckable(checkable)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def capped(widget):
    """`widget` inside a container: it grows up to its maximum height and the rest of the room stays empty below."""
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    layout.addWidget(widget, 1000)
    layout.addStretch(1)
    return box


def scrolled(widget):
    """`widget` in an area without a frame that scrolls when the window is smaller than it (small screens)."""
    area = QScrollArea()
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setWidgetResizable(True)
    area.setWidget(widget)
    # The page keeps the background of the window.
    widget.setAutoFillBackground(False)
    cast(QWidget, area.viewport()).setAutoFillBackground(False)
    return area


# First size of the window, and the room its frame and title bar take of the screen.
WINDOW_SIZE = QSize(1060, 760)
WINDOW_FRAME = QSize(16, 40)


def first_size(available):
    """First size of the window on a screen with `available` room: the size of the Rust app, or what fits."""
    return WINDOW_SIZE.boundedTo(available - WINDOW_FRAME)


class Centered(QWidget):
    """Central area of the window: the line under the menu bar, then `child` with 16 px around it, at most MAX_W
    wide (with that margin) and centered, as the Rust app: a maximized window keeps the layout."""

    # Placed by hand: layout stretches would take 1 px each from a narrow window, and margins that grow with a
    # maximized window would become its minimum size.
    def __init__(self, child):
        super().__init__()
        self.line = rule(self)
        self.child = child
        child.setParent(self)

    def minimumSizeHint(self):
        return self.child.minimumSizeHint() + QSize(32, 33)

    def sizeHint(self):
        return self.child.sizeHint() + QSize(32, 33)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        inner = min(self.width(), MAX_W) - 32
        self.line.setGeometry(0, 0, self.width(), 1)
        self.child.setGeometry((self.width() - inner) // 2, 17, inner, self.height() - 33)


class MenuBarStyle(QProxyStyle):
    """Menu bar of the Rust app: each menu in a MENU_SLOT px slot (wider for a longer name), its name 12 px in, the
    bar MENU_BAR_H px high with 8 px before the first menu."""

    def sizeFromContents(self, kind, option, size, widget=None):
        if kind == QStyle.ContentsType.CT_MenuBarItem and isinstance(option, QStyleOptionMenuItem):
            text = option.fontMetrics.horizontalAdvance(option.text.replace("&", ""))
            return QSize(max(MENU_SLOT, text + 24), MENU_BAR_H)
        return super().sizeFromContents(kind, option, size, widget)

    def pixelMetric(self, metric, option=None, widget=None):
        if metric == QStyle.PixelMetric.PM_MenuBarHMargin:
            return 8
        if metric in (
            QStyle.PixelMetric.PM_MenuBarItemSpacing,
            QStyle.PixelMetric.PM_MenuBarVMargin,
            QStyle.PixelMetric.PM_MenuBarPanelWidth,
        ):
            return 0
        return super().pixelMetric(metric, option, widget)

    def drawControl(self, element, option, painter, widget=None):
        if element != QStyle.ControlElement.CE_MenuBarItem or not isinstance(option, QStyleOptionMenuItem):
            super().drawControl(element, option, painter, widget)
            return
        if painter is None:
            return
        # Open menu and hover in the theme's selected and hover colors, as the Rust menu bar.
        if option.state & QStyle.StateFlag.State_Sunken:
            painter.fillRect(option.rect, QColor(theme.palette()["selected"]))
        elif option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, QColor(theme.palette()["hover"]))
        painter.setPen(option.palette.color(QPalette.ColorRole.ButtonText))
        flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextShowMnemonic
        painter.drawText(option.rect.adjusted(12, 0, 0, 0), int(flags), option.text)


def column_needs(headers, rows):
    """Width each column needs, by the rule of the Rust app (column_widths): 8 px per character of its longest text
    and 28 px; a header counts 10% more characters and one more, as it is bold."""
    chars = [len(header) * 11 // 10 + 1 for header in headers]
    for row in rows:
        chars = [max(count, len(cell)) for count, cell in zip(chars, row, strict=False)]
    return [count * 8 + 28 for count in chars]


def swatch_block(names, font):
    """Width of the square-and-name block of a color column, its longest color name measured in `font`: the same in
    the whole column, so the squares line up."""
    metrics = QFontMetricsF(font)
    longest = max((metrics.horizontalAdvance(name) for name in names if name in COLOR_SWATCH), default=0)
    return SwatchDelegate.SWATCH + SwatchDelegate.GAP + longest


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


def fill_selected(painter, option):
    """The theme's selected color under a selected cell. Painted here: the Windows 11 style draws only a bar and a frame,
    and ignores the background of the option."""
    if painter is not None and option.state & QStyle.StateFlag.State_Selected:
        painter.fillRect(option.rect, QColor(theme.palette()["selected"]))


def cell_background(delegate, painter, option, index):
    """Draw the cell of `index` without its text (background, selection) for a delegate that writes the text itself;
    returns (text, style option, text color), or None without a painter or a style."""
    style = option.widget.style() if option.widget is not None else None
    if painter is None or style is None:
        return None
    fill_selected(painter, option)
    opt = QStyleOptionViewItem(option)
    delegate.initStyleOption(opt, index)
    text, opt.text = opt.text, ""
    style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, option.widget)
    return text, opt, opt.palette.color(QPalette.ColorRole.Text)


class CellDelegate(QStyledItemDelegate):
    """A selected cell filled with the theme's selected color, whatever the platform style draws (Rust app)."""

    def paint(self, painter, option, index):
        fill_selected(painter, option)
        super().paint(painter, option, index)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if option is not None and option.state & QStyle.StateFlag.State_Selected:
            option.palette.setColor(QPalette.ColorRole.Text, QColor(theme.palette()["selected_text"]))
            option.state &= ~(QStyle.StateFlag.State_Selected | QStyle.StateFlag.State_HasFocus)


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


class EquationDelegate(CellDelegate):
    """A rule of the ranges table typeset as an equation, as the Rust app: every "=" of the column at the same place
    (the left side right aligned in a 50 px box, 4 px on each side of "=") and the variable d in italics."""

    LEFT_W = 50

    def paint(self, painter, option, index):
        cell = cell_background(self, painter, option, index)
        if painter is None or cell is None:
            return
        text, opt, color = cell
        rect = QRectF(option.rect).adjusted(CELL_PADDING, 0, -CELL_PADDING, 0)
        left, equals, right = text.partition(" = ")
        if not equals:
            draw_html(painter, rect, math_html(text), opt.font, color)
            return
        painter.save()
        painter.setFont(opt.font)
        painter.setPen(color)
        middle = Qt.AlignmentFlag.AlignVCenter
        painter.drawText(QRectF(rect.left(), rect.top(), self.LEFT_W, rect.height()), middle | Qt.AlignmentFlag.AlignRight, left)
        x = rect.left() + self.LEFT_W + 4
        painter.drawText(QRectF(x, rect.top(), rect.right() - x, rect.height()), middle | Qt.AlignmentFlag.AlignLeft, "=")
        painter.restore()
        x += QFontMetricsF(opt.font).horizontalAdvance("=") + 4
        draw_html(painter, QRectF(x, rect.top(), rect.right() - x, rect.height()), math_html(right), opt.font, color)


class SwatchDelegate(CellDelegate):
    """Cable color name after a small square of its (sober) color. Square and name form one block as wide as the
    longest color name of the column (swatch_block, set by DataTable.fit), left aligned inside and centered in the
    cell, so the squares line up."""

    SWATCH = 10
    GAP = 8

    def __init__(self, parent=None):
        super().__init__(parent)
        # Set by DataTable.fit, which knows the font and the names of the column.
        self.block = 0

    def paint(self, painter, option, index):
        swatch = COLOR_SWATCH.get(str(index.data()).strip())
        if swatch is None:
            super().paint(painter, option, index)
            return
        background = cell_background(self, painter, option, index)
        if painter is None or background is None:
            return
        name, opt, text_color = background
        name = name.strip()
        cell = QRectF(option.rect)
        left = cell.left() + (cell.width() - self.block) / 2
        square = QRectF(left, cell.center().y() - self.SWATCH / 2, self.SWATCH, self.SWATCH)
        painter.save()
        painter.setClipRect(cell)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Square border in the theme's line color, as the Rust app.
        painter.setPen(QColor(theme.palette()["line"]))
        painter.setBrush(QColor(swatch))
        painter.drawRoundedRect(square, 2, 2)
        painter.setPen(text_color)
        painter.setFont(opt.font)
        text_rect = QRectF(square.right() + self.GAP, cell.top(), cell.right() - square.right(), cell.height())
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, name)
        painter.restore()


class FoundDelegate(CellDelegate):
    """Cells "Ir" found (DataTable.found): their text in the theme's found color, no background (owner 23/11)."""

    def initStyleOption(self, option, index):
        selected = option is not None and bool(option.state & QStyle.StateFlag.State_Selected)
        super().initStyleOption(option, index)
        table = self.parent()
        if option is None or selected or not isinstance(table, DataTable):
            return
        if (index.row(), index.column()) in table.found:
            option.palette.setColor(QPalette.ColorRole.Text, QColor(theme.palette()["found"]))


class DataTable(QTableWidget):
    """Read-only table with the copy menu, built from its data as the Rust app (table_data): `rows` are the data rows
    and `shown` the clean rows on screen (searched, sorted), which copy and fit read; marks such as "*" exist only in
    the cell texts (cell_text). Columns are spaced by their centers (fit_widths) and measured again whenever the size,
    the rows or the font change. `scroll`: the table fills the height left and scrolls; else it takes the height of
    its rows. `sortable`: a click on a header sorts the rows by that column, the same header again flips the order."""

    def __init__(self, headers, scroll=True, row_height=ROW_14, sortable=False):
        super().__init__()
        self.scrolls = scroll
        self.rows, self.shown, self.bold_row = [], [], None
        # Header clicked (column, descending), search text, text "Ir" marked and the cells on screen it found.
        self.sort, self.query, self.marked, self.found = None, "", "", set()
        self.setItemDelegate(FoundDelegate(self))
        # One cell at a time, as in the Rust app; Selecionar tudo still takes the whole table (selectAll below).
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        # A click on any cell ends the marks of "Ir", as in the Rust app.
        self.cellPressed.connect(lambda _row, _column: self.mark(""))
        self.setColumnCount(len(headers))
        self.setHorizontalHeader(MathHeader(Qt.Orientation.Horizontal, self))
        self.setHorizontalHeaderLabels(list(headers))
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        # No scroll bars, as in the Rust app: the wheel and the keys still scroll the rows.
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header = cast(QHeaderView, self.horizontalHeader())
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionsClickable(True)
        header.setHighlightSections(False)
        if sortable:
            # Qt's header flips its sort indicator on a click; the rows are sorted from the data (sort_by). The rows
            # stay in the order of the data until a header is clicked.
            header.setSortIndicatorShown(True)
            header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
            header.sortIndicatorChanged.connect(self.sort_by)
        # The header is one row of the table, as in the Rust app.
        header.setFixedHeight(row_height)
        for column, text in enumerate(headers):
            eng_tip(cast(QTableWidgetItem, self.horizontalHeaderItem(column)), text)
        vertical = cast(QHeaderView, self.verticalHeader())
        vertical.setMinimumSectionSize(row_height)
        vertical.setDefaultSectionSize(row_height)
        # No row numbers, as in the Rust app.
        vertical.setVisible(False)
        if not scroll:
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_rows(self, rows, alignment="kind", bold_row=None):
        """Show `rows`. `alignment` of every column, from all the rows: "kind" (REGRA_VISUAL), "center" or "label"
        (first column left, values centered). `bold_row`: index of a row shown in bold."""
        if rows != self.rows:
            # A selected row index would point to another point of the calculator ("Atual" came, went or moved).
            self.clearSelection()
        self.rows, self.bold_row = rows, bold_row
        for column in range(self.columnCount()):
            kind = max((cell_kind(str(row[column])) for row in rows), default=EMPTY_CELL)
            centered = {"center": True, "label": column > 0, "kind": kind in (NUMBER_CELL, CODE_CELL)}[alignment]
            flag = Qt.AlignmentFlag.AlignHCenter if centered else Qt.AlignmentFlag.AlignLeft
            header = cast(QTableWidgetItem, self.horizontalHeaderItem(column))
            header.setTextAlignment(flag | Qt.AlignmentFlag.AlignVCenter)
        self.refill()

    def view(self):
        """The clean rows on screen: the rows with the search text, in the order of the header clicked."""
        rows = [self.rows[index] for index in sorted_rows(self.rows, self.sort)]
        return [rows[index] for index in search.matching_rows(rows, self.query)]

    def cell_text(self, row, column):
        """Text of a cell on screen, exactly as in the data (e.g. "127,6")."""
        return str(self.shown[row][column])

    def row_tip(self, row) -> str | None:
        """Hover text of row `row` on screen (None: no hover text)."""
        return None

    def mark_room(self, column) -> int:
        """Pixels `column` needs beyond its text for a mark drawn in it."""
        return 0

    def refill(self):
        self.shown = self.view()
        self.setRowCount(len(self.shown))
        for row in range(len(self.shown)):
            tip = self.row_tip(row)
            for column in range(self.columnCount()):
                item = QTableWidgetItem(self.cell_text(row, column))
                item.setTextAlignment(cast(QTableWidgetItem, self.horizontalHeaderItem(column)).textAlignment())
                if tip:
                    item.setToolTip(tip)
                if row == self.bold_row:
                    font = QFont(item.font())
                    font.setBold(True)
                    item.setFont(font)
                self.setItem(row, column, item)
        # Marks of "Ir" found again in the new order, as the Rust app.
        self.mark(self.marked)
        self.fit()

    def sort_by(self, column, order):
        # Rows move: a selected row index would now point elsewhere (Rust sort_by). No column: the data order.
        self.sort = (column, order == Qt.SortOrder.DescendingOrder) if column >= 0 else None
        # The current cell too: Enter would open the cable group that came to its place.
        self.setCurrentCell(-1, -1)
        self.refill()

    def filter(self, text):
        """Only the rows holding `text` in any column; typing ends the marks of "Ir"."""
        self.query, self.marked = text, ""
        self.clearSelection()
        self.refill()

    def mark(self, text):
        """"Ir": the cells on screen holding `text` (none for "") are painted in the found color (FoundDelegate)."""
        self.marked = text
        needle = search.fold(text.strip())
        self.found = {
            (row, column)
            for row, cells in enumerate(self.shown)
            for column, cell in enumerate(cells[: self.columnCount()])
            if needle and needle in search.fold(str(cell))
        }
        cast(QWidget, self.viewport()).update()

    def selectAll(self):
        # SingleSelection makes Qt's selectAll do nothing; the selection model still takes every cell.
        if self.rowCount() and self.columnCount():
            model = cast(QAbstractItemModel, self.model())
            whole = QItemSelection(model.index(0, 0), model.index(self.rowCount() - 1, self.columnCount() - 1))
            cast(QItemSelectionModel, self.selectionModel()).select(whole, QItemSelectionModel.SelectionFlag.Select)

    def fit(self):
        header = cast(QHeaderView, self.horizontalHeader())
        vertical = cast(QHeaderView, self.verticalHeader())
        if not self.scrolls:
            self.setFixedHeight(header.height() + vertical.length() + 2 * self.frameWidth())
        viewport = self.viewport()
        if viewport is None or not self.columnCount():
            return
        headers = [cast(QTableWidgetItem, self.horizontalHeaderItem(c)).text() for c in range(self.columnCount())]
        # Every data row counts, not only the rows the search leaves: typing never moves the columns.
        rows = [[str(cell) for cell in row[: len(headers)]] for row in [*self.rows, *self.shown]]
        need = column_needs(headers, rows)
        # Never less than the text as shown ("*" and group marks included), measured in bold (headers, the "Atual"
        # row), with the cell padding on each side: wider Linux fonts would cut it.
        bold = QFont(self.font())
        bold.setBold(True)
        metrics = QFontMetrics(bold)
        for column, header_text in enumerate(headers):
            shown = [self.cell_text(row, column) for row in range(len(self.shown))]
            texts = [header_text, *shown, *(row[column] for row in rows)]
            need[column] = max(need[column], max(map(metrics.horizontalAdvance, texts)) + 2 * CELL_PADDING + 4)
            delegate = self.itemDelegateForColumn(column)
            if isinstance(delegate, SwatchDelegate):
                delegate.block = swatch_block([row[column] for row in rows], self.font())
            need[column] += self.mark_room(column)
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


class ChannelTable(DataTable):
    """IEC 104 rows (channel_tip): "*" after the UTR, explained by the note under the table, and their address as the
    hover text; App.channel_menu_extra copies it."""

    def cell_text(self, row, column):
        text = super().cell_text(row, column)
        return text + NOTE_MARK if column == 0 and channel_tip(self.shown[row]) else text

    def row_tip(self, row):
        return channel_tip(self.shown[row])


class CableTable(DataTable):
    """Laranja/Violeta rows are groups: a click, Enter or Espaço opens their 9 conductor rows under them (the mark on
    the Par cell shows it) and closes them again. The mouse pointer is a hand over a group row."""

    def __init__(self, headers):
        super().__init__(headers, sortable=True)
        # Indexes in `rows` of the open groups; per row on screen, the index of its group row (None for the others).
        self.open_groups, self.groups = set(), []
        self.setMouseTracking(True)
        self.cellClicked.connect(self.toggle)

    def view(self):
        shown = cable_shown(self.rows, self.sort, self.open_groups)
        self.groups = [group for group, _row in shown]
        return [row for _group, row in shown]

    def cell_text(self, row, column):
        text, group = super().cell_text(row, column), self.groups[row]
        if group is None or column != CABLE_PAIR:
            return text
        return (CABLE_GROUP_OPEN if group in self.open_groups else CABLE_GROUP_CLOSED) + text

    def row_tip(self, row):
        group = self.groups[row]
        return None if group is None else CABLE_GROUP_TIPS[group in self.open_groups]

    def mark_room(self, column):
        # From the data, as the Rust app (main.rs table): the open/close mark of the group rows on their pair number.
        return 16 if column == CABLE_PAIR and any(group is not None for group in self.groups) else 0

    def toggle(self, row, _column=0):
        group = self.groups[row]
        if group is not None:
            self.open_groups ^= {group}
            # Rows below move: a selected row index would now point elsewhere (Rust).
            self.clearSelection()
            self.refill()

    def mouseMoveEvent(self, e):
        viewport = self.viewport()
        if e is not None and viewport is not None:
            index = self.indexAt(e.position().toPoint())
            if index.isValid() and self.groups[index.row()] is not None:
                viewport.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                viewport.unsetCursor()
        super().mouseMoveEvent(e)

    def keyPressEvent(self, e):
        keys = (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space)
        if e is not None and e.key() in keys and self.currentRow() >= 0:
            self.toggle(self.currentRow())
            return
        super().keyPressEvent(e)


class SearchRow(QWidget):
    """Search field of one table: typing filters its rows; "Ir" also marks the matching cells (DataTable.mark)."""

    def __init__(self, table):
        super().__init__()
        self.table = table
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.input = QLineEdit()
        self.input.setPlaceholderText("Buscar na tabela")
        self.input.setObjectName("searchInput")
        # A screen reader says what the screen shows.
        self.input.setAccessibleName(self.input.placeholderText())
        self.input.setClearButtonEnabled(True)
        table_copy.install_field(self.input)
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
        self.table.filter(text)

    def select(self):
        # No scroll to the first mark, as in the Rust app: the filter already leaves only the matching rows.
        self.table.clearSelection()
        self.table.mark(self.input.text())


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
        self.transducer_buttons = self.choices(top, "Transdutor", {name: name for name in TRANSDUCERS}, self.calc.set_transducer)
        top.addSpacing(16)
        polarities = {bipolar: POLARITIES[bipolar] for bipolar in (False, True)}
        self.polarity_buttons = self.choices(top, "Faixa", polarities, self.calc.set_bipolar)
        top.addStretch(1)
        # Right edge of the row, aligned with the table below; opens the chart in its own window.
        self.chart_button = segment("Gráfico", checkable=False)
        self.chart_button.clicked.connect(self.show_chart)
        top.addWidget(self.chart_button)
        layout.addLayout(top)

        self.fields, self.labels = {}, []
        left = self.left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        left_layout.addWidget(section("Escala (UTR → SCADA)"))
        left_layout.addLayout(self.field_row(("min", "max", "bias", "scale")))
        # Escala and Valor 16 px apart (the Rust app's 22.65 px text lines round up here: 6 + 8 measures the same).
        left_layout.addSpacing(6)
        left_layout.addWidget(section("Valor"))
        left_layout.addLayout(self.field_row(("eng", "ma", "int16", "hex16")))
        # One line of fixed height: a message coming or going never moves the rest of the tab.
        self.status = QLabel()
        self.status.setFixedHeight(LINE_14)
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
        block = QVBoxLayout()
        block.setSpacing(8)
        block.addWidget(section("Tabela"))
        block.addWidget(self.table)
        block.addLayout(legend(ANALOG_NOTE, 2)[0])
        layout.addLayout(block)
        layout.addStretch(1)
        self.fit_fields()
        self.sync()

    def showEvent(self, a0):
        # style.qss is applied when the window is shown: measure the labels with its font.
        super().showEvent(a0)
        self.fit_fields()

    def fit_fields(self):
        """The 8 fields equally wide: FIELD_W, or the longest label where the system font is wider (Linux)."""
        width = max(FIELD_W, *(label.sizeHint().width() for label in self.labels))
        for field in self.fields.values():
            field.setFixedSize(width, FIELD_H)
        self.left.setFixedWidth(4 * width + 3 * 12)

    def field_row(self, names):
        row = QHBoxLayout()
        row.setSpacing(12)
        for name in names:
            label = QLabel(FIELD_LABELS[name])
            label.setObjectName("fieldLabel")
            label.setFixedHeight(LINE_14)
            eng_tip(label, FIELD_LABELS[name])
            self.labels.append(label)
            field = self.fields[name] = QLineEdit(self.calc.text[name])
            field.setAccessibleName(FIELD_LABELS[name])
            table_copy.install_field(field)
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

    def choices(self, row, title, options, setter):
        """`title` and one option button per {value: text} of `options` in `row`, the chosen one filled; a click
        passes its value to `setter`. Returns {value: button}."""
        row.addWidget(QLabel(title))
        buttons, group = {}, QButtonGroup(self)
        for value, text in options.items():
            button = buttons[value] = segment(text)
            button.clicked.connect(partial(self.choose, setter, value))
            group.addButton(button)
            row.addWidget(button)
        return buttons

    def choose(self, setter, value, _checked=False):
        setter(value)
        self.sync()

    def reset(self):
        self.calc.reset()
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
        rows = analog_rows(calc)
        current = next((index for index, row in enumerate(rows) if row[0].startswith(CURRENT_ROW)), None)
        self.table.set_rows(rows, "label", bold_row=current)
        self.chart.update()
        if self.chart_window is not None:
            self.chart_window.refresh()

    def show_chart(self):
        if self.chart_window is None:
            window = self.chart_window = ChartWindow(self.calc)
            window.chart.dragged.connect(lambda raw: self.edit("int16", str(raw)))
            place(window, self.window())
        bring_to_front(self.chart_window)


class DigitalTab(QWidget):
    """Pontos Digitais: one converter line per direction, the ranges of the rule and its reference."""

    def __init__(self):
        super().__init__()
        self.setMaximumHeight(MAX_TAB_H)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 24, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(section(bitbyte.TITLE))
        # (input, output, message) of BITBYTE → PNTNO and of PNTNO → BITBYTE.
        self.converters = []
        for label, function in bitbyte.DIRECTIONS:
            layout.addLayout(self.converter_line(label, function))
        # The ranges sit halfway between the converter and the reference, which is at the bottom.
        layout.addStretch(1)
        layout.addWidget(section(bitbyte.RANGE_TITLE))
        self.table = DataTable(bitbyte.RANGE_HEADERS, scroll=False, row_height=ROW_13)
        self.table.setObjectName("rangesTable")
        self.table.setItemDelegateForColumn(len(bitbyte.RANGE_HEADERS) - 1, EquationDelegate(self.table))
        table_copy.install(self.table)
        self.table.set_rows(bitbyte.RANGES)
        layout.addWidget(self.table)
        row, self.legend = legend(bitbyte.RANGE_NOTE, 5, math=True)
        layout.addLayout(row)
        layout.addStretch(1)
        layout.addWidget(section(bitbyte.REFERENCE_TITLE))
        self.reference = note_line(bitbyte.SCOPE_LINE, bitbyte.EXCEPTIONS)
        layout.addWidget(self.reference)

    def converter_line(self, label, function):
        line = QHBoxLayout()
        line.setSpacing(12)
        name = QLabel(label)
        name.setObjectName("converterLabel")
        name.setFixedWidth(150)
        entry = QLineEdit()
        entry.setAccessibleName(label)
        table_copy.install_field(entry)
        entry.setFixedWidth(170)
        button = QPushButton(bitbyte.CONVERT)
        button.setObjectName("primaryButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        result = QLineEdit()
        result.setObjectName("converterResult")
        result.setAccessibleName(f"{label}: resultado")
        table_copy.install_field(result)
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
        result.setText(bitbyte.NO_VALUE if value is None else str(value))
        message.setText(bitbyte.INVALID_INPUT if value is None else "")

    def reset(self):
        for entry, result, message in self.converters:
            entry.clear()
            result.clear()
            message.clear()


class TableTab(QWidget):
    """A tab with one table: optional title, optional search field (SearchRow) of the table, the table and one note
    line."""

    def __init__(self, table, title=None, notes=(), search=None):
        super().__init__()
        self.table = table
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 24, 0, 0)
        layout.setSpacing(8)
        if title:
            layout.addWidget(section(title))
        self.search = search
        if search is not None:
            layout.addWidget(search)
        layout.addWidget(table, 1)
        self.note = note_line(*notes, muted=True)
        layout.addWidget(self.note)


class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_WINDOW_TITLE)
        # Chosen theme, kept for the next run (ini file in the user's settings folder).
        self.settings = QSettings(
            QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, APP_SLUG
        )
        self.theme_actions = {}
        self.guide_window = self.about_dialog = None

        self.analog_tab = AnalogTab()
        self.digital_tab = DigitalTab()
        self.rtu_table = DataTable(RTU_HEADERS, sortable=True)
        self.channel_table = ChannelTable(RTU_CHANNEL_HEADERS[:RTU_CHANNEL_SHOWN], sortable=True)
        self.cable_table = CableTable(CABLE_HEADERS)
        for column in CABLE_COLOR_COLUMNS:
            self.cable_table.setItemDelegateForColumn(column, SwatchDelegate(self.cable_table))
        # The tables built into the app (data/*.csv), as the Rust app: one source, nothing read from elsewhere.
        self.rtu_table.set_rows(rtu_rows(), "center")
        self.channel_table.set_rows(channel_rows(), "center")
        self.cable_table.set_rows(cable_rows(), "center")
        for table in (self.rtu_table, self.cable_table):
            table_copy.install(table)
        table_copy.install(self.channel_table, self.channel_menu_extra)
        # Only the UTR table has a search (owner 20/11).
        self.rtu_search = SearchRow(self.rtu_table)
        self.rtu_tab = TableTab(self.rtu_table, search=self.rtu_search)
        self.channel_tab = TableTab(self.channel_table, notes=RTU_CHANNEL_NOTES)
        self.cable_tab = TableTab(self.cable_table, CABLE_TITLE)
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
            scrolled(self.analog_tab),
            scrolled(capped(self.digital_tab)),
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
        self.setCentralWidget(Centered(self.tabs))

        self._setup_menus()
        self.apply_theme(str(self.settings.value("theme", theme.DEFAULT)))
        self.resize(first_size(cast(QScreen, self.screen()).availableSize()))

    def _setup_menus(self):
        menu_bar = cast(QMenuBar, self.menuBar())
        file_menu = cast(QMenu, menu_bar.addMenu("Arquivo"))
        file_menu.addAction("Limpar filtros/cálculos", self.reset_all)
        file_menu.addAction("Sair", QKeySequence("Ctrl+Q"), self.close)

        # As the Rust app. A focused text field keeps its own Ctrl+C and Ctrl+A (Qt lets it override the shortcut).
        edit_menu = cast(QMenu, menu_bar.addMenu("Editar"))
        edit_menu.addAction(table_copy.COPY, QKeySequence("Ctrl+C"), self.copy_selection)
        edit_menu.addAction(table_copy.COPY_TABLE, QKeySequence("Ctrl+Shift+C"), lambda: table_copy.copy_table(self.current_table()))
        edit_menu.addAction("Selecionar tudo", QKeySequence("Ctrl+A"), self.select_all)

        view_menu = cast(QMenu, menu_bar.addMenu("Exibir"))
        for index, name in enumerate(TAB_NAMES):
            view_menu.addAction(name, QKeySequence(f"Ctrl+{index + 1}"), partial(self.tabs.setCurrentIndex, index))
        view_menu.addSeparator()
        view_menu.addAction(CHART_NAME, QKeySequence("Ctrl+G"), self.analog_tab.show_chart)

        settings_menu = cast(QMenu, menu_bar.addMenu("Configurações"))
        theme_menu = self.theme_menu = cast(QMenu, settings_menu.addMenu("Tema"))
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        for name, (label, _palette) in theme.THEMES.items():
            action = QAction(label, self)
            action.setCheckable(True)
            action.triggered.connect(partial(self.set_theme, name))
            theme_group.addAction(action)
            theme_menu.addAction(action)
            self.theme_actions[name] = action

        help_menu = cast(QMenu, menu_bar.addMenu("Ajuda"))
        help_menu.addAction(guide_window.NAME, QKeySequence("F1"), self.show_guide)
        help_menu.addAction("Guia no navegador", guide_window.open_in_browser)
        help_menu.addAction(about.NAME, self.show_about)

    def current_table(self):
        """Table the Editar menu copies from: the one of the tab on screen."""
        return self.tables[self.tabs.currentIndex()]

    def copy_selection(self):
        """Editar > Copiar: the focused field's selection (or its whole text), else the selected cells of the tab's
        table (the whole table after Selecionar tudo)."""
        focus = QApplication.focusWidget()
        if isinstance(focus, QLineEdit):
            table_copy.copy_text(focus.selectedText() or focus.text())
        else:
            table_copy.copy_selection(self.current_table())

    def select_all(self):
        """Editar > Selecionar tudo: the focused field's text, else the table of the tab."""
        focus = QApplication.focusWidget()
        if isinstance(focus, QLineEdit):
            focus.selectAll()
        else:
            self.current_table().selectAll()

    def apply_theme(self, key, _checked=False):
        """Show theme `key` in every window (Rust theme::set); what paints by hand reads theme.palette()."""
        theme.choose(key)
        # The whole app, as the Rust palette: every window (main, chart, dialogs) takes the theme and repaints.
        cast(QApplication, QApplication.instance()).setStyleSheet(theme.style_sheet())
        for name, action in self.theme_actions.items():
            action.setChecked(name == theme.current())
        # The links of an open Sobre or Linux notice in the new accent.
        relink()
        # The new font metrics change what each column needs; the chart window's values are rich text in its colors.
        for table in self.tables:
            table.fit()
        if self.analog_tab.chart_window is not None:
            self.analog_tab.chart_window.refresh()

    def set_theme(self, key, _checked=False):
        """Configurações > Tema and the theme square (Rust set_theme): show `key` and keep it for the next run."""
        self.apply_theme(key)
        self.settings.setValue("theme", theme.current())
        # A settings file that cannot be written only loses the choice (as the Rust app, which logs it).
        self.settings.sync()
        if self.settings.status() != QSettings.Status.NoError:
            log_error(f"tema: {self.settings.fileName()}: nao gravado")

    def cycle_theme(self):
        keys = list(theme.THEMES)
        self.set_theme(keys[(keys.index(theme.current()) + 1) % len(keys)])

    def show_guide(self):
        """One guide window: opening it again brings it back (also from minimized) to the front."""
        guide = self.guide_window
        if guide is None:
            guide = self.guide_window = guide_window.GuideWindow()
            place(guide, self)
        bring_to_front(guide)

    def show_about(self):
        """One Sobre window (about.py): opening it while it is open brings it to the front."""
        if self.about_dialog is None:
            self.about_dialog = about.AboutWindow(self)
            self.about_dialog.finished.connect(lambda _result: setattr(self, "about_dialog", None))
        bring_to_front(self.about_dialog)

    def reset_all(self):
        self.digital_tab.reset()
        self.analog_tab.reset()
        self.rtu_search.input.clear()
        # Every table, as the Rust app: nothing selected is left to copy.
        for table in self.tables:
            table.clearSelection()

    def channel_menu_extra(self, menu, item):
        """IP and Porta are not columns: the rows that have them get a copy entry."""
        address = None if item is None else channel_address(self.channel_table.shown[item.row()])
        if address is not None:
            address = ":".join(address)
            menu.addSeparator()
            menu.addAction(table_copy.COPY_ADDRESS).triggered.connect(lambda _checked=False: table_copy.copy_text(address))


def argument(name):
    """Value after `name` on the command line, or None. Capture scripts: "--tab N" opens tab N (0-4) and
    "--theme NAME" a theme for this run, as the Rust app; the other flags: capture_arguments."""
    args = sys.argv
    return args[args.index(name) + 1] if name in args[:-1] else None


def capture_arguments(window):
    """Capture scripts, no clicking, the same flags as the Rust app (main.rs): "--bitbyt N" / "--pntno N" convert N,
    "--eng X" types X in Valor de ENG, "--search TEXT" searches Localização das UTRs and presses Ir, "--sort 6" /
    "--sort 6,6" click header 6 of the tab's table once / twice, "--menu N" opens menu N (0-4) of the bar ("--menu 3
    --themes" with Tema open), "--chart" / "--guide" / "--about" open those windows."""
    for index, name in enumerate(("--bitbyt", "--pntno")):
        if (number := argument(name)) is not None:
            entry = window.digital_tab.converters[index][0]
            entry.setText(number)
            entry.returnPressed.emit()
    if (eng := argument("--eng")) is not None:
        window.analog_tab.edit("eng", eng)
    if (query := argument("--search")) is not None:
        window.rtu_search.input.setText(query)
        window.rtu_search.select()
    table = window.current_table()
    header = cast(QHeaderView, table.horizontalHeader())
    for column in (argument("--sort") or "").split(","):
        if column.isdigit() and int(column) < table.columnCount():
            # A second click on the same header sorts descending, as a click on the header does.
            again = header.sortIndicatorSection() == int(column)
            down = again and header.sortIndicatorOrder() == Qt.SortOrder.AscendingOrder
            header.setSortIndicator(int(column), Qt.SortOrder.DescendingOrder if down else Qt.SortOrder.AscendingOrder)
    menus = cast(QMenuBar, window.menuBar()).actions()
    menu = argument("--menu") or ""
    if menu.isdigit() and int(menu) < len(menus):
        cast(QMenuBar, window.menuBar()).setActiveAction(menus[int(menu)])
        if "--themes" in sys.argv:
            opened = cast(QMenu, menus[int(menu)].menu())
            tema = window.theme_menu.menuAction()
            if tema in opened.actions():
                opened.setActiveAction(tema)
                window.theme_menu.popup(opened.mapToGlobal(opened.actionGeometry(tema).topRight()))
    if "--chart" in sys.argv:
        window.analog_tab.show_chart()
    if "--guide" in sys.argv:
        window.show_guide()
    if "--about" in sys.argv:
        window.show_about()


def handle_exception(kind, value, tb):
    """sys.excepthook (owner rule: close only on a critical event): every unexpected error goes to the log and the
    app goes on, except out of memory and a broken invariant (assert), which end it with exit code 1, also when the
    log itself fails. A failure before the main window ends the run anyway (the error leaves main())."""
    try:
        log_exception(kind, value, tb)
    finally:
        if issubclass(kind, (MemoryError, AssertionError)):
            QApplication.exit(1)


def qt_message(kind, _context, text):
    """Qt's own warnings (a style sheet that does not parse, a missing guide file) go to the log too: the exe
    has no console to show them."""
    if kind not in (QtMsgType.QtDebugMsg, QtMsgType.QtInfoMsg):
        log_error(f"Qt: {text}")


def main():
    sys.excepthook = handle_exception
    qInstallMessageHandler(qt_message)
    choice = None
    if sys.platform.startswith("linux"):
        choice = display.choose()
        if choice.error:
            log_error(choice.error)
            sys.exit(2)
    # Exact scale factors (125%, 150%): Qt draws text and widgets at the real DPI, no rounding nor bitmap stretch.
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    # The application's style (it only changes menu bar items), so the theme style sheet on the QApplication wraps
    # it as every other widget: a style set on the menu bar alone missed the theme text color.
    app.setStyle(MenuBarStyle())
    # No application display name: Qt would append it to every window title; each title is set in full instead.
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    app.setDesktopFileName(DESKTOP_FILE)
    window = App()
    # A theme asked for one run is not the user's choice: shown, not saved.
    if (key := argument("--theme")) in theme.THEMES:
        window.apply_theme(key)
    tab = argument("--tab") or ""
    if tab.isdigit() and int(tab) < len(TAB_NAMES):
        window.tabs.setCurrentIndex(int(tab))
    window.show()
    # From the event loop, as any other action: an error there goes to the log and the open window stays.
    QTimer.singleShot(0, lambda: capture_arguments(window))
    warning = None
    if "--display-warning" in sys.argv or os.environ.get(display.PREVIEW_VAR) == "1":
        warning = display.preview_warning()
    elif choice is not None and choice.backend is not None and app.platformName() != "xcb":
        warning = choice.warning
    if warning is not None:
        QTimer.singleShot(0, lambda: notice.show(window, warning))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
