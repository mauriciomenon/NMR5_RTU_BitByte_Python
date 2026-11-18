import math
import re
from dataclasses import dataclass

from bitbyte_logic import ASCII_INT

RAW_MIN = -(2**15)
RAW_MAX = 2**15 - 1
RAW_MODES = ("raw_int16", "raw_hex16")
NEAR_ZERO = 1e-12
# Same grammar as ASCII_INT, plus one decimal separator (the comma is already a point here) or a 0x prefix.
ASCII_DECIMAL = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)")
ASCII_HEX = re.compile(r"[+-]?(?:0x)?[0-9a-f]+")


@dataclass(frozen=True)
class AnalogResult:
    measured_value: float
    current_ma: float
    bias: float
    scale: float
    raw_int16: int
    raw_hex16: str
    range_percent: float
    raw_percent: float
    out_of_scale: bool


@dataclass(frozen=True)
class TableRow:
    measured_value: float
    current_ma: float
    raw_int16: int
    raw_hex16: str
    scada_value: float


# Plan1 rows 12-16 of the original spreadsheet: min, 25%, 50%, 75% and max of the engineering range.
TABLE_STEPS = (0.0, 0.25, 0.5, 0.75, 1.0)


def calculate_analog(
    lim_inf, lim_sup, range_inf, range_sup, value, input_mode="measured", bipolar=False
):
    lim_inf_value = parse_finite_float(lim_inf, "Limite inferior")
    lim_sup_value = parse_finite_float(lim_sup, "Limite superior")
    range_inf_value = parse_finite_float(range_inf, "Range inf")
    range_sup_value = parse_finite_float(range_sup, "Range sup")
    input_value = parse_analog_input(value, input_mode)
    # Bipolar (dipole, 0-20 mA type): current -20..+20 mA; Range inf is the value at -20 mA, BIAS the one at 0 mA.
    if bipolar and abs(lim_inf_value + lim_sup_value) > NEAR_ZERO:
        raise ValueError("Bipolar: limites de corrente devem ser simetricos (-20 e 20 mA)")

    # Same rule and span messages as the C++ AnalogCalculator (qFuzzyIsNull): a near-zero divisor is an error.
    range_span = range_sup_value - range_inf_value
    if abs(range_span) <= NEAR_ZERO:
        raise ValueError("Range superior deve ser diferente do inferior")

    if abs(lim_sup_value) <= NEAR_ZERO:
        raise ValueError("Limite superior deve ser diferente de zero")

    current_span = lim_sup_value - lim_inf_value
    if abs(current_span) <= NEAR_ZERO:
        raise ValueError("Limites de corrente invalidos")

    if input_mode == "measured":
        measured_value = input_value
        current_ma = current_from_measured(
            measured_value,
            lim_inf_value,
            current_span,
            range_inf_value,
            range_span,
        )
    elif input_mode == "current_ma":
        current_ma = input_value
        measured_value = measured_from_current(
            current_ma,
            lim_inf_value,
            current_span,
            range_inf_value,
            range_span,
        )
    elif input_mode in RAW_MODES:
        raw_from_input = input_value
        current_ma = current_from_raw(raw_from_input, lim_sup_value, bipolar)
        measured_value = measured_from_current(
            current_ma,
            lim_inf_value,
            current_span,
            range_inf_value,
            range_span,
        )
    else:
        raise ValueError("Modo analogico invalido.")

    # NMR5 SCADA: eng = BIAS + (SCALE - BIAS) * INT16 / 32767, so BIAS is eng at INT16 0 and SCALE is eng at 32767.
    # SCALE is Range sup itself (as Java): BIAS + slope loses it when |Range inf| dwarfs Range sup (-1e16..0.1).
    slope = lim_sup_value * range_span / current_span
    bias = range_sup_value - slope
    scale = range_sup_value
    raw_float = raw_float_from_current(current_ma, lim_sup_value, bipolar)
    for name, number in (
        ("Corrente (mA)", current_ma),
        ("Medido", measured_value),
        ("SCALE", scale),
        ("BIAS", bias),
        ("INT16", raw_float),
    ):
        if not math.isfinite(number):
            raise ValueError(f"{name}: resultado fora da faixa numerica.")

    if input_mode in RAW_MODES:
        # The typed raw is the result; the float round trip can truncate to raw-1.
        raw_int16 = input_value
    else:
        raw_int16 = int(raw_float)
    if RAW_MIN <= raw_int16 <= RAW_MAX:
        raw_hex16 = f"0x{raw_int16 & 0xFFFF:04x}"
    else:
        # A masked hex would look like a valid reading.
        raw_hex16 = "--"
    range_percent = ((measured_value - range_inf_value) / range_span) * 100
    raw_percent = (raw_int16 / _raw_full_scale(raw_int16, bipolar)) * 100
    # Float rounding can push an exact full-scale input just past the limit.
    tolerance = abs(current_span) * 1e-9
    current_low = min(lim_inf_value, lim_sup_value) - tolerance
    current_high = max(lim_inf_value, lim_sup_value) + tolerance
    out_of_sensor_range = not current_low <= current_ma <= current_high
    out_of_raw_range = raw_int16 < (RAW_MIN if bipolar else 0) or raw_int16 > RAW_MAX
    out_of_scale = out_of_sensor_range or out_of_raw_range

    return AnalogResult(
        measured_value=measured_value,
        current_ma=current_ma,
        bias=bias,
        scale=scale,
        raw_int16=raw_int16,
        raw_hex16=raw_hex16,
        range_percent=range_percent,
        raw_percent=raw_percent,
        out_of_scale=out_of_scale,
    )


def parse_analog_input(value, input_mode):
    if input_mode == "raw_hex16":
        return parse_hex16_to_int(value)
    if input_mode == "raw_int16":
        return parse_int16(value)
    return parse_finite_float(value, "Valor")


def parse_finite_float(value, field):
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        # Decimal comma is accepted because operators type PT-BR numbers.
        text = str(value).strip().replace(",", ".")
        # float() also takes "1_0", "1e3", "inf" and non-ASCII digits; the field grammar does not.
        if not ASCII_DECIMAL.fullmatch(text):
            raise ValueError(f"{field}: valor numerico invalido.")
        number = float(text)
    if not math.isfinite(number):
        raise ValueError(f"{field}: valor deve ser um numero finito.")
    return number


def parse_int16(value):
    message = f"INT16 deve ser um inteiro entre {RAW_MIN} e {RAW_MAX}."
    text = str(value).strip()
    if not ASCII_INT.fullmatch(text):
        raise ValueError(message)
    try:
        raw_value = int(text)
    except ValueError:
        raise ValueError(message) from None
    if not RAW_MIN <= raw_value <= RAW_MAX:
        raise ValueError(message)
    return raw_value


def parse_hex16_to_int(value):
    message = "HEX16 deve estar entre 0x0000 e 0xffff."
    text = str(value).strip().lower()
    if not ASCII_HEX.fullmatch(text):
        raise ValueError(message)
    try:
        raw_value = int(text, 16)
    except ValueError:
        raise ValueError(message) from None
    if not 0 <= raw_value <= 0xFFFF:
        raise ValueError(message)
    if raw_value > 0x7FFF:
        return raw_value - 0x10000
    return raw_value


def current_from_measured(
    measured_value,
    lim_inf_value,
    current_span,
    range_inf_value,
    range_span,
):
    return (
        (measured_value - range_inf_value) * current_span / range_span
    ) + lim_inf_value


def measured_from_current(
    current_ma,
    lim_inf_value,
    current_span,
    range_inf_value,
    range_span,
):
    return ((current_ma - lim_inf_value) * range_span / current_span) + range_inf_value


def _raw_full_scale(signed, bipolar):
    # Bipolar as the original spreadsheet (Plan1!C12): negative side over 32768, positive over 32767.
    # Unipolar keeps 32767 on both sides (desktop apps rule; a negative count is out of scale there anyway).
    return -RAW_MIN if bipolar and signed < 0 else RAW_MAX


def raw_float_from_current(current_ma, lim_sup_value, bipolar=False):
    # int() of this truncates toward zero: INT() on the positive side, ROUNDDOWN() on the negative side.
    ratio = current_ma / lim_sup_value
    return ratio * _raw_full_scale(ratio, bipolar)


def current_from_raw(raw_int16, lim_sup_value, bipolar=False):
    return (raw_int16 * lim_sup_value) / _raw_full_scale(raw_int16, bipolar)


def scada_value(bias, scale, raw_int16):
    """What the NMR5 SCADA shows for a raw count (SDRM SOANLG: BIAS at 0 counts, SCALE at maximum counts)."""
    return bias + (scale - bias) * raw_int16 / RAW_MAX


def table_points(lim_inf, lim_sup, range_inf, range_sup, bipolar=False):
    """The five rows of the original spreadsheet: eng -> mA -> INT16 -> HEX16 -> value read by the SCADA."""
    # Unipolar: min, 25%, 50%, 75%, max. Bipolar: -20 mA, -10 mA, BIAS (0 mA), +10 mA, +20 mA - the same steps.
    low = parse_finite_float(range_inf, "Range inf")
    high = parse_finite_float(range_sup, "Range sup")
    rows = []
    for step in TABLE_STEPS:
        measured = high if step == 1.0 else low + (high - low) * step
        result = calculate_analog(lim_inf, lim_sup, low, high, measured, bipolar=bipolar)
        reading = scada_value(result.bias, result.scale, result.raw_int16)
        rows.append(TableRow(measured, result.current_ma, result.raw_int16, result.raw_hex16, reading))
    return rows


def range_from_bias_scale(lim_inf, lim_sup, bias, scale, bipolar=False):
    """Inverse path, BIAS and SCALE (as in the database) -> (range inf, range sup).

    Only for a known transducer, where it is unique and exact: the same BIAS/SCALE is another range for another
    transducer (BIAS 100, SCALE 200 is 0-20 mA 100..200 or 4-20 mA 120..200). Other current limits: no inverse.
    """
    lim_inf_value = parse_finite_float(lim_inf, "Limite inferior")
    lim_sup_value = parse_finite_float(lim_sup, "Limite superior")
    bias_value = parse_finite_float(bias, "BIAS")
    scale_value = parse_finite_float(scale, "SCALE")
    if abs(scale_value - bias_value) <= NEAR_ZERO:
        raise ValueError("SCALE deve ser diferente do BIAS")
    if bipolar:
        # BIAS is the value at 0 mA, the middle of -20..+20 mA.
        low = 2 * bias_value - scale_value
    elif (lim_inf_value, lim_sup_value) == (4, 20):
        low = (4 * bias_value + scale_value) / 5
    elif (lim_inf_value, lim_sup_value) == (0, 20):
        low = bias_value
    else:
        raise ValueError("Inverso so com transdutor 0-20 mA ou 4-20 mA: com outros limites o range nao e unico")
    for name, number in (("Range inf", low), ("Range sup", scale_value)):
        if not math.isfinite(number):
            raise ValueError(f"{name}: resultado fora da faixa numerica.")
    return low, scale_value
