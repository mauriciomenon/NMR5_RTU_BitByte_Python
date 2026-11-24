"""BITBYT/PNTNO calculations: SDRM Section 21 (IEC-870-5 unbalanced), same rule and texts in the five apps.

The internal names stay from the first version: "ptno" is the IEC address (screen: BITBYTE, database: BITBYT) and
"bitbyte" is the Network Manager point (screen and database: PNTNO). The reverse conversion is not a strict
inverse: BITBYT 0-2047 is returned unchanged (analog branch) and PNTNO 0-2047 is read back as 2WAY.
"""

import re

# (first IEC address, last IEC address, first NM point) - SDRM 21.4 a: 2WAY without and with timestamp.
ONE_BIT_BLOCKS = ((10000, 11023, 0), (15000, 16023, 2048))
# SDRM 21.4 b/c: 4WAY and LACH, without and with timestamp; 8 IEC addresses per group of 16 NM points.
TWO_BIT_BLOCKS = ((20000, 20255, 4096), (25000, 25255, 4608), (33000, 33255, 5120), (36000, 36255, 5632))

# Number grammar shared by every numeric field: optional sign, ASCII digits only.
# int()/float()/str.isdigit() also take "1_0" and non-ASCII digits (fullwidth, Arabic-Indic); Java and C++ do not.
ASCII_INT = re.compile(r"[+-]?[0-9]+")


def parse_input(value):
    # str.strip() removes every Unicode whitespace (tab, NBSP, U+3000, ...).
    text = str(value).strip()
    if not ASCII_INT.fullmatch(text):
        return -1
    try:
        return int(text)
    except ValueError:
        # int() refuses texts above its digit limit (thousands of digits).
        return -1


def bitbyte_from_ptno(value):
    ptno = parse_input(value)
    if ptno < 0:
        return -1

    if 0 <= ptno <= 2047:
        return ptno
    for start, end, base in ONE_BIT_BLOCKS:
        if start <= ptno <= end:
            return (ptno - start) * 2 + base
    for start, end, base in TWO_BIT_BLOCKS:
        if start <= ptno <= end:
            offset = ptno - start
            return (offset // 8) * 16 + offset % 8 + base

    return -1


def ptno_from_bitbyte(value):
    bitbyte = parse_input(value)
    if bitbyte < 0:
        return -1

    for start, end, base in ONE_BIT_BLOCKS:
        if base <= bitbyte <= base + (end - start) * 2 + 1:
            # Only even NM point numbers exist in the 1-bit blocks.
            return -1 if bitbyte % 2 else start + (bitbyte - base) // 2
    for start, end, base in TWO_BIT_BLOCKS:
        if base <= bitbyte <= base + (end - start) // 8 * 16 + 15:
            offset = bitbyte - base
            # Only the first 8 NM points of each group of 16 are used.
            return -1 if offset % 16 > 7 else start + (offset // 16) * 8 + offset % 16
    if 7000 <= bitbyte <= 8192:
        return 0

    return -1


# Visible texts of the Pontos Digitais tab, the same as the Rust app (bitbyte.rs). On screen the field is BITBYTE.
# The only message of the converter: no informative texts, a short error only.
INVALID_INPUT = "Entrada inválida."
TAB = "Pontos Digitais"
TITLE = "Conversão"
REFERENCE_TITLE = "Referência"
SCOPE_LINE = "Fonte: SDRM Seção 21 (ABB/Hitachi) e database SCADA NMR5."
EXCEPTIONS = (
    "Atenção: cálculo não aplicável para SEMD1, SEMD3, SEMD4, CAG60, UTRCLP, pseudo (UTR), "
    "CD-01 (4WAY), ECCANDE e 765kV."
)
TO_PNTNO = "BITBYTE → PNTNO"
TO_BITBYT = "PNTNO → BITBYTE"
CONVERT = "Converter"
# In place of a number that does not exist: the converter result of an invalid input, a count outside 16 bits.
NO_VALUE = "--"
RANGE_TITLE = "Faixas definidas"
# "S_F" is TeX notation: the screen writes S with a subscript F (start of the BITBYTE range of the row).
RANGE_HEADERS = ("Tipo", "S_F", "BITBYTE", "PNTNO", "Equação")
# One short line per equation, all with d = BITBYTE - S_F (RANGE_NOTE); no dot for thousands. S_F only where an
# equation uses d.
RANGES = (
    ("Analógico", "", "0-2047", "0-2047", "PNTNO = BITBYTE"),
    ("2WAY sem timestamp", "10000", "10000-11023", "0-2046", "PNTNO = 2·d"),
    ("2WAY com timestamp", "15000", "15000-16023", "2048-4094", "PNTNO = 2048 + 2·d"),
    ("4WAY sem timestamp", "20000", "20000-20255", "4096-4599", "PNTNO = 4096 + 16·(d div 8) + (d mod 8)"),
    ("4WAY com timestamp", "25000", "25000-25255", "4608-5111", "PNTNO = 4608 + 16·(d div 8) + (d mod 8)"),
    ("LACH sem timestamp", "33000", "33000-33255", "5120-5623", "PNTNO = 5120 + 16·(d div 8) + (d mod 8)"),
    ("LACH com timestamp", "36000", "36000-36255", "5632-6135", "PNTNO = 5632 + 16·(d div 8) + (d mod 8)"),
    ("Pseudoponto", "", "-", "7000-8192", "PNTNO → BITBYTE é 0"),
)
# Legend under the table, one line: d with its example, a wide gap (about 5 tabs), div and mod.
RANGE_NOTE = (
    "Legenda: d = BITBYTE − S_F  (Exemplo: no 4WAY sem timestamp S_F é 20000)",
    "div e mod: quociente e resto da divisão inteira.",
)
