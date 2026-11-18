#!/usr/bin/env -S uv run python

import json
import math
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
    QPoint,
    QPointF,
    QRectF,
    QSettings,
    QSize,
    Qt,
    QUrl,
)
from PyQt6.QtGui import (
    QAction,
    QActionGroup,
    QClipboard,
    QColor,
    QImage,
    QPainter,
    QPalette,
    QPen,
    QPolygonF,
    QTextDocument,
)
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMenuBar,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

import display_mode
import table_copy
from analog_logic import (
    RAW_MAX,
    RAW_MIN,
    calculate_analog,
    range_from_bias_scale,
    scada_value,
    table_points,
)
from bitbyte_data import (
    CABLE_COLOR_DATA,
    CABLE_GROUP_RINGS,
    RTU_CHANNEL_DATA,
    RTU_CHANNEL_HEADERS,
    RTU_CHANNEL_NOTE,
    RTU_DATA,
    RTU_TABLE_NOTE,
    cable_group_rows,
    check_cable_rows,
    load_rows,
)
from bitbyte_logic import (
    FIELD_LABEL,
    SCOPE_EXCEPTIONS,
    SCOPE_NOTE,
    TO_BITBYT_BUTTON,
    TO_BITBYT_TIP,
    TO_PNTNO_BUTTON,
    TO_PNTNO_TIP,
    bitbyte_from_ptno_result,
    ptno_from_bitbyte_result,
)

ANALOG_LABEL_WIDTH = 112
ANALOG_CONTROL_WIDTH = 96
ANALOG_ROW_HEIGHT = 30
SEARCH_ROW_HEIGHT = 34
SUBTITLE_ROW_HEIGHT = 28
COMPACT_SUBTITLE_BUTTON_HEIGHT = 26
# APP_NAME is the Qt application name (settings/data paths): it must not change. APP_TITLE is what the user sees.
APP_NAME = "NMR5 RTU"
APP_TITLE = "NMR5 RTU BitByte (Python)"
APP_SLUG = "nmr5-rtu-bitbyte-python"
APP_VERSION = "1.6.0"
# First cell of a cable group row (Laranja/Violeta): closed and open marks.
CABLE_GROUP_CLOSED = "\u25b8 "
CABLE_GROUP_OPEN = "\u25be "
# The expand arrow is shown on the number: the Par cell of the group row (e.g. "37-40").
CABLE_PAIR_COLUMN = 2
CABLE_GROUP_TOOLTIP = "Clique (ou Enter/Espaco) para abrir ou fechar os 9 condutores do grupo"
APP_AUTHOR = "Mauricio Menon"
# SPDX GPL-2.0-or-later, as in pyproject.toml; full text in LICENSE (shipped in every product).
APP_LICENSE = "GPL v2 ou posterior"
APP_URL = "https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python"
APP_GITLAB_URL = "https://gitlab.com/mauricio.menon/nmr5_rtu_bitbyte_python"
# Short window title, same pattern in every NMR5 RTU BitByte app; the details are in Ajuda > Sobre.
APP_LANGUAGE = "Python"
APP_WINDOW_TITLE = f"NMR5 RTU BitByte {APP_VERSION} - {APP_LANGUAGE}"
APP_FUNCTION = "Conversao BITBYT/PNTNO, calculadora analogica, UTRs e cabos do SCADA NMR5."
# Written next to this file by the official build (scripts/python); absent in a source run ("build dev").
BUILD_INFO_PATH = Path(__file__).with_name("build_info.json")
# Guia NMR5 (same generated content in the 5 apps), next to this file in the source tree and in every build.
GUIDE_DIR = Path(__file__).with_name("guia")
GUIDE_TITLE = "Guia NMR5"
SETTINGS_ORG = "NMR5"
# Menu order and names: the same six themes, with the same names, in the Java and C++ versions.
THEME_NAMES = {
    "gruvbox": "Gruvbox",
    "dark": "Escuro",
    "light": "Claro",
    "gray": "Cinza",
    "blue": "Azul",
    "dracula": "Dracula",
}
AVAILABLE_THEMES = tuple(THEME_NAMES)
THEME_ACCENTS = {
    "gruvbox": ("#fe8019", "#fabd2f"),
    "dark": ("#7aa2f7", "#9cc1ff"),
    "light": ("#2563eb", "#3b82f6"),
    "gray": ("#4b6f8f", "#5f86aa"),
    "blue": ("#1d64b7", "#2f7ed3"),
    "dracula": ("#bd93f9", "#ff79c6"),
}
# Text color of each theme (QWidget color in THEME_STYLE_OVERRIDES / style.qss), for the radio rings.
THEME_TEXT = {
    "gruvbox": "#fbf1c7",
    "dark": "#f1f3f5",
    "light": "#1f2a32",
    "gray": "#242c33",
    "blue": "#ecf4ff",
    "dracula": "#f8f8f2",
}


def build_label(path=BUILD_INFO_PATH):
    """'build N (AAAA-MM-DD)' from the file the official build writes, else 'build dev'."""
    try:
        info = json.loads(path.read_text(encoding="utf-8"))
        return f"build {int(info['build'])} ({date.fromisoformat(info['date']).isoformat()})"
    except (OSError, ValueError, KeyError, TypeError):
        return "build dev"


def make_selectable(label):
    """Result text that can be selected with the mouse or keyboard and copied (Ctrl+C or right click)."""
    label.setTextInteractionFlags(
        Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard
    )


def radio_style(accent, ring):
    """Unipolar/Bipolar marks: hollow ring in the text color, the chosen one filled with the theme accent."""
    # palette(window-text) resolved to black under the dark themes: an invisible ring.
    return f"""
QRadioButton {{ spacing: 6px; background: transparent; }}
QRadioButton::indicator {{ width: 12px; height: 12px; border-radius: 8px; border: 2px solid {ring}; }}
QRadioButton::indicator:checked {{ background: {accent}; border-color: {accent}; }}
"""


def format_number(value):
    """Number for an input field: up to 10 significant digits, no float noise, no '-0'."""
    return f"{value + 0.0:.10g}"


# Row names of the five-point table, as in the spreadsheet (Plan1 rows 12-16).
TABLE_STEPS_TEXT = ("min", "25%", "50%", "75%", "max")
BIPOLAR_STEPS_TEXT = ("-max", "-50%", "0", "+50%", "max")


def nice_step(span, count=5):
    """Grid step of 1, 2, 2.5 or 5 times a power of ten giving about `count` divisions."""
    raw = abs(span) / count or 1.0
    power = 10 ** math.floor(math.log10(raw))
    return next(m * power for m in (1, 2, 2.5, 5, 10) if m * power >= raw)


class AnalogChart(QWidget):
    """SCADA line eng = BIAS + (SCALE - BIAS) * INT16 / 32767 with the five spreadsheet points and the value."""

    def __init__(self):
        super().__init__()
        self.setMinimumSize(540, 300)
        # ENG on the vertical axis.
        self.setToolTip("ENG: unidades de engenharia")
        self.rows = []
        self.bias = self.scale = 0.0
        self.bipolar = False
        self.marker = None
        self.accents = ("#fe8019", "#fabd2f")

    def set_data(self, rows, bias, scale, bipolar, marker, accents):
        self.rows, self.bias, self.scale, self.bipolar = rows, bias, scale, bipolar
        self.marker, self.accents = marker, accents
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        background = palette.color(QPalette.ColorRole.Window)
        foreground = palette.color(QPalette.ColorRole.WindowText)
        painter.fillRect(self.rect(), background)
        if not self.rows:
            painter.setPen(foreground)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Sem grafico")
            return
        accent, second = (QColor(c) for c in self.accents)
        faint = QColor(foreground)
        faint.setAlpha(45)
        muted = QColor(foreground)
        muted.setAlpha(150)

        x_low = RAW_MIN if self.bipolar else 0
        y_values = [self.bias, self.scale, scada_value(self.bias, self.scale, x_low)]
        y_values += [row.measured_value for row in self.rows]
        marker = self.marker if self.marker and x_low <= self.marker[0] <= RAW_MAX else None
        if marker:
            y_values.append(marker[1])
        step = nice_step(max(y_values) - min(y_values))
        # 1% slack: -100.003 (INT16 -32768 read with /32767) must not open a whole extra grid step.
        y_min = math.floor(min(y_values) / step + 0.01) * step
        y_max = math.ceil(max(y_values) / step - 0.01) * step
        if y_max == y_min:
            y_max = y_min + step
        plot = QRectF(self.rect()).adjusted(78, 40, -34, -62)

        def point(raw, eng):
            x = plot.left() + (raw - x_low) / (RAW_MAX - x_low) * plot.width()
            y = plot.bottom() - (eng - y_min) / (y_max - y_min) * plot.height()
            return QPointF(x, y)

        painter.setFont(self.font())
        # Horizontal grid with the engineering values.
        tick = y_min
        while tick <= y_max + step / 2:
            y = point(x_low, tick).y()
            painter.setPen(QPen(muted if abs(tick) < step / 1e6 else faint, 1))
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            painter.setPen(foreground)
            painter.drawText(QRectF(4, y - 9, plot.left() - 10, 18), Qt.AlignmentFlag.AlignRight, f"{tick:.6g}")
            tick += step
        # Vertical grid on the INT16 of the table rows (and INT16 0), with the mA below.
        ticks = {x_low: None, 0: None}
        ticks.update({row.raw_int16: row.current_ma for row in self.rows})
        for raw, current in sorted(ticks.items()):
            x = point(raw, y_min).x()
            painter.setPen(QPen(faint, 1))
            painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
            painter.setPen(foreground)
            label = str(raw) if current is None else f"{raw}\n{current:.4g} mA"
            painter.drawText(QRectF(x - 45, plot.bottom() + 4, 90, 34), Qt.AlignmentFlag.AlignHCenter, label)
        painter.setPen(QPen(muted, 1))
        painter.drawRect(plot)
        painter.setPen(foreground)
        # Axis names: ENG over the value column, INT16 (mA) under the counts.
        painter.drawText(
            QRectF(4, 6, plot.left() - 10, 30), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "ENG"
        )
        painter.drawText(
            QRectF(plot.left(), 6, plot.width(), 30),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
            "SCADA: ENG = BIAS + (SCALE - BIAS) x INT16 / 32767",
        )
        painter.drawText(
            QRectF(plot.left(), self.height() - 20, plot.width(), 18), Qt.AlignmentFlag.AlignHCenter, "INT16 (mA)"
        )

        # Below the transducer range (e.g. 0..4 mA of a 4-20 mA) the same line, dashed: it ends at BIAS on INT16 0.
        first = self.rows[0].raw_int16
        if first > x_low:
            painter.setPen(QPen(muted, 2, Qt.PenStyle.DashLine))
            painter.drawLine(
                point(x_low, scada_value(self.bias, self.scale, x_low)),
                point(first, scada_value(self.bias, self.scale, first)),
            )
        painter.setPen(QPen(accent, 3))
        painter.drawLine(point(first, scada_value(self.bias, self.scale, first)), point(RAW_MAX, self.scale))

        def dot(at, fill, radius=5.0):
            painter.setPen(QPen(background, 2))
            painter.setBrush(fill)
            painter.drawEllipse(at, radius, radius)
            painter.setBrush(Qt.BrushStyle.NoBrush)

        def label(at, text, color, below=False, right=False):
            painter.setPen(color)
            box = QRectF(at.x() - 110, at.y() + (8 if below else -26), 220, 18)
            # Right of the mark, on the side away from the line (below a rising one), when it fits.
            right = right and at.x() + 12 + box.width() <= plot.right() - 2
            if right:
                box.moveLeft(at.x() + 12)
            box.moveLeft(min(max(box.left(), plot.left() + 2), plot.right() - box.width() - 2))
            align = Qt.AlignmentFlag.AlignHCenter
            if right:
                align = Qt.AlignmentFlag.AlignLeft
            elif at.x() > plot.right() - 60:
                align = Qt.AlignmentFlag.AlignRight
            elif at.x() < plot.left() + 60:
                align = Qt.AlignmentFlag.AlignLeft
            painter.drawText(box, align, text)

        if all(row.raw_int16 != 0 for row in self.rows):
            at = point(0, self.bias)
            dot(at, foreground, 4.0)
            label(at, f"BIAS {self.bias:.6g}", foreground, below=self.bias > (y_min + y_max) / 2)
        for row in self.rows:
            at = point(row.raw_int16, row.scada_value)
            dot(at, accent)
            if row.raw_int16 == RAW_MAX:
                text = f"SCALE {self.scale:.6g}"
            elif row.raw_int16 == 0:
                text = f"BIAS {self.bias:.6g}"
            else:
                text = f"{row.measured_value:.6g}"
            label(at, text, foreground)
        if marker:
            at = point(marker[0], marker[1])
            painter.setPen(QPen(second, 2))
            painter.setBrush(background)
            painter.drawPolygon(
                QPolygonF([at + QPointF(0, -8), at + QPointF(8, 0), at + QPointF(0, 8), at + QPointF(-8, 0)])
            )
            painter.setBrush(Qt.BrushStyle.NoBrush)
            label(at, f"valor {marker[2]:.6g} (INT16 {marker[0]})", second, below=self.scale >= self.bias, right=True)


class AnalogChartDialog(QDialog):
    TABLE_HEADERS = ("Engenharia", "mA", "INT16", "HEX16", "SCADA le")

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Grafico BIAS/SCALE")
        layout = QVBoxLayout(self)
        self.summary = QLabel()
        self.summary.setObjectName("chartSummary")
        make_selectable(self.summary)
        layout.addWidget(self.summary)
        self.chart = AnalogChart()
        layout.addWidget(self.chart, 1)
        self.table = QTableWidget(len(TABLE_STEPS_TEXT), len(self.TABLE_HEADERS))
        self.table.setObjectName("chartTable")
        self.table.setHorizontalHeaderLabels(self.TABLE_HEADERS)
        self.table.setVerticalHeaderLabels(TABLE_STEPS_TEXT)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        cast(QHeaderView, self.table.horizontalHeader()).setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        layout.addWidget(self.table)
        self.resize(780, 620)

    def update_data(self, lim_inf, lim_sup, range_inf, range_sup, bipolar, result, accents):
        try:
            rows = table_points(lim_inf, lim_sup, range_inf, range_sup, bipolar)
        except (ValueError, OverflowError) as exc:
            self.summary.setText(f"Sem grafico: {exc}")
            self.chart.set_data([], 0.0, 0.0, bipolar, None, accents)
            self.table.clearContents()
            return
        first = calculate_analog(lim_inf, lim_sup, range_inf, range_sup, rows[0].measured_value, bipolar=bipolar)
        mode = "Bipolar" if bipolar else "Unipolar"
        currents = f"{rows[0].current_ma:.4g} a {rows[-1].current_ma:.4g} mA"
        self.summary.setText(f"BIAS {first.bias:.6g}  |  SCALE {first.scale:.6g}  |  {mode}, {currents}")
        marker = None
        if result is not None and result.raw_hex16 != "--":
            reading = scada_value(result.bias, result.scale, result.raw_int16)
            marker = (result.raw_int16, reading, result.measured_value)
        self.chart.set_data(rows, first.bias, first.scale, bipolar, marker, accents)
        table_rows = [
            (
                f"{row.measured_value:.6g}",
                f"{row.current_ma:.6g}",
                str(row.raw_int16),
                row.raw_hex16,
                f"{row.scada_value:.6g}",
            )
            for row in rows
        ]
        for index, cells in enumerate(table_rows):
            for column, text in enumerate(cells):
                self.table.setItem(index, column, QTableWidgetItem(text))
        align_columns(self.table, table_rows)
        self.table.setVerticalHeaderLabels(BIPOLAR_STEPS_TEXT if bipolar else TABLE_STEPS_TEXT)
        # Exactly the five rows, no empty band below them.
        header = cast(QHeaderView, self.table.horizontalHeader())
        rows_height = cast(QHeaderView, self.table.verticalHeader()).length()
        self.table.setFixedHeight(header.height() + rows_height + 2 * self.table.frameWidth())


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
QMainWindow, QWidget { background: #f2f3f7; color: #1f2a32; }
QGroupBox { border-color: #c5ccd5; background: #f8fafc; }
QGroupBox#sostatPanel { background: #f2f4f8; }
QGroupBox#calcSection { background: #ffffff; }
QLabel { color: #1f2a32; }
QLabel#analogInlineLabel, QLabel#analogResultLabel { background: #eef2f6; color: #1f2a32; }
QLabel#analogPrimaryValue, QLabel#analogPrimaryIntValue, QLabel#analogOutputValue { background: #ffffff; border-color: #c5ccd5; color: #1f2a32; }
QLineEdit { background: #ffffff; color: #1f2a32; border-color: #9ca6b2; }
QLineEdit#ptnoInput { background: #ffffff; border-color: #9ca6b2; }
QLabel#ptnoResult { background: #ffffff; border-color: #c5ccd5; color: #1f2a32; }
QLabel#analogStatusOk { color: #4b5563; }
QLabel#analogStatusWarning { color: #9a3412; }
QLineEdit#analogInputNarrow, QLineEdit#analogInputWide, QComboBox#analogInputMode { border-color: #9ca6b2; }
QPushButton { background: #edf2f7; border-color: #9ca6b2; }
QPushButton:hover { background: #e3e9f0; }
QTableWidget { background: #f7f8fa; alternate-background-color: #eceff4; selection-background-color: #a0b7d6; }
QHeaderView::section { background: #e5eaf2; color: #1f2a32; border-color: #c9d1db; }
QScrollBar:vertical, QScrollBar:horizontal { background: #e5eaf2; }
""",
    "gray": """
QMainWindow, QWidget { background: #d8dce0; color: #242c33; }
QGroupBox { border-color: #8f969f; background: #ebeef1; }
QGroupBox#sostatPanel { background: #d8dce0; }
QLabel { color: #20252b; }
QLabel#analogInlineLabel, QLabel#analogResultLabel { background: #d6dbe0; color: #20252b; }
QLabel#analogPrimaryValue, QLabel#analogPrimaryIntValue, QLabel#analogOutputValue { background: #ffffff; border-color: #a0a7b0; color: #20252b; }
QLineEdit#analogInputNarrow, QLineEdit#analogInputWide, QComboBox#analogInputMode { border-color: #8f969f; }
QGroupBox#calcSection { background: #f4f5f7; border-color: #a0a7b0; }
QLineEdit { background: #ffffff; color: #20252b; border-color: #8f969f; }
QLineEdit#ptnoInput { background: #ffffff; border-color: #8f969f; }
QLabel#ptnoResult { background: #f5f6f8; border-color: #a0a7b0; color: #20252b; }
QLabel#analogStatusOk { color: #374151; }
QLabel#analogStatusWarning { color: #9a3412; }
QPushButton { background: #f0f2f5; border-color: #8f969f; }
QPushButton:hover { background: #dfe3e8; }
QTableWidget { background: #f5f6f8; alternate-background-color: #edf0f3; selection-background-color: #8d99aa; }
QHeaderView::section { background: #d2d8de; color: #20252b; border-color: #a0a7b0; }
QScrollBar:vertical, QScrollBar:horizontal { background: #d2d8de; }
""",
    "blue": """
QMainWindow, QWidget { background: #12324f; color: #ecf4ff; }
QGroupBox { border-color: #4d7190; background: #194b75; }
QGroupBox#sostatPanel { background: #12324f; }
QLabel { color: #ecf4ff; }
QLabel#analogInlineLabel, QLabel#analogResultLabel { background: #0f344f; color: #ecf4ff; }
QLabel#analogPrimaryValue, QLabel#analogPrimaryIntValue, QLabel#analogOutputValue { background: #0f344f; border-color: #5e89aa; color: #ecf4ff; }
QGroupBox#calcSection { background: #1e5a87; border-color: #3f6688; }
QLineEdit { background: #163f5f; color: #ecf4ff; border-color: #3f6688; }
QLineEdit#ptnoInput { background: #163f5f; border-color: #3f6688; }
QLabel#ptnoResult { background: #0f344f; border-color: #4d7190; color: #ecf4ff; }
QLineEdit#analogInputNarrow, QLineEdit#analogInputWide, QComboBox#analogInputMode { border-color: #86aeca; }
QPushButton { background: #2f6891; border-color: #4e7ca4; }
QPushButton:hover { background: #3e84ad; }
QTableWidget { background: #163f5f; alternate-background-color: #194b75; gridline-color: #3f6688; selection-background-color: #2f6891; selection-color: #ecf4ff; }
QHeaderView::section { background: #275f87; color: #ecf4ff; border-color: #4d7190; }
""",
    "gruvbox": """
QMainWindow, QWidget { background: #282828; color: #fbf1c7; }
QGroupBox { border-color: #665c54; background: #32302f; }
QGroupBox#sostatPanel { background: #282828; }
QLabel { color: #fbf1c7; }
QLabel#analogInlineLabel, QLabel#analogResultLabel { background: #1d2021; color: #ebdbb2; }
QLabel#analogPrimaryValue, QLabel#analogPrimaryIntValue, QLabel#analogOutputValue { background: #1d2021; border-color: #d5c4a1; color: #fbf1c7; }
QGroupBox#calcSection { background: #32302f; border-color: #665c54; }
QLineEdit { background: #1d2021; color: #fbf1c7; border-color: #928374; }
QLineEdit#ptnoInput { background: #1d2021; border-color: #928374; }
QLabel#ptnoResult { background: #1d2021; border-color: #665c54; color: #ebdbb2; }
QLineEdit#analogInputNarrow, QLineEdit#analogInputWide, QComboBox#analogInputMode { border-color: #d5c4a1; }
QPushButton { background: #3c3836; border-color: #665c54; }
QPushButton:hover { background: #504945; }
QTableWidget { background: #1d2021; alternate-background-color: #282828; gridline-color: #504945; selection-background-color: #665c54; selection-color: #fabd2f; }
QHeaderView::section { background: #3c3836; color: #fbf1c7; border-color: #665c54; }
""",
    # Colors of the C++ Dracula theme (qml/Theme.qml).
    "dracula": """
QMainWindow, QWidget { background: #282a36; color: #f8f8f2; }
QGroupBox { border-color: #44475a; background: #343746; }
QGroupBox#sostatPanel { background: #282a36; }
QLabel { color: #f8f8f2; }
QLabel#analogInlineLabel, QLabel#analogResultLabel { background: #21222c; color: #f8f8f2; }
QLabel#analogPrimaryValue, QLabel#analogPrimaryIntValue, QLabel#analogOutputValue { background: #191a21; border-color: #6272a4; color: #f8f8f2; }
QLabel#ptnoResult { background: #21222c; border-color: #44475a; color: #f8f8f2; }
QGroupBox#calcSection { background: #343746; border-color: #44475a; }
QLineEdit { background: #191a21; color: #f8f8f2; border-color: #6272a4; }
QLineEdit#ptnoInput { background: #191a21; border-color: #6272a4; }
QLineEdit#analogInputNarrow, QLineEdit#analogInputWide, QComboBox#analogInputMode { border-color: #bfbfbf; }
QPushButton { background: #44475a; border-color: #6272a4; }
QPushButton:hover { background: #6272a4; }
QTableWidget { background: #191a21; alternate-background-color: #21222c; gridline-color: #44475a; selection-background-color: #44475a; selection-color: #f1fa8c; }
QHeaderView::section { background: #343746; color: #f8f8f2; border-color: #6272a4; }
""",
}


class AnalogPanel(QGroupBox):
    def __init__(self):
        super().__init__("Conversao Raw Counts - Bias/Scale")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        analog_layout = QVBoxLayout(self)
        analog_layout.setSpacing(8)

        self.analog_lim_inf = QLineEdit("4")
        self.analog_lim_inf.setObjectName("analogInputNarrow")
        self.analog_lim_sup = QLineEdit("20")
        self.analog_lim_sup.setObjectName("analogInputNarrow")
        self.analog_range_inf = QLineEdit("0")
        self.analog_range_inf.setObjectName("analogInputNarrow")
        self.analog_range_sup = QLineEdit("10")
        self.analog_range_sup.setObjectName("analogInputNarrow")
        self.analog_measured = QLineEdit("5")
        self.analog_measured.setObjectName("analogInputNarrow")
        # The inline labels are not buddies: name the fields for screen readers and UI Automation.
        for field, name in (
            (self.analog_lim_inf, "Limite inferior"),
            (self.analog_lim_sup, "Limite superior"),
            (self.analog_range_inf, "Range inf"),
            (self.analog_range_sup, "Range sup"),
            (self.analog_measured, "Valor"),
        ):
            field.setAccessibleName(name)
        self.analog_input_mode = QComboBox()
        self.analog_input_mode.addItems(["Medido", "mA", "INT16", "HEX16"])
        self.analog_input_mode.setObjectName("analogInputMode")
        self.analog_input_mode.setAccessibleName("Entrada")
        # Two visible choices, like the spreadsheet list: one click, and plain buttons for automation.
        self.range_unipolar = QRadioButton("Unipolar")
        self.range_unipolar.setToolTip("Unipolar (monopolo): faixa do limite inferior ao superior")
        self.range_bipolar = QRadioButton("Bipolar")
        self.range_bipolar.setToolTip(
            "Bipolar (dipolo, tipo 0-20 mA): -20..+20 mA, INT16 -32768..32767; Range inf e o valor em -20 mA, BIAS em 0 mA"
        )
        self.range_unipolar.setChecked(True)
        self.range_group = QButtonGroup(self)
        self.range_group.addButton(self.range_unipolar)
        self.range_group.addButton(self.range_bipolar)
        self.analog_db_bias = QLineEdit()
        self.analog_db_bias.setObjectName("analogInputNarrow")
        self.analog_db_bias.setPlaceholderText("BIAS")
        self.analog_db_bias.setAccessibleName("BIAS do banco")
        self.analog_db_scale = QLineEdit()
        self.analog_db_scale.setObjectName("analogInputNarrow")
        self.analog_db_scale.setPlaceholderText("SCALE")
        self.analog_db_scale.setAccessibleName("SCALE do banco")
        self.analog_current = QLabel("--")
        self.analog_current.setObjectName("analogOutputValue")
        self.analog_measured_result = QLabel("--")
        self.analog_measured_result.setObjectName("analogOutputValue")
        self.analog_bias = QLabel("--")
        self.analog_bias.setObjectName("analogOutputValue")
        self.analog_scale = QLabel("--")
        self.analog_scale.setObjectName("analogOutputValue")
        self.analog_raw_int = QLabel("--")
        self.analog_raw_int.setObjectName("analogOutputValue")
        self.analog_raw_hex = QLabel("--")
        self.analog_raw_hex.setObjectName("analogOutputValue")
        self.analog_primary_hex = QLabel("--")
        self.analog_primary_hex.setObjectName("analogPrimaryValue")
        self.analog_primary_int = QLabel("--")
        self.analog_primary_int.setObjectName("analogPrimaryIntValue")
        self.analog_status = QLabel("--")
        self.analog_status.setObjectName("analogStatusOk")
        for label in (
            self.analog_current,
            self.analog_measured_result,
            self.analog_bias,
            self.analog_scale,
            self.analog_raw_int,
            self.analog_raw_hex,
            self.analog_primary_hex,
            self.analog_primary_int,
            self.analog_status,
        ):
            make_selectable(label)
        self.analog_measured.returnPressed.connect(lambda: self.calculate_analog())

        self.preset_4_20 = QPushButton("4-20 mA")
        self.preset_4_20.setObjectName("analogPresetButton")
        self.preset_4_20.setToolTip("Transdutor 4-20 mA (unipolar); range e valor ficam como estao")
        self.preset_4_20.clicked.connect(self.apply_4_20_preset)
        self.preset_0_20 = QPushButton("0-20 mA")
        self.preset_0_20.setObjectName("analogPresetButton")
        self.preset_0_20.setToolTip("Transdutor 0-20 mA (unipolar); range e valor ficam como estao")
        self.preset_0_20.clicked.connect(self.apply_0_20_preset)
        self.inverse_button = self.create_compact_button("Range pelo BIAS/SCALE", 170)
        self.inverse_button.setToolTip(
            "Preenche Range inf e Range sup a partir do BIAS e SCALE do banco, para o transdutor dos limites acima"
        )
        self.inverse_button.clicked.connect(self.apply_bias_scale)
        self.chart_button = self.create_compact_button("Grafico", ANALOG_CONTROL_WIDTH)
        self.chart_button.setToolTip("Reta do SCADA e tabela de 5 pontos, como na planilha original")
        self.chart_button.clicked.connect(self.show_chart)
        self.preset_0_20.setFixedWidth(ANALOG_CONTROL_WIDTH)
        self.preset_4_20.setFixedWidth(ANALOG_CONTROL_WIDTH)
        self.preset_0_20.setFixedHeight(ANALOG_ROW_HEIGHT)
        self.preset_4_20.setFixedHeight(ANALOG_ROW_HEIGHT)
        self.analog_button = self.create_compact_button(
            "Calcular", ANALOG_CONTROL_WIDTH
        )
        self.analog_button.clicked.connect(lambda: self.calculate_analog())
        self.analog_lim_inf.setFixedWidth(ANALOG_CONTROL_WIDTH)
        self.analog_lim_sup.setFixedWidth(ANALOG_CONTROL_WIDTH)
        self.analog_range_inf.setFixedWidth(ANALOG_CONTROL_WIDTH)
        self.analog_range_sup.setFixedWidth(ANALOG_CONTROL_WIDTH)
        self.analog_input_mode.setFixedWidth(ANALOG_CONTROL_WIDTH)
        self.analog_measured.setFixedWidth(ANALOG_CONTROL_WIDTH)
        self.analog_db_bias.setFixedWidth(ANALOG_CONTROL_WIDTH)
        self.analog_db_scale.setFixedWidth(ANALOG_CONTROL_WIDTH)
        for field in (
            self.analog_lim_inf,
            self.analog_lim_sup,
            self.analog_range_inf,
            self.analog_range_sup,
            self.analog_input_mode,
            self.analog_measured,
            self.analog_db_bias,
            self.analog_db_scale,
        ):
            field.setFixedHeight(ANALOG_ROW_HEIGHT)

        current_box = QGroupBox("Valores de corrente do transdutor (mA)")
        current_box.setObjectName("calcSection")
        current_layout = self.create_analog_grid(current_box)
        current_layout.addWidget(
            self.create_inline_label("Limite inferior", ANALOG_LABEL_WIDTH), 0, 0
        )
        current_layout.addWidget(self.analog_lim_inf, 0, 1)
        current_layout.addWidget(
            self.create_inline_label("Limite superior", ANALOG_LABEL_WIDTH), 0, 2
        )
        current_layout.addWidget(self.analog_lim_sup, 0, 3)
        current_layout.addWidget(
            self.create_inline_label("Valores tipicos", ANALOG_LABEL_WIDTH), 1, 0
        )
        current_layout.addWidget(self.preset_0_20, 1, 1)
        current_layout.addWidget(self.preset_4_20, 1, 3)
        current_layout.addWidget(self.create_inline_label("Faixa", ANALOG_LABEL_WIDTH), 2, 0)
        range_layout = QHBoxLayout()
        range_layout.setSpacing(18)
        range_layout.addWidget(self.range_unipolar)
        range_layout.addWidget(self.range_bipolar)
        range_layout.addStretch(1)
        current_layout.addLayout(range_layout, 2, 1, 1, 3)
        analog_layout.addWidget(current_box)

        scale_box = QGroupBox("Escala do equipamento")
        scale_box.setObjectName("calcSection")
        scale_layout = self.create_analog_grid(scale_box)
        scale_layout.setVerticalSpacing(10)
        scale_layout.addWidget(
            self.create_inline_label("Range inf", ANALOG_LABEL_WIDTH), 0, 0
        )
        scale_layout.addWidget(self.analog_range_inf, 0, 1)
        scale_layout.addWidget(
            self.create_inline_label("Range sup", ANALOG_LABEL_WIDTH), 0, 2
        )
        scale_layout.addWidget(self.analog_range_sup, 0, 3)
        scale_layout.addWidget(
            self.create_inline_label("Entrada", ANALOG_LABEL_WIDTH), 1, 0
        )
        scale_layout.addWidget(self.analog_input_mode, 1, 1)
        scale_layout.addWidget(
            self.create_inline_label("Valor", ANALOG_LABEL_WIDTH), 1, 2
        )
        scale_layout.addWidget(self.analog_measured, 1, 3)
        scale_layout.addWidget(self.create_inline_label("BIAS (banco)", ANALOG_LABEL_WIDTH), 2, 0)
        scale_layout.addWidget(self.analog_db_bias, 2, 1)
        scale_layout.addWidget(self.create_inline_label("SCALE (banco)", ANALOG_LABEL_WIDTH), 2, 2)
        scale_layout.addWidget(self.analog_db_scale, 2, 3)
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(8)
        buttons_layout.addStretch(1)
        for button in (self.analog_button, self.inverse_button, self.chart_button):
            buttons_layout.addWidget(button)
        buttons_layout.addStretch(1)
        scale_layout.addLayout(buttons_layout, 3, 0, 1, 4)
        analog_layout.addWidget(scale_box)

        result_box = QGroupBox("Resultado")
        result_box.setObjectName("calcSection")
        result_layout = QGridLayout(result_box)
        result_layout.setHorizontalSpacing(8)
        result_layout.setVerticalSpacing(4)
        result_layout.setContentsMargins(10, 10, 10, 10)
        primary_layout = QHBoxLayout()
        primary_layout.setSpacing(6)
        primary_layout.addWidget(self.analog_primary_hex, 1)
        primary_layout.addWidget(self.analog_primary_int, 1)
        result_layout.addLayout(primary_layout, 0, 0, 1, 2)
        result_labels = [
            ("Medido", self.analog_measured_result),
            ("mA", self.analog_current),
            ("BIAS", self.analog_bias),
            ("SCALE", self.analog_scale),
            ("INT16", self.analog_raw_int),
            ("HEX16", self.analog_raw_hex),
        ]
        for row, (label, value_label) in enumerate(result_labels):
            result_label = QLabel(label)
            result_label.setObjectName("analogResultLabel")
            result_layout.addWidget(result_label, row + 1, 0)
            result_layout.addWidget(value_label, row + 1, 1)
        analog_layout.addWidget(result_box)

        analog_layout.addWidget(self.analog_status)
        # Current limits typed in Unipolar, given back when the user leaves Bipolar.
        self.unipolar_limits = None
        self.last_result = None
        self.chart_dialog = None
        # Like the spreadsheet: every edit recalculates the rest and nothing the user typed is cleared.
        for field in (
            self.analog_lim_inf,
            self.analog_lim_sup,
            self.analog_range_inf,
            self.analog_range_sup,
            self.analog_measured,
        ):
            field.textEdited.connect(self.recalculate)
        self.analog_input_mode.currentTextChanged.connect(self.convert_value_to_mode)
        self.range_bipolar.toggled.connect(self.set_range_mode)
        self.calculate_analog(show_warning=False)

    def create_compact_button(self, text, width, height=COMPACT_SUBTITLE_BUTTON_HEIGHT):
        button = QPushButton(text)
        button.setObjectName("compactButton")
        button.setFixedWidth(width)
        button.setFixedHeight(height)
        return button

    def create_inline_label(self, text, width):
        label = QLabel(text)
        label.setObjectName("analogInlineLabel")
        label.setFixedWidth(width)
        label.setFixedHeight(ANALOG_ROW_HEIGHT)
        return label

    def create_analog_grid(self, parent):
        layout = QGridLayout(parent)
        layout.setHorizontalSpacing(8)
        layout.setVerticalSpacing(7)
        layout.setContentsMargins(8, 10, 8, 10)
        layout.setColumnStretch(4, 1)
        return layout

    def is_bipolar(self):
        return self.range_bipolar.isChecked()

    def chart_inputs(self):
        return (
            self.analog_lim_inf.text(),
            self.analog_lim_sup.text(),
            self.analog_range_inf.text(),
            self.analog_range_sup.text(),
            self.is_bipolar(),
        )

    def recalculate(self, _text=None):
        self.calculate_analog(show_warning=False)

    def calculate_analog(self, show_warning=True):
        try:
            result = calculate_analog(
                self.analog_lim_inf.text(),
                self.analog_lim_sup.text(),
                self.analog_range_inf.text(),
                self.analog_range_sup.text(),
                self.analog_measured.text(),
                self.current_analog_input_mode(),
                self.is_bipolar(),
            )
        except (ValueError, OverflowError) as exc:
            self.last_result = None
            for label in (
                self.analog_measured_result,
                self.analog_current,
                self.analog_bias,
                self.analog_scale,
                self.analog_raw_int,
                self.analog_raw_hex,
                self.analog_primary_hex,
                self.analog_primary_int,
            ):
                label.setText("--")
            if isinstance(exc, OverflowError):
                message = "Valor fora da faixa numerica suportada."
            else:
                message = str(exc)
            if show_warning:
                self.set_analog_status("--", warning=False)
                QMessageBox.warning(self, "Erro", message)
            else:
                # While typing: the reason goes to the status line, no dialog in the middle of a number.
                self.set_analog_status(message, warning=True)
            self.refresh_chart()
            return

        self.last_result = result
        # Outside int16 there is no valid raw count to show.
        raw_text = "--" if result.raw_hex16 == "--" else str(result.raw_int16)
        self.analog_measured_result.setText(f"{result.measured_value:.6g}")
        self.analog_current.setText(f"{result.current_ma:.6g}")
        self.analog_bias.setText(f"{result.bias:.6g}")
        self.analog_scale.setText(f"{result.scale:.6g}")
        self.analog_raw_int.setText(raw_text)
        self.analog_raw_hex.setText(result.raw_hex16)
        self.analog_primary_hex.setText(result.raw_hex16)
        self.analog_primary_int.setText(f"INT16 {raw_text}")
        self.set_analog_status(self.format_analog_status(result), result.out_of_scale)
        self.refresh_chart()

    def set_range_mode(self, bipolar):
        # Bipolar is always the 0-20 mA type at -20..+20 mA (same rule in every app); the range stays as typed.
        if bipolar and self.unipolar_limits is None:
            self.unipolar_limits = (self.analog_lim_inf.text(), self.analog_lim_sup.text())
            self.analog_lim_inf.setText("-20")
            self.analog_lim_sup.setText("20")
        elif not bipolar and self.unipolar_limits is not None:
            lim_inf, lim_sup = self.unipolar_limits
            self.unipolar_limits = None
            self.analog_lim_inf.setText(lim_inf)
            self.analog_lim_sup.setText(lim_sup)
        for field in (self.analog_lim_inf, self.analog_lim_sup):
            field.setReadOnly(bipolar)
        self.calculate_analog(show_warning=False)

    def convert_value_to_mode(self, mode_text):
        # The same point in the new unit, so changing Entrada never moves the reading.
        result = self.last_result
        if result is not None:
            valid_raw = result.raw_hex16 != "--"
            text = {
                "Medido": format_number(result.measured_value),
                "mA": format_number(result.current_ma),
                "INT16": str(result.raw_int16) if valid_raw else None,
                "HEX16": result.raw_hex16 if valid_raw else None,
            }[mode_text]
            if text is not None:
                self.analog_measured.setText(text)
        self.calculate_analog(show_warning=False)

    def apply_bias_scale(self):
        bipolar = self.is_bipolar()
        try:
            low, high = range_from_bias_scale(
                self.analog_lim_inf.text(),
                self.analog_lim_sup.text(),
                self.analog_db_bias.text(),
                self.analog_db_scale.text(),
                bipolar,
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Erro", str(exc))
            return
        self.analog_range_inf.setText(format_number(low))
        self.analog_range_sup.setText(format_number(high))
        self.calculate_analog()

    def show_chart(self):
        if self.chart_dialog is None:
            self.chart_dialog = AnalogChartDialog(self.window())
        self.chart_dialog.show()
        self.refresh_chart()
        self.chart_dialog.raise_()
        self.chart_dialog.activateWindow()

    def refresh_chart(self):
        dialog = self.chart_dialog
        if dialog is None or not dialog.isVisible():
            return
        theme = getattr(self.window(), "current_theme", "gruvbox")
        dialog.update_data(*self.chart_inputs(), self.last_result, THEME_ACCENTS.get(theme, THEME_ACCENTS["gruvbox"]))

    def set_analog_status(self, text, warning):
        if warning:
            self.analog_status.setObjectName("analogStatusWarning")
        else:
            self.analog_status.setObjectName("analogStatusOk")
        self.analog_status.setText(text)
        status_style = self.analog_status.style()
        if status_style is not None:
            status_style.unpolish(self.analog_status)
            status_style.polish(self.analog_status)

    def apply_4_20_preset(self):
        self.apply_preset("4", "20")

    def apply_0_20_preset(self):
        self.apply_preset("0", "20")

    def apply_preset(self, lim_inf, lim_sup):
        # Only the transducer changes: range, Entrada and Valor stay as the user typed them.
        if self.is_bipolar() and lim_inf == "0":
            # Bipolar already is the 0-20 mA type; leaving it later gives 0-20 mA unipolar.
            self.unipolar_limits = (lim_inf, lim_sup)
        else:
            # 4-20 mA has no bipolar form: back to Unipolar.
            self.range_unipolar.setChecked(True)
            self.analog_lim_inf.setText(lim_inf)
            self.analog_lim_sup.setText(lim_sup)
        self.calculate_analog()

    def reset_values(self):
        self.range_unipolar.setChecked(True)
        self.analog_db_bias.clear()
        self.analog_db_scale.clear()
        self.analog_lim_inf.setText("4")
        self.analog_lim_sup.setText("20")
        self.analog_range_inf.setText("0")
        self.analog_range_sup.setText("10")
        self.analog_input_mode.setCurrentText("Medido")
        self.analog_measured.setText("5")
        self.calculate_analog(show_warning=False)

    def current_analog_input_mode(self):
        mode_map = {
            "Medido": "measured",
            "mA": "current_ma",
            "INT16": "raw_int16",
            "HEX16": "raw_hex16",
        }
        return mode_map[self.analog_input_mode.currentText()]

    def format_analog_status(self, result):
        status_parts = (
            f"{result.current_ma:.4g} mA",
            f"{result.range_percent:.1f}% range",
            f"{result.raw_percent:.1f}% raw",
        )
        if result.out_of_scale:
            return "FORA ESCALA | " + " | ".join(status_parts)
        return " | ".join(status_parts)


class SostatPanel(QGroupBox):
    def __init__(self):
        super().__init__("Conversao de Pontos SCADA")
        self.setObjectName("sostatPanel")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        bitbyte_layout = QVBoxLayout(self)
        bitbyte_layout.setContentsMargins(8, 30, 8, 8)
        bitbyte_layout.setSpacing(6)

        # One visible line; the exceptions are only in the tooltip of the "?" (full text in the README).
        self.scope_note = QLabel(SCOPE_NOTE)
        self.scope_note.setObjectName("rtuTableNote")
        # One line on Windows; a wider font wraps it instead of cutting the end under the "?".
        self.scope_note.setWordWrap(True)
        self.scope_hint = QPushButton("?")
        self.scope_hint.setObjectName("scopeHint")
        self.scope_hint.setAccessibleName("Excecoes")
        self.scope_hint.setAccessibleDescription(SCOPE_EXCEPTIONS)
        # Rich text so Qt wraps the long tooltip instead of showing one screen-wide line.
        self.scope_hint.setToolTip(f"<p>{SCOPE_EXCEPTIONS}</p>")
        self.scope_hint.clicked.connect(self.show_scope_exceptions)
        note_row = QHBoxLayout()
        note_row.setSpacing(6)
        note_row.addWidget(self.scope_note, 1)
        note_row.addWidget(self.scope_hint, 0, Qt.AlignmentFlag.AlignTop)
        bitbyte_layout.addLayout(note_row)
        bitbyte_layout.addSpacing(4)

        self.entry_input = QLineEdit()
        self.entry_input.setObjectName("ptnoInput")
        self.entry_input.setAccessibleName(FIELD_LABEL)
        self.entry_input.setFixedHeight(SEARCH_ROW_HEIGHT)
        self.entry_input.returnPressed.connect(self.calcula_1)
        field_label = QLabel(FIELD_LABEL)
        field_label.setBuddy(self.entry_input)
        self.field_label = field_label
        bitbyte_layout.addWidget(field_label)
        bitbyte_layout.addWidget(self.entry_input)
        bitbyte_layout.addSpacing(4)

        self.result_label = QLabel("Resultado")
        self.result_label.setObjectName("analogResultLabel")
        self.result_label.setFixedSize(170, SUBTITLE_ROW_HEIGHT)
        self.entry_ptno_bitbyte_resultbox = QLabel("--")
        self.entry_ptno_bitbyte_resultbox.setObjectName("ptnoResult")
        make_selectable(self.entry_ptno_bitbyte_resultbox)
        self.entry_ptno_bitbyte_resultbox.setFixedHeight(SUBTITLE_ROW_HEIGHT)
        result_row = QHBoxLayout()
        result_row.setSpacing(8)
        result_row.addWidget(self.result_label)
        result_row.addWidget(self.entry_ptno_bitbyte_resultbox, 1)
        bitbyte_layout.addLayout(result_row)
        bitbyte_layout.addSpacing(4)

        buttons_layout = QHBoxLayout()
        buttons_layout.setContentsMargins(0, 0, 0, 0)
        buttons_layout.setSpacing(14)
        buttons_layout.addStretch(1)
        for text, tip, function, width in (
            (TO_PNTNO_BUTTON, TO_PNTNO_TIP, self.calcula_1, 120),
            (TO_BITBYT_BUTTON, TO_BITBYT_TIP, self.calcula_2, 120),
            ("Limpar", "", self.limpar_valores, 84),
        ):
            button = self.createButton(text, function, buttons_layout, compact=True)
            button.setToolTip(tip)
            # Minimum, not fixed: a wider font (Linux) grows the button instead of cutting "BITBYT → PNTNO".
            button.setMinimumWidth(width)
            button.setFixedHeight(COMPACT_SUBTITLE_BUTTON_HEIGHT)
        buttons_layout.addStretch(1)
        bitbyte_layout.addLayout(buttons_layout)

    def show_scope_exceptions(self):
        # A click (or Space on the focused "?") shows the same tooltip as the mouse hover.
        hint = self.scope_hint
        QToolTip.showText(hint.mapToGlobal(QPoint(0, hint.height())), hint.toolTip(), hint)

    def createButton(self, text, function, layout, compact=False):
        button = QPushButton(text)
        button.setObjectName("compactButton" if compact else "standardButton")
        if not compact:
            button.setFixedHeight(SUBTITLE_ROW_HEIGHT)
        button.clicked.connect(function)
        layout.addWidget(button)
        return button

    def limpar_valores(self):
        self.entry_input.clear()
        self.result_label.setText("Resultado")
        self.entry_ptno_bitbyte_resultbox.setText("--")

    def calcula_1(self):
        """BITBYT -> PNTNO (the typed number is the IEC address)."""
        self.show_conversion(bitbyte_from_ptno_result(self.entry_input.text()), "PNTNO do BITBYT ")

    def calcula_2(self):
        """PNTNO -> BITBYT (the typed number is the NM point)."""
        self.show_conversion(ptno_from_bitbyte_result(self.entry_input.text()), "BITBYT do PNTNO ")

    def show_conversion(self, answer, label_prefix):
        result, message, title = answer
        failed = result < 0
        self.result_label.setText("Resultado" if failed else label_prefix + self.entry_input.text().strip())
        self.entry_ptno_bitbyte_resultbox.setText("--" if failed else str(result))
        if title == "Resultado":
            if message:
                QMessageBox.information(self, title, message)
        else:
            QMessageBox.warning(self, title, message)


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
        # Built on first use: the channel table is never part of the main layout.
        self.channel_dialog = None
        self.guide_window = None
        self._setup_menus()
        self.apply_theme(self.current_theme)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QHBoxLayout(central_widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        controls_panel = QWidget()
        controls_panel.setMinimumWidth(470)
        controls_panel.setMaximumWidth(490)
        controls_layout = QVBoxLayout(controls_panel)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(5)
        self.setupInitialComponents(controls_layout)
        # The calculator column scrolls when the window is shorter than it (small or scaled screens).
        calc_scroll = QScrollArea()
        calc_scroll.setObjectName("calcScroll")
        calc_scroll.setWidget(controls_panel)
        calc_scroll.setWidgetResizable(True)
        calc_scroll.setFrameShape(QFrame.Shape.NoFrame)
        calc_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Room for the 12 px scroll bar of style.qss beside the narrowest column; without it, 490 as before.
        calc_scroll.setMinimumWidth(482)
        calc_scroll.setMaximumWidth(490)
        self.calc_scroll = calc_scroll
        layout.addWidget(calc_scroll, 0)

        tables_panel = QWidget()
        tables_layout = QVBoxLayout(tables_panel)
        tables_layout.setContentsMargins(0, 0, 0, 0)
        theme_button = QPushButton("")
        theme_button.setObjectName("themeCycleButton")
        theme_button.setToolTip("tema")
        theme_button.setFixedSize(14, 14)
        theme_button.clicked.connect(self.cycle_theme)
        self.theme_button = theme_button
        self.apply_theme(self.current_theme)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar nas tabelas")
        self.search_input.setObjectName("searchInput")
        self.search_input.setAccessibleName("Pesquisar")
        self.search_input.setFixedHeight(34)
        self.search_input.setClearButtonEnabled(True)
        # Typing filters the rows of both tables; "Ir" also selects the matching cells.
        self.search_input.textChanged.connect(self.apply_filter)
        search_layout = QHBoxLayout()
        search_layout.setSpacing(8)
        search_layout.addWidget(self.search_input)
        self.filter_label = QLabel("Filtro ativo")
        self.filter_label.setObjectName("filterActive")
        self.filter_label.setVisible(False)
        search_layout.addWidget(self.filter_label)
        search_button = self.createButton(
            "Ir", self.procurar_geral, search_layout, compact=True
        )
        search_button.setFixedWidth(42)
        search_button.setFixedHeight(SEARCH_ROW_HEIGHT)
        search_layout.addWidget(theme_button)
        tables_layout.addLayout(search_layout)

        tables_body_layout = QHBoxLayout()
        tables_body_layout.setSpacing(8)
        self.setupMainTable(tables_body_layout)
        self.setupSecondTable(tables_body_layout)
        tables_layout.addLayout(tables_body_layout)
        self.tables_body_layout = tables_body_layout
        layout.addWidget(tables_panel, 1)

        self.resize(1520, 700)

    def _setup_menus(self):
        menu_bar = cast(QMenuBar, self.menuBar())
        app_menu = cast(QMenu, menu_bar.addMenu("NMR5 RTU"))
        app_menu.addAction("Limpar filtros/calculos", self.reset_all)

        # Same actions as the right-click menu of the tables, for keyboard and screen-reader users.
        # No shortcut here: a window shortcut would take Ctrl+C away from the text fields.
        edit_menu = cast(QMenu, menu_bar.addMenu("Editar"))
        table_copy.fill_menu(edit_menu, self.copy_table, show_shortcuts=False)

        tables_menu = cast(QMenu, menu_bar.addMenu("Tabelas"))
        tables_menu.addAction("Canais e protocolos", self.show_channel_table)

        settings_menu = cast(QMenu, menu_bar.addMenu("Configuracoes"))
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
        help_menu.addAction(GUIDE_TITLE, self.show_guide)
        help_menu.addAction("Sobre", self.show_about)

    def copy_table(self):
        """Table the Editar menu copies from: the one with the focus, else the last one with a selection change."""
        focus = QApplication.focusWidget()
        return focus if focus in (self.table, self.second_table) else self.last_table

    def show_channel_table(self):
        if self.channel_dialog is None:
            dialog = QDialog(self)
            dialog.setWindowTitle("Canais e protocolos das UTRs")
            dialog_layout = QVBoxLayout(dialog)
            search = QLineEdit()
            search.setPlaceholderText("Pesquisar")
            search.setAccessibleName("Pesquisar")
            search.setObjectName("searchInput")
            search.setFixedHeight(SEARCH_ROW_HEIGHT)
            search.setClearButtonEnabled(True)
            dialog_layout.addWidget(search)
            table = QTableWidget()
            table.setColumnCount(len(RTU_CHANNEL_HEADERS))
            table.setHorizontalHeaderLabels(RTU_CHANNEL_HEADERS)
            self.configure_table(table)
            self.populate_table(table, self.channel_rows)
            table.setSortingEnabled(True)
            search.textChanged.connect(partial(table_copy.filter_rows, table))
            # Editar menu of this window: copy and select all act on its table.
            menu_bar = QMenuBar(dialog)
            table_copy.fill_menu(cast(QMenu, menu_bar.addMenu("Editar")), lambda: table, show_shortcuts=False)
            dialog_layout.setMenuBar(menu_bar)
            dialog_layout.addWidget(table)
            note = QLabel(RTU_CHANNEL_NOTE)
            note.setObjectName("rtuTableNote")
            note.setWordWrap(True)
            dialog_layout.addWidget(note)
            dialog.resize(980, 620)
            self.channel_table = table
            self.channel_search = search
            self.channel_note = note
            self.channel_dialog = dialog
            # Measured only now: show() polishes the window, so the widths use the font of style.qss.
            dialog.show()
            fit_window_to_table(dialog, table)
        self.channel_dialog.show()
        self.channel_dialog.raise_()
        self.channel_dialog.activateWindow()

    def apply_theme(self, theme_name, _checked=False):
        theme_name = theme_name.lower()
        if theme_name not in THEME_STYLE_OVERRIDES:
            theme_name = "gruvbox"
        self.current_theme = theme_name
        self.settings.setValue("theme", theme_name)
        self.setStyleSheet(self.base_style + THEME_STYLE_OVERRIDES[theme_name] + radio_style(THEME_ACCENTS[theme_name][0], THEME_TEXT[theme_name]))
        theme_button = getattr(self, "theme_button", None)
        if theme_button is not None:
            accent, hover = THEME_ACCENTS[theme_name]
            theme_button.setStyleSheet(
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
        for name, action in self.theme_actions.items():
            action.setChecked(name == theme_name)

    def cycle_theme(self):
        current_index = AVAILABLE_THEMES.index(self.current_theme)
        self.apply_theme(AVAILABLE_THEMES[(current_index + 1) % len(AVAILABLE_THEMES)])

    def about_text(self):
        versions = self.about_versions
        lines = [
            APP_TITLE,
            f"Versao {APP_VERSION} - {build_label()}",
            APP_FUNCTION,
            f"Python {versions['python']}, PyQt6 {versions['pyqt6']} (Qt {versions['qt']})",
            f"Autor: {APP_AUTHOR}",
            f"Licenca: {APP_LICENSE}",
            f"GitHub: {APP_URL}",
            f"GitLab: {APP_GITLAB_URL}",
        ]
        return "\n".join(lines)

    def about_html(self):
        versions = self.about_versions
        accent = THEME_ACCENTS[self.current_theme][0]
        link = f'style="color: {accent}; text-decoration: none;"'
        rows = (
            ("Versao", f"{APP_VERSION} ({build_label()})"),
            ("Linguagem", f"Python {versions['python']}"),
            ("Interface", f"PyQt6 {versions['pyqt6']}, Qt {versions['qt']}"),
            ("Autor", APP_AUTHOR),
            ("Licenca", APP_LICENSE),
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
            widen_window(guide, 0)
        guide.setWindowState(guide.windowState() & ~Qt.WindowState.WindowMinimized)
        guide.show()
        guide.raise_()
        guide.activateWindow()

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
        self.sostat_panel.limpar_valores()
        self.analog_panel.reset_values()
        self.search_input.clear()
        self.table.clearSelection()
        self.second_table.clearSelection()

    def setupInitialComponents(self, layout):
        self.sostat_panel = SostatPanel()
        layout.addWidget(self.sostat_panel)

        self.analog_panel = AnalogPanel()
        layout.addWidget(self.analog_panel)
        # Maximized: the extra height goes below the calculator, not into gaps between the panels.
        layout.addStretch(1)

    def setupMainTable(self, layout):
        panel = QWidget()
        panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        self.createButton("Localizacao das UTRs", self.focus_main_table, panel_layout)
        self.table = QTableWidget()
        self.last_table = self.table
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(
            [
                "UTR",
                "SOM",
                "Logic",
                "Link",
                "Localizacao",
                "Unidade",
                "Cota [m]",
                "Eixo",
            ]
        )
        panel_layout.addWidget(self.table)
        self.rtu_note = QLabel(RTU_TABLE_NOTE)
        self.rtu_note.setObjectName("rtuTableNote")
        self.rtu_note.setWordWrap(True)
        panel_layout.addWidget(self.rtu_note)
        self.configure_table(self.table)
        self.table.itemSelectionChanged.connect(partial(setattr, self, "last_table", self.table))
        self.add_table_data()
        self.table.setSortingEnabled(True)
        layout.addWidget(panel, 3)

    def setupSecondTable(self, layout):
        panel = QWidget()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        self.createButton(
            "Codigo e Cores dos Cabos de UTRs (6006-DC-7199-E R1)",
            self.focus_second_table,
            panel_layout,
        )
        self.second_table = CableTable()
        self.second_table.cellClicked.connect(self.toggle_cable_group)
        self.second_table.setColumnCount(6)
        self.second_table.setHorizontalHeaderLabels(
            [
                "Cor",
                "P&B",
                "Par",
                "Fio",
                "Anilha",
                "Cor an.",
            ]
        )
        panel_layout.addWidget(self.second_table)
        self.configure_table(self.second_table)
        self.second_table.itemSelectionChanged.connect(partial(setattr, self, "last_table", self.second_table))
        self.populate_second_table()
        self.second_table.setSortingEnabled(True)
        layout.addWidget(panel, 2)

    def createButton(self, text, function, layout, compact=False):
        button = QPushButton(text)
        button.setObjectName("compactButton" if compact else "standardButton")
        if not compact:
            button.setFixedHeight(SUBTITLE_ROW_HEIGHT)
        button.clicked.connect(function)
        layout.addWidget(button)
        return button

    def fit_to_tables(self):
        """After show: split the room between the two tables as their columns need it, and widen the window
        by what is still missing (up to the screen width), so every column is in view.

        Before that, the window and its minimum get the height of the whole calculator column (as in 1.3.1),
        but never more than the work area of the screen: there the calculator column scrolls."""
        screen = self.screen()
        if screen is not None:
            room = screen.availableGeometry().size() - (self.frameGeometry().size() - self.size())
            needed = QSize(
                self.minimumSizeHint().width(),
                cast(QWidget, self.calc_scroll.widget()).minimumSizeHint().height()
                + self.height()
                - self.calc_scroll.height(),
            )
            self.setMinimumSize(needed.boundedTo(room))
            self.resize(self.size().expandedTo(needed).boundedTo(room))
        widths = [table_width(table) for table in (self.table, self.second_table)]
        for index, width in enumerate(widths):
            self.tables_body_layout.setStretch(index, width)
        widen_window(self, sum(widths) - self.table.width() - self.second_table.width())

    def configure_table(self, table):
        table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table_copy.install(table)
        # Every column as wide as its widest cell or header, measured again whenever the text, the font
        # (style.qss is applied when the window is shown) or the visible rows change: nothing is cut.
        cast(QHeaderView, table.horizontalHeader()).setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        vertical_header = table.verticalHeader()
        if vertical_header is not None:
            vertical_header.setDefaultSectionSize(26)
            vertical_header.setFixedWidth(28)

    def focus_main_table(self):
        self.table.setFocus()
        if self.table.rowCount() > 0:
            self.table.scrollToItem(self.table.item(0, 0))

    def focus_second_table(self):
        self.second_table.setFocus()
        if self.second_table.rowCount() > 0:
            self.second_table.scrollToItem(self.second_table.item(0, 0))

    def cable_group_cells(self, row):
        """Text of the 9 conductors of a closed or open group row: the filter finds a group by any of them."""
        head = self.second_table.item(row, 0)
        if not is_group_head(head):
            return []
        group = self.cable_rows[head.family - 1]
        return [text for row_data in cable_group_rows(group) for text in row_data]

    def apply_filter(self):
        text = self.search_input.text()
        self.filter_label.setVisible(bool(text.strip()))
        table_copy.filter_rows(self.table, text)
        table_copy.filter_rows(self.second_table, text, self.cable_group_cells)

    def procurar_geral(self):
        search_text = table_copy.fold(self.search_input.text().strip())
        self.table.clearSelection()
        self.second_table.clearSelection()
        self.select_matching_items(self.table, search_text)
        self.select_matching_items(self.second_table, search_text)

    def select_matching_items(self, table, search_text):
        if not search_text:
            return
        first_match = None
        for row in range(table.rowCount()):
            for col in range(table.columnCount()):
                item = table.item(row, col)
                if item and search_text in table_copy.fold(item.text()):
                    item.setSelected(True)
                    if first_match is None:
                        first_match = item
        if first_match is not None:
            table.scrollToItem(first_match)

    def add_table_data(self):
        self.populate_table(self.table, self.rtu_rows)

    def populate_second_table(self):
        self.populate_table(self.second_table, self.cable_rows)
        # Laranja/Violeta rows are groups: one row that opens its 9 conductor rows on click.
        for row, row_data in enumerate(self.cable_rows):
            if row_data[5] not in CABLE_GROUP_RINGS:
                continue
            for column, text in enumerate(row_data):
                item = SortableItem(text, family=row + 1, sort_text=text)
                item.setToolTip(CABLE_GROUP_TOOLTIP)
                self.second_table.setItem(row, column, item)
            cast(SortableItem, self.second_table.item(row, CABLE_PAIR_COLUMN)).setText(
                CABLE_GROUP_CLOSED + row_data[CABLE_PAIR_COLUMN]
            )
        apply_alignment(self.second_table)

    def toggle_cable_group(self, row, _column=0):
        table = self.second_table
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
                    # Indented first cell; the row sorts with its group (sort_text).
                    shown = "   " + text if column == 0 else text
                    item = SortableItem(
                        shown, family=family, child=child, sort_text=group[column]
                    )
                    table.setItem(row + child, column, item)
            pair.setText(CABLE_GROUP_OPEN + group[CABLE_PAIR_COLUMN])
        apply_alignment(table)
        table.setSortingEnabled(True)
        # The new conductor rows follow the search text too.
        self.apply_filter()

    def populate_table(self, table, data):
        table.setRowCount(len(data))
        for row_index, row_data in enumerate(data):
            for column_index, cell_data in enumerate(row_data):
                # Text is shown exactly as in the data (e.g. "127,6"); sorting is numeric.
                table.setItem(row_index, column_index, SortableItem(str(cell_data)))
        align_columns(table, data)


# REGRA_VISUAL (same rule as the Rust app): a column takes the highest kind of its cells; numbers right, ranges and
# short codes (0-2047, 0x4ccc, IP) centered, text left. "", "-" and "--" do not decide the column.
EMPTY_CELL, NUMBER_CELL, CODE_CELL, TEXT_CELL = range(4)
CODE_PATTERN = re.compile(r"[0-9]+-[0-9]+|0x[0-9a-fA-F]+|[0-9]+(?:\.[0-9]+){3}")
NUMBER_PATTERN = re.compile(r"[+-]?(?:[0-9]+[.,]?[0-9]*|[.,][0-9]+)(?:e[+-]?[0-9]+)?")
CELL_ALIGNMENT = {NUMBER_CELL: Qt.AlignmentFlag.AlignRight, CODE_CELL: Qt.AlignmentFlag.AlignHCenter}


def cell_kind(text):
    text = text.strip()
    if text in ("", "-", "--"):
        return EMPTY_CELL
    if CODE_PATTERN.fullmatch(text):
        return CODE_CELL
    return NUMBER_CELL if NUMBER_PATTERN.fullmatch(text) else TEXT_CELL


def align_columns(table, rows):
    """Header and cells of each column aligned by what the column holds (`rows`: the data, without marks)."""
    for column in range(table.columnCount()):
        kind = max((cell_kind(str(row[column])) for row in rows), default=EMPTY_CELL)
        alignment = CELL_ALIGNMENT.get(kind, Qt.AlignmentFlag.AlignLeft) | Qt.AlignmentFlag.AlignVCenter
        header = table.horizontalHeaderItem(column)
        if header is not None:
            header.setTextAlignment(alignment)
    apply_alignment(table)


def apply_alignment(table):
    """Every cell as its header (also the rows a cable group opens later)."""
    for column in range(table.columnCount()):
        header = table.horizontalHeaderItem(column)
        if header is None:
            continue
        for row in range(table.rowCount()):
            item = table.item(row, column)
            if item is not None:
                item.setTextAlignment(header.textAlignment())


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


def table_width(table):
    """Width that shows every column whole; the columns are measured now (call after show: style.qss font)."""
    table.resizeColumnsToContents()
    scroll_bar = table.verticalScrollBar()
    return (
        cast(QHeaderView, table.horizontalHeader()).length()
        + cast(QHeaderView, table.verticalHeader()).width()
        + 2 * table.frameWidth()
        + (scroll_bar.sizeHint().width() if scroll_bar is not None else 0)
    )


def widen_window(window, extra):
    """Make the window `extra` pixels wider (if positive), never wider than its screen, and move it left or up
    if it ends past the right or bottom edge of the screen."""
    screen = window.screen()
    if screen is None:
        window.resize(window.width() + max(extra, 0), window.height())
        return
    available = screen.availableGeometry()
    if extra > 0:
        frame = window.frameGeometry().width() - window.width()
        window.resize(max(min(window.width() + extra, available.width() - frame), window.width()), window.height())
    right = window.frameGeometry().right() - available.right()
    bottom = window.frameGeometry().bottom() - available.bottom()
    if right > 0 or bottom > 0:
        window.move(max(available.left(), window.x() - max(right, 0)), max(available.top(), window.y() - max(bottom, 0)))


def fit_window_to_table(window, table):
    """Widen the window until every column of the table is in view (margins around the table stay)."""
    widen_window(window, table_width(table) - table.width())


class CableTable(QTableWidget):
    """Enter and Space on the current row act like a click (open or close a cable group).

    The mouse pointer is a hand over a group row: a click there opens or closes it.
    """

    def __init__(self):
        super().__init__()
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
        # The theme's warning color and weight (as FORA ESCALA), flush with the lines below.
        first.setObjectName("analogStatusWarning")
        first.setStyleSheet("padding: 0;")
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
    window.show()
    window.fit_to_tables()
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
