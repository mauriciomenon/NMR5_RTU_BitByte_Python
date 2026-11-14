"""Inputs where Python disagreed with the Java/C++ versions in the 2026-11-13 differential test."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from analog_logic import calculate_analog
from bitbyte_logic import parse_input


@pytest.mark.parametrize("text", ["1_0", "1_000", "_12", "12_"])
def test_point_input_rejects_underscores(text: str) -> None:
    assert parse_input(text) == -1


def test_point_input_still_accepts_plain_and_padded_numbers() -> None:
    assert parse_input(" 12 ") == 12
    assert parse_input("+5") == 5


@pytest.mark.parametrize(
    ("value", "mode"),
    [
        ("1_0", "measured"),
        ("1_0.5", "measured"),
        ("1_0", "raw_int16"),
        ("1_0", "raw_hex16"),
        ("0x1_0", "raw_hex16"),
    ],
)
def test_analog_inputs_reject_underscores(value: str, mode: str) -> None:
    with pytest.raises(ValueError):
        calculate_analog("4", "20", "0", "10", value, mode)
