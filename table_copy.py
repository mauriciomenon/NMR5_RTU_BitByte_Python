"""Copy value / row / table, shared by every table of the app (SCADA_NMR5_tool.DataTable). What is copied is the
clean data of the rows on screen (DataTable.shown), as the Rust app's table_data: never a mark of the screen."""

import os
import re
from functools import partial

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMenu

# Entries of the right-click menus and of Editar, as the Rust app ("Copiar" is also the button of the Linux notice).
COPY = "Copiar"
COPY_VALUE = "Copiar valor"
COPY_ROW = "Copiar linha"
COPY_TABLE = "Copiar tabela"
COPY_HEADER = "Copiar cabeçalho"
COPY_ADDRESS = "Copiar IP e porta"


def clean_cell(text):
    """One cell as it is copied: TAB and line breaks would split the cell when pasted in a spreadsheet."""
    return re.sub(r"[\t\r\n]+", " ", str(text)).strip()


def rows_to_text(rows, headers=None):
    """Rows as text: TAB between cells, one line per row, optional header line first."""
    lines = ([headers] if headers else []) + list(rows)
    # The system's line end, the one its spreadsheets and editors expect (Windows CRLF, else LF): Qt copies text as is.
    return os.linesep.join("\t".join(clean_cell(cell) for cell in line) for line in lines)


def _selected_cells(table):
    """(row, column) of the selected cells; with none, the cells "Ir" marked (DataTable.found), as in the Rust app.
    Nothing shown selected copies nothing (the current cell alone is not shown)."""
    return sorted({(index.row(), index.column()) for index in table.selectedIndexes()}) or sorted(table.found)


def _row(table, row):
    """Data of a row on screen, as many cells as columns (the channel rows also hold IP and Porta)."""
    return table.shown[row][: table.columnCount()]


def value_text(table):
    """Selected cells (or the "Ir" marks), laid out by row and column like a spreadsheet copy."""
    by_row = {}
    for row, column in _selected_cells(table):
        by_row.setdefault(row, []).append(table.shown[row][column])
    return rows_to_text(by_row.values())


def _headers(table):
    items = (table.horizontalHeaderItem(column) for column in range(table.columnCount()))
    return [item.text() if item is not None else "" for item in items]


def rows_text(table):
    """Every column of each row that has a selected cell, in the order shown."""
    return rows_to_text([_row(table, row) for row in sorted({row for row, _column in _selected_cells(table)})])


def table_text(table):
    """The header and every row on screen (rows the search leaves out are not on screen)."""
    return rows_to_text([_row(table, row) for row in range(len(table.shown))], _headers(table))


def copy_text(text):
    clipboard = QApplication.clipboard()
    # Nothing selected: keep what the clipboard already has.
    if text and clipboard is not None:
        clipboard.setText(text)


def copy_value(table):
    copy_text(value_text(table))


def copy_rows(table):
    copy_text(rows_text(table))


def copy_table(table):
    copy_text(table_text(table))


def copy_selection(table):
    """Editar > Copiar on a table: the selected cells, or the whole table with its header after Selecionar tudo."""
    if table.shown and len(_selected_cells(table)) == len(table.shown) * table.columnCount():
        copy_table(table)
    else:
        copy_value(table)


def _add(menu, label, action):
    menu.addAction(label).triggered.connect(lambda _checked=False: action())


def context_menu(table, pos, extra=None):
    """Right click on a cell, as in the Rust app: the cell is selected and the menu copies it, its row or the table.
    extra(menu, item) may add entries for the cell under the mouse (item is None outside the rows)."""
    item = table.itemAt(pos)
    if item is not None:
        table.setCurrentItem(item)
    menu = QMenu(table)
    _add(menu, COPY_VALUE, partial(copy_value, table))
    _add(menu, COPY_ROW, partial(copy_rows, table))
    _add(menu, COPY_TABLE, partial(copy_table, table))
    if extra is not None:
        extra(menu, item)
    return menu


def header_menu(table):
    """Right click on the header, as in the Rust app: copy the header or the table."""
    menu = QMenu(table)
    _add(menu, COPY_HEADER, lambda: copy_text(rows_to_text([_headers(table)])))
    _add(menu, COPY_TABLE, partial(copy_table, table))
    return menu


def _show(menu, at):
    menu.exec(at)
    menu.deleteLater()


def install(table, extra=None):
    """Right-click menus on the cells and on the header, and double-click copy, on a DataTable. Ctrl+C and the
    other keys are the shortcuts of the window's Editar menu."""
    table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    table.customContextMenuRequested.connect(
        lambda pos: _show(context_menu(table, pos, extra), table.viewport().mapToGlobal(pos))
    )
    header = table.horizontalHeader()
    header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    header.customContextMenuRequested.connect(lambda pos: _show(header_menu(table), header.mapToGlobal(pos)))
    # The cell clicked, also on a cable group row, which a click opens or closes (and so clears the selection).
    table.itemDoubleClicked.connect(lambda item: copy_text(clean_cell(table.shown[item.row()][item.column()])))


def install_field(field):
    """Right click on a text field, as in the Rust app: only "Copiar valor" (its selection, or all of its text)."""
    field.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def show(pos):
        menu = QMenu(field)
        _add(menu, COPY_VALUE, lambda: copy_text(field.selectedText() or field.text()))
        _show(menu, field.mapToGlobal(pos))

    field.customContextMenuRequested.connect(show)
