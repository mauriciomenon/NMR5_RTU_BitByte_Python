import os
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QShortcut
from PyQt6.QtWidgets import QApplication, QTableWidget, QTableWidgetItem

import table_copy

HEADERS = ["UTR", "Local", "Cota [m]"]
ROWS = [
    ["UTR101", "Casa de Forca", "108"],
    ["UTR202", "GIS\t500 kV", "127,6"],
    ["SEMD1", "linha 1\r\nlinha 2", "-"],
]


def test_clean_cell_replaces_tab_and_line_breaks_and_drops_group_marks():
    assert table_copy.clean_cell("  a\tb ") == "a b"
    assert table_copy.clean_cell("linha 1\r\nlinha 2\n") == "linha 1 linha 2"
    assert table_copy.clean_cell("▸ 37-40") == "37-40"
    assert table_copy.clean_cell("▾ 37-40") == "37-40"
    assert table_copy.clean_cell("   Verde") == "Verde"
    assert table_copy.clean_cell("") == ""


def test_rows_to_text_uses_tab_between_cells_and_one_line_per_row():
    assert table_copy.rows_to_text([ROWS[0]]) == "UTR101\tCasa de Forca\t108"
    assert table_copy.rows_to_text(ROWS[:2], HEADERS) == (
        "UTR\tLocal\tCota [m]\nUTR101\tCasa de Forca\t108\nUTR202\tGIS 500 kV\t127,6"
    )
    # A TAB or line break inside a value never adds a column or a row.
    text = table_copy.rows_to_text(ROWS)
    assert [line.count("\t") for line in text.split("\n")] == [2, 2, 2]
    # Empty cells keep their column.
    assert table_copy.rows_to_text([["a", "", "c"]]) == "a\t\tc"
    assert table_copy.rows_to_text([]) == ""


def test_row_matches_any_cell_ignoring_case():
    assert table_copy.row_matches(ROWS[0], "")
    assert table_copy.row_matches(ROWS[0], "forca")
    assert table_copy.row_matches(ROWS[1], "127,6")
    assert not table_copy.row_matches(ROWS[0], "gis")


def test_search_ignores_accents_both_ways():
    assert table_copy.fold("Força Ação") == "forca acao"
    # Typed with accent, data without; and data with accent, typed without.
    assert table_copy.row_matches(ROWS[0], table_copy.fold("FORÇA"))
    assert table_copy.row_matches(["Usina Itaipú"], table_copy.fold("itaipu"))
    assert not table_copy.row_matches(ROWS[0], table_copy.fold("forte"))


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def table(qapp):
    table = QTableWidget(len(ROWS), len(HEADERS))
    table.setHorizontalHeaderLabels(HEADERS)
    for row, cells in enumerate(ROWS):
        for column, text in enumerate(cells):
            table.setItem(row, column, QTableWidgetItem(text))
    table_copy.install(table)
    clipboard = qapp.clipboard()
    before = clipboard.text()
    clipboard.setText("untouched")
    yield table
    clipboard.setText(before)
    table.deleteLater()


def test_copy_value_copies_the_current_cell_or_the_selected_cells(table, qapp):
    table_copy.copy_value(table)
    assert qapp.clipboard().text() == "untouched"

    table.setCurrentCell(1, 1)
    table_copy.copy_value(table)
    assert qapp.clipboard().text() == "GIS 500 kV"

    table.clearSelection()
    for row, column in ((2, 0), (0, 2), (0, 0)):
        table.item(row, column).setSelected(True)
    assert table_copy.value_text(table) == "UTR101\t108\nSEMD1"


def test_copy_rows_copies_every_selected_row(table, qapp):
    table.setCurrentCell(0, 2)
    table_copy.copy_rows(table)
    assert qapp.clipboard().text() == "UTR101\tCasa de Forca\t108"

    table.item(2, 1).setSelected(True)
    table_copy.copy_rows(table)
    assert qapp.clipboard().text() == "UTR101\tCasa de Forca\t108\nSEMD1\tlinha 1 linha 2\t-"


def test_copy_selection_is_the_cells_or_the_whole_table_after_select_all(table, qapp):
    table.setCurrentCell(1, 2)
    table_copy.copy_selection(table)
    assert qapp.clipboard().text() == "127,6"
    table.selectAll()
    table_copy.copy_selection(table)
    assert qapp.clipboard().text().split("\n") == [
        "UTR\tLocal\tCota [m]",
        "UTR101\tCasa de Forca\t108",
        "UTR202\tGIS 500 kV\t127,6",
        "SEMD1\tlinha 1 linha 2\t-",
    ]


def test_filter_hides_rows_and_hidden_rows_are_not_copied(table):
    table.selectAll()
    table_copy.filter_rows(table, "  UTR ")
    assert [table.isRowHidden(row) for row in range(3)] == [False, False, True]
    assert table_copy.rows_text(table).split("\n") == [
        "UTR101\tCasa de Forca\t108",
        "UTR202\tGIS 500 kV\t127,6",
    ]

    # Text that is not on screen (conductors of a closed cable group) can keep a row.
    table_copy.filter_rows(table, "verde", lambda row: ["Verde"] if row == 2 else [])
    assert [table.isRowHidden(row) for row in range(3)] == [True, True, False]

    table_copy.filter_rows(table, "")
    assert not any(table.isRowHidden(row) for row in range(3))


def test_right_click_menus_are_the_ones_of_the_rust_app(table, qapp):
    assert table.contextMenuPolicy() == Qt.ContextMenuPolicy.CustomContextMenu
    assert table.horizontalHeader().contextMenuPolicy() == Qt.ContextMenuPolicy.CustomContextMenu
    # No shortcut of its own: Ctrl+C and the other keys belong to the window's Editar menu.
    assert not table.findChildren(QShortcut)

    # Right click on a cell: only that cell is selected and the menu copies it, its row or the table.
    table.selectAll()
    pos = table.visualItemRect(table.item(1, 2)).center()
    menu = table_copy.context_menu(table, pos)
    actions = {action.text(): action for action in menu.actions()}
    assert list(actions) == ["Copiar valor", "Copiar linha", "Copiar tabela"]
    assert [item.text() for item in table.selectedItems()] == ["127,6"]
    actions["Copiar valor"].trigger()
    assert qapp.clipboard().text() == "127,6"
    actions["Copiar linha"].trigger()
    assert qapp.clipboard().text() == "UTR202\tGIS 500 kV\t127,6"
    actions["Copiar tabela"].trigger()
    assert qapp.clipboard().text().splitlines()[:2] == ["UTR\tLocal\tCota [m]", "UTR101\tCasa de Forca\t108"]
    assert len(qapp.clipboard().text().splitlines()) == 4
    # An extra entry for the cell under the mouse (the channel table's "Copiar IP e porta").
    seen = []
    table_copy.context_menu(table, pos, lambda menu, item: seen.append((menu.actions()[-1].text(), item.text())))
    assert seen == [("Copiar tabela", "127,6")]

    # Right click on the header.
    header = {action.text(): action for action in table_copy.header_menu(table).actions()}
    assert list(header) == ["Copiar cabeçalho", "Copiar tabela"]
    header["Copiar cabeçalho"].trigger()
    assert qapp.clipboard().text() == "UTR\tLocal\tCota [m]"

    # Double click on a cell copies its value.
    table.clearSelection()
    table.setCurrentCell(2, 0)
    table.itemDoubleClicked.emit(table.item(2, 0))
    assert qapp.clipboard().text() == "SEMD1"
