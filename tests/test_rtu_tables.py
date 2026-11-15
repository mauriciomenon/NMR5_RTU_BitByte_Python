"""RTU table, channel/protocol table and the cable groups against their sources."""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bitbyte_data import (
    CABLE_COLOR_DATA,
    CABLE_GROUP_RINGS,
    RTU_CHANNEL_DATA,
    RTU_CHANNEL_HEADERS,
    RTU_DATA,
    cable_group_rows,
)


def read_csv(name: str) -> list[list[str]]:
    with open(ROOT / "data" / name, encoding="utf-8", newline="") as handle:
        return list(csv.reader(handle))


def test_rtu_table_has_66_rows_ending_with_semd() -> None:
    assert len(RTU_DATA) == 66
    assert RTU_DATA[-2] == ["SEMD1", "-", "102", "68", "-", "-", "-", "-"]
    assert RTU_DATA[-1] == ["SEMD3", "-", "105", "72", "-", "-", "-", "-"]
    assert len({row[0] for row in RTU_DATA}) == 66


def test_rtu_rows_csv_is_the_app_table() -> None:
    # data/rtu_rows.csv is the input of tools/gen_rtu_channel_table.py.
    rows = read_csv("rtu_rows.csv")
    assert rows[0] == ["utr", "som", "logic", "link", "localizacao", "unidade", "cota", "eixo"]
    assert rows[1:] == RTU_DATA


def test_channel_table_is_the_generated_csv() -> None:
    rows = read_csv("rtu_channel_rows.csv")
    assert rows[1:] == RTU_CHANNEL_DATA
    assert len(rows[0]) == len(RTU_CHANNEL_HEADERS) == 10
    assert [row[0] for row in RTU_CHANNEL_DATA] == [row[0] for row in RTU_DATA]


def test_channel_table_rows() -> None:
    assert len(RTU_CHANNEL_DATA) == 66
    by_utr = {row[0]: row for row in RTU_CHANNEL_DATA}
    assert by_utr["UTR501"] == ["UTR501", "1", "1", "129", "1", "IEC 60870-5-101", "PCI", "19200", "", ""]
    utr506 = by_utr["UTR506"]
    assert (utr506[2], utr506[4], utr506[5], utr506[6]) == ("73", "1", "IEC 60870-5-104", "TCP")
    assert utr506[7:] == ["", "172.31.93.14", "2404"]
    assert by_utr["UTR506-1"][8] == "172.31.93.56"
    assert by_utr["SEMD3"][1:3] == ["105", "71"]


def test_cable_groups_expand_to_the_document_rows() -> None:
    groups = [row for row in CABLE_COLOR_DATA if row[5] in CABLE_GROUP_RINGS]
    expanded = [cable_group_rows(group) for group in groups]
    assert [len(rows) for rows in expanded] == [9] * 6

    rosa = [row for row in CABLE_COLOR_DATA if row[5] == "Rosa"]
    for group, rows in zip(groups, expanded, strict=True):
        first_pair, last_pair = (int(part) for part in group[2].split("-"))
        assert [row[:2] for row in rows] == [row[:2] for row in rosa[:9]]
        pairs = [str(pair) for pair in range(first_pair, last_pair + 1) for _ in range(2)]
        assert [row[2] for row in rows] == [*pairs, "-"]
        assert f"{rows[0][3]}-{rows[-1][3]}" == group[3]
        assert all(row[4:] == group[4:] for row in rows)

    by_wire = {row[3]: row for rows in expanded for row in rows}
    assert len(by_wire) == 54
    assert by_wire["95"] == ["Verde", "Preto", "35", "95", "I", "Violeta"]
    assert by_wire["09"] == ["Ciano", "-", "-", "09", "II", "Violeta"]
    assert by_wire["51"] == ["Azul", "Preto", "17", "51", "I", "Laranja"]
    # Same rule gives the Rosa rows the document prints one by one.
    assert cable_group_rows(["-", "-", "1-4", "11-19", "I", "Rosa"]) == rosa[:9]
