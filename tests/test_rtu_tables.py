"""RTU table, channel/protocol table and the cable groups against their sources."""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest

from bitbyte_data import (
    CABLE_COLOR_DATA,
    CABLE_GROUP_RINGS,
    CSV_HEADERS,
    RTU_CHANNEL_DATA,
    RTU_CHANNEL_HEADERS,
    RTU_DATA,
    cable_group_rows,
    check_cable_rows,
    load_rows,
    read_csv_rows,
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


def test_data_csv_files_are_the_built_in_tables_with_the_cpp_headers() -> None:
    # The same files (names and header lines) as the C++ version, usable as templates for an external CSV.
    for name, built_in in (
        ("rtu_rows.csv", RTU_DATA),
        ("cable_rows.csv", CABLE_COLOR_DATA),
        ("rtu_channel_rows.csv", RTU_CHANNEL_DATA),
    ):
        assert read_csv_rows(ROOT / "data" / name, CSV_HEADERS[name]) == built_in, name


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_external_csv_replaces_the_built_in_table(tmp_path: Path) -> None:
    first, second = tmp_path / "app" / "data", tmp_path / "cwd" / "data"
    header = "utr,som,logic,link,localizacao,unidade,cota,eixo\n"
    # Excel style: BOM, quoted decimal comma, spaces around fields, blank line at the end.
    write(second / "rtu_rows.csv", "﻿" + header + 'UTR9, X1 ,1,2,Casa de Forca,U01,"127,6",C-D\n\n')
    assert load_rows("rtu_rows.csv", [first, second], RTU_DATA) == [
        ["UTR9", "X1", "1", "2", "Casa de Forca", "U01", "127,6", "C-D"]
    ]
    # The first folder that has the file wins.
    write(first / "rtu_rows.csv", header + "UTR1,A,1,1,GIS,U02,124,A-B\n")
    assert load_rows("rtu_rows.csv", [first, second], RTU_DATA)[0][0] == "UTR1"
    # No file at all: built-in table.
    assert load_rows("rtu_rows.csv", [tmp_path / "none"], RTU_DATA) is RTU_DATA


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ("utr,som\nUTR1,A\n", "Cabecalho CSV invalido"),
        ("", "Cabecalho CSV invalido"),
        ("utr,som,logic,link,localizacao,unidade,cota,eixo\n", "CSV sem dados"),
        ("utr,som,logic,link,localizacao,unidade,cota,eixo\nUTR1,A,1,1,GIS,U02,124,A-B\nUTR2,A\n", "Linha CSV invalida: 3"),
    ],
)
def test_invalid_external_csv_falls_back_and_says_why(tmp_path: Path, capsys, text: str, error: str) -> None:
    path = write(tmp_path / "rtu_rows.csv", text)
    with pytest.raises(ValueError, match=error):
        read_csv_rows(path, CSV_HEADERS["rtu_rows.csv"])
    # An invalid first file is not skipped for a later one: the built-in table is used.
    write(tmp_path / "later" / "rtu_rows.csv", "utr,som,logic,link,localizacao,unidade,cota,eixo\nX,A,1,1,G,U,1,A\n")
    assert load_rows("rtu_rows.csv", [tmp_path, tmp_path / "later"], RTU_DATA) is RTU_DATA
    assert error in capsys.readouterr().err


def test_external_cable_csv_with_a_broken_group_range_is_refused(tmp_path: Path) -> None:
    write(tmp_path / "cable_rows.csv", "cor,pb,par,fio,anilha,corAnilha\n-,-,dezessete,51-59,I,Laranja\n")
    assert load_rows("cable_rows.csv", [tmp_path], CABLE_COLOR_DATA, check_cable_rows) is CABLE_COLOR_DATA
    write(tmp_path / "cable_rows.csv", "cor,pb,par,fio,anilha,corAnilha\n-,-,17-20,51-59,I,Laranja\n")
    assert load_rows("cable_rows.csv", [tmp_path], CABLE_COLOR_DATA, check_cable_rows) == [
        ["-", "-", "17-20", "51-59", "I", "Laranja"]
    ]


# A group is always 4 pairs and 9 wires: other ranges expanded to rows outside what the file declares (audit 14).
@pytest.mark.parametrize(
    ("pairs", "wires"),
    [("17-18", "51-59"), ("17-20", "51-52"), ("17-18", "51-52"), ("17", "51-59"), ("17-20", "51-59-60")],
)
def test_external_cable_csv_with_group_ranges_that_are_not_4_pairs_and_9_wires_is_refused(
    tmp_path: Path, capsys, pairs: str, wires: str
) -> None:
    write(tmp_path / "cable_rows.csv", f"cor,pb,par,fio,anilha,corAnilha\n-,-,{pairs},{wires},I,Laranja\n")
    assert load_rows("cable_rows.csv", [tmp_path], CABLE_COLOR_DATA, check_cable_rows) is CABLE_COLOR_DATA
    assert "cable_rows.csv" in capsys.readouterr().err
