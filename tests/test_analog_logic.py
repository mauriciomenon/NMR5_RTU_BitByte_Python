import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from analog_logic import (
    RAW_MAX,
    calculate_analog,
    range_from_bias_scale,
    scada_value,
    table_points,
)


def test_calculate_analog_defaults():
    result = calculate_analog(4, 20, 0, 10, 5)

    assert result.current_ma == 12.0
    assert result.measured_value == 5.0
    assert result.bias == -2.5
    assert result.scale == 10
    assert result.raw_int16 == 19660
    assert result.raw_hex16 == "0x4ccc"
    assert result.range_percent == 50.0
    assert result.raw_percent == pytest.approx(60.0, abs=0.01)
    assert result.out_of_scale is False


def test_calculate_analog_scaled_range():
    result = calculate_analog(4, 20, 0, 100, 50)

    assert result.current_ma == 12.0
    assert result.measured_value == 50.0
    assert result.bias == -25.0
    assert result.scale == 100
    assert result.raw_int16 == 19660
    assert result.raw_hex16 == "0x4ccc"
    assert result.range_percent == 50.0
    assert result.raw_percent == pytest.approx(60.0, abs=0.01)


def test_calculate_analog_uses_configured_current_limits():
    result = calculate_analog(0, 10, 0, 100, 5)

    assert result.current_ma == 0.5
    assert result.measured_value == 5.0
    assert result.bias == 0.0
    assert result.scale == 100
    assert result.raw_int16 == 1638
    assert result.raw_hex16 == "0x0666"
    assert result.range_percent == 5.0
    assert result.raw_percent == pytest.approx(5.0, abs=0.01)


def test_calculate_analog_formats_negative_raw_as_hex16():
    result = calculate_analog(4, 20, 0, 10, -5)

    assert result.raw_int16 < 0
    assert result.raw_hex16 == "0xe667"
    assert result.out_of_scale is True


def test_calculate_analog_from_current_ma():
    result = calculate_analog(4, 20, 0, 10, 12, "current_ma")

    assert result.measured_value == 5.0
    assert result.current_ma == 12.0
    assert result.raw_int16 == 19660
    assert result.raw_hex16 == "0x4ccc"


def test_calculate_analog_from_raw_int16():
    result = calculate_analog(4, 20, 0, 10, 19660, "raw_int16")

    assert result.measured_value == pytest.approx(4.999, abs=0.01)
    assert result.current_ma == pytest.approx(12.0, abs=0.01)
    assert result.raw_int16 == 19660
    assert result.raw_hex16 == "0x4ccc"


def test_calculate_analog_from_raw_hex16():
    result = calculate_analog(4, 20, 0, 10, "0x4ccc", "raw_hex16")

    assert result.measured_value == pytest.approx(4.999, abs=0.01)
    assert result.current_ma == pytest.approx(12.0, abs=0.01)
    assert result.raw_int16 == 19660
    assert result.raw_hex16 == "0x4ccc"


def test_calculate_analog_from_negative_hex16():
    result = calculate_analog(4, 20, 0, 10, "0xe667", "raw_hex16")

    assert result.raw_int16 == -6553
    assert result.raw_hex16 == "0xe667"
    assert result.out_of_scale is True


def test_calculate_analog_rejects_zero_range_span():
    with pytest.raises(ValueError, match="^Range superior deve ser diferente do inferior$"):
        calculate_analog(4, 20, 10, 10, 5)


def test_calculate_analog_rejects_zero_current_span():
    with pytest.raises(ValueError, match="^Limites de corrente invalidos$"):
        calculate_analog(4, 4, 0, 10, 5)


def test_calculate_analog_rejects_zero_upper_limit():
    with pytest.raises(ValueError, match="diferente de zero"):
        calculate_analog(-20, 0, 0, 10, 5)
    # lim_sup == 0 wins over the zero span check.
    with pytest.raises(ValueError, match="diferente de zero"):
        calculate_analog(0, 0, 0, 10, 5)


@pytest.mark.parametrize("span", [1e-12, -1e-12, 1e-13, 0.0])
def test_calculate_analog_rejects_near_zero_spans_like_cpp(span):
    with pytest.raises(ValueError, match="^Range superior deve ser diferente do inferior$"):
        calculate_analog(4, 20, 0, span, 5)
    with pytest.raises(ValueError, match="^Limites de corrente invalidos$"):
        # 4 + 1e-12 - 4 is not exactly 1e-12 in binary floats, so the current span uses half of it.
        calculate_analog(4, 4 + span / 2, 0, 10, 5)
    with pytest.raises(ValueError, match="^Limite superior deve ser diferente de zero$"):
        calculate_analog(-4, span, 0, 10, 5)


def test_calculate_analog_accepts_spans_just_above_the_limit():
    # 2e-12, not 1.1e-12: the subtraction of two floats must stay above 1e-12.
    assert calculate_analog(0, 2e-12, 0, 2e-12, 1e-12).range_percent == 50.0
    assert calculate_analog(0, -2e-12, 0, -2e-12, -1e-12).range_percent == 50.0


FIELD_NAMES = ("Limite inferior", "Limite superior", "Range inf", "Range sup", "Valor")


@pytest.mark.parametrize("bad", ["inf", "-inf", "nan", "1e999", "9" * 400, "abc", ""])
@pytest.mark.parametrize("position", range(5))
def test_calculate_analog_rejects_non_finite_inputs(bad, position):
    args = ["4", "20", "0", "10", "5"]
    args[position] = bad

    with pytest.raises(ValueError, match=f"^{FIELD_NAMES[position]}: "):
        calculate_analog(*args)


def test_calculate_analog_rejects_non_finite_current_ma_input():
    with pytest.raises(ValueError, match="^Valor: "):
        calculate_analog(4, 20, 0, 10, "nan", "current_ma")


def test_calculate_analog_rejects_non_finite_computed_current():
    with pytest.raises(ValueError, match=r"^Corrente \(mA\): "):
        calculate_analog(4, 20, 0, 1e-11, 1e308)
    with pytest.raises(ValueError, match="fora da faixa numerica"):
        calculate_analog(0, 1e-11, 0, 1e308, 1e300, "current_ma")


@pytest.mark.parametrize("lim_sup", [20, 10, 0.3, 7.77])
def test_raw_input_round_trips_over_full_int16_range(lim_sup):
    for raw in range(-32768, 32768):
        result = calculate_analog(4, lim_sup, 0, 10, raw, "raw_int16")
        assert result.raw_int16 == raw
        assert result.raw_hex16 == f"0x{raw & 0xFFFF:04x}"

        from_hex = calculate_analog(
            4, lim_sup, 0, 10, f"{raw & 0xFFFF:04x}", "raw_hex16"
        )
        assert from_hex.raw_int16 == raw


@pytest.mark.parametrize(
    "value", ["-32769", "32768", "9" * 400, "1.5", "abc", "", "inf"]
)
def test_raw_int16_input_rejects_out_of_range(value):
    with pytest.raises(
        ValueError, match="INT16 deve ser um inteiro entre -32768 e 32767"
    ):
        calculate_analog(4, 20, 0, 10, value, "raw_int16")


@pytest.mark.parametrize(
    "value", ["-ffffff", "-1", "0x10000", "10000", "zz", "", "f" * 400]
)
def test_raw_hex16_input_rejects_out_of_range(value):
    with pytest.raises(ValueError, match="HEX16 deve estar entre 0x0000 e 0xffff"):
        calculate_analog(4, 20, 0, 10, value, "raw_hex16")


def test_raw_input_accepts_limits_and_whitespace():
    assert calculate_analog(4, 20, 0, 10, " -32768 ", "raw_int16").raw_hex16 == "0x8000"
    assert calculate_analog(4, 20, 0, 10, "32767", "raw_int16").raw_hex16 == "0x7fff"
    assert calculate_analog(4, 20, 0, 10, " 0XFFFF ", "raw_hex16").raw_int16 == -1
    assert calculate_analog(4, 20, 0, 10, "0000", "raw_hex16").raw_int16 == 0


@pytest.mark.parametrize(
    ("value", "mode"),
    [
        (100, "measured"),
        (-100, "measured"),
        (40.001, "current_ma"),
        (-20.01, "current_ma"),
    ],
)
def test_value_outside_int16_has_no_masked_hex(value, mode):
    result = calculate_analog(4, 20, 0, 10, value, mode)

    assert not -32768 <= result.raw_int16 <= 32767
    assert result.raw_hex16 == "--"
    assert result.out_of_scale is True


def test_exact_full_scale_is_not_out_of_scale_by_rounding():
    # 0.1 + (100.1 - 0.1) * (0.3 - 0.1) / 100.0 == 0.30000000000000004
    top = calculate_analog(0.1, 0.3, 0.1, 100.1, 100.1)
    assert top.current_ma > 0.3
    assert top.out_of_scale is False

    assert calculate_analog(4, 20, 0, 10, 10).out_of_scale is False
    assert calculate_analog(4, 20, 0, 10, 0).out_of_scale is False
    assert calculate_analog(4, 20, 0, 10, 10.001).out_of_scale is True
    assert calculate_analog(4, 20, 0, 10, -0.001).out_of_scale is True


def test_decimal_comma_and_whitespace_are_accepted():
    result = calculate_analog(" 4,0 ", "20", "0", "10,0", " 4,5\t")

    assert result == calculate_analog(4, 20, 0, 10, 4.5)
    with pytest.raises(ValueError, match="^Valor: valor numerico invalido"):
        calculate_analog(4, 20, 0, 10, "1.234,5")


def scada_eng(bias, scale, raw_int16):
    # NMR5 SCADA (RANGER_SOANLG and the original Excel calculator): SCALE is the value at INT16 32767.
    return bias + (scale - bias) * raw_int16 / RAW_MAX


# (lim_inf mA, lim_sup mA, range_inf, range_sup) -> (BIAS, SCALE)
SCADA_VECTORS = [
    ((4, 20, 0, 100), (-25, 100)),  # DB4: GENERADOR DEVANADO ESTATOR TEMP
    ((4, 20, 0, 80), (-20, 80)),  # Excel calculator, Plan1
    ((4, 20, -10, 10), (-15, 10)),
    ((0, 20, -36, 36), (-36, 36)),
    ((0, 20, 0, 100), (0, 100)),
    ((-20, 20, -100, 100), (0, 100)),  # bipolar
]


@pytest.mark.parametrize(("limits", "expected"), SCADA_VECTORS)
def test_bias_scale_match_nmr5_scada(limits, expected):
    result = calculate_analog(*limits, limits[3])

    assert (result.bias, result.scale) == pytest.approx(expected)


@pytest.mark.parametrize(("limits", "expected"), SCADA_VECTORS)
def test_bias_scale_round_trip_through_scada_formula(limits, expected):
    lim_inf, lim_sup, range_inf, range_sup = limits
    result = calculate_analog(*limits, range_sup)

    assert scada_eng(result.bias, result.scale, RAW_MAX) == pytest.approx(range_sup)
    if lim_inf == -lim_sup:
        assert scada_eng(result.bias, result.scale, -RAW_MAX) == pytest.approx(range_inf)
    else:
        raw_at_lim_inf = lim_inf / lim_sup * RAW_MAX
        assert scada_eng(result.bias, result.scale, raw_at_lim_inf) == pytest.approx(range_inf)


@pytest.mark.parametrize(
    ("eng", "current_ma", "raw_int16"),
    [(0, 4, 6553), (20, 8, 13106), (40, 12, 19660), (60, 16, 26213), (80, 20, 32767)],
)
def test_excel_calculator_table_4_20_ma_0_to_80(eng, current_ma, raw_int16):
    result = calculate_analog(4, 20, 0, 80, eng)

    assert result.current_ma == pytest.approx(current_ma)
    assert result.raw_int16 == raw_int16
    assert (result.bias, result.scale) == pytest.approx((-20, 80))
    # The truncated INT16 reads back within one count of the engineering value.
    assert scada_eng(result.bias, result.scale, raw_int16) == pytest.approx(eng, abs=100 / RAW_MAX)


def test_table_matches_the_spreadsheet_unipolar_4_20_ma_0_to_80():
    rows = table_points(4, 20, 0, 80)

    assert [row.measured_value for row in rows] == [0, 20, 40, 60, 80]
    assert [row.current_ma for row in rows] == pytest.approx([4, 8, 12, 16, 20])
    assert [row.raw_int16 for row in rows] == [6553, 13106, 19660, 26213, 32767]
    assert [row.raw_hex16 for row in rows] == ["0x1999", "0x3332", "0x4ccc", "0x6665", "0x7fff"]
    # Column I of the spreadsheet: what the SCADA shows for each INT16, within one count.
    assert [row.scada_value for row in rows] == pytest.approx([0, 20, 40, 60, 80], abs=100 / RAW_MAX)
    assert rows[-1].scada_value == 80


def test_table_unipolar_steps_start_at_range_inf():
    # The spreadsheet uses span*25% (assumes min 0); the apps keep min + span*25%.
    rows = table_points(4, 20, 50, 150)
    assert [row.measured_value for row in rows] == [50, 75, 100, 125, 150]
    assert [row.raw_int16 for row in rows] == [6553, 13106, 19660, 26213, 32767]


def test_table_matches_the_spreadsheet_bipolar_0_20_ma():
    # Bipolar (dipole): -20..+20 mA, negative INT16 is ROUNDDOWN(mA/20*32768), positive INT(mA/20*32767).
    rows = table_points(0, 20, 0, 100, bipolar=True)

    assert [row.measured_value for row in rows] == [-100, -50, 0, 50, 100]
    assert [row.current_ma for row in rows] == pytest.approx([-20, -10, 0, 10, 20])
    assert [row.raw_int16 for row in rows] == [-32768, -16384, 0, 16383, 32767]
    assert [row.raw_hex16 for row in rows] == ["0x8000", "0xc000", "0x0000", "0x3fff", "0x7fff"]
    assert [row.scada_value for row in rows] == pytest.approx([-100, -50, 0, 50, 100], abs=2 * 100 / RAW_MAX)


def test_bipolar_uses_the_upper_limits_only_and_has_bias_zero():
    typed = calculate_analog(4, 20, 30, 100, -50, bipolar=True)

    assert typed == calculate_analog(-20, 20, -100, 100, -50, bipolar=True)
    # The lower fields are mirrors in bipolar: not read, so a stale or empty text is no error.
    assert typed == calculate_analog("--", 20, "", 100, -50, bipolar=True)
    assert (typed.bias, typed.scale) == (0, 100)
    assert typed.current_ma == -10
    assert typed.raw_int16 == -16384
    assert typed.out_of_scale is False
    assert calculate_analog(0, 20, 0, 100, -100, bipolar=True).out_of_scale is False
    assert calculate_analog(0, 20, 0, 100, -100.01, bipolar=True).out_of_scale is True


def test_unipolar_negative_reading_is_out_of_scale_and_uses_the_negative_rule():
    result = calculate_analog(0, 20, 0, 100, -50)

    assert result.current_ma == -10
    assert result.raw_int16 == -16384
    assert result.out_of_scale is True


@pytest.mark.parametrize(("raw", "current_ma", "measured"), [(-32768, -20, -100), (-16384, -10, -50), (32767, 20, 100)])
def test_bipolar_raw_input_goes_back_to_ma_and_eng(raw, current_ma, measured):
    result = calculate_analog(0, 20, 0, 100, raw, "raw_int16", bipolar=True)

    assert result.current_ma == current_ma
    assert result.measured_value == measured
    assert result.raw_int16 == raw


@pytest.mark.parametrize(("limits", "expected"), SCADA_VECTORS[:5])
def test_range_from_bias_scale_inverts_the_calculator_exactly(limits, expected):
    lim_inf, lim_sup, range_inf, range_sup = limits

    assert range_from_bias_scale(lim_inf, lim_sup, *expected) == (range_inf, range_sup)


def test_range_from_bias_scale_needs_the_transducer_because_it_is_not_unique_without_it():
    # Same BIAS/SCALE, different transducer, different range (762 points of the DB4 are like this).
    assert range_from_bias_scale(0, 20, 100, 200) == (100, 200)
    assert range_from_bias_scale(4, 20, 100, 200) == (120, 200)
    # The spreadsheet rule for 4-20 mA: min = (4*BIAS + SCALE)/5.
    assert range_from_bias_scale(4, 20, "-2,5", "10") == (0, 10)


def test_range_from_bias_scale_bipolar_and_errors():
    assert range_from_bias_scale(4, 20, 0, 100, bipolar=True) == (-100, 100)
    with pytest.raises(ValueError, match="^Bipolar: BIAS deve ser 0"):
        range_from_bias_scale(0, 20, -25, 100, bipolar=True)
    with pytest.raises(ValueError, match="^SCALE deve ser diferente do BIAS$"):
        range_from_bias_scale(4, 20, 5, 5)
    with pytest.raises(ValueError, match="^Limites de corrente invalidos$"):
        range_from_bias_scale(20, 20, -25, 100)
    with pytest.raises(ValueError, match="^Limite superior deve ser diferente de zero$"):
        range_from_bias_scale(4, 0, -25, 100)
    with pytest.raises(ValueError, match="^BIAS: valor numerico invalido"):
        range_from_bias_scale(4, 20, "abc", 100)


def test_scada_value_reads_bias_at_zero_and_scale_at_full_scale():
    assert scada_value(-25, 100, 0) == -25
    assert scada_value(-25, 100, RAW_MAX) == 100
