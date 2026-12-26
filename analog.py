import math
import re
from dataclasses import dataclass
from decimal import Decimal

from bitbyte import ASCII_INT, NO_VALUE

RAW_MIN = -(2**15)
RAW_MAX = 2**15 - 1
NEAR_ZERO = 1e-12
# Largest range end, engineering value or current (either sign): far above any point of the database (100000), low
# enough for every result to be a finite number that the fields write in full.
MAX_VALUE = 1_000_000_000
# A count this close to a whole one is that one: float noise, far below one digit of any field.
COUNT_NOISE = 1e-8
# Significant digits of a field, and of a table value too small for 4 decimals (below SMALL).
FIELD_DIGITS, SMALL_DIGITS = 10, 6
SMALL = 0.0001
# Same grammar as ASCII_INT, plus one decimal separator (the comma is already a point here) or a 0x prefix.
ASCII_DECIMAL = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)")
ASCII_HEX = re.compile(r"[+-]?(?:0x)?[0-9a-f]+")
# Fields of the calculator (Calc) and what the screen calls them, also in their messages, as the Rust Field::label.
FIELD_LABELS = {
    "min": "Valor de ENG mínimo", "max": "Valor de ENG máximo", "bias": "BIAS", "scale": "SCALE",
    "eng": "Valor de ENG", "ma": "Corrente (mA)", "int16": "INT16", "hex16": "HEX16",
}  # fmt: skip
FIELDS = tuple(FIELD_LABELS)
RANGE_FIELDS = ("min", "max", "bias", "scale")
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


def past_limit(field):
    """"SCALE" and the others: the message of a number past MAX_VALUE in the field named `field`."""
    return f"{field} fora de -{MAX_VALUE} a {MAX_VALUE}."


def clean(value, span):
    """`value` without the residue of a subtraction that should give 0 (-1.4e-17 in a range of 0.2)."""
    return 0.0 if abs(value) <= NEAR_ZERO * abs(span) else value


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
        # Each form directly: max minus the slope left a residue where BIAS is min or 0. SCALE is max itself.
        if self.bipolar:
            bias = (self.min + self.max) / 2
        elif self.lo > 0:
            bias = (5 * self.min - self.max) / 4
        else:
            bias = self.min
        return clean(bias, self.max - self.min), self.max

    def ma_from_eng(self, eng):
        # The fraction of the range first: exactly 1 at max (x * 20 / x is not always 20, and lost one count).
        return clean((eng - self.min) / (self.max - self.min) * (self.hi - self.lo) + self.lo, self.hi - self.lo)

    def eng_from_ma(self, ma):
        span = self.max - self.min
        return clean((ma - self.lo) / (self.hi - self.lo) * span + self.min, span)

    def int16_from_ma(self, ma):
        """Spreadsheet: INT() on the positive side, ROUNDDOWN() on the negative side; not limited to 16 bits. None
        past i64, as analog.rs: the same "Resultado fora da faixa numérica." instead of a count of 20 digits."""
        count = ma / self.hi * self._factor(ma < 0)
        nearest = round(count)
        raw = nearest if abs(count - nearest) <= COUNT_NOISE else int(count)
        return raw if -(2**63) <= raw < 2**63 else None

    def ma_from_int16(self, raw):
        return raw * self.hi / self._factor(raw < 0)

    def _factor(self, negative):
        # Bipolar as the original spreadsheet (Plan1!C12): negative side over 32768, positive over 32767.
        # Unipolar keeps 32767 on both sides (desktop apps rule; a negative count is out of scale there anyway).
        return -RAW_MIN if self.bipolar and negative else RAW_MAX

    def ma_out_of_scale(self, ma):
        """Outside the transducer current range."""
        # Float rounding can push an exact full-scale input just past the limit.
        tolerance = (self.hi - self.lo) * 1e-9
        return not self.lo - tolerance <= ma <= self.hi + tolerance

    def count_out_of_scale(self, raw):
        """Outside the counts the RTU sends: from the count of the low current, cut to a whole one (6553 at 4 mA,
        which goes back to 3.99976 mA), to RAW_MAX."""
        return not (self.int16_from_ma(self.lo) or 0) <= raw <= RAW_MAX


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
        span = scaling.max - scaling.min
        eng = scaling.max if k == 4 else clean(scaling.min + span * k / 4, span)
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
        return clean(2 * bias - scale, scale - bias), scale
    if transducer == MA_4_20:
        return clean((4 * bias + scale) / 5, scale - bias), scale
    return bias, scale


def fits16(raw):
    return RAW_MIN <= raw <= RAW_MAX


def hex16(raw):
    """"0x%04x" of a 16-bit count; NO_VALUE outside 16 bits (a masked hex would look like a valid reading)."""
    return f"0x{raw & 0xFFFF:04x}" if fits16(raw) else NO_VALUE


def parse_finite_float(value, field):
    # Decimal comma is accepted because operators type PT-BR numbers.
    text = str(value).strip().replace(",", ".")
    # float() also takes "1_0", "1e3", "inf" and non-ASCII digits; the field grammar does not.
    if not ASCII_DECIMAL.fullmatch(text):
        raise ValueError(invalid(field))
    number = float(text)
    if not math.isfinite(number):
        raise ValueError(past_limit(field))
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
    return clean(bias + (scale - bias) * raw_int16 / RAW_MAX, scale - bias)


def fmt_num(value, digits=FIELD_DIGITS):
    """Field text: `digits` significant digits, never with an exponent (a field does not read one back) nor as "-0"."""
    return format(Decimal(f"{value + 0.0:.{digits}g}"), "f")


def fmt4(value):
    """Table and chart text: fmt_num with at most 4 decimal places; a value they would hide keeps SMALL_DIGITS."""
    if abs(value) < SMALL:
        return fmt_num(value, SMALL_DIGITS)
    text = fmt_num(value)
    return text if len(text.partition(".")[2]) <= 4 else f"{value:.4f}".rstrip("0").rstrip(".")


def fmt_axis(value):
    """Chart axis text, short enough for the room left of the plot: a whole number from 100000 up, else at most
    SMALL_DIGITS digits and 4 decimal places."""
    return f"{value:.0f}" if abs(value) >= 10**5 else fmt4(float(fmt_num(value, SMALL_DIGITS)))


def analog_rows(calc):
    """Rows of the calculator table: the 5 points (0% to 100% of the range) and the value of the calculator
    (CURRENT_ROW), in INT16 order. A value on one of the points marks that row instead of repeating it."""
    rows = []
    for step, row in enumerate(calc.table() or ()):
        int16 = row.int16
        counts = (NO_VALUE,) * 3 if int16 is None else (str(int16), hex16(int16), fmt4(row.scada))
        rows.append((int16, [f"{step * 25}%", fmt4(row.eng), fmt4(row.ma), *counts]))
    if calc.scaling and calc.point and not calc.status:
        eng, ma, raw = calc.point
        same = next((cells for int16, cells in rows if int16 == raw), None)
        if same is not None:
            same[0] = f"{CURRENT_ROW} ({same[0]})"
        else:
            at = 0
            while at < len(rows) and rows[at][0] is not None and rows[at][0] < raw:
                at += 1
            scada = scada_value(*calc.scaling.bias_scale(), raw)
            rows.insert(at, (raw, [CURRENT_ROW, fmt4(eng), fmt4(ma), str(raw), hex16(raw), fmt4(scada)]))
    return [cells for _int16, cells in rows]


class Calc:
    """Calculator state of the Pontos Analógicos tab, as in the Rust app (analog.rs): any field recalculates the
    others and nothing typed is erased. `text` holds what each field shows; `exact` the number behind a text the app
    wrote, so the app never reads its own rounded text."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Back to the start (Arquivo > Limpar), in place: the charts keep this object."""
        self.transducer = MA_4_20
        self.bipolar = False
        self.text: dict[str, str] = dict.fromkeys(FIELDS, "")
        self.text.update(min="0", max="100", eng="0")
        self.exact: dict[str, float] = {}
        # The value field (eng, ma, int16 or hex16) the others are computed from.
        self.source = "eng"
        # The range in use, or None with its message in range_error; (eng, mA, count) of the value, or None.
        self.scaling: Scaling | None = None
        self.range_error = ""
        self.point: tuple[float, float, int] | None = None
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
        self._read_range(from_bias=False)
        self._recompute()

    def faixa(self):
        return f"{self.transducer} {POLARITIES[self.bipolar]}"

    def number(self, field):
        """Value of a decimal field; ValueError with its message (e.g. "Valor de ENG inválido.")."""
        if field in self.exact:
            return self.exact[field]
        number = parse_finite_float(self.text[field], FIELD_LABELS[field])
        # BIAS and SCALE are checked by the range they give: BIAS alone goes past the limit in 4-20 mA.
        if field not in ("bias", "scale") and not abs(number) <= MAX_VALUE:
            raise ValueError(past_limit(FIELD_LABELS[field]))
        return number

    def edit(self, field, text):
        """The user typed `text` in `field`: keep it and recompute what depends on it."""
        self.text[field] = text
        self.exact.pop(field, None)
        if field in RANGE_FIELDS:
            self._read_range(from_bias=field in ("bias", "scale"))
        else:
            self.source = field
        self._recompute()

    def _read_range(self, from_bias):
        """The range from BIAS and SCALE or from its ends, and the other two fields written from it. An error stays in
        range_error until a range field is valid again: no value is computed with a range the screen does not show."""
        self.scaling = None
        try:
            if from_bias:
                bias, scale = self.number("bias"), self.number("scale")
                if abs(scale - bias) <= NEAR_ZERO:
                    raise ValueError(SAME_BIAS_SCALE)
                low, high = range_from_bias_scale(self.transducer, self.bipolar, bias, scale)
                for field, value in (("max", high), ("min", low)):
                    if not abs(value) <= MAX_VALUE:
                        raise ValueError(past_limit(FIELD_LABELS[field]))
            else:
                low, high = self.number("min"), self.number("max")
            if abs(high - low) <= NEAR_ZERO:
                raise ValueError(SAME_RANGE)
        except ValueError as exc:
            self.range_error = str(exc)
            return
        scaling = Scaling.new(self.transducer, self.bipolar, low, high)
        written = {"min": low, "max": high} if from_bias else dict(zip(("bias", "scale"), scaling.bias_scale(), strict=True))
        for field, value in written.items():
            self._write_range(field, value)
        self.scaling = scaling

    def _write_range(self, field, value):
        """A field that already has this value keeps its text: editing BIAS does not rewrite the max typed."""
        try:
            if self.number(field) == value:
                return
        except ValueError:
            # Not a number: written below.
            pass
        self._write(field, value)

    def _write(self, field, value):
        self.text[field], self.exact[field] = fmt_num(value), value

    def _recompute(self):
        self.point = None
        scaling, source = self.scaling, self.source
        if scaling is None:
            self.status = self.range_error
            return
        try:
            if source in ("eng", "ma"):
                value = self.number(source)
                eng, ma = (value, scaling.ma_from_eng(value)) if source == "eng" else (scaling.eng_from_ma(value), value)
                raw = scaling.int16_from_ma(ma)
                if raw is None:
                    raise ValueError(OUT_OF_NUMBERS)
                outside = scaling.ma_out_of_scale(ma)
            else:
                # The typed count is the result; the float round trip can truncate to raw-1.
                raw = (parse_int16 if source == "int16" else parse_hex16_to_int)(self.text[source])
                ma = scaling.ma_from_int16(raw)
                eng = scaling.eng_from_ma(ma)
                outside = scaling.count_out_of_scale(raw)
        except ValueError as exc:
            self.status = str(exc)
            return
        for field, value in (("eng", eng), ("ma", ma)):
            if field != source:
                self._write(field, value)
        for field, text in (("int16", str(raw)), ("hex16", hex16(raw))):
            if field != source:
                self.text[field] = text
        self.point = (eng, ma, raw)
        self.status = OUT_OF_SCALE.format(self.faixa()) if outside else ""

    def table(self):
        """The 5 table rows (TableRow), or None while the range is invalid."""
        return table(self.scaling) if self.scaling else None

    def int16(self):
        """INT16 of the calculator value, or None without a value or past 16 bits."""
        return self.point[2] if self.point and fits16(self.point[2]) else None
