import os
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QKeyEvent, QShortcut
from PyQt6.QtWidgets import QAbstractItemView, QApplication, QDialog, QMessageBox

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
        ]
    window.channel_dialog.close()


def test_edit_menu_copies_from_the_last_table_used(window, qapp):
    clipboard = qapp.clipboard()
    before = clipboard.text()
    menus = {action.text(): action.menu() for action in window.menuBar().actions()}
    assert list(menus) == ["NMR5 RTU", "Editar", "Tabelas"]
    entries = {action.text(): action for action in menus["Editar"].actions()}
    assert list(entries) == ["Copiar valor", "Copiar linha", "Copiar linha com cabecalho"]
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

    window.reset_all()
    assert len(shown(window.table)) == 66
    assert len(shown(window.second_table)) == 42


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
