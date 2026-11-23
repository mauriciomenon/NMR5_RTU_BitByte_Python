"""Scale chart of the Pontos Analógicos tab, as in the Rust app (chart.rs): SCADA engineering value against INT16
(and mA), with the 5 table points and the calculator value. Small beside the calculator fields, large in its own
window, where the red point can be dragged along the line."""

from dataclasses import dataclass

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPalette, QPen
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from analog_logic import (
    RAW_MAX,
    RAW_MIN,
    fmt4,
    fmt_num,
    parse_finite_float,
    scada_value,
)

# Plot size in the chart window; height of the small chart beside the fields.
W, H = 760, 400
SMALL_H = 210
LEFT, RIGHT, TOP, BOTTOM = 90, 30, 34, 60
# Least distance between two axis labels of 14 px text: closer ones are left out, the ends always stay.
Y_LABEL_GAP, X_LABEL_GAP = 16, 48
# The red point is caught by a press within this many pixels of it.
GRAB = 14
TITLE = "Pontos Analógicos: BIAS, SCALE e Valores de Engenharia"
WINDOW_TITLE = "Gráfico da escala - NMR5 RTU BitByte"
INVALID_SCALE = "Escala inválida."


def spaced(positions, gap):
    """Which labels at `positions` (pixels along one axis) stay: none closer than `gap` to another. The last one
    always stays; intermediate ones go first."""
    keep = [False] * len(positions)
    order = sorted(range(len(positions)), key=positions.__getitem__)
    if not order:
        return keep
    last, previous = order[-1], None
    for index in order:
        clear = (previous is None or positions[index] - previous >= gap) and (
            index == last or positions[last] - positions[index] >= gap
        )
        if clear or index == last:
            keep[index] = True
            previous = positions[index]
    return keep


def caption(calc):
    """Line under the small chart: "BIAS: b   SCALE: s   (INT16, Valor de ENG)", three spaces apart, in the number
    format of the fields; without the point while its INT16 or value is invalid. None while the scale is invalid."""
    try:
        _low, _high, bias, scale = calc.range()
    except ValueError:
        return None
    text = f"BIAS: {fmt_num(bias)}   SCALE: {fmt_num(scale)}"
    raw = calc.int16()
    try:
        # The pair is the calculator's own INT16 and Valor de ENG (0, not the -0.00152593 the SCADA reads).
        eng = parse_finite_float(calc.text["eng"], "")
    except ValueError:
        return text
    return text if raw is None else f"{text}   ({raw}, {fmt_num(eng)})"


@dataclass(frozen=True)
class Geometry:
    """What a chart of the calculator draws, in a widget of w x h pixels."""

    w: float
    h: float
    xmin: float
    xmax: float
    ymin: float
    ymax: float
    # INT16 range of the transducer (0..32767 unipolar, -32768..32767 bipolar).
    low: int
    line: tuple
    # (INT16, SCADA eng, mA, table eng) of the 5 table points.
    points: tuple
    # (INT16, SCADA eng) of the calculator value, or None.
    current: tuple | None

    def x(self, raw):
        return LEFT + (raw - self.xmin) / (self.xmax - self.xmin) * (self.w - LEFT - RIGHT)

    def y(self, eng):
        return TOP + (self.ymax - eng) / (self.ymax - self.ymin) * (self.h - TOP - BOTTOM)

    def raw(self, x):
        """INT16 under the horizontal position `x`, inside the transducer range."""
        raw = self.xmin + (x - LEFT) / (self.w - LEFT - RIGHT) * (self.xmax - self.xmin)
        return int(min(max(round(raw), self.low), RAW_MAX))


def geometry(calc, w, h):
    """Geometry of the calculator's chart, or None while the scale is invalid."""
    rows = calc.table()
    if rows is None:
        return None
    _low, _high, bias, scale = calc.range()
    low = RAW_MIN if calc.bipolar else 0
    raw = calc.int16()
    current = None if raw is None else (raw, scada_value(bias, scale, raw))
    # A negative INT16 while unipolar (out of scale) widens the axis, so the point stays inside the plot.
    xmin = low if raw is None else min(raw, low)
    line = tuple((x, scada_value(bias, scale, x)) for x in (xmin, RAW_MAX))
    points = tuple(
        (row.raw_int16, row.scada_value, row.current_ma, row.measured_value) for row in rows if row.raw_hex16 != "--"
    )
    ys = [p[1] for p in line] + [p[1] for p in points] + ([current[1]] if current else [])
    pad = max(abs(max(ys) - min(ys)), 1e-9) * 0.06
    return Geometry(w, h, xmin, RAW_MAX, min(ys) - pad, max(ys) + pad, low, line, points, current)


class ChartWidget(QWidget):
    """The plot. `full`: the large one of the chart window (14 px axis numbers, red point draggable); else the small
    one beside the fields (11 px numbers and the caption line under the plot)."""

    # INT16 under the mouse while the red point is dragged.
    dragged = pyqtSignal(int)

    def __init__(self, calc, full=False):
        super().__init__()
        self.calc = calc
        self.full = full
        self.dragging = False
        # The theme's THEME_COLORS entry, as the Rust chart reads its palette: "primary" (scale line), "point" (table
        # points), "error" (calculator value), "line" (frame) and "muted" (zero dashes, mA row). Rust theme first.
        self.colors = {"primary": "#2563eb", "point": "#1e3a8a", "error": "#b91c1c", "line": "#a9b2bd", "muted": "#5b6773"}
        if full:
            self.setFixedSize(W, H)
        else:
            self.setFixedHeight(SMALL_H)
            self.setMinimumWidth(240)
            self.setMaximumWidth(W)

    def set_colors(self, colors):
        self.colors = colors
        self.update()

    def geometry_now(self):
        return geometry(self.calc, self.width(), self.height())

    def mousePressEvent(self, e):
        g = self.geometry_now()
        if self.full and e is not None and g is not None and g.current is not None:
            at = e.position()
            self.dragging = abs(at.x() - g.x(g.current[0])) <= GRAB and abs(at.y() - g.y(g.current[1])) <= GRAB

    def mouseMoveEvent(self, e):
        g = self.geometry_now()
        if not self.dragging or e is None or g is None:
            return
        raw = g.raw(e.position().x())
        if g.current is None or g.current[0] != raw:
            self.dragged.emit(raw)

    def mouseReleaseEvent(self, _e):
        self.dragging = False

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Nothing is drawn outside the chart's own area.
        painter.setClipRect(self.rect())
        text = self.palette().color(QPalette.ColorRole.WindowText)
        g = self.geometry_now()
        if g is None:
            painter.setPen(text)
            painter.drawText(QRectF(0, 0, self.width(), 24), Qt.AlignmentFlag.AlignLeft, INVALID_SCALE)
            return
        # Grid: the text at alpha 40 (the Rust palette's grid is the same mix); frame and dashes: the theme roles.
        faint = QColor(text)
        faint.setAlpha(40)
        border, muted, line_color, point_color, current_color = (
            QColor(self.colors[key]) for key in ("line", "muted", "primary", "point", "error")
        )
        x0, x1, y0, y1 = LEFT, g.w - RIGHT, TOP, g.h - BOTTOM

        def stroke(width, color, start, end, dash=None):
            pen = QPen(color, width)
            if dash:
                pen.setDashPattern(dash)
            painter.setPen(pen)
            painter.drawLine(QPointF(*start), QPointF(*end))

        # Three line patterns: solid and light for the frame and the table points, dashed for zero, fine red dots
        # from each axis to the calculator value.
        for raw, eng, _ma, _table in g.points:
            stroke(1, faint, (g.x(raw), y0), (g.x(raw), y1))
            stroke(1, faint, (x0, g.y(eng)), (x1, g.y(eng)))
        stroke(1, border, (x0, y0), (x1, y0))
        stroke(1, border, (x1, y0), (x1, y1))
        if g.ymin < 0 < g.ymax:
            stroke(1, muted, (x0, g.y(0)), (x1, g.y(0)), [4, 3])
        if g.xmin < 0:
            stroke(1, muted, (g.x(0), y0), (g.x(0), y1), [4, 3])
        if g.current is not None:
            cx, cy = g.x(g.current[0]), g.y(g.current[1])
            stroke(1, current_color, (cx, y1), (cx, cy), [1.5, 2.5])
            stroke(1, current_color, (x0, cy), (cx, cy), [1.5, 2.5])
        stroke(1.5, text, (x0, y1), (x1, y1))
        stroke(1.5, text, (x0, y0), (x0, y1))
        (ax, ay), (bx, by) = g.line
        stroke(2.5, line_color, (g.x(ax), g.y(ay)), (g.x(bx), g.y(by)))
        painter.setPen(Qt.PenStyle.NoPen)
        for raw, eng, _ma, _table in g.points:
            painter.fillRect(QRectF(g.x(raw) - 4.5, g.y(eng) - 4.5, 9, 9), point_color)
        # Last, so on a table point the calculator value covers it (larger, in front).
        if g.current is not None:
            painter.fillRect(QRectF(g.x(g.current[0]) - 6, g.y(g.current[1]) - 6, 12, 12), current_color)

        # Labels: start of the line (INT16 0 = BIAS when unipolar) and the 5 points with their table values; labels
        # too close to another are left out.
        labeled = list(g.points)
        if all(point[0] != g.xmin for point in g.points):
            factor = -RAW_MIN if self.calc.bipolar and g.xmin < 0 else RAW_MAX
            labeled.insert(0, (g.xmin, g.line[0][1], g.xmin * self.calc.limits()[1] / factor, g.line[0][1]))
        axis_px = 14 if self.full else 11
        row_gap = axis_px + 4
        keep_x = spaced([g.x(p[0]) for p in labeled], X_LABEL_GAP * axis_px / 14)
        keep_y = spaced([g.y(p[1]) for p in labeled], Y_LABEL_GAP * axis_px / 14)
        font = QFont(self.font())
        font.setPixelSize(14)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(text)
        painter.drawText(QRectF(LEFT, 6, g.w - LEFT, 20), Qt.AlignmentFlag.AlignLeft, "Valor no SCADA")
        font.setPixelSize(axis_px)
        font.setWeight(QFont.Weight.Normal)
        painter.setFont(font)
        center, right = Qt.AlignmentFlag.AlignHCenter, Qt.AlignmentFlag.AlignRight
        # "INT16" and "mA" end just left of the first tick label, so they never overlap a long first number.
        first_chars = max(len(str(labeled[0][0])), len(fmt4(labeled[0][2])))
        names_right = max(LEFT - first_chars * axis_px * 0.6 / 2 - 12, 0)
        top = y1 + 6
        painter.drawText(QRectF(0, top, names_right, row_gap), right, "INT16")
        painter.setPen(muted)
        painter.drawText(QRectF(0, top + row_gap, names_right, row_gap), right, "mA")
        for index, (raw, eng, ma, table_eng) in enumerate(labeled):
            if keep_x[index]:
                painter.setPen(text)
                painter.drawText(QRectF(g.x(raw) - 50, top, 100, row_gap), center, str(raw))
                painter.setPen(muted)
                painter.drawText(QRectF(g.x(raw) - 50, top + row_gap, 100, row_gap), center, fmt4(ma))
            if keep_y[index]:
                painter.setPen(text)
                painter.drawText(QRectF(0, g.y(eng) - axis_px * 0.65, LEFT - 8, row_gap), right, fmt4(table_eng))
        line = None if self.full else caption(self.calc)
        if line:
            # Right under the mA row, bold, centered on the plot (not on the axis labels).
            font.setPixelSize(12)
            font.setWeight(QFont.Weight.Bold)
            painter.setFont(font)
            painter.setPen(text)
            painter.drawText(QRectF(LEFT, g.h - 20, x1 - LEFT, 18), center, line)


def pair(label, value, color=None):
    """ "label value" in rich text: label in bold; a calculated value in `color` and bold."""
    if color is None:
        return f"<b>{label}</b> {value}"
    return f'<b>{label}</b> <b style="color: {color};">{value}</b>'


class ChartWindow(QWidget):
    """Title, large chart and, under a separator, the range line and the calculated value line, all centered. It
    always follows the calculator of the main window. Its own window, as the Rust app: minimize, maximize, behind or
    in front of the main window; the app theme reaches it through the QApplication style sheet."""

    def __init__(self, calc):
        super().__init__()
        self.calc = calc
        # Closing the main window still ends the app while the chart is open.
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.setWindowTitle(WINDOW_TITLE)
        # As chart.rs: 20 px around, 16 px under the title, 8 px between the chart, the line and the two text lines.
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        title = QLabel(TITLE)
        title.setObjectName("chartTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        # 17 px title: a GPUI line of 1.618 x 17 = 28 px.
        title.setMinimumHeight(28)
        layout.addWidget(title)
        body = QVBoxLayout()
        body.setSpacing(8)
        layout.addLayout(body)
        self.chart = ChartWidget(calc, full=True)
        body.addWidget(self.chart, 0, Qt.AlignmentFlag.AlignHCenter)
        separator = QFrame()
        separator.setObjectName("sectionLine")
        separator.setFixedHeight(1)
        body.addWidget(separator)
        # Three groups a tab apart on each line.
        self.summary = [QLabel() for _ in range(3)]
        self.value = [QLabel() for _ in range(3)]
        for labels in (self.summary, self.value):
            row = QHBoxLayout()
            row.setSpacing(32)
            row.addStretch(1)
            for label in labels:
                label.setTextFormat(Qt.TextFormat.RichText)
                row.addWidget(label)
            row.addStretch(1)
            body.addLayout(row)
        layout.addStretch(1)
        self.resize(W + 40, H + 190)
        self.refresh()

    def refresh(self):
        calc = self.calc
        self.chart.update()
        gap = "&nbsp;" * 3
        try:
            low, high, bias, scale = calc.range()
        except ValueError:
            for label in self.summary + self.value:
                label.setText("")
            return
        texts = (
            pair("Faixa:", calc.faixa()),
            pair("mín:", fmt4(low)) + gap + pair("máx:", fmt4(high)),
            pair("BIAS:", fmt4(bias)) + gap + pair("SCALE:", fmt4(scale)),
        )
        raw = calc.int16()
        if raw is None:
            values = ("", "INT16 inválido.", "")
        else:
            red = self.chart.colors["error"]
            values = (
                "<b>Valor Calculado:</b>" + gap + pair("INT16:", raw, red),
                pair("HEX16:", f"0x{raw & 0xFFFF:04x}", red),
                pair("SCADA:", fmt4(scada_value(bias, scale, raw)), red),
            )
        for label, text in zip(self.summary + self.value, texts + values, strict=True):
            label.setText(text)
            label.setVisible(bool(text))
