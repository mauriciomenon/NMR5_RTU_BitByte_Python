"""Digital converter (SOSTAT), SDRM Section 21.4: vectors 6.2 and 6.3 of AUDITORIA_SOSTAT.md (2026-11-17), the
same list as tests/sostat.mjs of the canonical Web app. Internal names: bitbyte_from_ptno = BITBYT -> PNTNO,
ptno_from_bitbyte = PNTNO -> BITBYT."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

import bitbyte_logic
from bitbyte_logic import bitbyte_from_ptno, ptno_from_bitbyte

E = -1  # error

# 6.2: BITBYT (IEC address) -> PNTNO (NM point).
FORWARD = [
    (10000, 0), (10001, 2), (10590, 1180), (11023, 2046), (11024, E),
    (15000, 2048), (15134, 2316), (16023, 4094), (16024, E),
    (20000, 4096), (20007, 4103), (20008, 4112), (20064, 4224), (20255, 4599), (20256, E),
    (25000, 4608), (25007, 4615), (25008, 4624), (25063, 4727), (25064, 4736), (25133, 4869), (25143, 4887),
    (25255, 5111), (25256, E),
    (33000, 5120), (33008, 5136), (33255, 5623), (33256, E),
    (36000, 5632), (36023, 5671), (36063, 5751), (36064, 5760), (36086, 5798), (36087, 5799), (36088, 5808),
    (36094, 5814), (36095, 5815), (36255, 6135), (36256, E),
    (0, 0), (1, 1), (156, 156), (2047, 2047),
    (2048, E), (9999, E), (40000, E), (66817, E),
    (-1, E), ("abc", E), ("", E),
]  # fmt: skip

# 6.3: PNTNO (NM point) -> BITBYT (IEC address).
BACKWARD = [
    (0, 10000), (2, 10001), (1180, 10590), (2046, 11023), (1, E), (2047, E), (2049, E), (4095, E),
    (2048, 15000), (2316, 15134), (4094, 16023),
    (4096, 20000), (4103, 20007), (4104, E), (4112, 20008), (4599, 20255), (4600, E),
    (4608, 25000), (4615, 25007), (4616, E), (4624, 25008), (4727, 25063), (4728, E), (4736, 25064), (4869, 25133),
    (4887, 25143), (5111, 25255), (5112, E),
    (5120, 33000), (5127, 33007), (5128, E), (5136, 33008), (5623, 33255),
    (5632, 36000), (5671, 36023), (5751, 36063), (5752, E), (5760, 36064), (5798, 36086), (5799, 36087),
    (5808, 36088), (5814, 36094), (5815, 36095), (5816, E), (6135, 36255), (6136, E),
    (6144, E), (6999, E), (7000, 0), (7934, 0), (8192, 0), (8193, E),
    (-1, E), ("abc", E), ("", E),
]  # fmt: skip


@pytest.mark.parametrize(("bitbyt", "expected"), FORWARD)
def test_bitbyt_to_pntno_vectors(bitbyt, expected):
    assert bitbyte_from_ptno(str(bitbyt)) == expected


@pytest.mark.parametrize(("pntno", "expected"), BACKWARD)
def test_pntno_to_bitbyt_vectors(pntno, expected):
    assert ptno_from_bitbyte(str(pntno)) == expected


def test_java_compatible_collision_and_trimmed_or_missing_input():
    # BITBYT 100 and 10050 both give PNTNO 100; back, 100 gives 10050 (the Java rule, kept on purpose).
    assert bitbyte_from_ptno("100") == bitbyte_from_ptno("10050") == 100 and ptno_from_bitbyte("100") == 10050
    assert bitbyte_from_ptno(" 15100 ") == 2248 and ptno_from_bitbyte("\t2248\n") == 15100
    assert bitbyte_from_ptno(None) == ptno_from_bitbyte(None) == -1


def test_round_trip_of_the_3072_addresses_without_a_repeated_pntno():
    seen = {}
    for bitbyt in range(10000, 36256):
        pntno = bitbyte_from_ptno(str(bitbyt))
        if pntno >= 0:
            assert pntno not in seen, (bitbyt, seen.get(pntno))
            seen[pntno] = bitbyt
            assert ptno_from_bitbyte(str(pntno)) == bitbyt, bitbyt
    assert len(seen) == 3072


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


def test_the_old_rule_copy_refused_the_points_of_the_database():
    assert old_bitbyte_from_ptno(36086) == -1 and old_ptno_from_bitbyte(5798) == -1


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


def test_screen_texts_are_the_approved_ones_and_carry_no_old_names():
    # One short error and nothing else; arrows U+2192, minus U+2212 and product U+00B7 as in the Rust app.
    assert bitbyte_logic.INVALID_INPUT == "Entrada inválida."
    assert (bitbyte_logic.TO_PNTNO, bitbyte_logic.TO_BITBYT) == ("BITBYTE → PNTNO", "PNTNO → BITBYTE")
    assert bitbyte_logic.RANGE_NOTE[0].startswith("Legenda: d = BITBYTE − S_F  (Exemplo")
    assert bitbyte_logic.RANGES[3][4] == "PNTNO = 4096 + 16·(d div 8) + (d mod 8)"
    # Every range of the table is the one the rule answers, end to end.
    for _kind, start, bitbyte, pntno, _rule in bitbyte_logic.RANGES[1:-1]:
        first, last = bitbyte.split("-")
        assert first == start
        assert f"{bitbyte_from_ptno(first)}-{bitbyte_from_ptno(last)}" == pntno
    texts = [value for name, value in vars(bitbyte_logic).items() if name.isupper() and isinstance(value, str)]
    texts += [cell for row in bitbyte_logic.RANGES for cell in row] + list(bitbyte_logic.RANGE_NOTE)
    assert not any(re.search(r"\bPTNO\b|BitByte|BITBYT\b|DB4|2026-07-14", text) for text in texts)
