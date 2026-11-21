"""Copy value / copy row and the text filter shared by every table of the app."""

import re
import unicodedata
from functools import partial

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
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


def rows_text(table, with_header=False):
    """Every column of each row that has a selected cell, in the order shown."""
    rows = sorted({item.row() for item in _selected_items(table)})
    if not rows:
        return ""
    return rows_to_text([_row_cells(table, row) for row in rows], _headers(table) if with_header else None)


def table_text(table):
    """The header and every row on screen (rows hidden by the filter are left out)."""
    rows = [row for row in range(table.rowCount()) if not table.isRowHidden(row)]
    return rows_to_text([_row_cells(table, row) for row in rows], _headers(table))


def _copy(text):
    clipboard = QApplication.clipboard()
    # Nothing selected: keep what the clipboard already has.
    if text and clipboard is not None:
        clipboard.setText(text)


def copy_value(table):
    _copy(value_text(table))


def copy_rows(table):
    _copy(rows_text(table))


def copy_rows_with_header(table):
    _copy(rows_text(table, with_header=True))


def copy_table(table):
    _copy(table_text(table))


# Label, shortcut on the table (None: menu only), action.
COPY_ACTIONS = (
    ("Copiar valor", "Ctrl+C", copy_value),
    ("Copiar linha", "Ctrl+Shift+C", copy_rows),
    ("Copiar linha com cabeçalho", None, copy_rows_with_header),
    ("Copiar tabela", None, copy_table),
)


def fill_menu(menu, get_table, show_shortcuts=True):
    """Add the copy actions to a menu; get_table() gives the table they act on when triggered."""
    for label, keys, action in COPY_ACTIONS:
        entry = menu.addAction(label)
        entry.triggered.connect(lambda _checked=False, action=action: action(get_table()))
        # Shown as a hint only: the working shortcut is the QShortcut of the table (see install).
        if keys and show_shortcuts:
            entry.setShortcut(QKeySequence(keys))
    menu.addSeparator()
    # Ctrl+A is the table's own key; the hint is only shown where it works (context menu).
    select_all = menu.addAction("Selecionar tudo")
    select_all.triggered.connect(lambda _checked=False: get_table().selectAll())
    if show_shortcuts:
        select_all.setShortcut(QKeySequence("Ctrl+A"))


def context_menu(table, pos, extra=None):
    """Context menu for a right click at pos; a click outside the selection moves the selection there.
    extra(menu, item) may add entries for the cell under the mouse (item is None outside the rows)."""
    item = table.itemAt(pos)
    if item is not None and not item.isSelected():
        table.setCurrentItem(item)
    menu = QMenu(table)
    fill_menu(menu, lambda: table)
    if extra is not None:
        extra(menu, item)
    return menu


def _show_context_menu(table, extra, pos):
    menu = context_menu(table, pos, extra)
    menu.exec(table.viewport().mapToGlobal(pos))
    menu.deleteLater()


def install(table, extra=None):
    """Right-click copy menu, copy shortcuts and double-click copy on a QTableWidget."""
    table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    table.customContextMenuRequested.connect(partial(_show_context_menu, table, extra))
    table.itemDoubleClicked.connect(lambda _item: copy_value(table))
    for _label, keys, action in COPY_ACTIONS:
        if keys:
            shortcut = QShortcut(QKeySequence(keys), table)
            # Only while the table has the focus: Ctrl+C in a text field keeps copying the field.
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(partial(action, table))


def filter_rows(table, text, extra_cells=None):
    """Show only the rows with the text in any column; extra_cells(row) adds text that is not on screen."""
    needle = fold(text.strip())
    for row in range(table.rowCount()):
        cells = _row_cells(table, row)
        if extra_cells is not None:
            cells += extra_cells(row)
        table.setRowHidden(row, not row_matches(cells, needle))
