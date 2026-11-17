"""Vectors of the SOSTAT converter (SDRM Section 21): the same list is tested in the five NMR5 RTU BitByte apps."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from bitbyte_logic import (
    ONE_BIT_BLOCKS,
    PSEUDO_POINT,
    TWO_BIT_BLOCKS,
    bitbyte_from_ptno,
    bitbyte_from_ptno_result,
    ptno_from_bitbyte,
    ptno_from_bitbyte_result,
)

ERR = -1

# PTNO (IEC address, column BITBYT) -> BitByte (NM point, column PNTNO).
PTNO_VECTORS = [
    (10000, 0), (10001, 2), (10590, 1180), (11023, 2046), (11024, ERR),
    (15000, 2048), (15134, 2316), (16023, 4094), (16024, ERR),
    (20000, 4096), (20007, 4103), (20008, 4112), (20064, 4224), (20255, 4599), (20256, ERR),
    (25000, 4608), (25007, 4615), (25008, 4624), (25063, 4727), (25064, 4736), (25133, 4869), (25143, 4887),
    (25255, 5111), (25256, ERR),
    (33000, 5120), (33008, 5136), (33255, 5623), (33256, ERR),
    (36000, 5632), (36023, 5671), (36063, 5751), (36064, 5760), (36086, 5798), (36087, 5799), (36088, 5808),
    (36094, 5814), (36095, 5815), (36255, 6135), (36256, ERR),
    (0, 0), (1, 1), (156, 156), (2047, 2047),
    (2048, ERR), (9999, ERR), (40000, ERR), (66817, ERR),
    (-1, ERR), ("abc", ERR), ("", ERR),
]  # fmt: skip

# BitByte (NM point, column PNTNO) -> PTNO (IEC address, column BITBYT).
BITBYTE_VECTORS = [
    (0, 10000), (2, 10001), (1180, 10590), (2046, 11023),
    (1, ERR), (2047, ERR), (2049, ERR), (4095, ERR),
    (2048, 15000), (2316, 15134), (4094, 16023),
    (4096, 20000), (4103, 20007), (4104, ERR), (4112, 20008), (4599, 20255), (4600, ERR),
    (4608, 25000), (4615, 25007), (4616, ERR), (4624, 25008), (4727, 25063), (4728, ERR), (4736, 25064),
    (4869, 25133), (4887, 25143), (5111, 25255), (5112, ERR),
    (5120, 33000), (5127, 33007), (5128, ERR), (5136, 33008), (5623, 33255),
    (5632, 36000), (5671, 36023), (5751, 36063), (5752, ERR), (5760, 36064), (5798, 36086), (5799, 36087),
    (5808, 36088), (5814, 36094), (5815, 36095), (5816, ERR), (6135, 36255), (6136, ERR),
    (6144, ERR), (6999, ERR),
    (7000, 0), (7934, 0), (8192, 0), (8193, ERR),
]  # fmt: skip


@pytest.mark.parametrize(("ptno", "expected"), PTNO_VECTORS)
def test_ptno_to_bitbyte_vectors(ptno, expected):
    assert bitbyte_from_ptno(str(ptno)) == expected


@pytest.mark.parametrize(("bitbyte", "expected"), BITBYTE_VECTORS)
def test_bitbyte_to_ptno_vectors(bitbyte, expected):
    assert ptno_from_bitbyte(str(bitbyte)) == expected


@pytest.mark.parametrize("bitbyte", [7000, 7934, 8192])
def test_pseudo_range_gives_zero_with_the_database_warning(bitbyte):
    assert ptno_from_bitbyte_result(str(bitbyte)) == (0, PSEUDO_POINT, "Atencao")


def test_points_of_the_database_that_were_an_error_before():
    # G12 of the audit: valid by the SDRM and present in the NMR5 database (UTR509A, UTR618A, ECCANDE).
    for ptno, bitbyte in ((36086, 5798), (36087, 5799), (25133, 4869), (25143, 4887)):
        assert bitbyte_from_ptno_result(str(ptno)) == (bitbyte, "", "Resultado")
        assert ptno_from_bitbyte_result(str(bitbyte)) == (ptno, "", "Resultado")


def test_round_trip_of_every_address_of_the_six_blocks():
    addresses = [x for start, end, _ in ONE_BIT_BLOCKS + TWO_BIT_BLOCKS for x in range(start, end + 1)]
    assert len(addresses) == 3072
    for ptno in addresses:
        assert ptno_from_bitbyte(str(bitbyte_from_ptno(str(ptno)))) == ptno, ptno


# Rule of version 1.4.0 and earlier, kept only as the reference of the non-regression sweep.
def old_bitbyte_from_ptno(ptno):
    if 0 <= ptno <= 2047:
        return ptno
    if 10000 <= ptno <= 11023:
        return (ptno - 10000) * 2
    if 15000 <= ptno <= 16023:
        return (ptno - 15000) * 2 + 2048
    for start, end, base in ((25000, 25063, 4608), (36000, 36063, 5632), (36088, 36095, 5808)):
        if start <= ptno <= end:
            return ((ptno - start) // 8) * 16 + (ptno - start) % 8 + base
    return -1


def old_ptno_from_bitbyte(bitbyte):
    if 0 <= bitbyte <= 2047:
        return -1 if bitbyte % 2 else bitbyte // 2 + 10000
    if 2048 <= bitbyte <= 4095:
        return -1 if bitbyte % 2 else (bitbyte + 27952) // 2
    for start, end, offset in ((4608, 4727, 20392), (5632, 5751, 30368)):
        if start <= bitbyte <= end:
            if (bitbyte - start) % 16 > 7:
                return -1
            return bitbyte + offset - 8 * ((bitbyte - start) // 16)
    if 5808 <= bitbyte <= 5815:
        return 36088 + (bitbyte - 5808)
    if 7000 <= bitbyte <= 8192:
        return 0
    return -1


@pytest.mark.parametrize(
    ("new", "old"), [(bitbyte_from_ptno, old_bitbyte_from_ptno), (ptno_from_bitbyte, old_ptno_from_bitbyte)]
)
def test_no_number_of_the_old_rule_changes(new, old):
    newly_valid = 0
    for value in range(-5, 70001):
        before, after = old(value), new(str(value))
        if before >= 0:
            assert after == before, value
        elif after >= 0:
            newly_valid += 1
    # 4 blocks x 256 addresses, less the 136 the old rule already answered.
    assert newly_valid == 888
