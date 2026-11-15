#!/usr/bin/env -S uv run python

import sys
from functools import partial
from pathlib import Path
from typing import cast

from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR, Qt
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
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
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import table_copy
from analog_logic import calculate_analog
from bitbyte_data import (
    CABLE_COLOR_DATA,
    CABLE_GROUP_RINGS,
    RTU_CHANNEL_DATA,
    RTU_CHANNEL_HEADERS,
    RTU_CHANNEL_NOTE,
    RTU_DATA,
    RTU_TABLE_NOTE,
    cable_group_rows,
)
from bitbyte_logic import bitbyte_from_ptno_result, ptno_from_bitbyte_result

ANALOG_LABEL_WIDTH = 108
ANALOG_CONTROL_WIDTH = 96
ANALOG_ROW_HEIGHT = 30
SEARCH_ROW_HEIGHT = 34
SUBTITLE_ROW_HEIGHT = 28
COMPACT_SUBTITLE_BUTTON_HEIGHT = 26
# APP_NAME is the Qt application name (settings/data paths): it must not change. APP_TITLE is what the user sees.
APP_NAME = "NMR5 RTU"
APP_TITLE = "NMR5 RTU BitByte (Python)"
APP_SLUG = "nmr5-rtu-bitbyte-python"
APP_VERSION = "1.2.0"
# First cell of a cable group row (Laranja/Violeta): closed and open marks.
CABLE_GROUP_CLOSED = "\u25b8 "
CABLE_GROUP_OPEN = "\u25be "
# The expand arrow is shown on the number: the Par cell of the group row (e.g. "37-40").
CABLE_PAIR_COLUMN = 2
CABLE_GROUP_TOOLTIP = "Clique (ou Enter/Espaco) para abrir ou fechar os 9 condutores do grupo"
APP_AUTHOR = "Mauricio Menon"
APP_URL = "https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python"
APP_FUNCTION = "Conversao BitByte/PTNO, calculo analogico (Raw Counts BIAS/SCALE) e localizacao de UTRs e cabos do SCADA NMR5 (Itaipu)."
AVAILABLE_THEMES = ("gruvbox", "dark", "light", "gray", "blue")
THEME_ACCENTS = {
    "gruvbox": ("#fe8019", "#fabd2f"),
    "dark": ("#7aa2f7", "#9cc1ff"),
    "light": ("#2563eb", "#3b82f6"),
    "gray": ("#4b6f8f", "#5f86aa"),
    "blue": ("#1d64b7", "#2f7ed3"),
}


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
QLineEdit#analogInputNarrow, QLineEdit#analogInputWide, QComboBox#analogInputMode { border-color: #9ca6b2; }
QPushButton { background: #edf2f7; border-color: #9ca6b2; }
QPushButton:hover { background: #e3e9f0; }
QTableWidget { background: #f7f8fa; alternate-background-color: #eceff4; selection-background-color: #a0b7d6; }
QHeaderView::section { background: #e5eaf2; color: #1f2a32; border-color: #c9d1db; }
""",
    "gray": """
QMainWindow, QWidget { background: #d8dce0; color: #242c33; }
QGroupBox { border-color: #8f969f; background: #ebeef1; }
QGroupBox#sostatPanel { background: #d8dce0; }
QLabel { color: #20252b; }
QLabel#analogInlineLabel, QLabel#analogResultLabel { background: #d6dbe0; color: #20252b; }
QGroupBox#calcSection { background: #f4f5f7; border-color: #a0a7b0; }
QLineEdit { background: #ffffff; color: #20252b; border-color: #8f969f; }
QPushButton { background: #f0f2f5; border-color: #8f969f; }
QPushButton:hover { background: #dfe3e8; }
QTableWidget { background: #f5f6f8; alternate-background-color: #edf0f3; selection-background-color: #8d99aa; }
QHeaderView::section { background: #d2d8de; color: #20252b; border-color: #a0a7b0; }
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
QLineEdit#analogInputNarrow, QLineEdit#analogInputWide, QComboBox#analogInputMode { border-color: #d5c4a1; }
QPushButton { background: #3c3836; border-color: #665c54; }
QPushButton:hover { background: #504945; }
QTableWidget { background: #1d2021; alternate-background-color: #282828; gridline-color: #504945; selection-background-color: #665c54; selection-color: #fabd2f; }
QHeaderView::section { background: #3c3836; color: #fbf1c7; border-color: #665c54; }
""",
}


class AnalogPanel(QGroupBox):
    def __init__(self):
        super().__init__("Conversão Raw Counts - Bias/Scale")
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
        self.analog_input_mode = QComboBox()
        self.analog_input_mode.addItems(["Medido", "mA", "INT16", "HEX16"])
        self.analog_input_mode.setObjectName("analogInputMode")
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

        self.preset_4_20 = QPushButton("4-20 mA")
        self.preset_4_20.setObjectName("analogPresetButton")
        self.preset_4_20.setToolTip("Automacao: 4-20mA com escala 0-10")
        self.preset_4_20.clicked.connect(self.apply_4_20_preset)
        self.preset_0_20 = QPushButton("0-20 mA")
        self.preset_0_20.setObjectName("analogPresetButton")
        self.preset_0_20.clicked.connect(self.apply_0_20_preset)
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
        for field in (
            self.analog_lim_inf,
            self.analog_lim_sup,
            self.analog_range_inf,
            self.analog_range_sup,
            self.analog_input_mode,
            self.analog_measured,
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
            self.create_inline_label("Valores tipicos:", ANALOG_LABEL_WIDTH), 1, 0
        )
        current_layout.addWidget(self.preset_0_20, 1, 1)
        current_layout.addWidget(self.preset_4_20, 1, 3)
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
        scale_layout.addWidget(
            self.analog_button, 2, 0, 1, 4, Qt.AlignmentFlag.AlignHCenter
        )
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

    def calculate_analog(self, show_warning=True):
        try:
            result = calculate_analog(
                self.analog_lim_inf.text(),
                self.analog_lim_sup.text(),
                self.analog_range_inf.text(),
                self.analog_range_sup.text(),
                self.analog_measured.text(),
                self.current_analog_input_mode(),
            )
        except (ValueError, OverflowError) as exc:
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
            self.set_analog_status("--", warning=False)
            if show_warning:
                if isinstance(exc, OverflowError):
                    message = "Valor fora da faixa numerica suportada."
                else:
                    message = str(exc)
                QMessageBox.warning(self, "Erro", message)
            return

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
        self.apply_preset("4", "20", "0", "10", "5")

    def apply_0_20_preset(self):
        self.apply_preset("0", "20", "0", "20", "10")

    def apply_preset(self, lim_inf, lim_sup, range_inf, range_sup, measured):
        self.analog_lim_inf.setText(lim_inf)
        self.analog_lim_sup.setText(lim_sup)
        self.analog_range_inf.setText(range_inf)
        self.analog_range_sup.setText(range_sup)
        self.analog_input_mode.setCurrentText("Medido")
        self.analog_measured.setText(measured)
        self.calculate_analog()

    def reset_values(self):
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
        super().__init__("Conversão de Pontos SCADA")
        self.setObjectName("sostatPanel")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMaximumHeight(166)
        bitbyte_layout = QVBoxLayout(self)
        bitbyte_layout.setContentsMargins(8, 30, 8, 8)
        bitbyte_layout.setSpacing(1)

        self.entry_input = QLineEdit()
        self.entry_input.setPlaceholderText("Digite PTNO ou BitByte")
        self.entry_input.setObjectName("ptnoInput")
        self.entry_input.setFixedHeight(SEARCH_ROW_HEIGHT)
        entry_row = QHBoxLayout()
        entry_row.setContentsMargins(0, 0, 0, 0)
        entry_row.setSpacing(8)
        entry_row.addWidget(self.entry_input)
        clear_button = self.createButton(
            "x", self.limpar_valores, entry_row, compact=True
        )
        clear_button.setFixedWidth(28)
        clear_button.setFixedHeight(SEARCH_ROW_HEIGHT)
        bitbyte_layout.addLayout(entry_row)
        bitbyte_layout.addSpacing(13)

        self.entry_ptno_bitbyte_resultbox = QLabel("Resultado")
        self.entry_ptno_bitbyte_resultbox.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.entry_ptno_bitbyte_resultbox.setObjectName("ptnoResult")
        self.entry_ptno_bitbyte_resultbox.setFixedHeight(SUBTITLE_ROW_HEIGHT)
        bitbyte_layout.addWidget(self.entry_ptno_bitbyte_resultbox)
        bitbyte_layout.addSpacing(5)

        buttons_layout = QHBoxLayout()
        buttons_layout.setContentsMargins(0, 0, 0, 0)
        buttons_layout.setSpacing(14)
        buttons_layout.addStretch(1)
        ptno_button = self.createButton(
            "PTNO", self.calcula_2, buttons_layout, compact=True
        )
        bitbyte_button = self.createButton(
            "BitByte", self.calcula_1, buttons_layout, compact=True
        )
        ptno_button.setFixedWidth(84)
        bitbyte_button.setFixedWidth(84)
        ptno_button.setFixedHeight(COMPACT_SUBTITLE_BUTTON_HEIGHT)
        bitbyte_button.setFixedHeight(COMPACT_SUBTITLE_BUTTON_HEIGHT)
        buttons_layout.addStretch(1)
        bitbyte_layout.addLayout(buttons_layout)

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
        self.entry_ptno_bitbyte_resultbox.setText("Resultado")
        self.entry_ptno_bitbyte_resultbox.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

    def calcula_1(self):
        result, message, title = bitbyte_from_ptno_result(self.entry_input.text())
        if result < 0:
            QMessageBox.warning(self, title, message)
            self.entry_ptno_bitbyte_resultbox.setText("Resultado")
            return

        if message:
            QMessageBox.information(self, title, message)
        self.entry_ptno_bitbyte_resultbox.setText(str(result))

    def calcula_2(self):
        result, message, title = ptno_from_bitbyte_result(self.entry_input.text())
        if result < 0:
            QMessageBox.warning(self, title, message)
            self.entry_ptno_bitbyte_resultbox.setText("Resultado")
            return

        if message:
            QMessageBox.information(self, title, message)
        self.entry_ptno_bitbyte_resultbox.setText(str(result))


class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_TITLE} {APP_VERSION}")
        self.about_versions = {
            "python": sys.version.split()[0],
            "pyqt6": PYQT_VERSION_STR,
            "qt": QT_VERSION_STR,
        }

        style_path = Path(__file__).with_name("style.qss")
        self.base_style = style_path.read_text(encoding="utf-8")
        self.current_theme = "gruvbox"
        self.theme_actions = {}
        # Built on first use: the channel table is never part of the main layout.
        self.channel_dialog = None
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
        layout.addWidget(controls_panel, 0)

        tables_panel = QWidget()
        tables_layout = QVBoxLayout(tables_panel)
        tables_layout.setContentsMargins(0, 0, 0, 0)
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.addWidget(QLabel("Localizacao das UTRs"))
        header_layout.addStretch(1)
        theme_button = QPushButton("")
        theme_button.setObjectName("themeCycleButton")
        theme_button.setToolTip("tema")
        theme_button.setFixedSize(14, 14)
        theme_button.clicked.connect(self.cycle_theme)
        self.theme_button = theme_button
        self.apply_theme(self.current_theme)
        header_layout.addWidget(theme_button)
        tables_layout.addLayout(header_layout)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar nas tabelas")
        self.search_input.setObjectName("searchInput")
        self.search_input.setAccessibleName("Pesquisar")
        self.search_input.setFixedHeight(34)
        # Typing filters the rows of both tables; "Ir" also selects the matching cells.
        self.search_input.textChanged.connect(self.apply_filter)
        search_layout = QHBoxLayout()
        search_layout.setSpacing(8)
        search_layout.addWidget(self.search_input)
        search_button = self.createButton(
            "Ir", self.procurar_geral, search_layout, compact=True
        )
        search_button.setFixedWidth(42)
        search_button.setFixedHeight(SEARCH_ROW_HEIGHT)
        tables_layout.addLayout(search_layout)

        tables_body_layout = QHBoxLayout()
        tables_body_layout.setSpacing(8)
        self.setupMainTable(tables_body_layout)
        self.setupSecondTable(tables_body_layout)
        tables_layout.addLayout(tables_body_layout)
        layout.addWidget(tables_panel, 1)

        self.resize(1520, 700)

    def _setup_menus(self):
        menu_bar = cast(QMenuBar, self.menuBar())
        app_menu = cast(QMenu, menu_bar.addMenu("NMR5 RTU"))

        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)

        for name in AVAILABLE_THEMES:
            action = QAction(name.capitalize(), self)
            action.setCheckable(True)
            action.setChecked(name == self.current_theme)
            action.triggered.connect(partial(self.apply_theme, name))
            theme_group.addAction(action)
            app_menu.addAction(action)
            self.theme_actions[name] = action

        app_menu.addSeparator()
        app_menu.addAction("Limpar filtros/calculos", self.reset_all)
        app_menu.addSeparator()
        app_menu.addAction("Sobre", self.show_about)

        # Same actions as the right-click menu of the tables, for keyboard and screen-reader users.
        # No shortcut here: a window shortcut would take Ctrl+C away from the text fields.
        edit_menu = cast(QMenu, menu_bar.addMenu("Editar"))
        table_copy.fill_menu(edit_menu, self.copy_table, show_shortcuts=False)

        tables_menu = cast(QMenu, menu_bar.addMenu("Tabelas"))
        tables_menu.addAction("Canais e protocolos", self.show_channel_table)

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
            self.populate_table(table, RTU_CHANNEL_DATA)
            table.setSortingEnabled(True)
            table.resizeColumnsToContents()
            search.textChanged.connect(partial(table_copy.filter_rows, table))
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
        self.channel_dialog.show()
        self.channel_dialog.raise_()
        self.channel_dialog.activateWindow()

    def apply_theme(self, theme_name, _checked=False):
        theme_name = theme_name.lower()
        if theme_name not in THEME_STYLE_OVERRIDES:
            theme_name = "gruvbox"
        self.current_theme = theme_name
        self.setStyleSheet(self.base_style + THEME_STYLE_OVERRIDES[theme_name])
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
            f"Versao {APP_VERSION}",
            APP_FUNCTION,
            f"Python {versions['python']}, PyQt6 {versions['pyqt6']} (Qt {versions['qt']})",
            f"Autor: {APP_AUTHOR}",
            f"Codigo: {APP_URL}",
            "Build: PyInstaller, Nuitka",
        ]
        return "\n".join(lines)

    def show_about(self):
        QMessageBox.about(self, "Sobre", self.about_text())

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
        header = self.table.horizontalHeader()
        if header is not None:
            header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
            header.setStretchLastSection(False)
            self.table.setColumnWidth(0, 62)
            self.table.setColumnWidth(1, 72)
            self.table.setColumnWidth(2, 42)
            self.table.setColumnWidth(3, 42)
            self.table.setColumnWidth(4, 150)
            self.table.setColumnWidth(5, 64)
            self.table.setColumnWidth(6, 70)
            self.table.setColumnWidth(7, 60)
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
        header = self.second_table.horizontalHeader()
        if header is not None:
            header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
            header.setStretchLastSection(False)
            self.second_table.setColumnWidth(0, 68)
            self.second_table.setColumnWidth(1, 60)
            # Room for the arrow and the pair range ("25b8 37-40").
            self.second_table.setColumnWidth(2, 62)
            self.second_table.setColumnWidth(3, 42)
            self.second_table.setColumnWidth(4, 48)
            self.second_table.setColumnWidth(5, 70)
        layout.addWidget(panel, 2)

    def createButton(self, text, function, layout, compact=False):
        button = QPushButton(text)
        button.setObjectName("compactButton" if compact else "standardButton")
        if not compact:
            button.setFixedHeight(SUBTITLE_ROW_HEIGHT)
        button.clicked.connect(function)
        layout.addWidget(button)
        return button

    def configure_table(self, table):
        table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table_copy.install(table)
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
        if not isinstance(head, SortableItem) or head.family == 0 or head.child:
            return []
        group = CABLE_COLOR_DATA[head.family - 1]
        return [text for row_data in cable_group_rows(group) for text in row_data]

    def apply_filter(self):
        text = self.search_input.text()
        table_copy.filter_rows(self.table, text)
        table_copy.filter_rows(self.second_table, text, self.cable_group_cells)

    def procurar_geral(self):
        search_text = self.search_input.text().strip().lower()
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
                if item and search_text in item.text().strip().lower():
                    item.setSelected(True)
                    if first_match is None:
                        first_match = item
        if first_match is not None:
            table.scrollToItem(first_match)

    def add_table_data(self):
        self.populate_table(self.table, RTU_DATA)

    def populate_second_table(self):
        self.populate_table(self.second_table, CABLE_COLOR_DATA)
        # Laranja/Violeta rows are groups: one row that opens its 9 conductor rows on click.
        for row, row_data in enumerate(CABLE_COLOR_DATA):
            if row_data[5] not in CABLE_GROUP_RINGS:
                continue
            for column, text in enumerate(row_data):
                item = SortableItem(text, family=row + 1, sort_text=text)
                item.setToolTip(CABLE_GROUP_TOOLTIP)
                self.second_table.setItem(row, column, item)
            cast(SortableItem, self.second_table.item(row, CABLE_PAIR_COLUMN)).setText(
                CABLE_GROUP_CLOSED + row_data[CABLE_PAIR_COLUMN]
            )

    def toggle_cable_group(self, row, _column=0):
        table = self.second_table
        head = table.item(row, 0)
        if not isinstance(head, SortableItem) or head.family == 0 or head.child:
            return
        family = head.family
        group = CABLE_COLOR_DATA[family - 1]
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
        table.setSortingEnabled(True)
        # The new conductor rows follow the search text too.
        self.apply_filter()

    def populate_table(self, table, data):
        table.setRowCount(len(data))
        for row_index, row_data in enumerate(data):
            for column_index, cell_data in enumerate(row_data):
                # Text is shown exactly as in the data (e.g. "127,6"); sorting is numeric.
                table.setItem(row_index, column_index, SortableItem(str(cell_data)))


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


class CableTable(QTableWidget):
    """Enter and Space on the current row act like a click (open or close a cable group)."""

    def keyPressEvent(self, e):
        keys = (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space)
        if e is not None and e.key() in keys and self.currentRow() >= 0:
            self.cellClicked.emit(self.currentRow(), self.currentColumn())
            return
        super().keyPressEvent(e)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    # Qt appends the display name to a window title that does not end with it, so it carries the version too.
    app.setApplicationDisplayName(f"{APP_TITLE} {APP_VERSION}")
    window = App()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
