import os
import re
import sys
from collections import Counter
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from PyQt6.QtCore import QEvent, QPointF, QRect, QSettings, Qt, QUrl
from PyQt6.QtGui import (
    QAction,
    QColor,
    QFontMetrics,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPalette,
    QShortcut,
    QTextDocument,
)
from PyQt6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QGroupBox,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStyle,
    QWidget,
)

import SCADA_NMR5_tool
import table_copy

RESULT_LABELS = (
    "analog_measured_result",
    "analog_current",
    "analog_bias",
    "analog_scale",
    "analog_raw_int",
    "analog_raw_hex",
    "analog_primary_hex",
    "analog_primary_int",
    "analog_status",
)


@pytest.fixture(scope="module")
def qapp(tmp_path_factory):
    # The saved theme goes to a test folder, never to the user's settings.
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path_factory.mktemp("settings")))
    return QApplication.instance() or QApplication([])


@pytest.fixture
def warnings(monkeypatch):
    # A real QMessageBox is modal and would block the test run.
    shown = []
    monkeypatch.setattr(
        QMessageBox, "warning", lambda _parent, title, text: shown.append((title, text))
    )
    monkeypatch.setattr(
        QMessageBox,
        "information",
        lambda _parent, title, text: shown.append((title, text)),
    )
    return shown


@pytest.fixture
def window(qapp, warnings):
    window = SCADA_NMR5_tool.App()
    yield window
    window.close()


def test_title_and_about_name_the_app_language_and_version(window):
    version = SCADA_NMR5_tool.APP_VERSION
    # Short title, same pattern in every app; the install name stays "NMR5 RTU BitByte (Python)".
    assert window.windowTitle() == f"NMR5 RTU BitByte {version} - Python"
    lines = window.about_text().splitlines()
    # Source run: no build file next to the module.
    assert lines[:3] == [
        "NMR5 RTU BitByte (Python)",
        f"Versao {version} - build dev",
        "Conversao BITBYT/PNTNO, calculadora analogica, UTRs e cabos do SCADA NMR5.",
    ]
    assert lines[3].startswith(f"Python {sys.version.split()[0]}, PyQt6 ")
    assert lines[4:] == [
        "Autor: Mauricio Menon",
        "Licenca: GPL v2 ou posterior",
        "GitHub: https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python",
        "GitLab: https://gitlab.com/mauricio.menon/nmr5_rtu_bitbyte_python",
    ]


def test_about_dialog_has_clickable_github_and_gitlab_links(window):
    window.show_about()
    shown = [window.about_dialog]
    assert shown[0].isVisible()

    label = shown[0].findChild(QLabel, "aboutText")
    assert label.openExternalLinks()
    assert label.textFormat() == Qt.TextFormat.RichText
    html = label.text()
    assert 'href="https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python"' in html
    assert 'href="https://gitlab.com/mauricio.menon/nmr5_rtu_bitbyte_python"' in html
    assert f"{SCADA_NMR5_tool.APP_VERSION} (build dev)" in html
    assert "<b>Licenca</b></td><td style=\"padding: 3px 0;\">GPL v2 ou posterior" in html
    assert shown[0].windowTitle() == "Sobre"
    shown[0].close()


def test_build_label_reads_the_file_written_by_the_build(tmp_path):
    info = tmp_path / "build_info.json"
    info.write_text('{"build": 57, "date": "2026-11-15"}', encoding="utf-8")
    assert SCADA_NMR5_tool.build_label(info) == "build 57 (2026-11-15)"
    for bad in ('{"build": "x", "date": "2026-11-15"}', '{"build": 3, "date": "15/11/2026"}', "{", "[]"):
        info.write_text(bad, encoding="utf-8")
        assert SCADA_NMR5_tool.build_label(info) == "build dev"
    assert SCADA_NMR5_tool.build_label(tmp_path / "missing.json") == "build dev"


def menus_of(window):
    return {action.text(): action.menu() for action in window.menuBar().actions()}


def test_menus_theme_in_settings_and_about_in_help(window):
    menus = menus_of(window)
    assert list(menus) == ["NMR5 RTU", "Editar", "Tabelas", "Configuracoes", "Ajuda"]
    assert [action.text() for action in menus["NMR5 RTU"].actions()] == ["Limpar filtros/calculos"]
    assert [action.text() for action in menus["Ajuda"].actions()] == ["Guia NMR5", "Sobre"]
    # Nothing duplicated: one "Guia NMR5" action in the whole window.
    assert [action.text() for action in window.findChildren(QAction)].count("Guia NMR5") == 1
    theme_menu = {action.text(): action.menu() for action in menus["Configuracoes"].actions()}["Tema"]
    themes = theme_menu.actions()
    assert [action.text() for action in themes] == ["Gruvbox", "Escuro", "Claro", "Cinza", "Azul", "Dracula"]
    assert [action.isChecked() for action in themes] == [True, False, False, False, False, False]


def test_guide_is_one_non_modal_window_and_the_main_window_stays_usable(window, qapp, warnings):
    window.show()
    guide_action = {action.text(): action for action in menus_of(window)["Ajuda"].actions()}["Guia NMR5"]
    guide_action.trigger()
    guide = window.guide_window
    assert guide.isVisible() and guide.isWindow() and guide.parent() is None
    assert guide.windowModality() == Qt.WindowModality.NonModal and QApplication.activeModalWidget() is None
    assert guide.windowTitle() == "Guia NMR5"
    assert guide.browser.isReadOnly()
    # The main window still works with the guide open.
    window.analog_panel.analog_measured.setText("12")
    window.analog_panel.analog_button.click()
    assert window.analog_panel.analog_measured_result.text() == "12"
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


def test_chosen_theme_comes_back_on_the_next_run(qapp, warnings):
    first = SCADA_NMR5_tool.App()
    first.theme_actions["dracula"].trigger()
    assert "#282a36" in first.styleSheet()
    first.close()

    second = SCADA_NMR5_tool.App()
    assert second.current_theme == "dracula"
    assert second.theme_actions["dracula"].isChecked()
    # An unknown saved value falls back to the default theme.
    second.settings.setValue("theme", "no-such-theme")
    second.close()
    third = SCADA_NMR5_tool.App()
    assert third.current_theme == "gruvbox"
    third.close()


def contrast_ratio(first, second):
    """WCAG contrast ratio of two QColors (1 to 21)."""

    def luminance(color):
        channels = [c / 255 for c in (color.red(), color.green(), color.blue())]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def test_calculator_fields_have_accessible_names(window):
    panel = window.analog_panel
    fields = (panel.analog_lim_inf, panel.analog_lim_sup, panel.analog_range_inf, panel.analog_range_sup)
    names = [field.accessibleName() for field in (*fields, panel.analog_measured)]
    assert names == ["Limite inferior", "Limite superior", "Range inf", "Range sup", "Valor"]


def test_analog_status_line_is_readable_in_every_theme(window, qapp):
    status = window.analog_panel.analog_status
    window.show()
    for theme in SCADA_NMR5_tool.AVAILABLE_THEMES:
        window.apply_theme(theme)
        for warning in (False, True):
            window.analog_panel.set_analog_status("12 mA | 50.0% range | 60.0% raw", warning)
            qapp.processEvents()
            text = status.palette().color(QPalette.ColorRole.WindowText)
            # Left padding of the label: the background as drawn on screen.
            background = status.grab().toImage().pixelColor(1, 1)
            ratio = contrast_ratio(text, background)
            assert ratio >= 4.5, (theme, warning, text.name(), background.name(), round(ratio, 2))


def test_results_are_selectable_and_enter_in_valor_calculates(window, warnings):
    selectable = Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard
    labels = [getattr(window.analog_panel, name) for name in RESULT_LABELS]
    labels.append(window.sostat_panel.entry_ptno_bitbyte_resultbox)
    assert all(label.textInteractionFlags() == selectable for label in labels)

    panel = window.analog_panel
    panel.analog_measured.setText("7,5")
    panel.analog_measured.returnPressed.emit()
    assert panel.analog_measured_result.text() == "7.5"


def test_calcular_with_valid_and_invalid_values(window, warnings):
    panel = window.analog_panel

    panel.analog_measured.setText(" 4,5 ")
    panel.analog_button.click()
    assert warnings == []
    assert panel.analog_measured_result.text() == "4.5"
    assert panel.analog_raw_hex.text() == "0x47ad"
    assert panel.analog_primary_int.text() == "INT16 18349"

    for bad in ("inf", "nan", "1e999", "9" * 400, "abc", ""):
        warnings.clear()
        panel.analog_measured.setText(bad)
        panel.analog_button.click()
        assert warnings == [("Erro", warnings[0][1])]
        assert warnings[0][1].startswith("Valor: valor ")
        for name in RESULT_LABELS:
            assert getattr(panel, name).text() == "--", name

    warnings.clear()
    panel.analog_measured.setText("5")
    panel.analog_button.click()
    assert warnings == []
    assert panel.analog_raw_int.text() == "19660"


def test_raw_modes_report_range_errors_in_ptbr(window, warnings):
    panel = window.analog_panel

    panel.analog_input_mode.setCurrentText("HEX16")
    panel.analog_measured.setText("-ffffff")
    panel.analog_button.click()
    panel.analog_input_mode.setCurrentText("INT16")
    panel.analog_measured.setText("40000")
    panel.analog_button.click()

    assert warnings == [
        ("Erro", "HEX16 deve estar entre 0x0000 e 0xffff."),
        ("Erro", "INT16 deve ser um inteiro entre -32768 e 32767."),
    ]


def test_value_outside_int16_shows_no_raw(window, warnings):
    panel = window.analog_panel

    panel.analog_measured.setText("100")
    panel.analog_button.click()

    assert warnings == []
    assert panel.analog_raw_hex.text() == "--"
    assert panel.analog_primary_hex.text() == "--"
    assert panel.analog_raw_int.text() == "--"
    assert panel.analog_primary_int.text() == "INT16 --"
    assert panel.analog_status.text().startswith("FORA ESCALA")
    assert panel.analog_status.objectName() == "analogStatusWarning"


def type_into(field, text):
    """What a user typing does: new text plus textEdited (setText alone does not emit it)."""
    field.setText(text)
    field.textEdited.emit(text)


def test_preset_changes_only_the_transducer(window, warnings):
    panel = window.analog_panel
    type_into(panel.analog_range_sup, "100")
    type_into(panel.analog_measured, "50")
    panel.analog_input_mode.setCurrentText("HEX16")

    panel.preset_0_20.click()

    assert warnings == []
    assert (panel.analog_lim_inf.text(), panel.analog_lim_sup.text()) == ("0", "20")
    assert (panel.analog_range_inf.text(), panel.analog_range_sup.text()) == ("0", "100")
    assert panel.analog_input_mode.currentText() == "HEX16"
    # The HEX16 typed for 4-20 mA is kept and read again with 0-20 mA.
    assert panel.analog_measured.text() == "0x4ccc"
    assert panel.analog_bias.text() == "0"
    assert panel.analog_scale.text() == "100"


def test_every_edit_recalculates_without_clearing_fields(window, warnings):
    panel = window.analog_panel
    type_into(panel.analog_range_sup, "100")
    assert (panel.analog_bias.text(), panel.analog_scale.text()) == ("-25", "100")
    type_into(panel.analog_measured, "50")
    assert panel.analog_raw_int.text() == "19660"

    # Half-typed number: the reason goes to the status line, no dialog, nothing typed is cleared.
    type_into(panel.analog_range_sup, "-")
    assert warnings == []
    assert panel.analog_status.text() == "Range sup: valor numerico invalido."
    assert panel.analog_status.objectName() == "analogStatusWarning"
    assert panel.analog_measured.text() == "50"
    type_into(panel.analog_range_sup, "80")
    assert (panel.analog_bias.text(), panel.analog_scale.text()) == ("-20", "80")
    assert panel.analog_measured.text() == "50"


def test_changing_entrada_converts_the_value_to_the_new_unit(window, warnings):
    panel = window.analog_panel
    type_into(panel.analog_range_sup, "80")
    type_into(panel.analog_measured, "40")

    panel.analog_input_mode.setCurrentText("mA")
    assert panel.analog_measured.text() == "12"
    panel.analog_input_mode.setCurrentText("INT16")
    assert panel.analog_measured.text() == "19660"
    panel.analog_input_mode.setCurrentText("HEX16")
    assert panel.analog_measured.text() == "0x4ccc"
    # INT16 19660 is 39.9994 (truncated count), the honest reading of the converted value.
    assert panel.analog_measured_result.text() == "39.9994"
    assert warnings == []


def test_bipolar_forces_minus_20_to_20_ma_and_gives_the_limits_back(window, warnings):
    panel = window.analog_panel
    type_into(panel.analog_range_inf, "-100")
    type_into(panel.analog_range_sup, "100")
    type_into(panel.analog_measured, "-50")

    panel.range_bipolar.setChecked(True)
    assert (panel.analog_lim_inf.text(), panel.analog_lim_sup.text()) == ("-20", "20")
    assert panel.analog_lim_inf.isReadOnly() and panel.analog_lim_sup.isReadOnly()
    # The range stays as typed (Range inf is the value at -20 mA) and is still editable.
    assert (panel.analog_range_inf.text(), panel.analog_range_sup.text()) == ("-100", "100")
    assert not panel.analog_range_inf.isReadOnly()
    assert (panel.analog_bias.text(), panel.analog_scale.text()) == ("0", "100")
    assert (panel.analog_current.text(), panel.analog_raw_int.text()) == ("-10", "-16384")
    assert panel.analog_raw_hex.text() == "0xc000"
    assert panel.analog_status.objectName() == "analogStatusOk"
    type_into(panel.analog_range_inf, "0")
    # BIAS is the value at 0 mA, the middle of the range.
    assert (panel.analog_bias.text(), panel.analog_scale.text()) == ("50", "100")

    # 0-20 mA keeps Bipolar; 4-20 mA has no bipolar form and goes back to Unipolar.
    panel.preset_0_20.click()
    assert panel.range_bipolar.isChecked()
    panel.preset_4_20.click()
    assert panel.range_unipolar.isChecked()
    assert (panel.analog_lim_inf.text(), panel.analog_lim_sup.text()) == ("4", "20")
    assert not panel.analog_lim_inf.isReadOnly()
    panel.range_bipolar.setChecked(True)
    panel.range_unipolar.setChecked(True)
    assert (panel.analog_lim_inf.text(), panel.analog_lim_sup.text()) == ("4", "20")
    assert warnings == []


def test_chosen_faixa_is_visible_in_every_theme(window, qapp):
    # The default radio mark vanished on the dark themes; the chosen one is now filled with the theme accent.
    panel = window.analog_panel
    window.show()
    panel.range_bipolar.setChecked(True)
    for theme in SCADA_NMR5_tool.AVAILABLE_THEMES:
        window.apply_theme(theme)
        qapp.processEvents()
        accent = QColor(SCADA_NMR5_tool.THEME_ACCENTS[theme][0])

        def has_accent(radio, accent=accent):
            image = radio.grab().toImage()
            return any(
                image.pixelColor(x, y) == accent for x in range(min(20, image.width())) for y in range(image.height())
            )

        assert has_accent(panel.range_bipolar), theme
        assert not has_accent(panel.range_unipolar), theme


def test_leaving_bipolar_after_0_20_preset_gives_0_20_ma(window, warnings):
    panel = window.analog_panel
    panel.range_bipolar.setChecked(True)
    panel.preset_0_20.click()
    panel.range_unipolar.setChecked(True)
    assert (panel.analog_lim_inf.text(), panel.analog_lim_sup.text()) == ("0", "20")
    assert warnings == []


def test_range_from_bias_scale_button_fills_the_range(window, warnings):
    panel = window.analog_panel
    panel.analog_db_bias.setText("-25")
    panel.analog_db_scale.setText("100")
    panel.inverse_button.click()
    assert (panel.analog_range_inf.text(), panel.analog_range_sup.text()) == ("0", "100")
    assert (panel.analog_bias.text(), panel.analog_scale.text()) == ("-25", "100")

    panel.preset_0_20.click()
    panel.inverse_button.click()
    assert (panel.analog_range_inf.text(), panel.analog_range_sup.text()) == ("-25", "100")
    assert warnings == []

    panel.range_bipolar.setChecked(True)
    panel.analog_db_bias.setText("40")
    panel.analog_db_scale.setText("80")
    panel.inverse_button.click()
    # Bipolar: min = 2 x BIAS - SCALE, max = SCALE.
    assert (panel.analog_range_inf.text(), panel.analog_range_sup.text()) == ("0", "80")
    assert (panel.analog_bias.text(), panel.analog_scale.text()) == ("40", "80")
    assert warnings == []

    # Other current limits: the inverse is not unique, so nothing is filled.
    panel.range_unipolar.setChecked(True)
    type_into(panel.analog_lim_inf, "2")
    panel.inverse_button.click()
    assert warnings == [
        ("Erro", "Inverso so com transdutor 0-20 mA ou 4-20 mA: com outros limites o range nao e unico")
    ]
    assert (panel.analog_range_inf.text(), panel.analog_range_sup.text()) == ("0", "80")


def test_chart_shows_the_five_point_table_and_follows_the_calculator(window, qapp, warnings):
    panel = window.analog_panel
    type_into(panel.analog_range_sup, "80")
    panel.chart_button.click()
    dialog = panel.chart_dialog
    assert dialog.isVisible()
    assert dialog.windowTitle() == "Grafico BIAS/SCALE"
    column = [dialog.table.item(row, 2).text() for row in range(5)]
    assert column == ["6553", "13106", "19660", "26213", "32767"]
    assert dialog.summary.text().startswith("BIAS -20  |  SCALE 80  |  Unipolar")
    assert not dialog.chart.grab().isNull()

    panel.range_bipolar.setChecked(True)
    qapp.processEvents()
    column = [dialog.table.item(row, 2).text() for row in range(5)]
    assert column == ["-32768", "-16384", "0", "16383", "32767"]
    assert [dialog.table.item(row, 0).text() for row in range(5)] == ["0", "20", "40", "60", "80"]
    assert dialog.summary.text().startswith("BIAS 40  |  SCALE 80  |  Bipolar, -20 a 20 mA")
    assert dialog.chart.marker is not None
    assert not dialog.chart.grab().isNull()

    type_into(panel.analog_range_sup, "x")
    assert dialog.summary.text() == "Sem grafico: Range sup: valor numerico invalido."
    assert not dialog.chart.grab().isNull()
    assert warnings == []
    dialog.close()


def converter_buttons(panel):
    return {button.text(): button for button in panel.findChildren(QPushButton)}


def test_pseudo_point_zero_is_shown_as_result(window, warnings):
    panel = window.sostat_panel

    panel.entry_input.setText("7000")
    converter_buttons(panel)["PNTNO → BITBYT"].click()

    assert warnings == [
        ("Aviso", "Faixa de pseudo ponto: BITBYT 0 nas UTRs padrao. SEMD1, SEMD3 e SEMD4 tem pontos reais aqui.")
    ]
    assert panel.result_label.text() == "BITBYT do PNTNO 7000"
    assert panel.entry_ptno_bitbyte_resultbox.text() == "0"


def test_converter_texts_are_the_canonical_ones(window, warnings):
    # TEXTOS_sostat.md (Web 0.3.0): names of the database and of the SDRM, one line of scope, exceptions in the "?".
    panel = window.sostat_panel
    assert panel.title() == "Conversao de Pontos SCADA"
    assert panel.scope_note.text() == "Regra do SDRM Secao 21. Para um ponto especifico, o banco e a referencia."
    exceptions = (
        "Excecoes: SEMD1, SEMD3, SEMD4, CAG60, UTRCLP, UTRs pseudo e 4WAY de CD01, ECCANDE e 765kV."
        " Ha pontos divergentes tambem em UTRs padrao (ex.: UTR670-1)."
    )
    assert (panel.scope_hint.text(), panel.scope_hint.accessibleName()) == ("?", "Excecoes")
    # A small "?" about one line of the note high, not a big round button.
    window.show()
    assert panel.scope_hint.height() <= panel.scope_note.fontMetrics().height() + 2  # 1 px border on each side
    assert panel.scope_hint.toolTip() == f"<p>{exceptions}</p>"
    assert panel.scope_hint.accessibleDescription() == exceptions
    assert panel.field_label.text() == "BITBYT (endereco IEC) ou PNTNO (ponto NM)"
    assert panel.entry_input.placeholderText() == ""
    buttons = converter_buttons(panel)
    assert list(buttons) == ["?", "BITBYT → PNTNO", "PNTNO → BITBYT", "Limpar"]
    assert buttons["BITBYT → PNTNO"].toolTip() == "Numero digitado = BITBYT (endereco IEC). Atalho: Enter"
    assert buttons["PNTNO → BITBYT"].toolTip() == "Numero digitado = PNTNO (ponto NM)"
    assert (panel.result_label.text(), panel.entry_ptno_bitbyte_resultbox.text()) == ("Resultado", "--")

    # A point of the database that the old rule refused (UTR509A, UTR618A); Enter is BITBYT -> PNTNO.
    panel.entry_input.setText(" 36086 ")
    panel.entry_input.returnPressed.emit()
    assert warnings == []
    assert (panel.result_label.text(), panel.entry_ptno_bitbyte_resultbox.text()) == ("PNTNO do BITBYT 36086", "5798")
    panel.entry_input.setText("5798")
    buttons["PNTNO → BITBYT"].click()
    assert (panel.result_label.text(), panel.entry_ptno_bitbyte_resultbox.text()) == ("BITBYT do PNTNO 5798", "36086")
    panel.entry_input.setText("100")
    buttons["BITBYT → PNTNO"].click()
    assert warnings == [("Resultado", "Faixa 0-2047: mesmo numero (analogico, SOANLG).")]
    panel.entry_input.setText("2")
    buttons["PNTNO → BITBYT"].click()
    assert warnings[-1] == ("Resultado", "Bloco 2WAY sem timestamp (Secao 21). Se for analogico (SOANLG): BITBYT = PNTNO.")
    assert panel.entry_ptno_bitbyte_resultbox.text() == "10001"
    panel.entry_input.setText("abc")
    buttons["PNTNO → BITBYT"].click()
    assert warnings[-1] == ("Erro", "Entrada invalida ou fora das faixas do SDRM.")
    assert (panel.result_label.text(), panel.entry_ptno_bitbyte_resultbox.text()) == ("Resultado", "--")
    panel.entry_input.setText("36086")
    buttons["BITBYT → PNTNO"].click()
    buttons["Limpar"].click()
    assert (panel.entry_input.text(), panel.result_label.text(), panel.entry_ptno_bitbyte_resultbox.text()) == (
        "",
        "Resultado",
        "--",
    )


def test_each_converter_button_exists_once_and_no_old_name_is_visible(window):
    window.show_about()
    window.show_channel_table()
    texts = [window.windowTitle()]
    for widget in window.findChildren(QWidget):
        texts += [widget.toolTip(), widget.accessibleName(), widget.accessibleDescription()]
        for getter in ("text", "title", "placeholderText", "windowTitle"):
            if hasattr(widget, getter):
                texts.append(getattr(widget, getter)())
    texts += [action.text() for action in window.findChildren(QAction)]
    buttons = [button.text() for button in window.findChildren(QPushButton)]
    for name in ("BITBYT → PNTNO", "PNTNO → BITBYT", "Limpar", "?"):
        assert buttons.count(name) == 1, name
    # The app name "NMR5 RTU BitByte" (and the repo NMR5_RTU_BitByte_Python) stays; PTNO and BitByte are gone.
    old = [text for text in texts if re.search(r"\bPTNO\b|BitByte", re.sub(r"NMR5[ _]RTU[ _]BitByte", "", text))]
    assert old == []
    # REGRA_VISUAL: the arrow on screen is U+2192, never "->".
    assert [text for text in texts if "->" in text] == []
    window.about_dialog.close()
    window.channel_dialog.close()


def test_converter_texts_are_readable_in_every_theme(window, qapp):
    panel = window.sostat_panel
    window.show()
    for theme in SCADA_NMR5_tool.AVAILABLE_THEMES:
        window.apply_theme(theme)
        qapp.processEvents()
        for label in (panel.scope_note, panel.field_label, panel.result_label, panel.entry_ptno_bitbyte_resultbox):
            text = label.palette().color(QPalette.ColorRole.WindowText)
            # Background = the most frequent pixel (a fixed pixel can fall on a glyph when the row is tight).
            image = label.grab().toImage()
            pixels = Counter(image.pixel(x, y) for x in range(image.width()) for y in range(image.height()))
            background = QColor.fromRgb(pixels.most_common(1)[0][0])
            ratio = contrast_ratio(text, background)
            assert ratio >= 4.5, (theme, label.text(), text.name(), background.name(), round(ratio, 2))


def test_rtu_table_note_is_the_owner_text(window):
    assert window.rtu_note.text() == (
        "Obs.: UTR506 e UTR506-1 utilizam o protocolo IEC 60870-5-104 (TCP); os valores de Link "
        "mantidos sao os do enlace anterior."
    )


def test_tables_are_read_only_and_sort_numerically(window):
    for table in (window.table, window.second_table):
        assert table.editTriggers() == QAbstractItemView.EditTrigger.NoEditTriggers

    table = window.table
    table.sortItems(2, Qt.SortOrder.AscendingOrder)
    logic = [int(table.item(row, 2).text()) for row in range(table.rowCount())]
    assert logic == sorted(logic)
    assert logic[:3] == [1, 2, 3]

    table.sortItems(6, Qt.SortOrder.DescendingOrder)
    cota_text = [table.item(row, 6).text() for row in range(table.rowCount())]
    # SEMD1/SEMD3 have no location ("-"): text sorts after the numbers, so first when descending.
    assert cota_text[:2] == ["-", "-"]
    cota = [float(text.replace(",", ".")) for text in cota_text[2:]]
    assert cota == sorted(cota, reverse=True)
    # Decimal comma is shown as written in the data, whatever the system locale.
    assert "127,6" in cota_text
    assert table.item(0, 0).text().startswith("SEMD")
    assert table.item(2, 0).text().startswith("UTR")


def test_search_selects_and_scrolls_to_first_match(window, monkeypatch):
    scrolled = []
    monkeypatch.setattr(
        window.table, "scrollToItem", lambda item: scrolled.append(item)
    )

    window.search_input.setText("  gis ")
    window.procurar_geral()

    selected = window.table.selectedItems()
    assert selected
    assert all("gis" in item.text().lower() for item in selected)
    assert len(scrolled) == 1
    assert scrolled[0].row() == min(item.row() for item in selected)

    window.search_input.setText("no such text")
    window.procurar_geral()
    assert window.table.selectedItems() == []
    assert len(scrolled) == 1


def test_main_table_shows_66_rtus(window):
    assert window.table.rowCount() == 66
    assert window.table.findItems("SEMD3", Qt.MatchFlag.MatchExactly)


def test_channel_table_opens_only_from_the_menu(window):
    assert window.channel_dialog is None
    assert not window.findChildren(QDialog)

    menus = {action.text(): action.menu() for action in window.menuBar().actions()}
    entries = {action.text(): action for action in menus["Tabelas"].actions()}
    entries["Canais e protocolos"].trigger()

    dialog = window.channel_dialog
    assert dialog.isVisible()
    assert dialog.windowTitle() == "Canais e protocolos das UTRs"
    table = window.channel_table
    assert table.rowCount() == 66
    assert table.editTriggers() == QAbstractItemView.EditTrigger.NoEditTriggers
    headers = [table.horizontalHeaderItem(col).text() for col in range(table.columnCount())]
    assert headers == [
        "UTR",
        "Logic",
        "Canal",
        "Canal alternativo",
        "Endereco no canal",
        "Protocolo",
        "Tipo do canal",
        "Baud",
        "IP",
        "Porta",
    ]
    row = table.findItems("UTR506", Qt.MatchFlag.MatchExactly)[0].row()
    assert [table.item(row, col).text() for col in (2, 5, 6, 8, 9)] == [
        "73",
        "IEC 60870-5-104",
        "TCP",
        "172.31.93.14",
        "2404",
    ]
    assert window.channel_note.text().startswith("Fonte: base SCADA NMR5 de 2026-07-14")

    # A second trigger shows the same window again.
    entries["Canais e protocolos"].trigger()
    assert window.channel_dialog is dialog
    dialog.close()


def assert_no_cut_column(table):
    """Every visible cell text fits its column, measured with the font the table really paints with."""
    # The 13px of style.qss, not the default font: the old bug measured before the stylesheet was applied.
    assert table.font().pixelSize() == 13
    metrics = QFontMetrics(table.font())
    # The item delegate keeps this margin on each side of the text; less room and Qt elides ("172.31...").
    margin = table.style().pixelMetric(QStyle.PixelMetric.PM_FocusFrameHMargin, None, table) + 1
    header = table.horizontalHeader()
    for column in range(table.columnCount()):
        texts = [table.item(row, column).text() for row in range(table.rowCount()) if not table.isRowHidden(row)]
        widest = max(metrics.horizontalAdvance(text) for text in texts)
        assert table.columnWidth(column) >= widest + 2 * margin, (column, texts[0])
        assert table.columnWidth(column) >= header.sectionSizeHint(column), column


def test_channel_window_shows_every_column_whole(window, qapp):
    window.show_channel_table()
    qapp.processEvents()
    table = window.channel_table
    assert_no_cut_column(table)
    assert table.horizontalHeaderItem(8).text() == "IP"
    # The window is as wide as all columns need, or as wide as the screen allows.
    dialog = window.channel_dialog
    limit = dialog.screen().availableGeometry().width() - (dialog.frameGeometry().width() - dialog.width())
    header = table.horizontalHeader()
    if dialog.width() < limit:
        assert header.sectionViewportPosition(9) + header.sectionSize(9) <= table.viewport().width()
    else:
        assert dialog.width() >= 980
    window.channel_dialog.close()


class FakeWindow:
    """Just what widen_window uses: a 1000x600 px window at (x, y), with a 640 px high frame, on a 1600x1000 px
    screen."""

    def __init__(self, x, y=0):
        self.size, self.left, self.top = 1000, x, y

    def width(self):
        return self.size

    def height(self):
        return 600

    def x(self):
        return self.left

    def y(self):
        return self.top

    def frameGeometry(self):
        return QRect(self.left, self.top, self.size + 16, 640)

    def screen(self):
        return self

    def availableGeometry(self):
        return QRect(0, 0, 1600, 1000)

    def resize(self, width, _height):
        self.size = width

    def move(self, x, y):
        self.left, self.top = x, y


@pytest.mark.parametrize(
    ("x", "extra", "width", "left"),
    [
        (0, 0, 1000, 0),
        (0, -50, 1000, 0),
        (0, 300, 1300, 0),
        # Wider than the screen allows: screen width minus the frame.
        (0, 900, 1584, 0),
        # It fits, but would end past the right edge: moved left just enough.
        (500, 300, 1300, 284),
        (500, 900, 1584, 0),
    ],
)
def test_widen_window_stays_inside_the_screen(x, extra, width, left):
    window = FakeWindow(x)
    SCADA_NMR5_tool.widen_window(window, extra)
    assert (window.width(), window.x()) == (width, left)
    assert window.frameGeometry().right() <= window.availableGeometry().right()


def test_widen_window_moves_a_window_that_ends_below_the_screen_up():
    window = FakeWindow(100, 500)
    SCADA_NMR5_tool.widen_window(window, 0)
    # The 640 px frame now ends on the last row of the 1000 px screen; x does not change.
    assert (window.x(), window.y()) == (100, 360)


def test_main_window_fits_a_small_screen_and_the_calculator_scrolls(window, qapp):
    # The offscreen screen (800x800) is shorter than the calculator column needs, like a laptop at 125-150%.
    window.show()
    window.fit_to_tables()
    qapp.processEvents()
    available = window.screen().availableGeometry()
    assert available.contains(window.frameGeometry()), (window.frameGeometry(), available)
    assert window.minimumWidth() <= available.width()
    assert window.minimumHeight() <= available.height()
    scroll = window.findChild(QScrollArea, "calcScroll")
    bar = scroll.verticalScrollBar()
    assert bar.isVisible() and bar.maximum() > 0
    # Scrolled to the end, the last line of the calculator is in view.
    bar.setValue(bar.maximum())
    qapp.processEvents()
    status = window.analog_panel.analog_status
    bottom = status.mapTo(scroll.viewport(), status.rect().bottomLeft())
    assert 0 <= bottom.y() < scroll.viewport().height()


def test_main_tables_fit_their_content_even_with_open_groups(window, qapp):
    window.show()
    window.fit_to_tables()
    qapp.processEvents()
    assert_no_cut_column(window.table)
    # The room is split as the columns need it (the offscreen screen is too small to test the widening).
    layout = window.tables_body_layout
    widths = [SCADA_NMR5_tool.table_width(table) for table in (window.table, window.second_table)]
    assert [layout.stretch(0), layout.stretch(1)] == widths
    cables = window.second_table
    for wires in ("51-59", "01-09"):
        cables.cellClicked.emit(cables.findItems(wires, Qt.MatchFlag.MatchExactly)[0].row(), 0)
    qapp.processEvents()
    assert_no_cut_column(cables)
    # Every theme keeps the same font size, so the widths stay right after a theme change.
    window.theme_actions["light"].trigger()
    qapp.processEvents()
    assert_no_cut_column(window.table)
    window.theme_actions["gruvbox"].trigger()


def test_channel_window_has_an_edit_menu_with_select_all(window, qapp):
    window.show_channel_table()
    bar = window.channel_dialog.layout().menuBar()
    menus = {action.text(): action.menu() for action in bar.actions()}
    entries = {action.text(): action for action in menus["Editar"].actions()}
    assert list(entries) == ["Copiar valor", "Copiar linha", "Copiar linha com cabecalho", "", "Selecionar tudo"]
    table = window.channel_table
    entries["Selecionar tudo"].trigger()
    assert len(table.selectedItems()) == 66 * 10
    clipboard = qapp.clipboard()
    before = clipboard.text()
    table.clearSelection()
    row = table.findItems("UTR506", Qt.MatchFlag.MatchExactly)[0].row()
    table.setCurrentCell(row, 8)
    entries["Copiar valor"].trigger()
    assert clipboard.text() == "172.31.93.14"
    clipboard.setText(before)
    window.channel_dialog.close()


def test_cable_group_rows_show_a_hand_pointer_and_a_tooltip(window):
    table = window.second_table
    group_row = table.findItems("Laranja", Qt.MatchFlag.MatchExactly)[0].row()
    assert table.item(group_row, 1).toolTip() == SCADA_NMR5_tool.CABLE_GROUP_TOOLTIP

    def move_to(row):
        pos = QPointF(table.visualItemRect(table.item(row, 1)).center())
        table.mouseMoveEvent(
            QMouseEvent(
                QEvent.Type.MouseMove, pos, pos, Qt.MouseButton.NoButton, Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
            )
        )
        return table.viewport().cursor().shape()

    group = table.findItems("91-99", Qt.MatchFlag.MatchExactly)[0].row()
    assert move_to(group) == Qt.CursorShape.PointingHandCursor
    assert move_to(0) == Qt.CursorShape.ArrowCursor


def press_key(widget, key):
    widget.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))


def cable_rows(table):
    return [
        [table.item(row, col).text().strip() for col in range(table.columnCount())]
        for row in range(table.rowCount())
    ]


def test_cable_group_opens_and_closes_on_click_and_keys(window):
    table = window.second_table
    closed, opened = SCADA_NMR5_tool.CABLE_GROUP_CLOSED, SCADA_NMR5_tool.CABLE_GROUP_OPEN
    assert table.rowCount() == 42
    before = cable_rows(table)
    # One arrow, on the number (Par cell); the first cell has no arrow.
    group_row = before.index(["-", "-", f"{closed}33-36", "91-99", "I", "Violeta"])
    assert [row[2] for row in before[36:]] == [
        f"{closed}{pairs}" for pairs in ("17-20", "21-24", "25-28", "29-32", "33-36", "37-40")
    ]

    # A Rosa row is not a group.
    table.cellClicked.emit(0, 0)
    assert table.rowCount() == 42

    table.cellClicked.emit(group_row, 3)
    rows = cable_rows(table)
    assert table.rowCount() == 51
    assert rows[group_row] == ["-", "-", f"{opened}33-36", "91-99", "I", "Violeta"]
    assert rows[group_row + 5] == ["Verde", "Preto", "35", "95", "I", "Violeta"]
    assert rows[group_row + 9] == ["Ciano", "-", "-", "99", "I", "Violeta"]
    assert rows[group_row + 10][2:4] == [f"{closed}37-40", "01-09"]

    # Group 37-40: a click on the number itself opens it.
    last = group_row + 10
    table.cellClicked.emit(last, 2)
    rows = cable_rows(table)
    assert rows[last][2] == f"{opened}37-40"
    assert rows[last + 1] == ["Azul", "Preto", "37", "01", "II", "Violeta"]
    assert rows[last + 9] == ["Ciano", "-", "-", "09", "II", "Violeta"]
    # The search still finds the group by its number.
    window.search_input.setText("37-40")
    window.procurar_geral()
    assert table.item(last, 2).isSelected()
    table.clearSelection()
    table.cellClicked.emit(last, 2)
    assert cable_rows(table)[last][2] == f"{closed}37-40"

    # A conductor row does nothing; Enter on the group row closes it, Space opens it again.
    table.cellClicked.emit(group_row + 1, 0)
    assert table.rowCount() == 51
    table.setFocus()
    table.setCurrentCell(group_row, 0)
    press_key(table, Qt.Key.Key_Return)
    assert cable_rows(table) == before
    press_key(table, Qt.Key.Key_Space)
    assert table.rowCount() == 51


@pytest.mark.parametrize("order", [Qt.SortOrder.AscendingOrder, Qt.SortOrder.DescendingOrder])
@pytest.mark.parametrize("column", range(6))
def test_open_cable_groups_stay_together_when_sorted(window, column, order):
    table = window.second_table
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


def shown(table):
    return [
        [table.item(row, col).text().strip() for col in range(table.columnCount())]
        for row in range(table.rowCount())
        if not table.isRowHidden(row)
    ]


def test_every_table_has_the_copy_menu_and_shortcuts(window):
    window.show_channel_table()
    for table in (window.table, window.second_table, window.channel_table):
        assert table.contextMenuPolicy() == Qt.ContextMenuPolicy.CustomContextMenu
        keys = sorted(shortcut.key().toString() for shortcut in table.findChildren(QShortcut))
        assert keys == ["Ctrl+C", "Ctrl+Shift+C"]
        menu = table_copy.context_menu(table, table.visualItemRect(table.item(0, 0)).center())
        assert [action.text() for action in menu.actions()] == [
            "Copiar valor",
            "Copiar linha",
            "Copiar linha com cabecalho",
            "",
            "Selecionar tudo",
        ]
    window.channel_dialog.close()


def test_edit_menu_copies_from_the_last_table_used(window, qapp):
    clipboard = qapp.clipboard()
    before = clipboard.text()
    menus = menus_of(window)
    entries = {action.text(): action for action in menus["Editar"].actions()}
    assert list(entries) == ["Copiar valor", "Copiar linha", "Copiar linha com cabecalho", "", "Selecionar tudo"]
    # A window-wide Ctrl+C would stop the text fields from copying.
    assert all(action.shortcut().isEmpty() for action in entries.values())

    table = window.table
    row = table.findItems("UTR506", Qt.MatchFlag.MatchExactly)[0].row()
    table.setCurrentCell(row, 3)
    entries["Copiar valor"].trigger()
    assert clipboard.text() == table.item(row, 3).text()
    entries["Copiar linha com cabecalho"].trigger()
    header, line = clipboard.text().split("\n")
    assert header == "UTR\tSOM\tLogic\tLink\tLocalizacao\tUnidade\tCota [m]\tEixo"
    assert line.split("\t") == [table.item(row, col).text() for col in range(8)]

    # Cable table: the open/closed mark and the indent of a conductor row are not copied.
    cables = window.second_table
    group = cables.findItems("91-99", Qt.MatchFlag.MatchExactly)[0].row()
    cables.cellClicked.emit(group, 0)
    cables.setCurrentCell(group, 2)
    entries["Copiar valor"].trigger()
    assert clipboard.text() == "33-36"
    cables.item(group + 5, 0).setSelected(True)
    entries["Copiar linha"].trigger()
    assert clipboard.text() == "-\t-\t33-36\t91-99\tI\tVioleta\nVerde\tPreto\t35\t95\tI\tVioleta"
    clipboard.setText(before)


def test_search_field_filters_both_tables_on_every_column(window):
    window.search_input.setText("  GIS ")
    rows = shown(window.table)
    assert 0 < len(rows) < 66
    assert all(any("gis" in cell.lower() for cell in row) for row in rows)
    assert shown(window.second_table) == []

    # The filter follows the rows when the table is sorted.
    window.table.sortItems(2, Qt.SortOrder.DescendingOrder)
    assert sorted(shown(window.table)) == sorted(rows)

    # Last column of each table.
    window.search_input.setText("violeta")
    assert shown(window.table) == []
    assert len(shown(window.second_table)) == 2

    # Accents do not matter: "Força" finds "Casa de Forca".
    window.search_input.setText("Força")
    assert shown(window.table) and all("Casa de Forca" in row for row in shown(window.table))
    assert not window.filter_label.isHidden()

    window.reset_all()
    assert len(shown(window.table)) == 66
    assert len(shown(window.second_table)) == 42
    assert window.filter_label.isHidden()


def test_search_finds_a_closed_cable_group_by_its_conductors(window):
    table = window.second_table
    closed, opened = SCADA_NMR5_tool.CABLE_GROUP_CLOSED, SCADA_NMR5_tool.CABLE_GROUP_OPEN
    # Wire 95 exists only inside the closed group 91-99.
    window.search_input.setText("95")
    assert shown(table) == [["-", "-", f"{closed}33-36", "91-99", "I", "Violeta"]]

    # Opening the group with the filter on shows only the matching conductor.
    row = table.findItems("91-99", Qt.MatchFlag.MatchExactly)[0].row()
    table.cellClicked.emit(row, 0)
    assert table.rowCount() == 51
    assert shown(table) == [
        ["-", "-", f"{opened}33-36", "91-99", "I", "Violeta"],
        ["Verde", "Preto", "35", "95", "I", "Violeta"],
    ]

    window.search_input.clear()
    assert len(shown(table)) == 51


def test_channel_window_has_its_own_search_field(window):
    window.show_channel_table()
    table, search = window.channel_table, window.channel_search
    assert search.placeholderText() == "Pesquisar"

    search.setText("60870-5-104")
    rows = shown(table)
    assert sorted(row[0] for row in rows) == ["UTR506", "UTR506-1"]
    table.sortItems(0, Qt.SortOrder.DescendingOrder)
    assert [row[0] for row in shown(table)] == ["UTR506-1", "UTR506"]

    # IP column; the main field does not touch this window.
    search.setText("172.31.93.14")
    assert [row[0] for row in shown(table)] == ["UTR506"]
    window.search_input.setText("no such text")
    assert len(shown(table)) == 1

    search.clear()
    assert len(shown(table)) == 66
    window.channel_dialog.close()


def test_one_font_size_in_every_theme(window, qapp):
    # Converter, calculator (labels, radios, fields, buttons, section titles) and tables: the 13 px of style.qss.
    # (Whether a label fits depends on the system font: checked on the Windows captures, not offscreen.)
    window.show()
    kinds = (QLabel, QAbstractButton, QLineEdit, QComboBox, QGroupBox, QHeaderView)
    for theme in SCADA_NMR5_tool.AVAILABLE_THEMES:
        window.apply_theme(theme)
        qapp.processEvents()
        assert {w.font().pixelSize() for w in window.findChildren(kinds) if w.isVisible()} == {13}, theme


def test_no_instruction_sentence_on_the_main_window(window):
    # Labels and data only; how-to text lives in the Guia NMR5 and in tooltips.
    texts = [label.text() for label in window.findChildren(QLabel)]
    for word in ("clique", "confira", "verifique", "lembre", "atencao", "qualquer campo", "Enter/Espaco"):
        assert not [text for text in texts if word.lower() in text.lower()], word
    assert "Conversao Raw Counts - Bias/Scale" in [box.title() for box in window.findChildren(QGroupBox)]
    assert [label.text() for label in window.findChildren(QLabel)].count("Localizacao das UTRs") == 0


def test_display_warning_dialog_lines_copy_and_help(window, qapp):
    import display_mode

    warning = display_mode.preview_warning('PRETTY_NAME="Debian GNU/Linux 13 (trixie)"\nID=debian')
    SCADA_NMR5_tool.show_display_warning(window, warning)
    dialog = window.display_warning
    assert dialog.isVisible() and dialog.windowTitle().startswith("Modo de exibicao")
    texts = [label.text() for label in dialog.findChildren(QLabel)]
    assert texts[:3] == [
        "X11 indisponivel; usando Wayland.",
        "Servidor X nao definido (DISPLAY)",
        "Debian GNU/Linux 13 (trixie):",
    ]
    assert dialog.command.isReadOnly() and dialog.command.text() == "sudo apt install xwayland"
    buttons = {button.text(): button for button in dialog.findChildren(QPushButton)}
    assert list(buttons) == ["Copiar", "OK"]
    buttons["Copiar"].click()
    assert qapp.clipboard().text() == "sudo apt install xwayland"
    assert dialog.help_link.openExternalLinks()
    assert dialog.help_link.text() == f'<a href="{display_mode.HELP_URL}">Ajuda</a>'
    buttons["OK"].click()
    assert not dialog.isVisible()


def test_cell_kind_gives_the_column_alignment():
    kinds = {
        "6553": SCADA_NMR5_tool.NUMBER_CELL,
        "-0.00152593": SCADA_NMR5_tool.NUMBER_CELL,
        "1.23457e+06": SCADA_NMR5_tool.NUMBER_CELL,
        "127,6": SCADA_NMR5_tool.NUMBER_CELL,
        "0x4ccc": SCADA_NMR5_tool.CODE_CELL,
        "0-2047": SCADA_NMR5_tool.CODE_CELL,
        "17-20": SCADA_NMR5_tool.CODE_CELL,
        "10.0.0.1": SCADA_NMR5_tool.CODE_CELL,
        "--": SCADA_NMR5_tool.EMPTY_CELL,
        "-": SCADA_NMR5_tool.EMPTY_CELL,
        "": SCADA_NMR5_tool.EMPTY_CELL,
        "UTR501": SCADA_NMR5_tool.TEXT_CELL,
        "C-D": SCADA_NMR5_tool.TEXT_CELL,
        "II": SCADA_NMR5_tool.TEXT_CELL,
        "inf": SCADA_NMR5_tool.TEXT_CELL,
    }
    assert {text: SCADA_NMR5_tool.cell_kind(text) for text in kinds} == kinds


def test_tables_align_numbers_right_codes_center_text_left(window, qapp, warnings):
    left, center, right = (
        flag | Qt.AlignmentFlag.AlignVCenter
        for flag in (Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignHCenter, Qt.AlignmentFlag.AlignRight)
    )

    def columns(table):
        aligned = []
        for column in range(table.columnCount()):
            header = table.horizontalHeaderItem(column).textAlignment()
            cells = {table.item(row, column).textAlignment() for row in range(table.rowCount())}
            assert cells == {header}, table.horizontalHeaderItem(column).text()
            aligned.append(Qt.AlignmentFlag(header))
        return aligned

    # UTR, SOM, Logic, Link, Localizacao, Unidade, Cota [m], Eixo
    assert columns(window.table) == [left, left, right, right, left, left, right, left]
    # Cor, P&B, Par (ranges in the group rows), Fio (ranges), Anilha, Cor an.
    assert columns(window.second_table) == [left, left, center, center, left, left]
    window.toggle_cable_group(next(r for r in range(window.second_table.rowCount()) if window.second_table.item(r, 2).text().startswith("▸")))
    columns(window.second_table)
    window.analog_panel.chart_button.click()
    # Engenharia, mA, INT16, HEX16, SCADA le
    assert columns(window.analog_panel.chart_dialog.table) == [right, right, right, center, right]
    window.analog_panel.chart_dialog.close()
