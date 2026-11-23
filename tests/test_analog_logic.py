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


def scada_eng(bias, scale, raw_int16):
    # NMR5 SCADA (RANGER_SOANLG and the original Excel calculator): SCALE is the value at INT16 32767.
    return bias + (scale - bias) * raw_int16 / RAW_MAX


def test_middle_of_the_range():
    for range_sup in (10, 100):
        result = calculate_analog(4, 20, 0, range_sup, range_sup / 2)
        assert (result.current_ma, result.measured_value) == (12.0, range_sup / 2)
        assert (result.bias, result.scale) == (-range_sup / 4, range_sup)
        assert (result.raw_int16, result.raw_hex16, result.out_of_scale) == (19660, "0x4ccc", False)
        assert result.range_percent == 50.0 and result.raw_percent == pytest.approx(60.0, abs=0.01)


def test_every_input_field_gives_the_same_point():
    for value, mode in ((12, "current_ma"), (19660, "raw_int16"), ("0x4ccc", "raw_hex16")):
        result = calculate_analog(4, 20, 0, 10, value, mode)
        assert result.measured_value == pytest.approx(5, abs=0.01) and result.current_ma == pytest.approx(12, abs=0.01)
        assert (result.raw_int16, result.raw_hex16) == (19660, "0x4ccc"), mode


def test_int16_and_hex16_are_the_twos_complement_pair():
    # 16-bit two's complement, and the spreadsheet's 4, 10 and 20 mA counts.
    pairs = [(-32768, "8000"), (-6553, "e667"), (-1, "ffff"), (0, "0000"), (6553, "1999"), (16383, "3fff"), (32767, "7fff")]
    for raw, hex16 in pairs:
        assert calculate_analog(4, 20, 0, 10, raw, "raw_int16").raw_hex16 == f"0x{hex16}"
        assert calculate_analog(4, 20, 0, 10, hex16, "raw_hex16").raw_int16 == raw
    assert calculate_analog(4, 20, 0, 10, "0xe667", "raw_hex16").out_of_scale is True
    assert calculate_analog(4, 20, 0, 10, " -32768 ", "raw_int16").raw_hex16 == "0x8000"
    assert calculate_analog(4, 20, 0, 10, " 0XFFFF ", "raw_hex16").raw_int16 == -1


def test_a_range_without_width_is_refused():
    # The same 1e-12 limit as the C++ version.
    for span in (0.0, 1e-13, 1e-12, -1e-12):
        with pytest.raises(ValueError, match="^Mínimo igual ao máximo.$"):
            calculate_analog(4, 20, 0, span, 5)
    with pytest.raises(ValueError, match="^Mínimo igual ao máximo.$"):
        calculate_analog(4, 20, 10, 10, 5)
    assert calculate_analog(4, 20, 0, 2e-12, 1e-12).out_of_scale is False


def test_non_numbers_are_refused_with_the_field_name():
    names = {2: "Valor de ENG mínimo", 3: "Valor de ENG máximo", 4: "Valor de ENG"}
    for position, name in names.items():
        for bad in ("inf", "-inf", "nan", "1e999", "9" * 400, "abc", ""):
            args = ["4", "20", "0", "10", "5"]
            args[position] = bad
            with pytest.raises(ValueError, match=f"^{name} inválido.$"):
                calculate_analog(*args)
    with pytest.raises(ValueError, match=r"^Corrente \(mA\) inválida.$"):
        calculate_analog(4, 20, 0, 10, "nan", "current_ma")
    with pytest.raises(ValueError, match="^Resultado fora da faixa numérica.$"):
        calculate_analog(4, 20, 0, 1e-11, 1e308)


def test_int16_and_hex16_out_of_range_are_refused():
    for value in ("-32769", "32768", "9" * 400, "1.5", "abc", "", "inf"):
        with pytest.raises(ValueError, match="^INT16 fora de -32768 a 32767.$"):
            calculate_analog(4, 20, 0, 10, value, "raw_int16")
    for value in ("-ffffff", "-1", "0x10000", "10000", "zz", "", "f" * 400):
        with pytest.raises(ValueError, match="^HEX16 fora de 0x0000 a 0xffff.$"):
            calculate_analog(4, 20, 0, 10, value, "raw_hex16")


def test_value_outside_int16_has_no_masked_hex():
    for value, mode in ((100, "measured"), (-100, "measured"), (40.001, "current_ma"), (-20.01, "current_ma")):
        result = calculate_analog(4, 20, 0, 10, value, mode)
        assert not -32768 <= result.raw_int16 <= 32767, value
        assert (result.raw_hex16, result.out_of_scale) == ("--", True), value


def test_ends_of_the_range_are_inside_the_scale():
    assert calculate_analog(4, 20, 0, 10, 10).out_of_scale is False
    assert calculate_analog(4, 20, 0, 10, 0).out_of_scale is False
    assert calculate_analog(4, 20, 0, 10, 10.001).out_of_scale is True
    assert calculate_analog(4, 20, 0, 10, -0.001).out_of_scale is True


def test_decimal_comma_and_whitespace_are_accepted():
    result = calculate_analog(" 4,0 ", "20", "0", "10,0", " 4,5\t")

    assert result == calculate_analog(4, 20, 0, 10, 4.5)
    with pytest.raises(ValueError, match="^Valor de ENG inválido.$"):
        calculate_analog(4, 20, 0, 10, "1.234,5")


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


def test_scale_is_range_sup_exactly_with_an_extreme_range():
    # BIAS + slope gave SCALE 0 here (Web): 0.1 vanishes next to 1.25e16.
    for limits, bipolar in (((4, 20), False), ((-20, 20), True)):
        assert calculate_analog(*limits, "-10000000000000000", "0.1", "0.1", bipolar=bipolar).scale == 0.1


def test_unipolar_table_matches_the_excel_calculator_4_20_ma_0_to_80():
    rows = table_points(4, 20, 0, 80)

    assert [row.measured_value for row in rows] == [0, 20, 40, 60, 80]
    assert [row.current_ma for row in rows] == pytest.approx([4, 8, 12, 16, 20])
    assert [row.raw_int16 for row in rows] == [6553, 13106, 19660, 26213, 32767]
    assert [row.raw_hex16 for row in rows] == ["0x1999", "0x3332", "0x4ccc", "0x6665", "0x7fff"]
    # Column I of the spreadsheet: what the SCADA shows for each INT16, within one count.
    assert [row.scada_value for row in rows] == pytest.approx([0, 20, 40, 60, 80], abs=100 / RAW_MAX)
    assert rows[-1].scada_value == 80
    for eng, raw in ((0, 6553), (20, 13106), (40, 19660), (60, 26213), (80, 32767)):
        result = calculate_analog(4, 20, 0, 80, eng)
        assert (result.raw_int16, result.bias, result.scale) == (raw, -20, 80), eng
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


def test_bipolar_table_and_currents_match_the_spreadsheet():
    # Bipolar (dipole, 0-20 mA type): -20..+20 mA; Range inf is the value at -20 mA, BIAS the value at 0 mA.
    rows = table_points(-20, 20, -80, 80, bipolar=True)

    assert [(r.measured_value, r.current_ma, r.raw_int16, r.raw_hex16) for r in rows] == SPREAD_BIPOLAR
    # Spreadsheet column I: -32768 is read as -80 minus one count.
    assert rows[0].scada_value == pytest.approx(80 / RAW_MAX * -32768)
    assert [r.scada_value for r in rows[1:]] == pytest.approx([-40, 0, 40, 80], abs=80 / RAW_MAX)
    for _eng, current, raw, _hex in SPREAD_BIPOLAR:
        assert calculate_analog(-20, 20, -80, 80, current, "current_ma", bipolar=True).raw_int16 == raw, current
    result = calculate_analog(-20, 20, -80, 80, 0, bipolar=True)
    assert (result.bias, result.scale) == (0, 80)


def test_bipolar_bias_is_the_value_at_0_ma():
    result = calculate_analog(-20, 20, 0, 80, 0, "current_ma", bipolar=True)

    assert (result.bias, result.scale) == (40, 80)
    assert result.measured_value == 40
    assert table_points(-20, 20, 0, 80, bipolar=True)[2].raw_int16 == 0


def test_bipolar_full_negative_count_goes_back_to_minus_20_ma():
    for text, mode in (("-32768", "raw_int16"), ("8000", "raw_hex16")):
        result = calculate_analog(-20, 20, -80, 80, text, mode, bipolar=True)
        assert (result.current_ma, result.measured_value, result.raw_percent) == (-20, -80, -100), mode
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


def test_int16_to_eng_is_unique_and_equals_the_scada_formula():
    assert (scada_value(-25, 100, 0), scada_value(-25, 100, RAW_MAX)) == (-25, 100)
    for limits in ((4, 20), (0, 20)):
        for raw in range(RAW_MAX + 1):
            result = calculate_analog(*limits, -10, 70, raw, "raw_int16")
            assert result.measured_value == pytest.approx(scada_eng(result.bias, result.scale, raw), abs=1e-9), raw


def test_eng_to_int16_truncates_so_the_scada_reads_at_most_one_count_below():
    for i in range(4001):
        eng = -10 + 80 * i / 4000
        result = calculate_analog(4, 20, -10, 70, eng)
        back = scada_eng(result.bias, result.scale, result.raw_int16)
        count = (result.scale - result.bias) / RAW_MAX
        assert back <= eng + 1e-9 and eng - back <= count + 1e-9, eng
