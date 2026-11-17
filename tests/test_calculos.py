import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from bitbyte_logic import (
    bitbyte_from_ptno,
    bitbyte_from_ptno_result,
    ptno_from_bitbyte,
    ptno_from_bitbyte_result,
)

INVALID = "Entrada invalida"
OUT_OF_RANGE = "Entrada fora dos intervalos validos"
SOSTAT = "Calculadora para SOSTAT, verifique a SOANLG para pontos analogicos"
TWO_WAY = "2WAY sem timestamp (Secao 21)"
PSEUDO = (
    "Faixa de pseudo ponto (7000-8192): nas UTRs padrao nao ha endereco IEC (BITBYT = 0). "
    "SEMD1, SEMD3 e SEMD4 tem pontos reais nesta faixa: consultar o banco."
)


@pytest.mark.parametrize(
    ("ptno", "expected"),
    [
        (0, 0),
        (2047, 2047),
        (2048, -1),
        (9999, -1),
        (10000, 0),
        (11023, 2046),
        (11024, -1),
        (15000, 2048),
        (16023, 4094),
        (16024, -1),
        (25000, 4608),
        (25063, 4727),
        (25064, 4736),
        (25255, 5111),
        (25256, -1),
        (36000, 5632),
        (36063, 5751),
        (36064, 5760),
        (36087, 5799),
        (36088, 5808),
        (36095, 5815),
        (36096, 5824),
        (36255, 6135),
        (36256, -1),
    ],
)
def test_ptno_range_boundaries(ptno, expected):
    assert bitbyte_from_ptno(str(ptno)) == expected


@pytest.mark.parametrize(
    ("bitbyte", "expected"),
    [
        (0, 10000),
        (2046, 11023),
        (2048, 15000),
        (4094, 16023),
        (4095, -1),
        (4096, 20000),
        (4607, -1),
        (4104, -1),
        (4608, 25000),
        (4727, 25063),
        (4728, -1),
        (5751, 36063),
        (5752, -1),
        (5815, 36095),
        (6999, -1),
        (7000, 0),
        (8192, 0),
        (8193, -1),
    ],
)
def test_bitbyte_range_boundaries(bitbyte, expected):
    assert ptno_from_bitbyte(str(bitbyte)) == expected


def test_bitbyte_from_ptno_result_messages():
    assert bitbyte_from_ptno_result("0") == (0, SOSTAT, "SOSTAT")
    assert bitbyte_from_ptno_result("2047") == (2047, SOSTAT, "SOSTAT")
    assert bitbyte_from_ptno_result("10000") == (0, "", "Resultado")
    assert bitbyte_from_ptno_result(" 15100 ") == (2248, "", "Resultado")
    assert bitbyte_from_ptno_result("36095") == (5815, "", "Resultado")
    # Text and negative numbers are invalid input; a number outside every range is out of range (as in C++).
    for value in ("-1", "abc", "1.5", "", None):
        assert bitbyte_from_ptno_result(value) == (-1, INVALID, "Erro")
    for value in ("2048", "36256", " 99999 "):
        assert bitbyte_from_ptno_result(value) == (-1, OUT_OF_RANGE, "Erro")


def test_ptno_from_bitbyte_result_messages():
    assert ptno_from_bitbyte_result("0") == (10000, TWO_WAY, "Resultado")
    assert ptno_from_bitbyte_result("2046") == (11023, TWO_WAY, "Resultado")
    assert ptno_from_bitbyte_result("2048") == (15000, "", "Resultado")
    assert ptno_from_bitbyte_result("4727") == (25063, "", "Resultado")
    for value in ("-5", "abc", "", None):
        assert ptno_from_bitbyte_result(value) == (-1, INVALID, "Erro")
    for value in ("1", "4095", "6999", "8193"):
        assert ptno_from_bitbyte_result(value) == (-1, OUT_OF_RANGE, "Erro")


@pytest.mark.parametrize("bitbyte", ["7000", "7001", "8192"])
def test_pseudo_point_result_zero_is_not_an_error(bitbyte):
    result, message, title = ptno_from_bitbyte_result(bitbyte)

    assert result == 0
    assert (message, title) == (PSEUDO, "Atencao")


def test_calculo_1_valid_ranges():
    assert bitbyte_from_ptno("100") == 100
    assert bitbyte_from_ptno("10100") == 200
    assert bitbyte_from_ptno("15100") == 2248
    assert bitbyte_from_ptno("25008") == 4624
    assert bitbyte_from_ptno("36008") == 5648
    assert bitbyte_from_ptno("36088") == 5808
    assert bitbyte_from_ptno("36095") == 5815


def test_calculo_1_invalid_ranges():
    for value in ("invalid", "-1", "2050", "12000", "20256", "36256", "40000"):
        assert bitbyte_from_ptno(value) == -1


def test_calculo_2_valid_ranges():
    assert ptno_from_bitbyte("0") == 10000
    assert ptno_from_bitbyte("200") == 10100
    assert ptno_from_bitbyte("2046") == 11023
    assert ptno_from_bitbyte("2248") == 15100
    assert ptno_from_bitbyte("4608") == 25000
    assert ptno_from_bitbyte("4624") == 25008
    assert ptno_from_bitbyte("4727") == 25063
    assert ptno_from_bitbyte("5632") == 36000
    assert ptno_from_bitbyte("5648") == 36008
    assert ptno_from_bitbyte("5751") == 36063
    assert ptno_from_bitbyte("5808") == 36088
    assert ptno_from_bitbyte("5815") == 36095
    assert ptno_from_bitbyte("7000") == 0


def test_calculo_2_invalid_ranges():
    for value in (
        "invalid",
        "-5",
        "1",
        "2047",
        "2049",
        "4616",
        "4744",
        "5768",
        "5816",
        "9000",
    ):
        assert ptno_from_bitbyte(value) == -1


def test_trimmed_and_none_inputs():
    assert bitbyte_from_ptno(" 15100 ") == 2248
    assert ptno_from_bitbyte("\t2248\n") == 15100
    assert bitbyte_from_ptno(None) == -1
    assert ptno_from_bitbyte(None) == -1


def test_java_compatible_collision_is_intentional():
    assert bitbyte_from_ptno("100") == 100
    assert bitbyte_from_ptno("10050") == 100
    assert ptno_from_bitbyte("100") == 10050


def test_ptno_to_bitbyte_and_back_is_exact_for_every_ptno_from_10000():
    # Parity with the Web calculator: the inverse is only used where it is unique.
    for ptno in range(10000, 36257):
        bitbyte = bitbyte_from_ptno(str(ptno))
        if bitbyte >= 0:
            assert ptno_from_bitbyte(str(bitbyte)) == ptno, ptno


def test_bitbyte_without_a_unique_ptno_stays_warning_or_error():
    for bitbyte in ("7000", "7500", "8192"):
        assert ptno_from_bitbyte_result(bitbyte) == (0, PSEUDO, "Atencao")
    for bitbyte in ("4616", "4623", "5640", "1", "2049"):
        assert ptno_from_bitbyte_result(bitbyte)[0] == -1
