"""Copy value / row / table and the text filter shared by every table of the app."""

import re
import unicodedata
from functools import partial

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMenu

# Open/closed marks of a cable group row: decoration, never part of the copied value.
GROUP_MARKS = "▸▾"
# After a value that a note under the table explains (the IEC 104 UTRs): on screen only, never copied.
NOTE_MARK = "*"


def clean_cell(text):
    """One cell as it is copied: TAB and line breaks would split the cell when pasted in a spreadsheet."""
    return re.sub(r"[\t\r\n]+", " ", text).strip().lstrip(GROUP_MARKS).strip().removesuffix(NOTE_MARK)


def rows_to_text(rows, headers=None):
    """Rows as text: TAB between cells, one line per row, optional header line first."""
    lines = ([headers] if headers else []) + list(rows)
    return "\n".join("\t".join(clean_cell(cell) for cell in line) for line in lines)


def fold(text):
    """Search form of a text: lower case, no accents ("Forca" finds "Força" and the other way round)."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower()


def row_matches(cells, needle):
    """True when the (already folded) needle is empty or is inside any cell, ignoring case and accents."""
    return not needle or any(needle in fold(cell) for cell in cells)


def _row_cells(table, row):
    items = (table.item(row, column) for column in range(table.columnCount()))
    return [item.text() if item is not None else "" for item in items]


def _selected_items(table):
    # Rows hidden by the filter can still hold an old selection: they are not copied.
    items = [item for item in table.selectedItems() if not table.isRowHidden(item.row())]
    if not items:
        # After "Ir": the cells it marked (DataTable.found), as in the Rust app.
        items = list(getattr(table, "found", ()))
    current = table.currentItem()
    if not items and current is not None and not table.isRowHidden(current.row()):
        items = [current]
    return items


def value_text(table):
    """Selected cells (or the current one), laid out by row and column like a spreadsheet copy."""
    by_row = {}
    for item in _selected_items(table):
        by_row.setdefault(item.row(), {})[item.column()] = item.text()
    return rows_to_text([[cells[col] for col in sorted(cells)] for _row, cells in sorted(by_row.items())])


def _headers(table):
    items = (table.horizontalHeaderItem(column) for column in range(table.columnCount()))
    return [item.text() if item is not None else "" for item in items]


def rows_text(table):
    """Every column of each row that has a selected cell, in the order shown."""
    rows = sorted({item.row() for item in _selected_items(table)})
    return rows_to_text([_row_cells(table, row) for row in rows]) if rows else ""


def table_text(table):
    """The header and every row on screen (rows hidden by the filter are left out)."""
    rows = [row for row in range(table.rowCount()) if not table.isRowHidden(row)]
    return rows_to_text([_row_cells(table, row) for row in rows], _headers(table))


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
    shown = [row for row in range(table.rowCount()) if not table.isRowHidden(row)]
    if shown and len(_selected_items(table)) == len(shown) * table.columnCount():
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
    _add(menu, "Copiar valor", partial(copy_value, table))
    _add(menu, "Copiar linha", partial(copy_rows, table))
    _add(menu, "Copiar tabela", partial(copy_table, table))
    if extra is not None:
        extra(menu, item)
    return menu


def header_menu(table):
    """Right click on the header, as in the Rust app: copy the header or the table."""
    menu = QMenu(table)
    _add(menu, "Copiar cabeçalho", lambda: copy_text(rows_to_text([_headers(table)])))
    _add(menu, "Copiar tabela", partial(copy_table, table))
    return menu


def _show(menu, at):
    menu.exec(at)
    menu.deleteLater()


def install(table, extra=None):
    """Right-click menus on the cells and on the header, and double-click copy, on a QTableWidget. Ctrl+C and the
    other keys are the shortcuts of the window's Editar menu."""
    table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    table.customContextMenuRequested.connect(
        lambda pos: _show(context_menu(table, pos, extra), table.viewport().mapToGlobal(pos))
    )
    header = table.horizontalHeader()
    header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    header.customContextMenuRequested.connect(lambda pos: _show(header_menu(table), header.mapToGlobal(pos)))
    table.itemDoubleClicked.connect(lambda _item: copy_value(table))


def install_field(field):
    """Right click on a text field, as in the Rust app: only "Copiar valor" (its selection, or all of its text)."""
    field.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def show(pos):
        menu = QMenu(field)
        _add(menu, "Copiar valor", lambda: copy_text(field.selectedText() or field.text()))
        _show(menu, field.mapToGlobal(pos))

    field.customContextMenuRequested.connect(show)


def filter_rows(table, text, extra_cells=None):
    """Show only the rows with the text in any column; extra_cells(row) adds text that is not on screen."""
    needle = fold(text.strip())
    for row in range(table.rowCount()):
        cells = _row_cells(table, row)
        if extra_cells is not None:
            cells += extra_cells(row)
        table.setRowHidden(row, not row_matches(cells, needle))
