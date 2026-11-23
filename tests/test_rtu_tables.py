"""RTU table, channel/protocol table and the cable groups, as read from the CSV files built into the app."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bitbyte_data import (
    CABLE_GROUP_RINGS,
    RTU_CHANNEL_HEADERS,
    cable_group_rows,
    cable_rows,
    channel_rows,
    rtu_rows,
    table_rows,
)


def test_rtu_table_has_66_rows_ending_with_semd() -> None:
    rows = rtu_rows()
    assert len(rows) == 66 and len({row[0] for row in rows}) == 66
    assert rows[-2] == ["SEMD1", "-", "102", "68", "-", "-", "-", "-"]
    assert rows[-1] == ["SEMD3", "-", "105", "72", "-", "-", "-", "-"]


def test_channel_table_rows() -> None:
    rows = channel_rows()
    assert len(rows) == 66 and all(len(row) == len(RTU_CHANNEL_HEADERS) == 10 for row in rows)
    assert [row[0] for row in rows] == [row[0] for row in rtu_rows()]
    by_utr = {row[0]: row for row in rows}
    assert by_utr["UTR501"] == ["UTR501", "1", "1", "129", "1", "IEC 60870-5-101", "PCI", "19200", "", ""]
    utr506 = by_utr["UTR506"]
    assert (utr506[2], utr506[4], utr506[5], utr506[6]) == ("73", "1", "IEC 60870-5-104", "TCP")
    assert utr506[7:] == ["", "172.31.93.14", "2404"]
    assert by_utr["UTR506-1"][8] == "172.31.93.56"
    assert by_utr["SEMD3"][1:3] == ["105", "71"]


def test_csv_reading_as_the_rust_parse_csv(tmp_path: Path, monkeypatch) -> None:
    # BOM, quoted decimal comma, spaces around fields and blank lines, as an Excel-saved file.
    (tmp_path / "t.csv").write_text('﻿utr,cota\n UTR9 ,"127,6"\n\n,\n', encoding="utf-8")
    monkeypatch.setattr("bitbyte_data.DATA_DIR", tmp_path)
    assert table_rows("t.csv") == [["UTR9", "127,6"]]


def test_cable_groups_expand_to_the_document_rows() -> None:
    cables = cable_rows()
    groups = [row for row in cables if row[5] in CABLE_GROUP_RINGS]
    expanded = [cable_group_rows(cables, group) for group in groups]
    assert [len(rows) for rows in expanded] == [9] * 6

    rosa = [row for row in cables if row[5] == "Rosa"]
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
    assert cable_group_rows(cables, ["-", "-", "1-4", "11-19", "I", "Rosa"]) == rosa[:9]
