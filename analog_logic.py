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
# Fields of the calculator (Calc) and what the screen calls them, as in the Rust app.
FIELDS = ("min", "max", "bias", "scale", "eng", "ma", "int16", "hex16")
MIN_LABEL, MAX_LABEL, ENG_LABEL, MA_LABEL = "Valor de ENG mínimo", "Valor de ENG máximo", "Valor de ENG", "Corrente (mA)"
FIELD_LABELS = dict(zip(FIELDS, (MIN_LABEL, MAX_LABEL, "BIAS", "SCALE", ENG_LABEL, MA_LABEL, "INT16", "HEX16")))
TRANSDUCERS = ("0-20 mA", "4-20 mA")
OUT_OF_NUMBERS = "Resultado fora da faixa numérica."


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
    range_inf_value = parse_finite_float(range_inf, MIN_LABEL)
    range_sup_value = parse_finite_float(range_sup, MAX_LABEL)
    input_value = parse_analog_input(value, input_mode)
    # Bipolar (dipole, 0-20 mA type): current -20..+20 mA; Range inf is the value at -20 mA, BIAS the one at 0 mA.
    if bipolar and abs(lim_inf_value + lim_sup_value) > NEAR_ZERO:
        raise ValueError("Bipolar: limites de corrente devem ser simetricos (-20 e 20 mA)")

    # Same rule and span messages as the C++ AnalogCalculator (qFuzzyIsNull): a near-zero divisor is an error.
    range_span = range_sup_value - range_inf_value
    if abs(range_span) <= NEAR_ZERO:
        raise ValueError("Mínimo igual ao máximo.")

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
    if not all(math.isfinite(number) for number in (current_ma, measured_value, scale, bias, raw_float)):
        raise ValueError(OUT_OF_NUMBERS)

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
    return parse_finite_float(value, MA_LABEL if input_mode == "current_ma" else ENG_LABEL)


def parse_finite_float(value, field):
    # Short, no lecturing: "Valor de ENG inválido."; "Corrente (mA)" is feminine.
    message = f"{field} {'inválida' if field.startswith('Corrente') else 'inválido'}."
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        # Decimal comma is accepted because operators type PT-BR numbers.
        text = str(value).strip().replace(",", ".")
        # float() also takes "1_0", "1e3", "inf" and non-ASCII digits; the field grammar does not.
        if not ASCII_DECIMAL.fullmatch(text):
            raise ValueError(message)
        number = float(text)
    if not math.isfinite(number):
        raise ValueError(message)
    return number


def parse_int16(value):
    message = f"INT16 fora de {RAW_MIN} a {RAW_MAX}."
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
    message = "HEX16 fora de 0x0000 a 0xffff."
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
    low = parse_finite_float(range_inf, MIN_LABEL)
    high = parse_finite_float(range_sup, MAX_LABEL)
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
        raise ValueError("BIAS igual a SCALE.")
    if bipolar:
        # BIAS is the value at 0 mA, the middle of -20..+20 mA.
        low = 2 * bias_value - scale_value
    elif (lim_inf_value, lim_sup_value) == (4, 20):
        low = (4 * bias_value + scale_value) / 5
    elif (lim_inf_value, lim_sup_value) == (0, 20):
        low = bias_value
    else:
        raise ValueError("Inverso so com transdutor 0-20 mA ou 4-20 mA: com outros limites o range nao e unico")
    if not math.isfinite(low):
        raise ValueError(OUT_OF_NUMBERS)
    return low, scale_value


def fmt_num(value):
    """Field text: "%.6g", without the "-0" of a negative zero."""
    return f"{value + 0.0:.6g}"


def fmt4(value):
    """Table and chart text: fmt_num with at most 4 decimal places; scientific notation stays as fmt_num writes it."""
    text = fmt_num(value)
    if "e" in text or len(text.partition(".")[2]) <= 4:
        return text
    fixed = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if fixed == "-0" else fixed


def table_rows(calc):
    """Rows of the calculator table: the 5 points (0% to 100% of the range) and the value of the calculator
    ("Atual"), in INT16 order. A value on one of the points marks that row instead of repeating it."""
    rows = []
    for step, row in enumerate(calc.table() or ()):
        valid = row.raw_hex16 != "--"
        cells = [
            f"{step * 25}%",
            fmt4(row.measured_value),
            fmt4(row.current_ma),
            str(row.raw_int16) if valid else "--",
            row.raw_hex16,
            fmt4(row.scada_value) if valid else "--",
        ]
        rows.append((row.raw_int16 if valid else None, cells))
    raw = None if calc.status else calc.int16()
    if rows and raw is not None:
        same = next((cells for int16, cells in rows if int16 == raw), None)
        if same is not None:
            same[0] = f"Atual ({same[0]})"
        else:
            _low, _high, bias, scale = calc.range()

            def value(field):
                # The typed or computed value, cut to 4 decimals like the rest of the table.
                try:
                    return fmt4(parse_finite_float(calc.text[field], ""))
                except ValueError:
                    return calc.text[field]

            at = 0
            while at < len(rows) and rows[at][0] is not None and rows[at][0] < raw:
                at += 1
            cells = ["Atual", value("eng"), value("ma"), str(raw), f"0x{raw & 0xFFFF:04x}", fmt4(scada_value(bias, scale, raw))]
            rows.insert(at, (raw, cells))
    return [cells for _int16, cells in rows]


class Calc:
    """Calculator state of the Pontos Analógicos tab, as in the Rust app (analog.rs): any field recalculates the
    others and nothing typed is erased. `text` holds what each field shows."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Back to the start (Arquivo > Limpar), in place: the charts keep this object."""
        self.transducer = TRANSDUCERS[1]
        self.bipolar = False
        self.text: dict[str, str] = dict.fromkeys(FIELDS, "")
        self.text.update(min="0", max="100", eng="0")
        # The value field (eng, ma, int16 or hex16) the others are computed from.
        self.source = "eng"
        self.status = ""
        self.edit("min", "0")

    def limits(self):
        """Current range of the transducer in mA; bipolar is always -20..+20."""
        if self.bipolar:
            return -20.0, 20.0
        return (4.0 if self.transducer == TRANSDUCERS[1] else 0.0), 20.0

    def set_transducer(self, transducer):
        # 4-20 mA has no bipolar form: choosing it while Bipolar switches to Unipolar.
        self.transducer = transducer
        if transducer == TRANSDUCERS[1]:
            self.bipolar = False
        self.edit("min", self.text["min"])

    def set_bipolar(self, bipolar):
        # Bipolar is -20..+20 mA: choosing it forces the 0-20 mA transducer.
        self.bipolar = bipolar
        if bipolar:
            self.transducer = TRANSDUCERS[0]
        self.edit("min", self.text["min"])

    def faixa(self):
        return f"{self.transducer} {'Bipolar' if self.bipolar else 'Unipolar'}"

    def edit(self, field, text):
        """The user typed `text` in `field`: keep it and recompute what depends on it."""
        self.text[field] = text
        try:
            if field in ("min", "max"):
                _low, _high, bias, scale = self.range()
                self.text.update(bias=fmt_num(bias), scale=fmt_num(scale))
            elif field in ("bias", "scale"):
                low, high = range_from_bias_scale(*self.limits(), self.text["bias"], self.text["scale"], self.bipolar)
                self.text.update(min=f"{low + 0.0:.10g}", max=f"{high + 0.0:.10g}")
            else:
                self.source = field
            self._recompute()
        except OverflowError:
            self.status = OUT_OF_NUMBERS
        except ValueError as exc:
            self.status = str(exc)

    def range(self):
        """(min, max, BIAS, SCALE) from the range fields; ValueError with the message of the status line."""
        low = parse_finite_float(self.text["min"], MIN_LABEL)
        high = parse_finite_float(self.text["max"], MAX_LABEL)
        if abs(high - low) <= NEAR_ZERO:
            raise ValueError("Mínimo igual ao máximo.")
        lim_inf, lim_sup = self.limits()
        return low, high, high - lim_sup * (high - low) / (lim_sup - lim_inf), high

    def _recompute(self):
        mode = {"eng": "measured", "ma": "current_ma", "int16": "raw_int16", "hex16": "raw_hex16"}[self.source]
        result = calculate_analog(
            *self.limits(), self.text["min"], self.text["max"], self.text[self.source], mode, self.bipolar
        )
        shown = {
            "eng": fmt_num(result.measured_value),
            "ma": fmt_num(result.current_ma),
            "int16": str(result.raw_int16),
            "hex16": result.raw_hex16,
        }
        del shown[self.source]
        self.text.update(shown)
        self.status = f"Fora da escala ({self.faixa()})" if result.out_of_scale else ""

    def table(self):
        """The 5 table rows (TableRow), or None while the range is invalid."""
        try:
            return table_points(*self.limits(), self.text["min"], self.text["max"], self.bipolar)
        except (ValueError, OverflowError):
            return None

    def int16(self):
        """INT16 of the calculator, or None while its field is invalid."""
        try:
            return parse_int16(self.text["int16"])
        except ValueError:
            return None
