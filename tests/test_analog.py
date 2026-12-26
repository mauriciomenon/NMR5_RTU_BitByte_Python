

import pytest

from analog import (
    FIELD_LABELS,
    MAX_VALUE,
    RAW_MAX,
    Calc,
    Scaling,
    analog_rows,
    fmt4,
    fmt_axis,
    hex16,
    range_from_bias_scale,
    table,
)


def calc_at(low, high, field, text, transducer="4-20 mA", bipolar=False):
    """The calculator after choosing the transducer, the range low..high and typing `text` in `field`."""
    calc = Calc()
    calc.set_transducer(transducer)
    calc.set_bipolar(bipolar)
    calc.edit("max", high)
    calc.edit("min", low)
    calc.edit(field, text)
    return calc


def test_middle_of_the_range():
    for high, eng, bias in (("10", "5", "-2.5"), ("100", "50", "-25")):
        assert calc_at("0", high, "eng", eng).text == {
            "min": "0", "max": high, "bias": bias, "scale": high,
            "eng": eng, "ma": "12", "int16": "19660", "hex16": "0x4ccc",
        }  # fmt: skip


def test_every_input_field_gives_the_same_point():
    for field, text in (("ma", "12"), ("int16", "19660"), ("hex16", "0x4ccc")):
        calc = calc_at("0", "10", field, text)
        assert float(calc.text["eng"]) == pytest.approx(5, abs=0.01) and float(calc.text["ma"]) == pytest.approx(12, abs=0.01)
        assert (calc.text["int16"], calc.text["hex16"], calc.status) == ("19660", "0x4ccc", ""), field


def test_int16_and_hex16_are_the_twos_complement_pair():
    # 16-bit two's complement, the spreadsheet's 4, 10 and 20 mA counts, and 207: the typed count is the result (a
    # float round trip gave 206; 4712 counts were like this).
    pairs = [(-32768, "8000"), (-6553, "e667"), (-1, "ffff"), (0, "0000"), (207, "00cf"), (6553, "1999"),
             (16383, "3fff"), (32767, "7fff")]  # fmt: skip
    calc = calc_at("0", "10", "eng", "0")
    for raw, hex_text in pairs:
        calc.edit("int16", str(raw))
        assert calc.text["hex16"] == f"0x{hex_text}", raw
        calc.edit("hex16", hex_text)
        assert calc.text["int16"] == str(raw), hex_text
    assert calc_at("0", "10", "hex16", "0xe667").status == "Fora da escala (4-20 mA Unipolar)"
    assert calc_at("0", "10", "int16", " -32768 ").text["hex16"] == "0x8000"
    assert calc_at("0", "10", "hex16", " 0XFFFF ").text["int16"] == "-1"


def test_a_range_without_width_is_refused():
    # The same 1e-12 limit as the C++ and Rust versions.
    calc = Calc()
    for high in ("0", "0.0000000000001", "0.000000000001", "-0.000000000001"):
        calc.edit("max", high)
        assert calc.status == "Mínimo igual ao máximo.", high
    assert calc_at("10", "10", "eng", "5").status == "Mínimo igual ao máximo."
    assert calc_at("0", "0.000000000002", "eng", "0.000000000001").status == ""


def test_non_numbers_are_refused_with_the_field_name():
    names = {"min": "Valor de ENG mínimo", "max": "Valor de ENG máximo", "eng": "Valor de ENG", "bias": "BIAS"}
    for field, name in names.items():
        for bad in ("inf", "-inf", "nan", "1e999", "abc", ""):
            calc = Calc()
            calc.edit(field, bad)
            assert (calc.status, calc.text[field]) == (f"{name} inválido.", bad), (field, bad)
    assert calc_at("0", "10", "ma", "nan").status == "Corrente (mA) inválida."
    # ENG 1e9 of 0..1e-11 is 2.6e24 counts, past i64: a message, and the INT16 field keeps its value.
    calc = calc_at("0", "0.00000000001", "eng", "0")
    calc.edit("eng", str(MAX_VALUE))
    assert (calc.status, calc.text["int16"]) == ("Resultado fora da faixa numérica.", "6553")


def test_numbers_past_the_limit_are_refused_with_the_limit():
    limit = "fora de -1000000000 a 1000000000."
    for field in ("min", "max", "eng", "ma"):
        for text in ("1000000000,1", "-1000000001", "1" + "0" * 308, "9" * 400):
            calc = Calc()
            calc.edit(field, text)
            assert (calc.status, calc.text[field]) == (f"{FIELD_LABELS[field]} {limit}", text), (field, text)
    # BIAS and SCALE by the range they give, named by the end that passes the limit; no float at all by their own name.
    for field, text, name in (("bias", "-2000000000", "min"), ("scale", "2000000000", "max"), ("bias", "9" * 400, "bias"),
                              ("bias", "1" + "0" * 308, "min"), ("bias", "-1" + "0" * 308, "min")):  # fmt: skip
        calc = Calc()
        calc.edit(field, text)
        assert (calc.status, calc.table()) == (f"{FIELD_LABELS[name]} {limit}", None), (field, text)
    # The limit itself is accepted; the BIAS it gives in 4-20 mA is past it and is still the app's own number.
    calc = calc_at("-1000000000", "1000000000", "eng", "0")
    assert (calc.text["bias"], calc.text["scale"], calc.status) == ("-1500000000", "1000000000", "")
    calc.edit("scale", "1000000000")
    assert (calc.text["min"], calc.text["max"], calc.status) == ("-1000000000", "1000000000", "")


def test_int16_is_the_exact_count_of_the_value():
    # Float noise lost one count: x * 20 / x is not always 20, and 9083 came as 9082.999999999998.
    for high, eng, bipolar, raw in (("0.94", "0.94", False, 32767), ("42.28", "27.0", True, 9083), ("0.0350", "0.03", False, 28086)):
        calc = calc_at("0", high, "eng", eng, "0-20 mA", bipolar)
        assert (calc.text["int16"], calc.status) == (str(raw), ""), (high, eng)


def test_the_app_accepts_every_number_it_writes():
    # BIAS 0 came as -1.38778e-17 and 0.00008 as 8e-05, which the fields refuse.
    calc = calc_at("0", "0.11", "scale", "0.2", "0-20 mA")
    assert (calc.text["bias"], calc.text["max"], calc.status) == ("0", "0.2", "")
    calc = calc_at("0", "0.00005", "bias", "0")
    assert (calc.text["min"], calc.text["scale"], calc.table() is None) == ("0.00001", "0.00005", False)
    calc = Calc()
    calc.edit("bias", "-1,2499")
    calc.edit("scale", "5")
    assert (calc.text["min"], calc.text["max"], calc.table() is None) == ("0.00008", "5", False)
    # The residue is of the sum, not of the range: the small end of a large range stays.
    calc = calc_at("0.0001", "1000000000", "int16", "0", "0-20 mA")
    assert (calc.text["bias"], calc.text["eng"], analog_rows(calc)[0][1]) == ("0.0001", "0.0001", "0.0001")
    # Editing BIAS keeps the maximum typed, also with more digits than a field writes.
    for high in ("123456.7", "1234567", "123456789.55"):
        calc = calc_at("0", high, "bias", "-30000")
        assert (calc.text["max"], calc.scaling and calc.scaling.max) == (high, float(high))


def test_int16_and_hex16_out_of_range_are_refused():
    calc = Calc()
    for text in ("-32769", "32768", "9" * 400, "1.5", "abc", "", "inf"):
        calc.edit("int16", text)
        assert calc.status == "INT16 fora de -32768 a 32767.", text
    for text in ("-ffffff", "-1", "0x10000", "10000", "zz", "", "f" * 400):
        calc.edit("hex16", text)
        assert calc.status == "HEX16 fora de 0x0000 a 0xffff.", text


def test_value_outside_int16_has_no_masked_hex():
    for field, text in (("eng", "100"), ("eng", "-100"), ("ma", "40.001"), ("ma", "-20.01")):
        calc = calc_at("0", "10", field, text)
        assert not -32768 <= int(calc.text["int16"]) <= 32767, text
        assert (calc.text["hex16"], calc.status) == ("--", "Fora da escala (4-20 mA Unipolar)"), text


def test_the_first_count_of_4_20_ma_is_inside_the_scale():
    # 4 mA is 6553.4 counts and the RTU sends 6553, the count ENG 0 gives; one less is below 4 mA.
    for field, text, status in (("int16", "6553", ""), ("hex16", "0x1999", ""), ("int16", "32767", ""),
                                ("int16", "6552", "Fora da escala (4-20 mA Unipolar)")):  # fmt: skip
        assert calc_at("0", "100", field, text).status == status, text


def test_ends_of_the_range_are_inside_the_scale():
    calc = calc_at("0", "10", "eng", "0")
    for eng, status in (("10", ""), ("0", ""), ("10.001", "Fora da escala (4-20 mA Unipolar)"), ("-0.001", "Fora da escala (4-20 mA Unipolar)")):
        calc.edit("eng", eng)
        assert calc.status == status, eng
    # The top of this range is 20.000000000000004 mA in floats: still inside (tolerance of 1e-9 of the span).
    assert calc_at("675.156", "2520", "eng", "2520", transducer="0-20 mA").status == ""


def test_decimal_comma_and_whitespace_are_accepted():
    typed = calc_at("0", "10,0", "eng", " 4,5\t")
    plain = calc_at("0", "10", "eng", "4.5")
    assert {k: typed.text[k] for k in ("bias", "scale", "ma", "int16", "hex16")} == {
        k: plain.text[k] for k in ("bias", "scale", "ma", "int16", "hex16")
    }
    assert calc_at("0", "10", "eng", "1.234,5").status == "Valor de ENG inválido."


# (transducer, bipolar, min, max) -> (BIAS, SCALE)
SCADA_VECTORS = [
    (("4-20 mA", False, 0, 100), (-25, 100)),  # database: GENERADOR DEVANADO ESTATOR TEMP
    (("4-20 mA", False, 0, 80), (-20, 80)),  # Excel calculator, Plan1
    (("4-20 mA", False, -10, 10), (-15, 10)),
    (("0-20 mA", False, -36, 36), (-36, 36)),
    (("0-20 mA", False, 0, 100), (0, 100)),
    (("0-20 mA", True, -100, 100), (0, 100)),  # bipolar
]


def test_bias_scale_match_nmr5_scada():
    for given, expected in SCADA_VECTORS:
        assert Scaling.new(*given).bias_scale() == pytest.approx(expected), given


def test_scale_is_range_sup_exactly_with_an_extreme_range():
    # BIAS + slope gave SCALE 0 here (Web): 0.1 vanishes next to 1.25e16.
    for transducer, bipolar in (("4-20 mA", False), ("0-20 mA", True)):
        assert Scaling.new(transducer, bipolar, -1e16, 0.1).bias_scale()[1] == 0.1


def test_unipolar_table_matches_the_excel_calculator_4_20_ma_0_to_80():
    rows = table(Scaling.new("4-20 mA", False, 0, 80))

    assert [row.eng for row in rows] == [0, 20, 40, 60, 80]
    assert [row.ma for row in rows] == pytest.approx([4, 8, 12, 16, 20])
    assert [row.int16 for row in rows] == [6553, 13106, 19660, 26213, 32767]
    assert [hex16(row.int16) for row in rows] == ["0x1999", "0x3332", "0x4ccc", "0x6665", "0x7fff"]
    # Column I of the spreadsheet: what the SCADA shows for each INT16, within one count.
    assert [row.scada for row in rows] == pytest.approx([0, 20, 40, 60, 80], abs=100 / RAW_MAX)
    assert rows[-1].scada == 80
    calc = calc_at("0", "80", "eng", "0")
    for eng, raw in (("0", "6553"), ("20", "13106"), ("40", "19660"), ("60", "26213"), ("80", "32767")):
        calc.edit("eng", eng)
        assert (calc.text["int16"], calc.text["bias"], calc.text["scale"]) == (raw, "-20", "80"), eng
    # The spreadsheet uses span*25% (assumes min 0); the apps keep min + span*25%.
    rows = table(Scaling.new("4-20 mA", False, 50, 150))
    assert [row.eng for row in rows] == [50, 75, 100, 125, 150]
    assert [row.int16 for row in rows] == [6553, 13106, 19660, 26213, 32767]


# Parity vectors shared with the Web 0.2.0 calculator (tests/calculadora_v2.mjs) and the other apps.
SPREAD_BIPOLAR = [
    (-80, -20, -32768, "0x8000"),
    (-40, -10, -16384, "0xc000"),
    (0, 0, 0, "0x0000"),
    (40, 10, 16383, "0x3fff"),
    (80, 20, 32767, "0x7fff"),
]


def test_bipolar_table_and_currents_match_the_spreadsheet():
    # Bipolar (dipole, 0-20 mA type): -20..+20 mA; the minimum is the value at -20 mA, BIAS the value at 0 mA.
    scaling = Scaling.new("0-20 mA", True, -80, 80)
    rows = table(scaling)

    assert [(r.eng, r.ma, r.int16, hex16(r.int16)) for r in rows] == SPREAD_BIPOLAR
    # Spreadsheet column I: -32768 is read as -80 minus one count.
    assert rows[0].scada == pytest.approx(80 / RAW_MAX * -32768)
    assert [r.scada for r in rows[1:]] == pytest.approx([-40, 0, 40, 80], abs=80 / RAW_MAX)
    calc = calc_at("-80", "80", "eng", "0", bipolar=True)
    for _eng, current, raw, _hex in SPREAD_BIPOLAR:
        calc.edit("ma", str(current))
        assert calc.text["int16"] == str(raw), current
    assert (calc.text["bias"], calc.text["scale"]) == ("0", "80")


def test_bipolar_bias_is_the_value_at_0_ma():
    calc = calc_at("0", "80", "ma", "0", bipolar=True)

    assert (calc.text["bias"], calc.text["scale"], calc.text["eng"]) == ("40", "80", "40")
    assert table(Scaling.new("0-20 mA", True, 0, 80))[2].int16 == 0


def test_bipolar_full_negative_count_goes_back_to_minus_20_ma():
    for field, text in (("int16", "-32768"), ("hex16", "8000")):
        calc = calc_at("-80", "80", field, text, bipolar=True)
        assert (calc.text["ma"], calc.text["eng"], calc.status) == ("-20", "-80", ""), field


def test_bipolar_is_out_of_scale_only_past_20_ma():
    calc = calc_at("-80", "80", "eng", "-80", bipolar=True)
    assert calc.status == ""
    calc.edit("eng", "-80.01")
    assert calc.status == "Fora da escala (0-20 mA Bipolar)"


def test_unipolar_keeps_32767_on_both_sides():
    # Desktop rule kept for unipolar: -10 mA -> -16383 (not the bipolar -16384), and it is out of scale.
    calc = calc_at("0", "100", "ma", "-10", transducer="0-20 mA")

    assert (calc.text["int16"], calc.status) == ("-16383", "Fora da escala (0-20 mA Unipolar)")


INVERSE_VECTORS = [
    # (transducer, bipolar, BIAS, SCALE) -> (min, max)
    (("4-20 mA", False, -25, 100), (0, 100)),  # database: GENERADOR DEVANADO ESTATOR TEMP
    (("4-20 mA", False, -20, 80), (0, 80)),  # spreadsheet
    (("4-20 mA", False, -15, 10), (-10, 10)),
    (("0-20 mA", False, -36, 36), (-36, 36)),
    (("0-20 mA", False, 0, 100), (0, 100)),
    (("0-20 mA", True, 0, 100), (-100, 100)),
    (("0-20 mA", True, 40, 80), (0, 80)),
]


def test_range_from_bias_scale_and_back():
    for given, expected in INVERSE_VECTORS:
        transducer, bipolar, bias, scale = given
        assert range_from_bias_scale(*given) == expected, given
        assert Scaling.new(transducer, bipolar, *expected).bias_scale() == (bias, scale), given


def test_range_from_bias_scale_needs_the_transducer_because_it_is_not_unique_without_it():
    # Same BIAS/SCALE, different transducer, different range (762 points of the database are like this).
    assert range_from_bias_scale("0-20 mA", False, 100, 200) == (100, 200)
    assert range_from_bias_scale("4-20 mA", False, 100, 200) == (120, 200)


def test_calculator_table_rows_and_the_current_value():
    # As the Rust analog_rows: ENG 0 is the 0% point, marked instead of repeated.
    calc = Calc()
    assert [row[0] for row in analog_rows(calc)] == ["Atual (0%)", "25%", "50%", "75%", "100%"]
    # Another count gets its own row, in INT16 order, values cut to 4 decimals like the rest of the table.
    calc.edit("int16", "16383")
    rows = analog_rows(calc)
    assert [row[0] for row in rows] == ["0%", "25%", "Atual", "50%", "75%", "100%"]
    assert rows[2] == ["Atual", "37.4981", "9.9997", "16383", "0x3fff", "37.4981"]
    assert rows[0] == ["0%", "0", "4", "6553", "0x1999", "-0.0015"]
    # An invalid value leaves the five points.
    calc.edit("int16", "x")
    assert [row[0] for row in analog_rows(calc)] == ["0%", "25%", "50%", "75%", "100%"]


def test_fmt4_keeps_at_most_four_decimals():
    # Same vectors as the Rust app (analog.rs).
    for value, text in (
        (-0.0015259255, "-0.0015"),
        (24.996948, "24.9969"),
        (-2760.0842, "-2760.0842"),
        (100.0, "100"),
        (-0.00001, "-0.00001"),
        (0.123456, "0.1235"),
        (-0.000049, "-0.000049"),
        (1234567.0, "1234567"),
        (0.000015259255, "0.0000152593"),
        (-0.0, "0"),
    ):
        assert fmt4(value) == text, value
    # The chart axis has room for about 10 characters.
    for value, text in ((-308641.9725, "-308642"), (1e9, "1000000000"), (12345.678, "12345.7"), (24.996948, "24.9969"), (-0.0000125, "-0.0000125")):
        assert fmt_axis(value) == text, value


def test_calc_starts_as_the_rust_app_and_any_field_recalculates_the_others():
    calc = Calc()
    # 4-20 mA Unipolar, 0..100, ENG 0.
    assert calc.text == {
        "min": "0", "max": "100", "bias": "-25", "scale": "100",
        "eng": "0", "ma": "4", "int16": "6553", "hex16": "0x1999",
    }  # fmt: skip
    assert calc.status == ""
    calc.edit("int16", "16383")
    assert (calc.text["eng"], calc.text["ma"], calc.text["hex16"]) == ("37.49809259", "9.999694815", "0x3fff")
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
    assert calc.scaling and (calc.transducer, calc.scaling.lo, calc.scaling.hi) == ("0-20 mA", -20.0, 20.0)
    calc.edit("min", "-100")
    assert (calc.text["bias"], calc.text["scale"]) == ("0", "100")
    assert [row.int16 for row in calc.table() or []] == [-32768, -16384, 0, 16383, 32767]
    calc.set_transducer("4-20 mA")
    assert calc.bipolar is False and calc.scaling and (calc.scaling.lo, calc.scaling.hi) == (4.0, 20.0)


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
    # No value is computed while the range on screen is invalid, whatever is typed below it.
    calc.edit("eng", "50")
    assert (calc.status, calc.table(), calc.int16(), analog_rows(calc)) == ("BIAS igual a SCALE.", None, None, [])
    calc.edit("bias", "x")
    calc.edit("eng", "25")
    assert (calc.status, calc.table()) == ("BIAS inválido.", None)
    calc.edit("bias", "-25")
    assert (calc.status, calc.int16()) == ("", 13106)
    # An invalid value has no point: the chart does not keep the one before.
    calc.edit("eng", "abc")
    assert (calc.int16(), calc.text["int16"], len(analog_rows(calc))) == (None, "13106", 5)


def test_a_range_past_the_limit_is_a_message_and_keeps_bias_and_scale():
    # A refused range never reaches BIAS and SCALE, nor the table or the chart; the message stays while it is there.
    calc = Calc()
    message = "Valor de ENG máximo fora de -1000000000 a 1000000000."
    calc.edit("max", "17" + "0" * 307)
    assert (calc.status, calc.text["bias"], calc.text["scale"]) == (message, "-25", "100")
    calc.edit("eng", "5")
    assert (calc.status, calc.table()) == (message, None)
    # The largest range: every cell is a number written in full.
    rows = analog_rows(calc_at("-1000000000", "1000000000", "eng", "0"))
    assert [row[1] for row in rows] == ["-1000000000", "-500000000", "0", "500000000", "1000000000"]
    assert not any("e" in cell or cell == "--" for row in rows for cell in row[1:])
