import os
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QAbstractItemView, QApplication, QMessageBox

import SCADA_NMR5_tool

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
def qapp():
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
    assert window.windowTitle() == f"NMR5 RTU BitByte (Python) {version}"
    lines = window.about_text().splitlines()
    assert lines[:2] == ["NMR5 RTU BitByte (Python)", f"Versao {version}"]
    assert "BitByte/PTNO" in lines[2]
    assert lines[3].startswith(f"Python {sys.version.split()[0]}, PyQt6 ")
    assert "Autor: Mauricio Menon" in lines
    assert "Codigo: https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python" in lines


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


def test_preset_resets_input_mode(window, warnings):
    panel = window.analog_panel
    panel.analog_input_mode.setCurrentText("HEX16")

    panel.preset_0_20.click()

    assert warnings == []
    assert panel.analog_input_mode.currentText() == "Medido"
    assert panel.analog_measured_result.text() == "10"
    assert panel.analog_raw_int.text() == "16383"


def test_pseudo_point_zero_is_shown_as_result(window, warnings):
    panel = window.sostat_panel

    panel.entry_input.setText("7000")
    panel.calcula_2()

    assert warnings == [("Atencao", "PseudoPoint retorna PTNO 0")]
    assert panel.entry_ptno_bitbyte_resultbox.text() == "0"


def test_rtu_table_note_names_the_full_protocols(window):
    text = window.rtu_note.text()
    assert "UTR506 e UTR506-1" in text
    assert "IEC 60870-5-104" in text
    assert "IEC 60870-5-101" in text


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
    cota = [float(text.replace(",", ".")) for text in cota_text]
    assert cota == sorted(cota, reverse=True)
    # Decimal comma is shown as written in the data, whatever the system locale.
    assert "127,6" in cota_text
    assert table.item(0, 0).text().startswith("UTR")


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
