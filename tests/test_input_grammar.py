"""Number input grammar, same table in the Java, Python and C++ repos.

Accepted: any Unicode whitespace around (trimmed), one optional sign, ASCII digits (plus the decimal separator or
the hex digits of the field). Everything else is rejected.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from analog_logic import parse_finite_float, parse_hex16_to_int, parse_int16
from bitbyte_logic import (
    bitbyte_from_ptno_result,
    parse_input,
    ptno_from_bitbyte_result,
)

ACCEPTED = [
    (" 7 ", 7),
    ("\t+5\u00a0", 5),
    ("-0", 0),
    ("\u3000 9 \u3000", 9),
    ("\u20078\u202f", 8),
]
REJECTED = [
    "\uff11\uff12",  # fullwidth 12
    "\u0663",  # Arabic-Indic 3
    "\u0969",  # Devanagari 3
    "1 2",
    "1_0",
    "++1",
    "+-1",
    "--1",
    "1z",
    "",
    " ",
    "+",
    "\u200b7",  # zero width space is not whitespace
]


@pytest.mark.parametrize(("text", "expected"), ACCEPTED)
def test_every_number_field_accepts(text: str, expected: int) -> None:
    assert parse_input(text) == expected
    assert parse_int16(text) == expected
    assert parse_hex16_to_int(text) == expected
    assert parse_finite_float(text, "Valor") == expected


@pytest.mark.parametrize("text", REJECTED)
def test_every_number_field_rejects(text: str) -> None:
    assert parse_input(text) == -1
    assert bitbyte_from_ptno_result(text)[2] == "Erro"
    assert ptno_from_bitbyte_result(text)[2] == "Erro"
    with pytest.raises(ValueError, match="^INT16 deve ser um inteiro"):
        parse_int16(text)
    with pytest.raises(ValueError, match="^HEX16 deve estar entre"):
        parse_hex16_to_int(text)
    with pytest.raises(ValueError, match="^Valor: valor numerico invalido"):
        parse_finite_float(text, "Valor")


@pytest.mark.parametrize(("text", "expected"), [("1,5", 1.5), ("-1.5", -1.5), (" +,5 ", 0.5), ("5.", 5.0)])
def test_decimal_separator_is_unchanged(text: str, expected: float) -> None:
    assert parse_finite_float(text, "Valor") == expected


@pytest.mark.parametrize("text", ["1e3", "inf", "nan", "0x10", "1.2.3", "1,2,3", ".", "\uff11,5", "1.\u0665"])
def test_decimal_field_rejects_letters_and_extra_separators(text: str) -> None:
    with pytest.raises(ValueError, match="^Valor: valor numerico invalido"):
        parse_finite_float(text, "Valor")


@pytest.mark.parametrize(("text", "expected"), [("0xFF", 255), ("ff", 255), (" 0X7fff ", 32767), ("+8000", -32768)])
def test_hex_field_accepts_ascii_hex_digits(text: str, expected: int) -> None:
    assert parse_hex16_to_int(text) == expected


@pytest.mark.parametrize("text", ["0x", "0x0x10", "0x+ff", "f f", "\uff46\uff46", "0x\u0661", "fg"])
def test_hex_field_rejects_everything_else(text: str) -> None:
    with pytest.raises(ValueError, match="^HEX16 deve estar entre"):
        parse_hex16_to_int(text)
