"""Digital converter (SOSTAT), SDRM Section 21.4: vectors 6.2 and 6.3 of AUDITORIA_SOSTAT.md (2026-11-17), the
same list as tests/sostat.mjs of the canonical Web app."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bitbyte
from bitbyte import bitbyte_from_pntno, pntno_from_bitbyte

E = None  # error

# 6.2: BITBYTE (IEC address) -> PNTNO (NM point).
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

# 6.3: PNTNO (NM point) -> BITBYTE (IEC address).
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


def test_audit_vectors_of_both_directions():
    for convert, vectors in ((pntno_from_bitbyte, FORWARD), (bitbyte_from_pntno, BACKWARD)):
        for typed, expected in vectors:
            assert convert(str(typed)) == expected, (convert.__name__, typed)


def test_java_compatible_collision_and_trimmed_or_missing_input():
    # BITBYTE 100 and 10050 both give PNTNO 100; back, 100 gives 10050 (the Java rule, kept on purpose).
    assert pntno_from_bitbyte("100") == pntno_from_bitbyte("10050") == 100 and bitbyte_from_pntno("100") == 10050
    assert pntno_from_bitbyte(" 15100 ") == 2248 and bitbyte_from_pntno("\t2248\n") == 15100
    assert pntno_from_bitbyte(None) is None and bitbyte_from_pntno(None) is None


def test_round_trip_of_the_3072_addresses_without_a_repeated_pntno():
    seen = {}
    for address in range(10000, 36256):
        pntno = pntno_from_bitbyte(str(address))
        if pntno is not None:
            assert pntno not in seen, (address, seen.get(pntno))
            seen[pntno] = address
            assert bitbyte_from_pntno(str(pntno)) == address, address
    assert len(seen) == 3072


def test_ranges_table_is_the_rule_and_no_old_name_is_on_screen():
    # Every range of the table is the one the rule answers, end to end.
    for _kind, start, addresses, pntno, _rule in bitbyte.RANGES[1:-1]:
        first, last = addresses.split("-")
        assert first == start
        assert f"{pntno_from_bitbyte(first)}-{pntno_from_bitbyte(last)}" == pntno
    texts = [value for name, value in vars(bitbyte).items() if name.isupper() and isinstance(value, str)]
    texts += [cell for row in bitbyte.RANGES for cell in row] + list(bitbyte.RANGE_NOTE)
    assert not any(re.search(r"\bPTNO\b|BitByte|BITBYT\b|DB4|2026-07-14", text) for text in texts)
