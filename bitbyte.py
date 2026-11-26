"""Digital point converter (SOSTAT): SDRM Section 21 (IEC-870-5 unbalanced), same rule and texts in the five apps.

BITBYTE is the IEC address (database column BITBYT), PNTNO the Network Manager point. Not a strict inverse:
BITBYTE 0-2047 (analog identity) and the 2WAY block share PNTNO values.
"""

import re

# (first BITBYTE, last BITBYTE, first PNTNO) of the 1-bit blocks, SDRM 21.4 a: 2WAY without and with timestamp.
ONE_BIT_BLOCKS = ((10000, 11023, 0), (15000, 16023, 2048))
# The same for the 2-bit blocks, SDRM 21.4 b/c: 4WAY and LACH, without and with timestamp; 8 BITBYTE per group of
# 16 PNTNO.
TWO_BIT_BLOCKS = ((20000, 20255, 4096), (25000, 25255, 4608), (33000, 33255, 5120), (36000, 36255, 5632))

# Number grammar shared by every numeric field: optional sign, ASCII digits only.
# int()/float()/str.isdigit() also take "1_0" and non-ASCII digits (fullwidth, Arabic-Indic); Java and C++ do not.
ASCII_INT = re.compile(r"[+-]?[0-9]+")


def parse_input(value):
    """Optional sign and ASCII digits after trimming; None for anything else."""
    # str.strip() removes every Unicode whitespace (tab, NBSP, U+3000, ...).
    text = str(value).strip()
    if not ASCII_INT.fullmatch(text):
        return None
    try:
        return int(text)
    except ValueError:
        # int() refuses texts above its digit limit (thousands of digits).
        return None


def pntno_from_bitbyte(value):
    """PNTNO of a typed BITBYTE; None for an invalid input or an address outside the blocks."""
    bitbyte = parse_input(value)
    if bitbyte is None:
        return None
    if 0 <= bitbyte <= 2047:
        return bitbyte
    for first, last, pntno in ONE_BIT_BLOCKS:
        if first <= bitbyte <= last:
            return pntno + 2 * (bitbyte - first)
    for first, last, pntno in TWO_BIT_BLOCKS:
        if first <= bitbyte <= last:
            d = bitbyte - first
            return pntno + 16 * (d // 8) + d % 8
    return None


def bitbyte_from_pntno(value):
    """BITBYTE of a typed PNTNO; 0 for a pseudo point (7000-8192); None for an invalid input or a PNTNO no address
    gives (odd in a 1-bit block, the last 8 of each group of 16 in a 2-bit block)."""
    pntno = parse_input(value)
    if pntno is None:
        return None
    # Every block spans two PNTNO per address.
    for first, last, base in ONE_BIT_BLOCKS:
        if base <= pntno < base + 2 * (last - first + 1):
            d = pntno - base
            return None if d % 2 else first + d // 2
    for first, last, base in TWO_BIT_BLOCKS:
        if base <= pntno < base + 2 * (last - first + 1):
            d = pntno - base
            # Only the first 8 NM points of each group of 16 exist.
            return None if d % 16 > 7 else first + d // 16 * 8 + d % 16
    return 0 if 7000 <= pntno <= 8192 else None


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

# The two directions of the converter, in the order on screen: (label, conversion).
DIRECTIONS = ((TO_PNTNO, pntno_from_bitbyte), (TO_BITBYT, bitbyte_from_pntno))
