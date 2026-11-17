"""BitByte/PTNO calculations: SDRM Section 21 (IEC-870-5 unbalanced), same rule in the five apps.

"PTNO" of the app is the IEC address (database column BITBYT); "BitByte" is the NM point (column PNTNO).
The reverse conversion is not a strict inverse: PTNO 0-2047 is returned unchanged (analog branch) and that
part of the BitByte space is read back as 2WAY without timestamp.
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
        return -1, _error_message(ptno), "Erro"
    if 0 <= ptno <= 2047:
        return (
            result,
            "Calculadora para SOSTAT, verifique a SOANLG para pontos analogicos",
            "SOSTAT",
        )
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
        return -1, _error_message(bitbyte), "Erro"
    if 0 <= bitbyte <= 2047:
        return result, TWO_WAY_NO_TIMESTAMP, "Resultado"
    if 7000 <= bitbyte <= 8192:
        return result, PSEUDO_POINT, "Atencao"
    return result, "", "Resultado"


# Same texts in the five apps; a negative number is an invalid input, like text.
INVALID_INPUT = "Entrada invalida"
OUT_OF_RANGE = "Entrada fora dos intervalos validos"
TWO_WAY_NO_TIMESTAMP = "2WAY sem timestamp (Secao 21)"
TIMESTAMP_NOTE = "Com/sem timestamp (pelo bloco do endereco; o tipo de SOE real esta no banco, SOETYP)."
PSEUDO_POINT = (
    "Faixa de pseudo ponto (7000-8192): nas UTRs padrao nao ha endereco IEC (BITBYT = 0). "
    "SEMD1, SEMD3 e SEMD4 tem pontos reais nesta faixa: consultar o banco."
)
# Fixed note of the converter: where the rule is valid.
SCOPE_NOTE = (
    "Regra da Secao 21 do SDRM (IEC-870-5 nao balanceado). Vale para as UTRs padrao. Nao vale para SEMD1, SEMD3, "
    "SEMD4, CAG60 e UTRCLP (numeracao propria: consultar o banco), nem para UTRs pseudo (CCR*, UTRRTC*, UTRDTS*, "
    "UTRCMD, UTRDUP, UTRIDB, UTRIBCAL, AGC*, STAUTR: BITBYT = 0). Nas UTRs CD01, ECCANDE (em parte), 765kV-P e "
    "765kV-A os pontos 4WAY usam PNTNO = 4096 + 2 x (BITBYT - 25000)."
)
# The field names of the app are the opposite of the database columns.
PTNO_LABEL = "PTNO (endereco IEC = BITBYT no banco)"
BITBYTE_LABEL = "BitByte (ponto NM = PNTNO no banco)"


def _error_message(parsed):
    return INVALID_INPUT if parsed < 0 else OUT_OF_RANGE
