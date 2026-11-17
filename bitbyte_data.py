import csv
import sys
from pathlib import Path

RTU_DATA = [
    ["UTR501", "A01R01", "1", "1", "Casa de Forca", "U01", "108", "C-D"],
    ["UTR502", "A02R01", "2", "2", "Casa de Forca", "U02", "108", "C-D"],
    ["UTR503", "A03R01", "3", "3", "Casa de Forca", "U03", "108", "C-D"],
    ["UTR504", "A04R01", "4", "4", "Casa de Forca", "U04", "108", "C-D"],
    ["UTR505", "A05R01", "5", "5", "Casa de Forca", "U05", "108", "C-D"],
    # Link value mirrors the Java source table.
    ["UTR506", "A06R01", "6", "1", "Casa de Forca", "U06", "108", "C-D"],
    ["UTR507", "A07R01", "7", "7", "Casa de Forca", "U07", "108", "C-D"],
    ["UTR508", "A08R01", "8", "8", "Casa de Forca", "U08", "108", "C-D"],
    ["UTR509", "A09R01", "9", "9", "Casa de Forca", "U09", "108", "C-D"],
    ["UTR610", "B10R01", "10", "10", "Casa de Forca", "U10", "108", "C-D"],
    ["UTR611", "B11R01", "11", "11", "Casa de Forca", "U11", "108", "C-D"],
    ["UTR612", "B12R01", "12", "12", "Casa de Forca", "U12", "108", "C-D"],
    ["UTR613", "B13R01", "13", "13", "Casa de Forca", "U13", "108", "C-D"],
    ["UTR614", "B14R01", "14", "14", "Casa de Forca", "U14", "108", "C-D"],
    ["UTR615", "B15R01", "15", "15", "Casa de Forca", "U15", "108", "C-D"],
    ["UTR616", "B16R01", "16", "16", "Casa de Forca", "U16", "108", "C-D"],
    ["UTR617", "B17R01", "17", "17", "Casa de Forca", "U17", "108", "C-D"],
    ["UTR618", "B18R01", "18", "18", "Casa de Forca", "U18", "108", "C-D"],
    ["UTR520", "C45A01", "20", "19", "GIS", "U02", "124", "A-B"],
    ["UTR520-1", "C45A02", "21", "20", "GIS", "U03", "124", "A-B"],
    ["UTR521", "C45A03", "22", "21", "GIS", "U05", "124", "A-B"],
    ["UTR522", "C45A04", "23", "22", "GIS", "U08", "124", "A-B"],
    ["UTR620", "D45A01", "24", "23", "GIS", "U12", "124", "A-B"],
    ["UTR621", "D45A02", "25", "24", "GIS", "U14", "124", "A-B"],
    ["UTR622", "D45A03", "26", "25", "GIS", "U16", "124", "A-B"],
    ["UTR622-1", "D45A04", "27", "26", "GIS", "U17", "124", "A-B"],
    ["UTR530", "J61A01", "30", "27", "Casa de Forca", "U3", "115", "C-D"],
    ["UTR531", "J61A02", "31", "28", "Casa de Forca", "U8", "115", "C-D"],
    ["UTR532", "J61A03", "32", "29", "Casa de Forca", "AMD2", "127,6", "C-D"],
    ["UTR533", "J61A04", "33", "30", "Casa de Forca", "AMD3", "144,5", "A-B"],
    ["UTR534", "J61A05", "34", "31", "Casa de Forca", "U7", "127,6", "C-D"],
    ["UTR534-1", "J61A06", "35", "32", "GIS", "U9A", "132", "A-B"],
    ["UTR630", "K61A01", "36", "33", "Casa de Forca", "U12", "115", "C-D"],
    ["UTR631", "K61A02", "37", "34", "Casa de Forca", "AMC2", "127,6", "C-D"],
    ["UTR632", "K61A03", "38", "35", "Casa de Forca", "U16", "115", "C-D"],
    ["UTR633", "K61A04", "39", "36", "Casa de Forca", "AMC1", "144,5", "A-B"],
    ["UTR634", "K61A05", "40", "37", "Casa de Forca", "U15", "115", "C-D"],
    ["UTR540", "J61A07", "41", "38", "Barragem", "U3", "214", ""],
    ["UTR541", "J61A08", "42", "39", "Barragem", "U9", "144,5", ""],
    ["UTR640", "K61A06", "43", "40", "Barragem", "U13", "214", ""],
    ["UTR641", "K61A07", "44", "41", "Barragem", "U16", "214", ""],
    ["UTR501-1", "A01R02", "51", "43", "Casa de Forca", "U01", "98", "A-B"],
    ["UTR502-1", "A02R02", "52", "44", "Casa de Forca", "U02", "98", "A-B"],
    ["UTR503-1", "A03R02", "53", "45", "Casa de Forca", "U03", "98", "A-B"],
    ["UTR504-1", "A04R02", "54", "46", "Casa de Forca", "U04", "98", "A-B"],
    ["UTR505-1", "A05R02", "55", "47", "Casa de Forca", "U05", "98", "A-B"],
    ["UTR506-1", "A06R02", "56", "48", "Casa de Forca", "U06", "98", "A-B"],
    ["UTR507-1", "A07R02", "57", "49", "Casa de Forca", "U07", "98", "A-B"],
    ["UTR508-1", "A08R02", "58", "50", "Casa de Forca", "U08", "98", "A-B"],
    ["UTR509-1", "A09R02", "59", "51", "Casa de Forca", "U09", "98", "A-B"],
    ["UTR610-1", "B10R02", "60", "52", "Casa de Forca", "U10", "98", "A-B"],
    ["UTR611-1", "B11R02", "61", "53", "Casa de Forca", "U11", "98", "A-B"],
    ["UTR612-1", "B12R02", "62", "54", "Casa de Forca", "U12", "98", "A-B"],
    ["UTR613-1", "B13R02", "63", "55", "Casa de Forca", "U13", "98", "A-B"],
    ["UTR614-1", "B14R02", "64", "56", "Casa de Forca", "U14", "98", "A-B"],
    ["UTR615-1", "B15R02", "65", "57", "Casa de Forca", "U15", "98", "A-B"],
    ["UTR616-1", "B16R02", "66", "58", "Casa de Forca", "U16", "98", "A-B"],
    ["UTR617-1", "B17R02", "67", "59", "Casa de Forca", "U17", "98", "A-B"],
    ["UTR618-1", "B18R02", "68", "60", "Casa de Forca", "U18", "98", "A-B"],
    ["UTR550", "H20A01", "80", "62", "Vertedouro", "", "214", ""],
    ["UTR570-2", "T75A04", "81", "63", "Casa de Forca", "U10", "131", "C-D"],
    ["UTR670-1", "T75A05", "82", "64", "Casa de Forca", "U9A", "131", "C-D"],
    ["UTR570-1", "T75A03", "84", "70", "Casa de Forca", "U9A", "131", "C-D"],
    ["UTR670-2", "T75A06", "87", "71", "Casa de Forca", "U10", "131", "C-D"],
    # Not UTRs of the plant floor: Logic/Link from the NMR5 database, no location data there.
    ["SEMD1", "-", "102", "68", "-", "-", "-", "-"],
    ["SEMD3", "-", "105", "72", "-", "-", "-", "-"],
]

# Shown below the RTU table: the two IEC 104 units keep their historic Link values (owner decision 2026-11-13).
RTU_TABLE_NOTE = (
    "Obs.: UTR506 e UTR506-1 agora usam o protocolo IEC 60870-5-104 (TCP); os valores de Link "
    "mantidos sao os do enlace anterior. As demais UTRs usam IEC 60870-5-101."
)

CABLE_COLOR_DATA = [
    ["Azul", "Preto", "1", "11", "I", "Rosa"],
    ["Vermelho", "Branco", "1", "12", "I", "Rosa"],
    ["Cinza", "Preto", "2", "13", "I", "Rosa"],
    ["Amarelo", "Branco", "2", "14", "I", "Rosa"],
    ["Verde", "Preto", "3", "15", "I", "Rosa"],
    ["Marrom", "Branco", "3", "16", "I", "Rosa"],
    ["Preto", "Preto", "4", "17", "I", "Rosa"],
    ["Branco", "Branco", "4", "18", "I", "Rosa"],
    ["Ciano", "-", "-", "19", "I", "Rosa"],
    ["Azul", "Preto", "5", "21", "II", "Rosa"],
    ["Vermelho", "Branco", "5", "22", "II", "Rosa"],
    ["Cinza", "Preto", "6", "23", "II", "Rosa"],
    ["Amarelo", "Branco", "6", "24", "II", "Rosa"],
    ["Verde", "Preto", "7", "25", "II", "Rosa"],
    ["Marrom", "Branco", "7", "26", "II", "Rosa"],
    ["Preto", "Preto", "8", "27", "II", "Rosa"],
    ["Branco", "Branco", "8", "28", "II", "Rosa"],
    ["Ciano", "-", "-", "29", "II", "Rosa"],
    ["Azul", "Preto", "9", "31", "III", "Rosa"],
    ["Vermelho", "Branco", "9", "32", "III", "Rosa"],
    ["Cinza", "Preto", "10", "33", "III", "Rosa"],
    ["Amarelo", "Branco", "10", "34", "III", "Rosa"],
    ["Verde", "Preto", "11", "35", "III", "Rosa"],
    ["Marrom", "Branco", "11", "36", "III", "Rosa"],
    ["Preto", "Preto", "12", "37", "III", "Rosa"],
    ["Branco", "Branco", "12", "38", "III", "Rosa"],
    ["Ciano", "-", "-", "39", "III", "Rosa"],
    ["Azul", "Preto", "13", "41", "IV", "Rosa"],
    ["Vermelho", "Branco", "13", "42", "IV", "Rosa"],
    ["Cinza", "Preto", "14", "43", "IV", "Rosa"],
    ["Amarelo", "Branco", "14", "44", "IV", "Rosa"],
    ["Verde", "Preto", "15", "45", "IV", "Rosa"],
    ["Marrom", "Branco", "15", "46", "IV", "Rosa"],
    ["Preto", "Preto", "16", "47", "IV", "Rosa"],
    ["Branco", "Branco", "16", "48", "IV", "Rosa"],
    ["Ciano", "-", "-", "49", "IV", "Rosa"],
    ["-", "-", "17-20", "51-59", "I", "Laranja"],
    ["-", "-", "21-24", "61-69", "II", "Laranja"],
    ["-", "-", "25-28", "71-79", "III", "Laranja"],
    ["-", "-", "29-32", "81-89", "IV", "Laranja"],
    ["-", "-", "33-36", "91-99", "I", "Violeta"],
    ["-", "-", "37-40", "01-09", "II", "Violeta"],
]

# Ring colors whose rows are one row per group of 9 conductors (4 pairs + Ciano).
CABLE_GROUP_RINGS = ("Laranja", "Violeta")


def cable_group_rows(group_row):
    """The 9 conductor rows of a grouped row, as in document 6006-DC-7199-E.

    Colors repeat the Rosa pattern; pairs and wires count from the first of the group's ranges
    ("17-20" and "51-59" give pairs 17,17,18,18,...,20,- and wires 51..59).
    """
    first_pair = int(group_row[2].split("-")[0])
    first_wire = int(group_row[3].split("-")[0])
    rows = []
    for index, (color, black_white) in enumerate(row[:2] for row in CABLE_COLOR_DATA[:9]):
        pair = "-" if index == 8 else str(first_pair + index // 2)
        rows.append([color, black_white, pair, f"{first_wire + index:02d}", group_row[4], group_row[5]])
    return rows


# Copy of data/rtu_channel_rows.csv (made by tools/gen_rtu_channel_table.py); tests/test_rtu_tables.py compares both.
RTU_CHANNEL_HEADERS = [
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
RTU_CHANNEL_NOTE = (
    "Fonte: base SCADA NMR5 de 2026-07-14 (RANGER_SORTU + RANGER_SOPCP). Tipo do canal como na base: "
    "PCI = canal serial, TCP = canal de rede. Baud so em canal serial; IP e porta so em canal TCP."
)
RTU_CHANNEL_DATA = [
    ["UTR501", "1", "1", "129", "1", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR502", "2", "2", "130", "2", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR503", "3", "3", "131", "3", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR504", "4", "4", "132", "4", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR505", "5", "5", "133", "5", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR506", "6", "73", "201", "1", "IEC 60870-5-104", "TCP", "", "172.31.93.14", "2404"],
    ["UTR507", "7", "7", "135", "7", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR508", "8", "8", "136", "8", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR509", "9", "9", "137", "9", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR610", "10", "10", "138", "10", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR611", "11", "11", "139", "11", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR612", "12", "12", "140", "12", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR613", "13", "13", "141", "13", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR614", "14", "14", "142", "14", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR615", "15", "15", "143", "15", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR616", "16", "16", "144", "16", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR617", "17", "17", "145", "17", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR618", "18", "18", "146", "18", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR520", "20", "19", "147", "19", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR520-1", "21", "20", "148", "20", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR521", "22", "21", "149", "21", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR522", "23", "22", "150", "22", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR620", "24", "23", "151", "23", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR621", "25", "24", "152", "24", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR622", "26", "25", "153", "25", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR622-1", "27", "26", "154", "26", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR530", "30", "27", "155", "27", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR531", "31", "28", "156", "28", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR532", "32", "29", "157", "29", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR533", "33", "30", "158", "30", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR534", "34", "31", "159", "31", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR534-1", "35", "36", "164", "32", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR630", "36", "37", "165", "33", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR631", "37", "38", "166", "34", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR632", "38", "39", "167", "35", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR633", "39", "40", "168", "36", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR634", "40", "41", "169", "37", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR540", "41", "42", "170", "38", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR541", "42", "43", "171", "39", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR640", "43", "44", "172", "40", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR641", "44", "45", "173", "41", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR501-1", "51", "46", "174", "43", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR502-1", "52", "47", "175", "44", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR503-1", "53", "48", "176", "45", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR504-1", "54", "49", "177", "46", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR505-1", "55", "50", "178", "47", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR506-1", "56", "74", "202", "1", "IEC 60870-5-104", "TCP", "", "172.31.93.56", "2404"],
    ["UTR507-1", "57", "52", "180", "49", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR508-1", "58", "53", "181", "50", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR509-1", "59", "54", "182", "51", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR610-1", "60", "55", "183", "52", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR611-1", "61", "56", "184", "53", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR612-1", "62", "57", "185", "54", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR613-1", "63", "58", "186", "55", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR614-1", "64", "59", "187", "56", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR615-1", "65", "60", "188", "57", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR616-1", "66", "61", "189", "58", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR617-1", "67", "62", "190", "59", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR618-1", "68", "63", "191", "60", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR550", "80", "64", "192", "62", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR570-2", "81", "65", "193", "63", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR670-1", "82", "66", "194", "64", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR570-1", "84", "34", "162", "70", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["UTR670-2", "87", "35", "163", "71", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["SEMD1", "102", "67", "195", "68", "IEC 60870-5-101", "PCI", "19200", "", ""],
    ["SEMD3", "105", "71", "199", "72", "IEC 60870-5-101", "PCI", "19200", "", ""],
]

# External CSV files that replace the built-in tables: same names and header lines as the C++ version.
CSV_HEADERS = {
    "rtu_rows.csv": ["utr", "som", "logic", "link", "localizacao", "unidade", "cota", "eixo"],
    "cable_rows.csv": ["cor", "pb", "par", "fio", "anilha", "corAnilha"],
    "rtu_channel_rows.csv": [
        "utr", "logic", "canal", "canal_alternativo", "endereco", "protocolo", "tipo_canal", "baud", "ip", "porta",
    ],
}


def check_cable_rows(rows):
    """A Laranja/Violeta row must declare exactly the 9 conductors it expands to: 4 pairs and 9 wires ("17-20", "51-59")."""
    for row in rows:
        if row[5] in CABLE_GROUP_RINGS:
            # Two-value unpacking raises ValueError for "17" or "51-59-60", like int() for "dezessete".
            (pair_low, pair_high), (wire_low, wire_high) = (map(int, text.split("-")) for text in row[2:4])
            if (pair_high - pair_low, wire_high - wire_low) != (3, 8):
                raise ValueError(f"Faixa de grupo invalida: par {row[2]}, fio {row[3]}")


def read_csv_rows(path, header):
    """Data rows of a table CSV; ValueError when the header, a row length or the content is wrong.

    Like the C++ version: fields are trimmed and blank lines skipped.
    """
    with open(path, encoding="utf-8-sig", newline="") as handle:
        lines = [[field.strip() for field in line] for line in csv.reader(handle)]
    if not lines or lines[0] != header:
        raise ValueError("Cabecalho CSV invalido")
    rows = []
    for number, line in enumerate(lines[1:], start=2):
        if not any(line):
            continue
        if len(line) != len(header):
            raise ValueError(f"Linha CSV invalida: {number}")
        rows.append(line)
    if not rows:
        raise ValueError("CSV sem dados")
    return rows


def load_rows(file_name, folders, built_in, check=None):
    """Rows of the first folder/file_name that exists, else built_in.

    An invalid file is reported on stderr and the built-in table is used (the next folders are not tried).
    """
    for folder in folders:
        path = Path(folder) / file_name
        if not path.is_file():
            continue
        try:
            rows = read_csv_rows(path, CSV_HEADERS[file_name])
            if check is not None:
                check(rows)
        except (OSError, UnicodeDecodeError, csv.Error, ValueError) as exc:
            print(f"Invalid table data file {path}: {exc} - using built-in data", file=sys.stderr)
            return built_in
        return rows
    return built_in
