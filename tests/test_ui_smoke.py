import os
import re
import sys
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
if sys.platform == "win32":
    # The offscreen platform finds no fonts on Windows by itself; without them every text measures as boxes.
    os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from PyQt6.QtCore import QEvent, QPointF, QSettings, Qt, QUrl
from PyQt6.QtGui import QColor, QIcon, QImage, QKeyEvent, QMouseEvent, QTextDocument
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableWidget,
)

import analog_chart
import bitbyte_logic
import SCADA_NMR5_tool
import table_copy
from SCADA_NMR5_tool import fit_widths


@pytest.fixture(scope="module")
def qapp(tmp_path_factory):
    # The saved theme goes to a test folder, never to the user's settings.
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path_factory.mktemp("settings")))
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp, monkeypatch):
    # No message box anywhere in the app: one would be modal and block the test run.
    def refuse(*_args, **_kwargs):
        raise AssertionError("message box")

    for name in ("warning", "information", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, refuse)
    window = SCADA_NMR5_tool.App()
    yield window
    window.close()


def menus_of(window):
    return {action.text(): action.menu() for action in window.menuBar().actions()}


def actions_of(menu):
    return {action.text(): action for action in menu.actions() if action.text()}


def type_in(field, text):
    """What the user does: the text goes in and the field says it was edited."""
    field.setText(text)
    field.textEdited.emit(text)


def texts(table, hidden=False):
    return [
        [table.item(row, col).text() for col in range(table.columnCount())]
        for row in range(table.rowCount())
        if hidden or not table.isRowHidden(row)
    ]


def contrast_ratio(first, second):
    """WCAG contrast ratio of two QColors (1 to 21)."""

    def luminance(color):
        channels = [c / 255 for c in (color.red(), color.green(), color.blue())]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def test_title_and_about_name_the_app_language_and_version(window):
    version = SCADA_NMR5_tool.APP_VERSION
    assert window.windowTitle() == f"NMR5 RTU BitByte {version} - Python"
    about = window.about_text().splitlines()
    assert about[:3] == [
        "NMR5 RTU BitByte (Python)",
        f"Versão {version} - dev",
        "Conversão BITBYTE/PNTNO, calculadora analógica, UTRs e cabos do SCADA NMR5.",
    ]
    assert "Licença: GPL v2 ou posterior" in about
    # Sobre as in the Rust app: the same lines in the same order, then the code links and OK.
    window.show_about()
    dialog = window.about_dialog
    assert dialog.windowTitle() == "Sobre - NMR5 RTU BitByte"
    labels = [label.text() for label in dialog.findChildren(QLabel)]
    assert labels[:3] == about[:3] and labels[4:7] == ["Autor: Mauricio Menon", "Licença: GPL v2 ou posterior", "Código"]
    assert labels[3].startswith("Python ") and labels[7] == "GitHub" and labels[9] == "GitLab"
    links = dialog.findChildren(QLabel, "aboutLink")
    for link, url in zip(links, (SCADA_NMR5_tool.APP_URL, SCADA_NMR5_tool.APP_GITLAB_URL), strict=True):
        assert link.openExternalLinks() and f'href="{url}">{url}</a>' in link.text()
    assert [button.text() for button in dialog.findChildren(QPushButton)] == ["OK"]
    dialog.close()


def test_build_label_is_the_full_commit_and_date_written_by_the_build(tmp_path):
    info = tmp_path / "build_info.json"
    commit = "0123456789abcdef0123456789abcdef01234567"
    info.write_text(f'{{"build": 310, "commit": "{commit}", "date": "2026-11-20"}}', encoding="utf-8")
    assert SCADA_NMR5_tool.build_label(info) == f"commit {commit} - 2026-11-20"
    for broken in ('{"commit": "abc", "date": "2026-11-20"}', f'{{"commit": "{commit}", "date": "20/11"}}', "{}", "x"):
        info.write_text(broken, encoding="utf-8")
        assert SCADA_NMR5_tool.build_label(info) == "dev", broken
    assert SCADA_NMR5_tool.build_label(tmp_path / "missing.json") == "dev"


def test_menus_tabs_and_their_shortcuts(window):
    menus = menus_of(window)
    assert list(menus) == ["Arquivo", "Editar", "Exibir", "Configurações", "Ajuda"]
    tabs = ["Pontos Analógicos", "Pontos Digitais", "Localização das UTRs", "Canais e Protocolos", "Cabos"]
    assert [window.tabs.tabText(index) for index in range(window.tabs.count())] == tabs
    view = actions_of(menus["Exibir"])
    assert list(view) == [*tabs, "Gráfico da escala"]
    assert [action.shortcut().toString() for action in view.values()] == [*(f"Ctrl+{n}" for n in range(1, 6)), "Ctrl+G"]
    for index, name in reversed(list(enumerate(tabs))):
        view[name].trigger()
        assert window.tabs.currentIndex() == index
        assert window.current_table() is window.tables[index]
    assert list(actions_of(menus["Arquivo"])) == ["Limpar filtros/cálculos", "Sair"]
    assert list(actions_of(menus["Ajuda"])) == ["Guia NMR5", "Guia no navegador", "Sobre"]
    # Editar as in the Rust app, with its keys.
    edit = actions_of(menus["Editar"])
    assert {name: action.shortcut().toString() for name, action in edit.items()} == {
        "Copiar": "Ctrl+C", "Copiar tabela": "Ctrl+Shift+C", "Selecionar tudo": "Ctrl+A",
    }  # fmt: skip
    theme_menu = actions_of(menus["Configurações"])["Tema"].menu()
    # The six themes of the Java and C++ versions, then the one of the Rust app.
    assert list(actions_of(theme_menu)) == ["Gruvbox", "Escuro", "Claro", "Cinza", "Azul", "Dracula", "Rust"]


def test_guide_is_one_non_modal_window_and_the_main_window_stays_usable(window, qapp):
    window.show()
    guide_action = actions_of(menus_of(window)["Ajuda"])["Guia NMR5"]
    guide_action.trigger()
    guide = window.guide_window
    assert guide.isVisible() and guide.isWindow() and guide.parent() is None
    assert guide.windowModality() == Qt.WindowModality.NonModal and QApplication.activeModalWidget() is None
    assert guide.windowTitle() == "Guia NMR5 - NMR5 RTU BitByte"
    assert guide.browser.isReadOnly()
    # The main window still works with the guide open.
    type_in(window.analog_tab.fields["eng"], "12")
    assert window.analog_tab.fields["ma"].text() == "5.92"
    # Opening it again (also from minimized) brings back the same window.
    guide.showMinimized()
    guide_action.trigger()
    assert window.guide_window is guide and guide.isVisible() and not guide.isMinimized()
    guide.close()


def test_guide_html_loads_with_all_figures_and_internal_links(window, qapp, monkeypatch):
    window.show_guide()
    browser = window.guide_window.browser
    html = (SCADA_NMR5_tool.GUIDE_DIR / "guia.html").read_text(encoding="ascii")
    assert "Guia NMR5" in browser.toPlainText() and "Mauricio" not in html
    figures = re.findall(r'<img src="([^"]+)"', html)
    assert len(figures) == 11
    for name in figures:
        image = QImage.fromData(browser.loadResource(QTextDocument.ResourceType.ImageResource.value, QUrl(name)))
        assert not image.isNull(), name
    # HiDPI: the @2x file, twice as wide.
    monkeypatch.setattr(browser, "devicePixelRatioF", lambda: 2.0)
    sharp = browser.loadResource(QTextDocument.ResourceType.ImageResource.value, QUrl(figures[0]))
    assert sharp.width() == 2 * QImage(str(SCADA_NMR5_tool.GUIDE_DIR / figures[0])).width()
    monkeypatch.undo()
    # A contents link (#digitais) scrolls the same page.
    bar = browser.verticalScrollBar()
    bar.setValue(0)
    browser.setSource(browser.source().resolved(QUrl("#digitais")))
    qapp.processEvents()
    assert bar.value() > 0 and browser.source().fileName() == "guia.html"
    window.guide_window.close()


def test_chosen_theme_comes_back_on_the_next_run(qapp):
    first = SCADA_NMR5_tool.App()
    first.theme_actions["dracula"].trigger()
    assert "#282a36" in QApplication.instance().styleSheet()
    first.close()

    second = SCADA_NMR5_tool.App()
    assert second.current_theme == "dracula"
    assert second.theme_actions["dracula"].isChecked()
    # The theme button goes to the next theme of the menu, and from the last back to the first.
    second.theme_button.click()
    assert second.current_theme == "rust"
    second.theme_button.click()
    assert second.current_theme == "gruvbox"
    # An unknown saved value falls back to the default theme, the Rust app's light theme in every app.
    second.settings.setValue("theme", "no-such-theme")
    second.close()
    third = SCADA_NMR5_tool.App()
    assert third.current_theme == SCADA_NMR5_tool.DEFAULT_THEME == "rust"
    third.close()


def test_every_theme_has_its_readable_pair_of_scale_colors_and_no_loud_fill(window):
    assert set(SCADA_NMR5_tool.THEME_COLORS) == set(SCADA_NMR5_tool.THEME_NAMES)
    for name, colors in SCADA_NMR5_tool.THEME_COLORS.items():
        window.apply_theme(name)
        # "dark" is style.qss itself; the other themes paint over it.
        override = re.search(r"QWidget \{ background: (#\w+)", SCADA_NMR5_tool.THEME_STYLE_OVERRIDES[name])
        background = QColor(override.group(1) if override else "#202224")
        assert background.name() in QApplication.instance().styleSheet()
        for key in ("ok", "bad", "error", "muted"):
            assert contrast_ratio(QColor(colors[key]), background) >= 4.5, (name, key)
        assert contrast_ratio(QColor(colors["on_primary"]), QColor(colors["primary"])) >= 3, name
        # A cell "Ir" found differs from the others by its text alone, readable on both row colors.
        rows = re.search(
            r"QTableWidget \{ background: (#\w+); alternate-background-color: (#\w+)",
            SCADA_NMR5_tool.THEME_STYLE_OVERRIDES[name],
        )
        for row in rows.groups() if rows else ("#151719", "#1b1e20"):
            assert contrast_ratio(QColor(colors["found"]), QColor(row)) >= 3, (name, row)
        text = re.search(r"QWidget \{ background: #\w+; color: (#\w+)", SCADA_NMR5_tool.THEME_STYLE_OVERRIDES[name])
        text = QColor(text.group(1) if text else "#f1f3f5")
        assert colors["found"] != text.name(), name
        assert contrast_ratio(text, background) >= 4.5, (name, "text")
        # The selected cell (Gruvbox's own yellow on its selection is 3.8:1).
        selection = re.search(
            r"selection-background-color: (#\w+); selection-color: (#\w+)", SCADA_NMR5_tool.THEME_STYLE_OVERRIDES[name]
        )
        fill, selected_text = selection.groups() if selection else ("#005f88", "#ffffff")
        assert contrast_ratio(QColor(selected_text), QColor(fill)) >= 3, (name, "selection")
        # The loud accent of a theme (Gruvbox orange) stays where it already was: the theme button and the links.
        accent = SCADA_NMR5_tool.THEME_ACCENTS[name][0]
        assert name in ("light", "gray", "rust") or accent not in SCADA_NMR5_tool.theme_style(name), name
        # Links (Sobre, the Linux notice) are text in the accent color on the window.
        assert contrast_ratio(QColor(accent), background) >= 4.5, (name, "links")
    # "rust" is the palette of the Rust app: white tables and buttons, its blue, lines and scale colors.
    rust = SCADA_NMR5_tool.THEME_COLORS["rust"]
    assert (rust["primary"], rust["line"], rust["ok"], rust["bad"]) == ("#2563eb", "#a9b2bd", "#2e6b3f", "#8f2d2d")
    assert "QTableWidget { background: #ffffff; alternate-background-color: #ffffff;" in QApplication.instance().styleSheet()
    # "Claro" keeps the look it had before the Rust theme came.
    assert "QPushButton { background: #edf2f7;" in SCADA_NMR5_tool.THEME_STYLE_OVERRIDES["light"]


def test_calculator_starts_as_the_rust_app_and_every_field_recalculates_the_others(window):
    tab = window.analog_tab
    assert [field.accessibleName() for field in tab.fields.values()] == [
        "Valor de ENG mínimo", "Valor de ENG máximo", "BIAS", "SCALE", "Valor de ENG", "Corrente (mA)", "INT16", "HEX16",
    ]  # fmt: skip
    assert [field.text() for field in tab.fields.values()] == ["0", "100", "-25", "100", "0", "4", "6553", "0x1999"]
    # BIAS and SCALE are the result boxes; the value fields are not.
    assert [name for name, field in tab.fields.items() if field.objectName() == "resultField"] == ["bias", "scale"]
    assert tab.transducer_buttons["4-20 mA"].isChecked() and tab.polarity_buttons[False].isChecked()
    assert (tab.status.text(), tab.status.objectName()) == ("Dentro da escala", "statusOk")

    type_in(tab.fields["int16"], "16383")
    assert [tab.fields[name].text() for name in ("eng", "ma", "hex16")] == ["37.4981", "9.99969", "0x3fff"]
    type_in(tab.fields["eng"], "150")
    assert (tab.status.text(), tab.status.objectName()) == ("Fora da escala (4-20 mA Unipolar)", "statusBad")
    # What was typed stays, with the reason on the status line (no dialog in the middle of a number).
    type_in(tab.fields["eng"], "12x")
    assert tab.fields["eng"].text() == "12x" and tab.status.text() == "Valor de ENG inválido."
    type_in(tab.fields["eng"], "50")
    # BIAS and SCALE read from the database give the range back.
    type_in(tab.fields["bias"], "-2,5")
    type_in(tab.fields["scale"], "10")
    assert [tab.fields[name].text() for name in ("min", "max")] == ["0", "10"]

    tab.polarity_buttons[True].click()
    assert tab.transducer_buttons["0-20 mA"].isChecked() and tab.calc.limits() == (-20.0, 20.0)
    tab.transducer_buttons["4-20 mA"].click()
    assert tab.polarity_buttons[False].isChecked() and not tab.calc.bipolar

    actions_of(menus_of(window)["Arquivo"])["Limpar filtros/cálculos"].trigger()
    assert [field.text() for field in tab.fields.values()] == ["0", "100", "-25", "100", "0", "4", "6553", "0x1999"]


def test_calculator_table_marks_the_current_row_in_bold(window):
    tab = window.analog_tab
    table = tab.table
    headers = [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
    assert headers == ["Ponto", "Valor de ENG", "Corrente (mA)", "INT16", "HEX16", "SCADA"]
    assert table.horizontalHeaderItem(1).toolTip() == "Unidades de Engenharia"
    # ENG 0 is the 0% point: that row is marked instead of repeated.
    assert [row[0] for row in texts(table)] == ["Atual (0%)", "25%", "50%", "75%", "100%"]
    type_in(tab.fields["int16"], "16383")
    rows = texts(table)
    assert [row[0] for row in rows] == ["0%", "25%", "Atual", "50%", "75%", "100%"]
    assert rows[2] == ["Atual", "37.4981", "9.9997", "16383", "0x3fff", "37.4981"]
    assert rows[0] == ["0%", "0", "4", "6553", "0x1999", "-0.0015"]
    bold = [[table.item(row, column).font().bold() for column in range(6)] for row in range(6)]
    assert bold == [[False] * 6, [False] * 6, [True] * 6, [False] * 6, [False] * 6, [False] * 6]
    left, center = Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignHCenter
    assert [bool(table.item(0, column).textAlignment() & center) for column in range(6)] == [False] + [True] * 5
    assert table.item(0, 0).textAlignment() & left
    # Six rows and nothing else: the table takes the height of its rows.
    assert table.height() == table.horizontalHeader().height() + 6 * SCADA_NMR5_tool.ROW_14 + 2 * table.frameWidth()
    # An invalid value leaves the five points.
    type_in(tab.fields["int16"], "x")
    assert [row[0] for row in texts(table)] == ["0%", "25%", "50%", "75%", "100%"]


def test_chart_follows_the_calculator_and_the_red_point_can_be_dragged(window, qapp):
    tab = window.analog_tab
    calc = tab.calc
    assert analog_chart.caption(calc) == "BIAS: -25   SCALE: 100   (6553, 0)"
    type_in(tab.fields["int16"], "abc")
    assert analog_chart.caption(calc) == "BIAS: -25   SCALE: 100"
    type_in(tab.fields["max"], "0")
    assert analog_chart.caption(calc) is None and analog_chart.geometry(calc, 500, 210) is None
    type_in(tab.fields["max"], "100")
    type_in(tab.fields["int16"], "16383")

    actions_of(menus_of(window)["Exibir"])["Gráfico da escala"].trigger()
    chart_window = tab.chart_window
    assert chart_window.isVisible() and chart_window.windowTitle() == "Gráfico da escala - NMR5 RTU BitByte"
    # Its own window, as the Rust app: no owner keeping it on top, closing it never ends the app.
    assert chart_window.isWindow() and chart_window.parent() is None
    assert not chart_window.testAttribute(Qt.WidgetAttribute.WA_QuitOnClose)
    assert analog_chart.TITLE == "Pontos Analógicos: BIAS, SCALE e Valores de Engenharia"
    labels = [label.text() for label in chart_window.findChildren(QLabel) if label.isVisibleTo(chart_window)]
    plain = [re.sub(r"<[^>]+>|&nbsp;", " ", text).split() for text in labels]
    assert plain == [
        analog_chart.TITLE.split(),
        ["Faixa:", "4-20", "mA", "Unipolar"],
        ["mín:", "0", "máx:", "100"],
        ["BIAS:", "-25", "SCALE:", "100"],
        ["Valor", "Calculado:", "INT16:", "16383"],
        ["HEX16:", "0x3fff"],
        ["SCADA:", "37.4981"],
    ]
    # A press on the red point, then a move: the INT16 under the mouse goes to the calculator as if typed.
    chart = chart_window.chart
    g = chart.geometry_now()

    def mouse(kind, x, y, buttons=Qt.MouseButton.LeftButton):
        at = QPointF(x, y)
        return QMouseEvent(kind, at, at, Qt.MouseButton.LeftButton, buttons, Qt.KeyboardModifier.NoModifier)

    chart.mousePressEvent(mouse(QEvent.Type.MouseButtonPress, g.x(16383) + 5, g.y(g.current[1]) - 5))
    chart.mouseMoveEvent(mouse(QEvent.Type.MouseMove, g.x(26213), 50))
    assert tab.fields["int16"].text() == "26213" and tab.fields["eng"].text() == "74.9977"
    assert [row[0] for row in texts(tab.table)] == ["0%", "25%", "50%", "Atual (75%)", "100%"]
    # Past the end of the axis the point stops at the last count of the transducer.
    chart.mouseMoveEvent(mouse(QEvent.Type.MouseMove, 5000, 50))
    assert tab.fields["int16"].text() == "32767"
    chart.mouseReleaseEvent(mouse(QEvent.Type.MouseButtonRelease, 5000, 50))
    chart.mouseMoveEvent(mouse(QEvent.Type.MouseMove, g.x(0), 50))
    assert tab.fields["int16"].text() == "32767"
    # A press away from the point does not catch it.
    chart.mousePressEvent(mouse(QEvent.Type.MouseButtonPress, g.x(0), g.y(0)))
    chart.mouseMoveEvent(mouse(QEvent.Type.MouseMove, g.x(6553), 50))
    assert tab.fields["int16"].text() == "32767"
    type_in(tab.fields["int16"], "x")
    assert [label.text() for label in chart_window.value if not label.isHidden()] == ["INT16 inválido."]
    chart_window.close()


def test_axis_labels_never_overlap_and_keep_the_ends():
    # Same vectors as the Rust app (chart.rs).
    assert analog_chart.spaced([0, 10, 30, 100], 16) == [True, False, True, True]
    assert analog_chart.spaced([100, 0, 90, 50], 16) == [True, True, False, True]
    assert analog_chart.spaced([5], 16) == [True]
    assert analog_chart.spaced([], 16) == []


def test_converter_has_one_line_per_direction_and_only_the_short_error(window):
    tab = window.digital_tab
    to_pntno, to_bitbyte = tab.converters
    labels = [label.text() for label in tab.findChildren(QLabel, "converterLabel")]
    assert labels == ["BITBYTE → PNTNO", "PNTNO → BITBYTE"]
    buttons = tab.findChildren(QPushButton, "primaryButton")
    assert [button.text() for button in buttons] == ["Converter", "Converter"]
    for entry, result, message in tab.converters:
        assert result.isReadOnly() and result.objectName() == "converterResult" and not entry.isReadOnly()
        assert message.text() == "" and message.height() == 30
    # Enter in the field or the button; analog and pseudo ranges answer without any informative text.
    for (entry, result, message), cases in (
        (to_pntno, (("20064", "4224"), (" 156 ", "156"), ("36086", "5798"))),
        (to_bitbyte, (("4224", "20064"), ("0", "10000"), ("7934", "0"))),
    ):
        for typed, answer in cases:
            entry.setText(typed)
            entry.returnPressed.emit()
            assert (result.text(), message.text()) == (answer, ""), typed
    for (entry, result, message), button in zip(tab.converters, buttons, strict=True):
        entry.setText("abc")
        button.click()
        assert (result.text(), message.text()) == ("--", "Entrada inválida.")
        # The message never changes the size of the line.
        assert message.height() == 30
    window.reset_all()
    assert all(widget.text() == "" for line in tab.converters for widget in line)


def test_ranges_table_legend_and_reference_are_the_approved_texts(window):
    tab = window.digital_tab
    table = tab.table
    headers = [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
    assert headers == ["Tipo", "S_F", "BITBYTE", "PNTNO", "Equação"]
    assert texts(table) == [list(row) for row in bitbyte_logic.RANGES]
    assert table.objectName() == "rangesTable" and not table.isSortingEnabled()
    center = Qt.AlignmentFlag.AlignHCenter
    assert [bool(table.item(1, column).textAlignment() & center) for column in range(5)] == [False, True, True, True, False]
    # The legend writes S with a subscript F and the variable d in italics; two spaces before the example.
    assert tab.legend[0].text() == (
        "Legenda: <i>d</i> = BITBYTE − S<sub>F</sub>&nbsp; (Exemplo: no 4WAY sem timestamp S<sub>F</sub> é 20000)"
    )
    assert tab.legend[1].text() == "div e mod: quociente e resto da divisão inteira."
    assert SCADA_NMR5_tool.math_html("PNTNO = 4096 + 16·(d div 8) + (d mod 8)") == (
        "PNTNO = 4096 + 16·(<i>d</i> div 8) + (<i>d</i> mod 8)"
    )
    notes = [label.text() for label in tab.reference.findChildren(QLabel)]
    assert notes == [
        "Fonte: SDRM Seção 21 (ABB/Hitachi) e database SCADA NMR5.",
        (
            "Atenção: cálculo não aplicável para SEMD1, SEMD3, SEMD4, CAG60, UTRCLP, pseudo (UTR), "
            "CD-01 (4WAY), ECCANDE e 765kV."
        ),
    ]


def test_rtu_table_is_the_data_in_its_order_centered_and_read_only(window):
    table = window.rtu_table
    headers = [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
    assert headers == ["UTR", "SOM", "Logic", "Link", "Localização", "Unidade", "Cota [m]", "Eixo"]
    rows = texts(table)
    assert len(rows) == 66 and rows == window.rtu_rows
    assert rows[0] == ["UTR501", "A001R001", "1", "1", "Casa de Força", "U01", "108", "C-D"]
    center = Qt.AlignmentFlag.AlignHCenter
    assert all(table.item(0, column).textAlignment() & center for column in range(8))
    assert table.editTriggers() == QTableWidget.EditTrigger.NoEditTriggers
    # No note under this table: one empty line keeps it off the bottom edge.
    assert [label.text() for label in window.rtu_tab.note.findChildren(QLabel)] == [" ", ""]
    # Sorting is numeric (127,6 between 124 and 132), on demand.
    table.sortItems(6, Qt.SortOrder.AscendingOrder)
    cotas = [row[6] for row in texts(table) if row[6] != "-"]
    assert cotas == sorted(cotas, key=lambda text: float(text.replace(",", ".")))


def test_channel_table_keeps_ip_and_port_out_of_the_columns(window, qapp):
    table = window.channel_table
    headers = [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
    assert headers == [
        "UTR", "Logic", "Canal", "Canal alternativo", "Endereço no canal", "Protocolo", "Tipo do canal", "Baud",
    ]  # fmt: skip
    rows = texts(table)
    assert len(rows) == 66 and rows[0] == ["UTR501", "1", "1", "129", "1", "IEC 60870-5-101", "PCI", "19200"]
    # "*" on the IEC 104 UTRs, on screen only.
    assert [row[0] for row in rows if row[0].endswith("*")] == ["UTR506*", "UTR506-1*"]
    row = [row[0] for row in rows].index("UTR506*")
    assert table.item(row, 3).toolTip() == "IEC 104 (TCP): IP 172.31.93.14, porta 2404"
    assert table.item(0, 0).toolTip() == ""
    table.setCurrentCell(row, 0)
    table_copy.copy_value(table)
    assert qapp.clipboard().text() == "UTR506"
    table_copy.copy_rows(table)
    assert qapp.clipboard().text() == "UTR506\t6\t73\t201\t1\tIEC 60870-5-104\tTCP\t"
    menu = table_copy.context_menu(table, table.visualItemRect(table.item(row, 1)).center(), window.channel_menu_extra)
    assert list(actions_of(menu))[-1] == "Copiar IP e porta"
    actions_of(menu)["Copiar IP e porta"].trigger()
    assert qapp.clipboard().text() == "172.31.93.14:2404"
    plain = table_copy.context_menu(table, table.visualItemRect(table.item(0, 1)).center(), window.channel_menu_extra)
    assert "Copiar IP e porta" not in actions_of(plain)
    assert [label.text() for label in window.channel_tab.note.findChildren(QLabel)] == [
        "Fonte: database SCADA NMR5 (RANGER_SORTU + RANGER_SOPCP).",
        "Obs. UTR-506 e UTR-506-1 utilizam o protocolo IEC 60870-5-104 atualmente.",
    ]


def test_copy_table_copies_the_header_and_the_rows_on_screen(window, qapp):
    window.tabs.setCurrentIndex(2)
    window.rtu_tab.search.input.setText("gis")
    actions_of(menus_of(window)["Editar"])["Copiar tabela"].trigger()
    lines = qapp.clipboard().text().splitlines()
    assert lines[0] == "UTR\tSOM\tLogic\tLink\tLocalização\tUnidade\tCota [m]\tEixo"
    assert len(lines) > 2 and all("\tGIS\t" in line for line in lines[1:])
    edit = actions_of(menus_of(window)["Editar"])
    # Copiar: a focused text field copies its own text; else the selected cell; after Selecionar tudo, the table.
    window.rtu_table.setFocus()
    first = next(row for row in range(window.rtu_table.rowCount()) if not window.rtu_table.isRowHidden(row))
    window.rtu_table.setCurrentCell(first, 0)
    edit["Copiar"].trigger()
    assert qapp.clipboard().text() == window.rtu_table.item(first, 0).text() == lines[1].split("\t")[0]
    edit["Selecionar tudo"].trigger()
    edit["Copiar"].trigger()
    assert qapp.clipboard().text().splitlines() == lines
    field = window.rtu_tab.search.input
    field.setFocus()
    qapp.processEvents()
    if QApplication.focusWidget() is field:  # offscreen windows may not take the focus
        edit["Copiar"].trigger()
        assert qapp.clipboard().text() == "gis"


def test_only_the_utr_tab_has_a_search(window):
    rtu = window.rtu_tab.search
    for tab in (window.channel_tab, window.cable_tab):
        assert tab.search is None and not tab.findChildren(QLineEdit)
    assert not rtu.active.isVisibleTo(rtu)
    rtu.input.setText("forca")
    # Case and accents are ignored; only the table of the tab is filtered.
    assert rtu.active.isVisibleTo(rtu)
    shown = texts(window.rtu_table)
    assert 0 < len(shown) < 66 and all(row[4] == "Casa de Força" for row in shown)
    assert len(texts(window.channel_table)) == 66 and len(texts(window.cable_table)) == 42
    # "Ir" (or Enter) marks the matching cells of the rows on screen by their text color only (owner 23/11).
    table = window.rtu_table
    window.apply_theme("gruvbox")
    rtu.input.setText("U9A")
    rtu.go.click()
    found = table.found
    assert found and all("U9A" in item.text() for item in found) and not table.selectedItems()
    assert {item.foreground().color().name() for item in found} == {"#fabd2f"}
    assert all(item.background().style() == Qt.BrushStyle.NoBrush for item in found)
    # Copiar with no selected cell copies the marks, as the Rust app; a new theme recolors them.
    table.setFocus()
    table_copy.copy_selection(table)
    assert "U9A" in QApplication.clipboard().text()
    window.apply_theme("light")
    assert {item.foreground().color().name() for item in table.found} == {"#2563eb"}
    window.apply_theme("gruvbox")
    # Typing ends the marks; so does a click on a cell, and Limpar.
    rtu.input.setText("U9")
    assert not table.found and found[0].foreground().style() == Qt.BrushStyle.NoBrush
    rtu.go.click()
    assert table.found
    table.cellPressed.emit(0, 0)
    assert not table.found
    rtu.go.click()
    window.reset_all()
    assert rtu.input.text() == "" and len(texts(table)) == 66 and not table.selectedItems() and not table.found


def test_tables_select_one_cell_and_fields_copy_their_value(window, qapp):
    # One cell at a time, as the Rust app; Selecionar tudo still takes the whole table.
    table = window.rtu_table
    assert table.selectionMode() == QAbstractItemView.SelectionMode.SingleSelection
    table.selectAll()
    assert len(table.selectedItems()) == table.rowCount() * table.columnCount()
    table.setCurrentCell(1, 1)
    assert len(table.selectedItems()) == 1
    # Right click on a text field: only "Copiar valor" (the selection, or the whole text), as the Rust app.
    field = window.rtu_tab.search.input
    assert field.contextMenuPolicy() == Qt.ContextMenuPolicy.CustomContextMenu
    field.setText("forca")
    menus = []
    with patch.object(table_copy, "_show", lambda menu, _at: menus.append(menu)):
        field.customContextMenuRequested.emit(field.rect().center())
    assert list(actions_of(menus[0])) == ["Copiar valor"]
    actions_of(menus[0])["Copiar valor"].trigger()
    assert qapp.clipboard().text() == "forca"


def test_window_icon_has_the_small_and_the_big_drawings(qapp):
    icon = QIcon(str(SCADA_NMR5_tool.ICON_PATH))
    sizes = {(size.width(), size.height()) for size in icon.availableSizes()}
    assert {(16, 16), (24, 24), (32, 32), (256, 256)} <= sizes


def cable_rows(table):
    return [[cell.strip() for cell in row] for row in texts(table, hidden=True)]


def press_key(widget, key):
    widget.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))


def test_cable_table_shows_color_squares_and_the_group_rows_have_no_special_look(window):
    table = window.cable_table
    headers = [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
    assert headers == ["Cor", "P&B", "Par", "Fio", "Anilha", "Cor Anilha"]
    title = window.cable_tab.findChild(QLabel, "sectionTitle").text()
    assert title == "Código e Cores dos Cabos de UTRs (6006-DC-7199-E R1)"
    swatch = [isinstance(table.itemDelegateForColumn(c), SCADA_NMR5_tool.SwatchDelegate) for c in range(6)]
    assert swatch == [True, True, False, False, False, True]
    # Every color name of the data has its square.
    names = {row[c] for row in window.cable_rows for c in (0, 1, 5)} - {"-"}
    assert names <= set(SCADA_NMR5_tool.COLOR_SWATCH)
    group = table.findItems("Laranja", Qt.MatchFlag.MatchExactly)[0].row()
    plain = table.item(0, 0)
    for column in range(6):
        item = table.item(group, column)
        assert item.toolTip() == SCADA_NMR5_tool.CABLE_GROUP_TIPS[False] == "Abrir os 9 condutores do grupo"
        assert item.font() == plain.font() and item.background() == plain.background()
    # The hover text follows the state, as the Rust app.
    window.toggle_cable_group(group)
    assert table.item(group, 3).toolTip() == "Fechar o grupo"
    window.toggle_cable_group(group)
    assert table.item(group, 3).toolTip() == "Abrir os 9 condutores do grupo"

    def move_to(row):
        pos = QPointF(table.visualItemRect(table.item(row, 1)).center())
        none = Qt.MouseButton.NoButton
        table.mouseMoveEvent(QMouseEvent(QEvent.Type.MouseMove, pos, pos, none, none, Qt.KeyboardModifier.NoModifier))
        return table.viewport().cursor().shape()

    assert move_to(group) == Qt.CursorShape.PointingHandCursor
    assert move_to(0) == Qt.CursorShape.ArrowCursor


def test_cable_group_opens_and_closes_on_click_and_keys(window):
    table = window.cable_table
    closed, opened = SCADA_NMR5_tool.CABLE_GROUP_CLOSED.strip(), SCADA_NMR5_tool.CABLE_GROUP_OPEN.strip()
    assert table.rowCount() == 42
    before = cable_rows(table)
    # One arrow, on the number (Par cell); the first cell has no arrow.
    group_row = before.index(["-", "-", f"{closed} 33-36", "91-99", "I", "Violeta"])
    assert [row[2] for row in before[36:]] == [
        f"{closed} {pairs}" for pairs in ("17-20", "21-24", "25-28", "29-32", "33-36", "37-40")
    ]
    # A Rosa row is not a group.
    table.cellClicked.emit(0, 0)
    assert table.rowCount() == 42

    table.cellClicked.emit(group_row, 3)
    rows = cable_rows(table)
    assert table.rowCount() == 51
    assert rows[group_row] == ["-", "-", f"{opened} 33-36", "91-99", "I", "Violeta"]
    assert rows[group_row + 5] == ["Verde", "Preto", "35", "95", "I", "Violeta"]
    assert rows[group_row + 9] == ["Ciano", "-", "-", "99", "I", "Violeta"]
    # The conductor rows have the plain look of every other row.
    assert table.item(group_row + 5, 0).font() == table.item(0, 0).font()
    # A conductor row does nothing; Enter on the group row closes it, Space opens it again.
    table.cellClicked.emit(group_row + 1, 0)
    assert table.rowCount() == 51
    table.setCurrentCell(group_row, 0)
    press_key(table, Qt.Key.Key_Return)
    assert cable_rows(table) == before
    press_key(table, Qt.Key.Key_Space)
    assert table.rowCount() == 51
    # The copied value never carries the open/close mark.
    table.setCurrentCell(group_row, 2)
    assert table_copy.value_text(table) == "33-36"


@pytest.mark.parametrize("order", [Qt.SortOrder.AscendingOrder, Qt.SortOrder.DescendingOrder])
@pytest.mark.parametrize("column", [0, 2, 3, 5])
def test_open_cable_groups_stay_together_when_sorted(window, column, order):
    table = window.cable_table
    for wires in ("51-59", "91-99", "01-09"):
        table.cellClicked.emit(table.findItems(wires, Qt.MatchFlag.MatchExactly)[0].row(), 0)
    assert table.rowCount() == 42 + 27

    table.sortItems(column, order)

    rows = cable_rows(table)
    for wires, first in (("51-59", 51), ("91-99", 91), ("01-09", 1)):
        start = [row[3] for row in rows].index(wires)
        assert [row[3] for row in rows[start + 1 : start + 10]] == [f"{first + n:02d}" for n in range(9)]
    # Closing after a sort removes exactly the conductor rows.
    table.cellClicked.emit(table.findItems("91-99", Qt.MatchFlag.MatchExactly)[0].row(), 0)
    assert table.rowCount() == 42 + 18
    assert not table.findItems("95", Qt.MatchFlag.MatchExactly)


def test_columns_are_spaced_by_their_centers():
    # Room for all: equal widths.
    assert fit_widths([50, 60, 70], 300) == [100, 100, 100]
    # A column that needs more than its share keeps what it needs; the others split the rest.
    assert fit_widths([50, 200, 50, 50], 500) == [100, 200, 100, 100]
    assert fit_widths([300, 50, 260, 50], 800) == [300, 120, 260, 120]
    # Too narrow for every text: each column gives back in proportion.
    assert fit_widths([100, 300], 200) == [50, 150]


def test_columns_need_what_the_rust_app_gives_them():
    # 8 px per character and 28 px; a bold header counts 10% more characters and one more (main.rs column_widths).
    assert SCADA_NMR5_tool.column_needs(["Tipo", "S_F"], [["Analógico", ""], ["Pseudoponto", "10000"]]) == [116, 68]
    assert SCADA_NMR5_tool.column_needs(["Localização"], [["GIS"]]) == [13 * 8 + 28]
    # Color block: square, 8 px and 7.5 px per character of the longest color name of the column.
    assert SCADA_NMR5_tool.swatch_block(["Azul", "Vermelho", "-"]) == 10 + 8 + 8 * 7.5
    assert SCADA_NMR5_tool.swatch_block(["Preto", "Branco", "-"]) == 10 + 8 + 6 * 7.5


def test_table_columns_fill_the_table_and_no_text_is_cut(window, qapp):
    window.resize(1060, 760)
    window.show()
    for index, table in enumerate(window.tables):
        window.tabs.setCurrentIndex(index)
        qapp.processEvents()
        widths = [table.columnWidth(column) for column in range(table.columnCount())]
        # No scroll bar takes room (Rust app): the columns fill the table inside its 1 px border.
        assert sum(widths) == table.viewport().width() == table.width() - 2, index
        assert not table.verticalScrollBar().isVisible() and not table.horizontalScrollBar().isVisible(), index
        metrics = table.fontMetrics()
        for column, width in enumerate(widths):
            longest = max(metrics.horizontalAdvance(row[column]) for row in texts(table))
            assert longest + 2 * SCADA_NMR5_tool.CELL_PADDING <= width, (index, column)
        # Rows and header as high as in the Rust app (the ranges table is one font size smaller).
        row = SCADA_NMR5_tool.ROW_13 if index == 1 else SCADA_NMR5_tool.ROW_14
        assert table.horizontalHeader().height() == row and table.rowHeight(0) == row, index
    # Localização: the columns are spaced by their centers; only Localização needs more than its share.
    headers = SCADA_NMR5_tool.RTU_HEADERS
    need = SCADA_NMR5_tool.column_needs(headers, texts(window.rtu_table))
    widths = [window.rtu_table.columnWidth(column) for column in range(8)]
    expected = [int(w) for w in fit_widths(need, window.rtu_table.viewport().width())]
    assert widths[:-1] == expected[:-1] and widths[4] > widths[0] == widths[1] == widths[7] - (widths[7] - expected[7])
    # Without a scroll bar the wheel still scrolls the rows.
    bar = window.channel_table.verticalScrollBar()
    window.tabs.setCurrentIndex(3)
    qapp.processEvents()
    assert bar.maximum() > 0
    window.channel_table.scrollToBottom()
    assert bar.value() == bar.maximum()


def test_menu_bar_and_window_titles_follow_the_rust_app(window, qapp):
    window.show()
    qapp.processEvents()
    bar = window.menuBar()
    assert bar.height() == SCADA_NMR5_tool.MENU_BAR_H
    slots = [(bar.actionGeometry(action).x(), bar.actionGeometry(action).width()) for action in bar.actions()]
    # Every menu in an 80 px slot from x = 8 (Configurações, longer, takes what its name needs).
    assert [x for x, _ in slots[:4]] == [8, 88, 168, 248] and [w for _, w in slots[:3]] == [80, 80, 80]
    assert slots[3][1] >= 80 and slots[4] == (248 + slots[3][1], 80)
    # The theme button is a square (no round corners beyond the 2 px of the other squares).
    assert "border-radius: 2px" in window.theme_button.styleSheet()


def test_a_maximized_window_keeps_the_layout(window, qapp):
    window.resize(1900, 1100)
    window.show()
    qapp.processEvents()
    # As the Rust app: at most MAX_W wide with the 16 px margin, centered.
    assert window.tabs.width() == SCADA_NMR5_tool.MAX_W - 32
    left = window.tabs.mapTo(window, window.tabs.rect().topLeft()).x()
    assert abs(left - (window.width() - window.tabs.width()) / 2) <= 1
    # A normal window: 16 px on each side, not one more.
    window.resize(1060, 760)
    qapp.processEvents()
    assert window.tabs.mapTo(window, window.tabs.rect().topLeft()).x() == 16 and window.tabs.width() == 1060 - 32
    window.resize(1900, 1100)
    qapp.processEvents()
    window.tabs.setCurrentIndex(1)
    qapp.processEvents()
    assert window.digital_tab.height() == SCADA_NMR5_tool.MAX_TAB_H


def test_cell_kind_gives_the_column_alignment():
    kinds = {
        SCADA_NMR5_tool.EMPTY_CELL: ("", "-", "--", " "),
        SCADA_NMR5_tool.NUMBER_CELL: ("0", "-25", "127,6", "37.4981", "1e-05", "+5"),
        SCADA_NMR5_tool.CODE_CELL: ("0-2047", "10000-11023", "0x4ccc", "172.31.93.14"),
        SCADA_NMR5_tool.TEXT_CELL: ("UTR501", "A001R001", "C-D", "IEC 60870-5-101", "25%", "PNTNO = 2·d"),
    }
    for kind, cells in kinds.items():
        for cell in cells:
            assert SCADA_NMR5_tool.cell_kind(cell) == kind, cell


def test_no_old_name_database_date_or_unaccented_word_is_on_screen(window):
    window.analog_tab.show_chart()
    shown = [label.text() for label in window.findChildren(QLabel)]
    shown += [button.text() for button in window.findChildren(QPushButton)]
    shown += [field.placeholderText() for field in window.findChildren(QLineEdit)]
    shown += [action.text() for menu in window.findChildren(QMenu) for action in menu.actions()]
    for table in window.tables:
        shown += [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
        shown += [cell for row in texts(table) for cell in row]
    shown += [window.tabs.tabText(index) for index in range(window.tabs.count())]
    text = "\n".join(shown)
    for old in ("DB4", "2026-07-14", "BitByt", "PTNO ", "BITBYT ", "Raw Counts", "Range ", "Medido"):
        assert old not in text, old
    # Words that had no accent in the old screens.
    for word in ("Localizacao", "Forca", "Configuracoes", "calculos", "Grafico", "Codigo", "Endereco", "Conversao"):
        assert word not in text, word
    window.analog_tab.chart_window.close()


def test_display_warning_dialog_lines_copy_and_help(window, qapp):
    import display_mode

    warning = display_mode.preview_warning('PRETTY_NAME="Debian GNU/Linux 13 (trixie)"\nID=debian')
    SCADA_NMR5_tool.show_display_warning(window, warning)
    dialog = window.display_warning
    assert dialog.isVisible() and dialog.windowTitle() == "Modo de exibição - NMR5 RTU BitByte"
    lines = [label.text() for label in dialog.findChildren(QLabel)]
    assert lines[:3] == [
        "X11 indisponível; usando Wayland.",
        "Servidor X não definido (DISPLAY)",
        "Debian GNU/Linux 13 (trixie):",
    ]
    assert dialog.command.isReadOnly() and dialog.command.text() == "sudo apt install xwayland"
    buttons = {button.text(): button for button in dialog.findChildren(QPushButton)}
    assert list(buttons) == ["Copiar", "OK"]
    buttons["Copiar"].click()
    assert qapp.clipboard().text() == "sudo apt install xwayland"
    assert dialog.help_link.openExternalLinks()
    assert f'href="{display_mode.HELP_URL}">Ajuda</a>' in dialog.help_link.text()
    buttons["OK"].click()
    assert not dialog.isVisible()
