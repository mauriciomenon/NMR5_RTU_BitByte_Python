import csv
from pathlib import Path

RTU_HEADERS = ["UTR", "SOM", "Logic", "Link", "Localização", "Unidade", "Cota [m]", "Eixo"]

CABLE_HEADERS = ["Cor", "P&B", "Par", "Fio", "Anilha", "Cor Anilha"]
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


def cable_group_rows(cables, group_row):
    """The 9 conductor rows of a grouped row, as in document 6006-DC-7199-E.

    Colors repeat the Rosa pattern; pairs and wires count from the first of the group's ranges
    ("17-20" and "51-59" give pairs 17,17,18,18,...,20,- and wires 51..59).
    """
    first_pair = int(group_row[2].split("-")[0])
    first_wire = int(group_row[3].split("-")[0])
    rows = []
    for index, (color, black_white) in enumerate(row[:2] for row in cables[:9]):
        pair = "-" if index == 8 else str(first_pair + index // 2)
        rows.append([color, black_white, pair, f"{first_wire + index:02d}", group_row[4], group_row[5]])
    return rows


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


def channel_tip(row):
    """Hover text of a channel row with an IEC 104 address (UTR506, UTR506-1), None for serial rows."""
    return f"IEC 104 (TCP): IP {row[8]}, porta {row[9]}" if row[8] else None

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
