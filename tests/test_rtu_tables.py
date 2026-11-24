"""RTU table, channel/protocol table and the cable groups, as read from the CSV files built into the app."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bitbyte_data import (
    CABLE_GROUP_RINGS,
    CODE_CELL,
    EMPTY_CELL,
    NUMBER_CELL,
    RTU_CHANNEL_HEADERS,
    TEXT_CELL,
    cable_group_rows,
    cable_rows,
    cable_shown,
    cell_kind,
    channel_rows,
    rtu_rows,
    sort_key,
    sorted_rows,
    table_rows,
)
from search import fold, matching_rows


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


def test_sort_puts_numbers_first_by_value_then_text_ignoring_case() -> None:
    # The vectors of the Rust app (data.rs).
    rows = [[cell] for cell in ("b", "127,6", "-", "A", "124", "10.5", "utr5", "132")]
    ascending = ["10.5", "124", "127,6", "132", "-", "A", "b", "utr5"]
    assert [rows[i][0] for i in sorted_rows(rows, (0, False))] == ascending
    assert [rows[i][0] for i in sorted_rows(rows, (0, True))] == ascending[::-1]
    assert sorted_rows(rows) == list(range(len(rows)))
    # Stable both ways: "1,0" = "1" and "x" = "X" keep their data order.
    ties = [[cell] for cell in ("x", "1,0", "X", "1")]
    assert sorted_rows(ties, (0, False)) == [1, 3, 0, 2] and sorted_rows(ties, (0, True)) == [0, 2, 1, 3]
    # Cota [m]: by value (127,6 between 124 and 132), then "-".
    cotas = [row[6] for row in (rtu_rows()[i] for i in sorted_rows(rtu_rows(), (6, False)))]
    values = [float(c.replace(",", ".")) for c in cotas if c != "-"]
    assert values == sorted(values) and 127.6 in values and cotas[len(values) :] == ["-"] * (len(cotas) - len(values))
    assert sort_key(" 127,6 ") < sort_key("-") < sort_key("a") == sort_key("A")


def test_open_cable_groups_stay_together_when_sorted() -> None:
    cables = cable_rows()
    groups = (("51-59", 51), ("91-99", 91), ("01-09", 1))
    open_groups = {i for i, row in enumerate(cables) if row[3] in dict(groups)}
    for column in (0, 2, 3, 5):
        for descending in (False, True):
            shown = cable_shown(cables, (column, descending), open_groups)
            wires = [row[3] for _group, row in shown]
            assert len(shown) == 42 + 27
            for group, first in groups:
                start = wires.index(group)
                assert wires[start + 1 : start + 10] == [f"{n:02d}" for n in range(first, first + 9)], (column, descending)
            # The other rows and the group rows keep the order of the column; the conductors follow their group.
            tops = [row for group, row in shown if group is not None or row[5] not in CABLE_GROUP_RINGS]
            assert tops == [cables[i] for i in sorted_rows(cables, (column, descending))]
    # Closed groups: the data rows, the group rows flagged with their index.
    assert [group for group, _row in cable_shown(cables, None, set())] == [
        i if row[5] in CABLE_GROUP_RINGS else None for i, row in enumerate(cables)
    ]


def test_search_ignores_case_and_accents_both_ways() -> None:
    assert fold("Força Ação") == "forca acao"
    rows = [["UTR501", "Casa de Força"], ["UTR520", "GIS"], ["SEMD1", "Usina Itaipú"]]
    assert matching_rows(rows, "forca") == [0] and matching_rows(rows, " FORÇA ") == [0]
    assert matching_rows(rows, "itaipu") == [2] and matching_rows(rows, "utr5") == [0, 1]
    assert matching_rows(rows, "") == [0, 1, 2] and matching_rows(rows, "forte") == []


def test_cell_kind_gives_the_column_alignment():
    # Same vectors as the Rust app (data.rs cell_kind), plus the cells of this app's tables.
    kinds = {
        EMPTY_CELL: ("", "-", "--", " "),
        NUMBER_CELL: ("0", "-25", "37.4981", "-0.00152593", "1.23457e+06", "1e-05", "+5"),
        CODE_CELL: ("0-2047", "10000-11023", "10.000-11.023", "0x4ccc", "172.31.93.14", "10.0.0.1"),
        TEXT_CELL: ("UTR501", "A001R001", "C-D", "IEC 60870-5-101", "25%", "PNTNO = 2·d", "inf", "127,6", ".-."),
    }
    for kind, cells in kinds.items():
        for cell in cells:
            assert cell_kind(cell) == kind, cell
    # A column of ranges with one "-" (pseudo point) stays a centered code column.
    assert max(cell_kind("-"), cell_kind("0-2047")) == CODE_CELL
