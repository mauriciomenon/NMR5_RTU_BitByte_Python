import math
import re
from dataclasses import dataclass

from bitbyte import ASCII_INT, NO_VALUE

RAW_MIN = -(2**15)
RAW_MAX = 2**15 - 1
NEAR_ZERO = 1e-12
# Same grammar as ASCII_INT, plus one decimal separator (the comma is already a point here) or a 0x prefix.
ASCII_DECIMAL = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)")
ASCII_HEX = re.compile(r"[+-]?(?:0x)?[0-9a-f]+")
# Fields of the calculator (Calc) and what the screen calls them, also in their messages, as the Rust Field::label.
FIELD_LABELS = {
    "min": "Valor de ENG mínimo", "max": "Valor de ENG máximo", "bias": "BIAS", "scale": "SCALE",
    "eng": "Valor de ENG", "ma": "Corrente (mA)", "int16": "INT16", "hex16": "HEX16",
}  # fmt: skip
FIELDS = tuple(FIELD_LABELS)
# Transducers (0-20 mA is also the bipolar one) and the two forms of the range, indexed by `bipolar`.
MA_0_20, MA_4_20 = "0-20 mA", "4-20 mA"
TRANSDUCERS = (MA_0_20, MA_4_20)
POLARITIES = ("Unipolar", "Bipolar")
# Calculator table: its columns and the label of the calculator's own row.
ANALOG_HEADERS = ("Ponto", *(FIELD_LABELS[field] for field in ("eng", "ma", "int16", "hex16")), "SCADA")
CURRENT_ROW = "Atual"
# Status line of the calculator (and the chart window), short, no lecturing; each message defined here only.
IN_SCALE = "Dentro da escala"
OUT_OF_SCALE = "Fora da escala ({})"
SAME_RANGE = "Mínimo igual ao máximo."
SAME_BIAS_SCALE = "BIAS igual a SCALE."
INT16_RANGE = f"INT16 fora de {RAW_MIN} a {RAW_MAX}."
HEX16_RANGE = "HEX16 fora de 0x0000 a 0xffff."
OUT_OF_NUMBERS = "Resultado fora da faixa numérica."
# In place of the chart while the range is invalid.
INVALID_SCALE = "Escala inválida."


def invalid(field):
    """"Valor de ENG inválido." for a field named `field`; "Corrente (mA)" is feminine."""
    return f"{field} {'inválida' if field == FIELD_LABELS['ma'] else 'inválido'}."


@dataclass(frozen=True)
class Scaling:
    """Engineering range [min, max] over the transducer current range [lo, hi] mA (Rust analog.rs Scaling).

    NMR5 SCADA: eng = BIAS + (SCALE - BIAS) * INT16 / 32767, so BIAS is eng at INT16 0 and SCALE is eng at 32767.
    """

    lo: float
    hi: float
    min: float
    max: float
    bipolar: bool

    @classmethod
    def new(cls, transducer, bipolar, low, high):
        # Bipolar (dipole, 0-20 mA type) is always -20..+20 mA: min is the value at -20 mA, BIAS the one at 0 mA.
        lo = -20.0 if bipolar else (4.0 if transducer == MA_4_20 else 0.0)
        return cls(lo, 20.0, low, high, bipolar)

    @property
    def raw_low(self):
        """Lowest INT16 the RTU sends for this transducer: -32768 bipolar, 0 unipolar."""
        return RAW_MIN if self.bipolar else 0

    def bias_scale(self):
        # SCALE is max itself (as Java): BIAS + slope loses it when |min| dwarfs max (-1e16..0.1).
        slope = self.hi * (self.max - self.min) / (self.hi - self.lo)
        return self.max - slope, self.max

    def ma_from_eng(self, eng):
        return (eng - self.min) * (self.hi - self.lo) / (self.max - self.min) + self.lo

    def eng_from_ma(self, ma):
        return (ma - self.lo) * (self.max - self.min) / (self.hi - self.lo) + self.min

    def int16_from_ma(self, ma):
        """Spreadsheet: INT() on the positive side, ROUNDDOWN() on the negative side; not limited to 16 bits. None
        past i64, as analog.rs: the same "Resultado fora da faixa numérica." instead of a count of 20 digits."""
        count = ma / self.hi * self._factor(ma < 0)
        return int(count) if -(2.0**63) <= count < 2.0**63 else None

    def ma_from_int16(self, raw):
        return raw * self.hi / self._factor(raw < 0)

    def _factor(self, negative):
        # Bipolar as the original spreadsheet (Plan1!C12): negative side over 32768, positive over 32767.
        # Unipolar keeps 32767 on both sides (desktop apps rule; a negative count is out of scale there anyway).
        return -RAW_MIN if self.bipolar and negative else RAW_MAX

    def out_of_scale(self, ma, raw):
        """Outside the transducer current range or outside the INT16 the RTU sends."""
        # Float rounding can push an exact full-scale input just past the limit.
        tolerance = abs(self.hi - self.lo) * 1e-9
        return not self.lo - tolerance <= ma <= self.hi + tolerance or not self.raw_low <= raw <= RAW_MAX


@dataclass(frozen=True)
class TableRow:
    """One row of the 5-point table: UTR side (eng, mA, INT16) and what the SCADA shows; None outside 16 bits."""

    eng: float
    ma: float
    int16: int | None
    scada: float | None


def table(scaling):
    """The 5 points of Plan1 rows 12-16 of the original spreadsheet: min, 25%, 50%, 75% and max of the range.
    For a symmetric bipolar range that is -max, -50%, BIAS, +50%, max."""
    bias, scale = scaling.bias_scale()
    rows = []
    for k in range(5):
        eng = scaling.max if k == 4 else scaling.min + (scaling.max - scaling.min) * k / 4
        ma = scaling.ma_from_eng(eng)
        raw = scaling.int16_from_ma(ma)
        int16 = raw if raw is not None and fits16(raw) else None
        rows.append(TableRow(eng, ma, int16, None if int16 is None else scada_value(bias, scale, int16)))
    return rows


def range_from_bias_scale(transducer, bipolar, bias, scale):
    """(min, max) from BIAS and SCALE read from the database; unique only with the transducer chosen (the same
    BIAS 100, SCALE 200 is 0-20 mA 100..200 or 4-20 mA 120..200)."""
    if bipolar:
        # BIAS is the value at 0 mA, the middle of -20..+20 mA.
        return 2 * bias - scale, scale
    if transducer == MA_4_20:
        return (4 * bias + scale) / 5, scale
    return bias, scale


def fits16(raw):
    return RAW_MIN <= raw <= RAW_MAX


def hex16(raw):
    """"0x%04x" of a 16-bit count; NO_VALUE outside 16 bits (a masked hex would look like a valid reading)."""
    return f"0x{raw & 0xFFFF:04x}" if fits16(raw) else NO_VALUE


def parse_finite_float(value, field):
    message = invalid(field)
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
    text = str(value).strip()
    if not ASCII_INT.fullmatch(text):
        raise ValueError(INT16_RANGE)
    try:
        raw_value = int(text)
    except ValueError:
        raise ValueError(INT16_RANGE) from None
    if not RAW_MIN <= raw_value <= RAW_MAX:
        raise ValueError(INT16_RANGE)
    return raw_value


def parse_hex16_to_int(value):
    text = str(value).strip().lower()
    if not ASCII_HEX.fullmatch(text):
        raise ValueError(HEX16_RANGE)
    try:
        raw_value = int(text, 16)
    except ValueError:
        raise ValueError(HEX16_RANGE) from None
    if not 0 <= raw_value <= 0xFFFF:
        raise ValueError(HEX16_RANGE)
    if raw_value > 0x7FFF:
        return raw_value - 0x10000
    return raw_value


def scada_value(bias, scale, raw_int16):
    """What the NMR5 SCADA shows for a raw count (SDRM SOANLG: BIAS at 0 counts, SCALE at maximum counts)."""
    return bias + (scale - bias) * raw_int16 / RAW_MAX


def fmt_num(value):
    """Field text: "%.6g", without the "-0" of a negative zero; NO_VALUE for a result past the float range (a range
    field of 300 digits)."""
    return f"{value + 0.0:.6g}" if math.isfinite(value) else NO_VALUE


def fmt4(value):
    """Table and chart text: fmt_num with at most 4 decimal places; scientific notation stays as fmt_num writes it."""
    text = fmt_num(value)
    if "e" in text or len(text.partition(".")[2]) <= 4:
        return text
    fixed = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if fixed == "-0" else fixed


def analog_rows(calc):
    """Rows of the calculator table: the 5 points (0% to 100% of the range) and the value of the calculator
    (CURRENT_ROW), in INT16 order. A value on one of the points marks that row instead of repeating it."""
    rows = []
    for step, row in enumerate(calc.table() or ()):
        int16 = row.int16
        counts = (NO_VALUE,) * 3 if int16 is None else (str(int16), hex16(int16), fmt4(row.scada))
        rows.append((int16, [f"{step * 25}%", fmt4(row.eng), fmt4(row.ma), *counts]))
    raw = None if calc.status else calc.int16()
    if rows and raw is not None:
        same = next((cells for int16, cells in rows if int16 == raw), None)
        if same is not None:
            same[0] = f"{CURRENT_ROW} ({same[0]})"
        else:
            _low, _high, bias, scale = calc.range()

            def value(field):
                # The typed or computed value, cut to 4 decimals like the rest of the table.
                try:
                    return fmt4(calc.number(field))
                except ValueError:
                    return calc.text[field]

            at = 0
            while at < len(rows) and rows[at][0] is not None and rows[at][0] < raw:
                at += 1
            cells = [CURRENT_ROW, value("eng"), value("ma"), str(raw), hex16(raw), fmt4(scada_value(bias, scale, raw))]
            rows.insert(at, (raw, cells))
    return [cells for _int16, cells in rows]


class Calc:
    """Calculator state of the Pontos Analógicos tab, as in the Rust app (analog.rs): any field recalculates the
    others and nothing typed is erased. `text` holds what each field shows."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Back to the start (Arquivo > Limpar), in place: the charts keep this object."""
        self.transducer = MA_4_20
        self.bipolar = False
        self.text: dict[str, str] = dict.fromkeys(FIELDS, "")
        self.text.update(min="0", max="100", eng="0")
        # The value field (eng, ma, int16 or hex16) the others are computed from.
        self.source = "eng"
        self.status = ""
        self.edit("min", "0")

    def set_transducer(self, transducer):
        # 4-20 mA has no bipolar form: choosing it while Bipolar switches to Unipolar.
        self.choose(transducer, self.bipolar and transducer != MA_4_20)

    def set_bipolar(self, bipolar):
        # Bipolar is -20..+20 mA: choosing it forces the 0-20 mA transducer.
        self.choose(MA_0_20 if bipolar else self.transducer, bipolar)

    def choose(self, transducer, bipolar):
        """Transducer and range form, then everything recomputed from the range fields."""
        self.transducer, self.bipolar = transducer, bipolar
        self.edit("min", self.text["min"])

    def faixa(self):
        return f"{self.transducer} {POLARITIES[self.bipolar]}"

    def number(self, field):
        """Value typed in `field`; ValueError with its message (e.g. "Valor de ENG inválido.")."""
        return parse_finite_float(self.text[field], FIELD_LABELS[field])

    def edit(self, field, text):
        """The user typed `text` in `field`: keep it and recompute what depends on it."""
        self.text[field] = text
        try:
            if field in ("min", "max"):
                _low, _high, bias, scale = self.range()
                self.text.update(bias=fmt_num(bias), scale=fmt_num(scale))
            elif field in ("bias", "scale"):
                bias, scale = self.number("bias"), self.number("scale")
                if abs(scale - bias) <= NEAR_ZERO:
                    raise ValueError(SAME_BIAS_SCALE)
                low, high = range_from_bias_scale(self.transducer, self.bipolar, bias, scale)
                if not (math.isfinite(low) and math.isfinite(high)):
                    raise ValueError(OUT_OF_NUMBERS)
                self.text.update(min=f"{low + 0.0:.10g}", max=f"{high + 0.0:.10g}")
            else:
                self.source = field
            self._recompute()
        except ValueError as exc:
            self.status = str(exc)

    def scaling(self):
        """Scaling of the range fields; ValueError with the message of the status line."""
        low, high = self.number("min"), self.number("max")
        if abs(high - low) <= NEAR_ZERO:
            raise ValueError(SAME_RANGE)
        scaling = Scaling.new(self.transducer, self.bipolar, low, high)
        # A range near the float limit gives an infinite BIAS: the message of the value fields, no table nor chart.
        if not all(map(math.isfinite, scaling.bias_scale())):
            raise ValueError(OUT_OF_NUMBERS)
        return scaling

    def range(self):
        """(min, max, BIAS, SCALE) from the range fields; ValueError with the message of the status line."""
        scaling = self.scaling()
        return scaling.min, scaling.max, *scaling.bias_scale()

    def _recompute(self):
        scaling, typed = self.scaling(), self.text[self.source]
        if self.source in ("eng", "ma"):
            value = self.number(self.source)
            eng, ma = (value, scaling.ma_from_eng(value)) if self.source == "eng" else (scaling.eng_from_ma(value), value)
            raw = scaling.int16_from_ma(ma)
            if not (math.isfinite(eng) and math.isfinite(ma)) or raw is None:
                raise ValueError(OUT_OF_NUMBERS)
        else:
            # The typed count is the result; the float round trip can truncate to raw-1.
            raw = parse_int16(typed) if self.source == "int16" else parse_hex16_to_int(typed)
            ma = scaling.ma_from_int16(raw)
            eng = scaling.eng_from_ma(ma)
            if not math.isfinite(eng):
                raise ValueError(OUT_OF_NUMBERS)
        shown = {"eng": fmt_num(eng), "ma": fmt_num(ma), "int16": str(raw), "hex16": hex16(raw)}
        del shown[self.source]
        self.text.update(shown)
        self.status = OUT_OF_SCALE.format(self.faixa()) if scaling.out_of_scale(ma, raw) else ""

    def table(self):
        """The 5 table rows (TableRow), or None while the range is invalid."""
        try:
            return table(self.scaling())
        except ValueError:
            return None

    def int16(self):
        """INT16 of the calculator, or None while its field is invalid."""
        try:
            return parse_int16(self.text["int16"])
        except ValueError:
            return None
