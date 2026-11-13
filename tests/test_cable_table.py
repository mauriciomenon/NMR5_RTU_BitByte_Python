"""Cable color table must match the source document 6006-DC-7199-E R1 (Itaipu, TADMIC/SCADA)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bitbyte_data import CABLE_COLOR_DATA

# (pairs, conductor numbers, group, ring color) for the grouped rows, as printed in the document.
DOC_GROUP_ROWS = [
    ("17-20", "51-59", "I", "Laranja"),
    ("21-24", "61-69", "II", "Laranja"),
    ("25-28", "71-79", "III", "Laranja"),
    ("29-32", "81-89", "IV", "Laranja"),
    ("33-36", "91-99", "I", "Violeta"),
    ("37-40", "01-09", "II", "Violeta"),
]


def test_grouped_rows_match_source_document() -> None:
    grouped = [tuple(row[2:6]) for row in CABLE_COLOR_DATA if row[5] in {"Laranja", "Violeta"}]
    assert grouped == DOC_GROUP_ROWS


def test_rosa_numbers_are_eleven_to_forty_nine_without_tens() -> None:
    numbers = [int(row[3]) for row in CABLE_COLOR_DATA if row[5] == "Rosa"]
    assert numbers == [n for n in range(11, 50) if n % 10 != 0]
