import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from analog_logic import (
    RAW_MAX,
    Calc,
    calculate_analog,
    fmt4,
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
    with pytest.raises(ValueError, match="^Mínimo igual ao máximo.$"):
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
    with pytest.raises(ValueError, match="^Mínimo igual ao máximo.$"):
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


FIELD_NAMES = ("Limite inferior", "Limite superior", "Valor de ENG mínimo", "Valor de ENG máximo", "Valor de ENG")


@pytest.mark.parametrize("bad", ["inf", "-inf", "nan", "1e999", "9" * 400, "abc", ""])
@pytest.mark.parametrize("position", range(5))
def test_calculate_analog_rejects_non_finite_inputs(bad, position):
    args = ["4", "20", "0", "10", "5"]
    args[position] = bad

    with pytest.raises(ValueError, match=f"^{FIELD_NAMES[position]} inválido.$"):
        calculate_analog(*args)


def test_calculate_analog_rejects_non_finite_current_ma_input():
    with pytest.raises(ValueError, match=r"^Corrente \(mA\) inválida.$"):
        calculate_analog(4, 20, 0, 10, "nan", "current_ma")


def test_calculate_analog_rejects_non_finite_computed_current():
    with pytest.raises(ValueError, match="^Resultado fora da faixa numérica.$"):
        calculate_analog(4, 20, 0, 1e-11, 1e308)
    with pytest.raises(ValueError, match="^Resultado fora da faixa numérica.$"):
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
        ValueError, match="^INT16 fora de -32768 a 32767.$"
    ):
        calculate_analog(4, 20, 0, 10, value, "raw_int16")


@pytest.mark.parametrize(
    "value", ["-ffffff", "-1", "0x10000", "10000", "zz", "", "f" * 400]
)
def test_raw_hex16_input_rejects_out_of_range(value):
    with pytest.raises(ValueError, match="^HEX16 fora de 0x0000 a 0xffff.$"):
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
    with pytest.raises(ValueError, match="^Valor de ENG inválido.$"):
        calculate_analog(4, 20, 0, 10, "1.234,5")


def scada_eng(bias, scale, raw_int16):
    # NMR5 SCADA (RANGER_SOANLG and the original Excel calculator): SCALE is the value at INT16 32767.
    return bias + (scale - bias) * raw_int16 / RAW_MAX


# (lim_inf mA, lim_sup mA, range_inf, range_sup) -> (BIAS, SCALE)
SCADA_VECTORS = [
    ((4, 20, 0, 100), (-25, 100)),  # database: GENERADOR DEVANADO ESTATOR TEMP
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


@pytest.mark.parametrize("bipolar", [False, True])
def test_scale_is_range_sup_exactly_with_an_extreme_range(bipolar):
    # BIAS + slope gave SCALE 0 here (Web): 0.1 vanishes next to 1.25e16.
    limits = (-20, 20) if bipolar else (4, 20)
    result = calculate_analog(*limits, "-10000000000000000", "0.1", "0.1", bipolar=bipolar)

    assert result.scale == 0.1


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


# Parity vectors shared with the Web 0.2.0 calculator (tests/calculadora_v2.mjs) and the other apps.
SPREAD_BIPOLAR = [
    (-80, -20, -32768, "0x8000"),
    (-40, -10, -16384, "0xc000"),
    (0, 0, 0, "0x0000"),
    (40, 10, 16383, "0x3fff"),
    (80, 20, 32767, "0x7fff"),
]


def test_table_matches_the_spreadsheet_bipolar():
    # Bipolar (dipole, 0-20 mA type): -20..+20 mA; Range inf is the value at -20 mA, BIAS the value at 0 mA.
    rows = table_points(-20, 20, -80, 80, bipolar=True)

    assert [(r.measured_value, r.current_ma, r.raw_int16, r.raw_hex16) for r in rows] == SPREAD_BIPOLAR
    # Spreadsheet column I: -32768 is read as -80 minus one count.
    assert rows[0].scada_value == pytest.approx(80 / RAW_MAX * -32768)
    assert [r.scada_value for r in rows[1:]] == pytest.approx([-40, 0, 40, 80], abs=80 / RAW_MAX)
    result = calculate_analog(-20, 20, -80, 80, 0, bipolar=True)
    assert (result.bias, result.scale) == (0, 80)


def test_bipolar_bias_is_the_value_at_0_ma():
    result = calculate_analog(-20, 20, 0, 80, 0, "current_ma", bipolar=True)

    assert (result.bias, result.scale) == (40, 80)
    assert result.measured_value == 40
    assert table_points(-20, 20, 0, 80, bipolar=True)[2].raw_int16 == 0


def test_bipolar_int16_follows_the_spreadsheet_formula_from_minus_20_to_20_ma():
    for tenths in range(-200, 201):
        current = tenths / 10
        expected = math.floor(current / 20 * 32767) if current > 0 else math.trunc(current / 20 * 32768)
        got = calculate_analog(-20, 20, -80, 80, current, "current_ma", bipolar=True).raw_int16
        assert got == expected, current


@pytest.mark.parametrize(("text", "mode"), [("-32768", "raw_int16"), ("8000", "raw_hex16")])
def test_bipolar_full_negative_count_goes_back_to_minus_20_ma(text, mode):
    result = calculate_analog(-20, 20, -80, 80, text, mode, bipolar=True)

    assert (result.current_ma, result.measured_value, result.raw_percent) == (-20, -80, -100)
    assert result.out_of_scale is False


def test_bipolar_needs_symmetric_current_limits_and_out_of_scale_only_past_20_ma():
    with pytest.raises(ValueError, match="simetricos"):
        calculate_analog(4, 20, 0, 80, 1, bipolar=True)
    assert calculate_analog(-20, 20, -80, 80, -80, bipolar=True).out_of_scale is False
    assert calculate_analog(-20, 20, -80, 80, -80.01, bipolar=True).out_of_scale is True


def test_unipolar_keeps_32767_on_both_sides():
    # Desktop rule kept for unipolar: -10 mA -> -16383 (not the bipolar -16384), and it is out of scale.
    plain = calculate_analog(0, 20, 0, 100, -10, "current_ma")

    assert plain == calculate_analog(0, 20, 0, 100, -10, "current_ma", bipolar=False)
    assert plain.raw_int16 == -16383
    assert plain.out_of_scale is True


INVERSE_VECTORS = [
    # (lim_inf, lim_sup, bipolar, BIAS, SCALE) -> (range inf, range sup)
    ((4, 20, False, -25, 100), (0, 100)),  # database: GENERADOR DEVANADO ESTATOR TEMP
    ((4, 20, False, -20, 80), (0, 80)),  # spreadsheet
    ((4, 20, False, -15, 10), (-10, 10)),
    ((0, 20, False, -36, 36), (-36, 36)),
    ((0, 20, False, 0, 100), (0, 100)),
    ((-20, 20, True, 0, 100), (-100, 100)),
    ((-20, 20, True, 40, 80), (0, 80)),
]


@pytest.mark.parametrize(("given", "expected"), INVERSE_VECTORS)
def test_range_from_bias_scale_and_back(given, expected):
    lim_inf, lim_sup, bipolar, bias, scale = given

    assert range_from_bias_scale(lim_inf, lim_sup, bias, scale, bipolar) == expected
    back = calculate_analog(lim_inf, lim_sup, *expected, 0, bipolar=bipolar)
    assert (back.bias, back.scale) == (bias, scale)


def test_range_from_bias_scale_needs_a_known_transducer_because_it_is_not_unique_without_it():
    # Same BIAS/SCALE, different transducer, different range (762 points of the database are like this).
    assert range_from_bias_scale(0, 20, 100, 200) == (100, 200)
    assert range_from_bias_scale(4, 20, 100, 200) == (120, 200)
    assert range_from_bias_scale(4, 20, "-2,5", "10") == (0, 10)
    with pytest.raises(ValueError, match="^Inverso so com transdutor 0-20 mA ou 4-20 mA"):
        range_from_bias_scale(2, 20, -5, 100)
    with pytest.raises(ValueError, match="^BIAS igual a SCALE.$"):
        range_from_bias_scale(4, 20, 5, 5)
    with pytest.raises(ValueError, match="^BIAS inválido.$"):
        range_from_bias_scale(4, 20, "x", 100)


def test_fmt4_keeps_at_most_four_decimals():
    # Same vectors as the Rust app (analog.rs).
    for value, text in (
        (-0.0015259255, "-0.0015"),
        (24.996948, "24.9969"),
        (-2760.0842, "-2760.08"),
        (100.0, "100"),
        (-0.00001, "-1e-05"),
        (0.123456, "0.1235"),
        (-0.000049, "-4.9e-05"),
        (-0.0, "0"),
    ):
        assert fmt4(value) == text, value


def test_calc_starts_as_the_rust_app_and_any_field_recalculates_the_others():
    calc = Calc()
    # 4-20 mA Unipolar, 0..100, ENG 0.
    assert calc.text == {
        "min": "0", "max": "100", "bias": "-25", "scale": "100",
        "eng": "0", "ma": "4", "int16": "6553", "hex16": "0x1999",
    }  # fmt: skip
    assert calc.status == ""
    calc.edit("int16", "16383")
    assert (calc.text["eng"], calc.text["ma"], calc.text["hex16"]) == ("37.4981", "9.99969", "0x3fff")
    calc.edit("hex16", "7fff")
    assert (calc.text["eng"], calc.text["int16"], calc.text["hex16"]) == ("100", "32767", "7fff")
    # BIAS and SCALE as read from the database give the range back, for the chosen transducer.
    calc.edit("bias", "-2,5")
    calc.edit("scale", "10")
    assert (calc.text["min"], calc.text["max"]) == ("0", "10")
    calc.set_transducer("0-20 mA")
    assert (calc.text["bias"], calc.text["scale"], calc.faixa()) == ("0", "10", "0-20 mA Unipolar")


def test_calc_bipolar_forces_0_20_and_4_20_forces_unipolar():
    calc = Calc()
    calc.set_bipolar(True)
    assert (calc.transducer, calc.limits()) == ("0-20 mA", (-20.0, 20.0))
    calc.edit("min", "-100")
    assert (calc.text["bias"], calc.text["scale"]) == ("0", "100")
    assert [row.raw_int16 for row in calc.table() or []] == [-32768, -16384, 0, 16383, 32767]
    calc.set_transducer("4-20 mA")
    assert calc.bipolar is False and calc.limits() == (4.0, 20.0)


def test_calc_status_carries_the_short_approved_messages_and_keeps_what_was_typed():
    calc = Calc()
    calc.edit("eng", "150")
    assert calc.status == "Fora da escala (4-20 mA Unipolar)"
    for field, text, message in (
        ("eng", "abc", "Valor de ENG inválido."),
        ("ma", "x", "Corrente (mA) inválida."),
        ("int16", "40000", "INT16 fora de -32768 a 32767."),
        ("hex16", "zz", "HEX16 fora de 0x0000 a 0xffff."),
        ("max", "0", "Mínimo igual ao máximo."),
        ("max", "", "Valor de ENG máximo inválido."),
    ):
        calc.edit(field, text)
        assert (calc.status, calc.text[field]) == (message, text), field
    calc.edit("max", "100")
    calc.edit("bias", "100")
    assert calc.status == "BIAS igual a SCALE."
    assert calc.table() is not None and calc.int16() is None
    calc.edit("eng", "50")
    assert calc.status == "" and calc.int16() == 19660


@pytest.mark.parametrize("limits", [(4, 20), (0, 20)])
def test_int16_to_eng_is_unique_and_equals_the_scada_formula(limits):
    for raw in range(RAW_MAX + 1):
        result = calculate_analog(*limits, -10, 70, raw, "raw_int16")
        assert result.measured_value == pytest.approx(scada_value(result.bias, result.scale, raw), abs=1e-9), raw


def test_eng_to_int16_truncates_so_the_scada_reads_at_most_one_count_below():
    for i in range(4001):
        eng = -10 + 80 * i / 4000
        result = calculate_analog(4, 20, -10, 70, eng)
        back = scada_value(result.bias, result.scale, result.raw_int16)
        count = (result.scale - result.bias) / RAW_MAX
        assert back <= eng + 1e-9 and eng - back <= count + 1e-9, eng


def test_scada_value_reads_bias_at_zero_and_scale_at_full_scale():
    assert scada_value(-25, 100, 0) == -25
    assert scada_value(-25, 100, RAW_MAX) == 100
