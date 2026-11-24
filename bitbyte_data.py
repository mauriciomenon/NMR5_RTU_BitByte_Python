import csv
import re
from pathlib import Path

from bitbyte_logic import NO_VALUE

RTU_HEADERS = ["UTR", "SOM", "Logic", "Link", "Localização", "Unidade", "Cota [m]", "Eixo"]

CABLE_HEADERS = ["Cor", "P&B", "Par", "Fio", "Anilha", "Cor Anilha"]
# Columns of a cable row read by the group rules (Par, Fio, Anilha, Cor Anilha).
CABLE_PAIR, CABLE_WIRE, CABLE_RING, CABLE_RING_COLOR = 2, 3, 4, 5
CABLE_TITLE = "Código e Cores dos Cabos de UTRs (6006-DC-7199-E R1)"
# Columns that hold a color name (Cor, P&B, Cor Anilha): a small square of the color comes before the name.
CABLE_COLOR_COLUMNS = (0, 1, 5)
# Sober tone of each cable color name, the same in the five apps.
COLOR_SWATCH = {
    "Azul": "#3d5a80",
    "Vermelho": "#9b3b3b",
    "Cinza": "#8a9099",
    "Amarelo": "#c9a43a",
    "Verde": "#4f7f5a",
    "Marrom": "#6e4f3a",
    "Preto": "#2b2b2b",
    "Branco": "#ffffff",
    "Ciano": "#4f97a3",
    "Rosa": "#c48b9f",
    "Laranja": "#c27a3a",
    "Violeta": "#6d5c94",
}
# Ring colors whose rows are one row per group of 9 conductors (4 pairs + Ciano).
CABLE_GROUP_RINGS = ("Laranja", "Violeta")
# Marks of a group row, closed and open, before its Par value: on screen only, never copied (Rust data.rs).
CABLE_GROUP_CLOSED, CABLE_GROUP_OPEN = "▸ ", "▾ "
# Hover text of a group row, closed and open; a click, Enter or Espaço toggles it.
CABLE_GROUP_TIPS = {False: "Abrir os 9 condutores do grupo", True: "Fechar o grupo"}


def cable_group_rows(cables, group_row):
    """The 9 conductor rows of a grouped row, as in document 6006-DC-7199-E.

    Colors repeat the Rosa pattern; pairs and wires count from the first of the group's ranges
    ("17-20" and "51-59" give pairs 17,17,18,18,...,20,- and wires 51..59).
    """
    first_pair = int(group_row[CABLE_PAIR].split("-")[0])
    first_wire = int(group_row[CABLE_WIRE].split("-")[0])
    ring = group_row[CABLE_RING:]
    rows = []
    for index, (color, black_white) in enumerate(row[:2] for row in cables[:9]):
        pair = "-" if index == 8 else str(first_pair + index // 2)
        rows.append([color, black_white, pair, f"{first_wire + index:02d}", *ring])
    return rows


def cable_shown(cables, sort, open_groups):
    """Cable rows as shown, in the order of `sort` (sorted_rows): (index in `cables` of a group row, else None; row).
    Under an open group come its 9 conductors in their own order: a group sorts by its own values and its conductors
    follow it both ways (Rust data.rs cable_shown)."""
    shown = []
    for index in sorted_rows(cables, sort):
        row = cables[index]
        shown.append((index if row[CABLE_RING_COLOR] in CABLE_GROUP_RINGS else None, row))
        if index in open_groups:
            shown += [(None, conductor) for conductor in cable_group_rows(cables, row)]
    return shown


def sort_key(text):
    """Order of a cell (Rust compare_cells): numbers (decimal comma or point, "127,6") first, by value; then text,
    ignoring case."""
    try:
        return (0, float(text.strip().replace(",", ".")), "")
    except ValueError:
        return (1, 0.0, text.strip().lower())


def sorted_rows(rows, sort=None):
    """Indexes of `rows` in the order of `sort`, the (column, descending) of the header clicked; the data order
    without one. Stable both ways: equal cells keep the data order (Rust data.rs sorted)."""
    order = list(range(len(rows)))
    if sort is not None:
        column, descending = sort
        order.sort(key=lambda index: sort_key(rows[index][column]), reverse=descending)
    return order


# REGRA_VISUAL kind of a cell (Rust data.rs cell_kind): a column takes the highest kind of its cells; numbers and codes
# (range 0-2047 or 10.000-11.023, hex 0x4ccc, IP) centered, text left. "", "-" and "--" do not decide the column.
EMPTY_CELL, NUMBER_CELL, CODE_CELL, TEXT_CELL = range(4)
CODE_PATTERN = re.compile(r"[.0-9]*[0-9][.0-9]*-[.0-9]*[0-9][.0-9]*|0x[0-9a-fA-F]+|[0-9]+(?:\.[0-9]+){3}")
# As the number fields: point only, no decimal comma ("127,6" is text here, a number only to sort_key).
NUMBER_PATTERN = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:e[+-]?[0-9]+)?")


def cell_kind(text):
    text = text.strip()
    if text in ("", "-", NO_VALUE):
        return EMPTY_CELL
    if CODE_PATTERN.fullmatch(text):
        return CODE_CELL
    return NUMBER_CELL if NUMBER_PATTERN.fullmatch(text) else TEXT_CELL


# Copy of data/rtu_channel_rows.csv (made by tools/gen_rtu_channel_table.py); tests/test_rtu_tables.py compares both.
RTU_CHANNEL_HEADERS = [
    "UTR",
    "Logic",
    "Canal",
    "Canal alternativo",
    "Endereço no canal",
    "Protocolo",
    "Tipo do canal",
    "Baud",
    "IP",
    "Porta",
]
# Columns on screen: IP and Porta leave the table and become the hover text and a copy entry of their rows.
RTU_CHANNEL_SHOWN = 8
# Left and right note under the channel table; the UTRs of the second one get a "*" on screen.
RTU_CHANNEL_NOTES = (
    "Fonte: database SCADA NMR5 (RANGER_SORTU + RANGER_SOPCP).",
    "Obs. UTR-506 e UTR-506-1 utilizam o protocolo IEC 60870-5-104 atualmente.",
)


# After a value that a note under the table explains (the IEC 104 UTRs): on screen only, never copied.
NOTE_MARK = "*"


def channel_address(row):
    """(IP, port) of a channel row with an IEC 104 address (UTR506, UTR506-1), None for serial rows."""
    return (row[8], row[9]) if row[8] else None


def channel_tip(row):
    """Hover text of a channel row with an IEC 104 address, None for serial rows."""
    address = channel_address(row)
    return None if address is None else "IEC 104 (TCP): IP {}, porta {}".format(*address)

# The three tables come from the CSV files of data/, built into every product (the Rust app embeds the same files
# with include_str!): one source, no copy in code and no file looked up elsewhere.
DATA_DIR = Path(__file__).with_name("data")


def table_rows(file_name):
    """Data rows of a built-in table CSV (header line dropped; fields trimmed, blank lines skipped), as the Rust
    app's parse_csv. A missing or broken file is a packaging error and stops the app with its message."""
    with open(DATA_DIR / file_name, encoding="utf-8-sig", newline="") as handle:
        lines = [[field.strip() for field in line] for line in csv.reader(handle)]
    return [line for line in lines[1:] if any(line)]


def rtu_rows():
    return table_rows("rtu_rows.csv")


def channel_rows():
    return table_rows("rtu_channel_rows.csv")


def cable_rows():
    return table_rows("cable_rows.csv")
