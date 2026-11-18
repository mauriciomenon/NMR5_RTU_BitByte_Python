"""BITBYT/PNTNO calculations: SDRM Section 21 (IEC-870-5 unbalanced), same rule and texts in the five apps.

The internal names stay from the first version: "ptno" is the IEC address (screen and database: BITBYT) and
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
    if value is None:
        return -1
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


def bitbyte_from_ptno_result(value):
    ptno = parse_input(value)
    result = bitbyte_from_ptno(value)

    if result < 0:
        return -1, INVALID_MESSAGE, "Erro"
    if 0 <= ptno <= 2047:
        return result, SAME_NUMBER_MESSAGE, "Resultado"
    return result, "", "Resultado"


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


def ptno_from_bitbyte_result(value):
    bitbyte = parse_input(value)
    result = ptno_from_bitbyte(value)

    if result < 0:
        return -1, INVALID_MESSAGE, "Erro"
    if 0 <= bitbyte <= 2047:
        return result, TWO_WAY_MESSAGE, "Resultado"
    if 7000 <= bitbyte <= 8192:
        return result, PSEUDO_MESSAGE, "Aviso"
    return result, "", "Resultado"


# Visible texts of the converter, copied from the canonical Web app (0.3.0); the same in the five apps.
INVALID_MESSAGE = "Entrada invalida ou fora das faixas do SDRM."
SAME_NUMBER_MESSAGE = "Faixa 0-2047: mesmo numero (analogico, SOANLG)."
TWO_WAY_MESSAGE = "Bloco 2WAY sem timestamp (Secao 21). Se for analogico (SOANLG): BITBYT = PNTNO."
PSEUDO_MESSAGE = "Faixa de pseudo ponto: BITBYT 0 nas UTRs padrao. SEMD1, SEMD3 e SEMD4 tem pontos reais aqui."
SCOPE_NOTE = "Regra do SDRM Secao 21. Para um ponto especifico, o banco e a referencia."
SCOPE_EXCEPTIONS = (
    "Excecoes: SEMD1, SEMD3, SEMD4, CAG60, UTRCLP, UTRs pseudo e 4WAY de CD01, ECCANDE e 765kV."
    " Ha pontos divergentes tambem em UTRs padrao (ex.: UTR670-1)."
)
FIELD_LABEL = "BITBYT (endereco IEC) ou PNTNO (ponto NM)"
TO_PNTNO_BUTTON = "BITBYT → PNTNO"
TO_PNTNO_TIP = "Numero digitado = BITBYT (endereco IEC). Atalho: Enter"
TO_BITBYT_BUTTON = "PNTNO → BITBYT"
TO_BITBYT_TIP = "Numero digitado = PNTNO (ponto NM)"
