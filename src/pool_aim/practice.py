"""Offline practice table: a self-contained pool simulator with aiming guides. No other game needed."""

from __future__ import annotations

import math

from PyQt5 import QtCore, QtGui, QtWidgets

from . import geometry, physics
from .physics import LENGTH, RADIUS, WIDTH

BALL_COLOURS = {
    0: "#f6f3e8",
    1: "#f2b90f",
    2: "#1c4fb8",
    3: "#cf2a27",
    4: "#5b2a86",
    5: "#e8701a",
    6: "#12724a",
    7: "#7c1d22",
    8: "#17171b",
}
GUIDE_NAMES = ["off", "short", "full"]
HELP = (
    "Move: aim    Drag back + release: shoot    Wheel: power + Space: shoot    ←/→: fine aim    "
    "Click cue ball icon: spin\n"
    "R: 8-ball    9: 9-ball    N: random    D: next drill    G: guides    U: undo shot    F1: this help    Esc: close"
)


def draw_table(p: QtGui.QPainter, r: QtCore.QRectF) -> None:
    """Paint a table whose playing surface is ``r``."""
    unit = r.width() / LENGTH
    p.setPen(QtCore.Qt.NoPen)
    frame = r.adjusted(-6.2 * unit, -6.2 * unit, 6.2 * unit, 6.2 * unit)
    wood = QtGui.QLinearGradient(frame.topLeft(), frame.bottomLeft())
    for stop, colour in ((0, "#6b3d1f"), (0.5, "#4a2812"), (1, "#5a3218")):
        wood.setColorAt(stop, QtGui.QColor(colour))
    p.setBrush(wood)
    p.drawRoundedRect(frame, 4 * unit, 4 * unit)
    p.setBrush(QtGui.QColor("#0b5a49"))
    p.drawRect(r.adjusted(-2 * unit, -2 * unit, 2 * unit, 2 * unit))
    felt = QtGui.QRadialGradient(r.center(), r.width() * 0.62)
    felt.setColorAt(0, QtGui.QColor("#1a8f74"))
    felt.setColorAt(1, QtGui.QColor("#0d6552"))
    p.setBrush(felt)
    p.drawRect(r)
    p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 40), max(1.0, 0.15 * unit)))
    head = r.left() + r.width() / 4
    p.drawLine(QtCore.QPointF(head, r.top()), QtCore.QPointF(head, r.bottom()))
    p.setPen(QtCore.Qt.NoPen)
    p.setBrush(QtGui.QColor("#e9dcb8"))
    for i in (1, 2, 3, 5, 6, 7):
        for y in (-4.2, WIDTH + 4.2):
            p.drawEllipse(QtCore.QPointF(r.left() + i * 12.5 * unit, r.top() + y * unit), 0.4 * unit, 0.4 * unit)
    for i in (1, 2, 3):
        for x in (-4.2, LENGTH + 4.2):
            p.drawEllipse(QtCore.QPointF(r.left() + x * unit, r.top() + i * 12.5 * unit), 0.4 * unit, 0.4 * unit)
    p.setBrush(QtGui.QColor("#050507"))
    for i, (x, y) in enumerate(physics.POCKETS):
        out = -0.6 if i < 3 else 0.6
        c = QtCore.QPointF(r.left() + x * unit, r.top() + (y + out) * unit)
        p.drawEllipse(c, 2.5 * unit, 2.5 * unit)


def draw_ball(p: QtGui.QPainter, c: QtCore.QPointF, radius: float, number: int) -> None:
    p.setPen(QtCore.Qt.NoPen)
    p.setBrush(QtGui.QColor(0, 0, 0, 80))
    p.drawEllipse(c + QtCore.QPointF(radius * 0.22, radius * 0.3), radius, radius)
    base = QtGui.QColor(BALL_COLOURS[number if number <= 8 else number - 8])
    p.setBrush(QtGui.QColor(BALL_COLOURS[0]) if number > 8 else base)
    p.drawEllipse(c, radius, radius)
    if number > 8:
        ball = QtGui.QPainterPath()
        ball.addEllipse(c, radius, radius)
        stripe = QtGui.QPainterPath()
        stripe.addRect(c.x() - radius, c.y() - radius * 0.55, radius * 2, radius * 1.1)
        p.setBrush(base)
        p.drawPath(ball.intersected(stripe))
    if number:
        p.setBrush(QtGui.QColor(BALL_COLOURS[0]))
        p.drawEllipse(c, radius * 0.48, radius * 0.48)
        font = QtGui.QFont("Arial")
        font.setBold(True)
        font.setPixelSize(max(5, int(radius * 0.72)))
        p.setFont(font)
        p.setPen(QtGui.QColor("#15151a"))
        p.drawText(
            QtCore.QRectF(c.x() - radius, c.y() - radius, 2 * radius, 2 * radius), QtCore.Qt.AlignCenter, str(number)
        )
        p.setPen(QtCore.Qt.NoPen)
    shine = QtGui.QRadialGradient(c - QtCore.QPointF(radius * 0.35, radius * 0.4), radius * 0.6)
    shine.setColorAt(0, QtGui.QColor(255, 255, 255, 190))
    shine.setColorAt(1, QtGui.QColor(255, 255, 255, 0))
    p.setBrush(shine)
    p.drawEllipse(c, radius, radius)


class PracticeWindow(QtWidgets.QWidget):
    closed = QtCore.pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent, QtCore.Qt.Window)
        self.setWindowTitle("Pool Aim: practice table")
        self.setMinimumSize(720, 460)
        self.resize(1120, 690)
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.StrongFocus)
        self.table = physics.Table()
        self.guides = 2
        self.power = 0.45
        self.follow = 0.0
        self.side = 0.0
        self.angle = 0.0
        self.shots = self.pots = self.streak = self.best_streak = 0
        self.message = ""
        self.show_help = True
        self.drill_index = -1
        self._undo: list[physics.Ball] | None = None
        self._pull_from: QtCore.QPointF | None = None
        self._placing = False
        self._shot_potted = False
        self._scratch = False
        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._clock = QtCore.QElapsedTimer()
        self.new_layout(physics.eight_ball(), "8-ball rack")

    # ---------------- Layouts -----------------
    def new_layout(self, balls: list[physics.Ball], message: str, drill: int = -1):
        if self._timer.isActive():  # a shot is still rolling: play it out so that it counts
            self._timer.stop()
            self._handle(self.table.settle())
            self._finish_shot()
        self.table = physics.Table(balls)
        self.drill_index = drill
        self._undo = None
        self._placing = self._scratch = False
        self._timer.stop()
        self.message = message
        cue = self.table.cue
        other = next((b for b in balls if b.number), None)
        if other is not None:
            self.angle = math.atan2(other.y - cue.y, other.x - cue.x)
        self.update()

    def next_drill(self):
        i = (self.drill_index + 1) % len(physics.DRILLS)
        name, hint, *_ = physics.DRILLS[i]
        self.new_layout(physics.drill(i), f"Drill {i + 1}/{len(physics.DRILLS)}: {name}. {hint}", i)

    # ---------------- Shot -----------------
    def shoot(self):
        if self.table.moving or self._placing or self.power < 0.02:
            return
        self._undo = self.table.snapshot()
        self._shot_potted = self._scratch = False
        self.shots += 1
        self.message = ""
        self.table.strike(self.angle, self.power, self.follow, self.side)
        self._clock.start()
        self._timer.start()

    def _tick(self):
        elapsed = min(self._clock.restart() / 1000, 0.05)
        self._handle(self.table.advance(elapsed))
        if not self.table.moving:
            self._timer.stop()
            self._finish_shot()
        self.update()

    def _handle(self, events: list[physics.Event]):
        for e in events:
            if e.kind == "pocket" and e.a == 0:
                self._scratch = True
            elif e.kind == "pocket":
                self.pots += 1
                self._shot_potted = True

    def _finish_shot(self):
        good = self._shot_potted and not self._scratch
        self.streak = self.streak + 1 if good else 0
        self.best_streak = max(self.best_streak, self.streak)
        if self._scratch:
            self.table.respot_cue()
            self._placing = True
            self.message = "Cue ball potted. Move the mouse and click to place it."
        elif not any(b.number and not b.pocketed for b in self.table.balls):
            self.message = "Table cleared! D: next drill, R: new rack."
        elif self.drill_index >= 0:
            target = next(b for b in self.table.balls if b.number == 1)
            self.message = "Drill done. Press D for the next one." if target.pocketed else "Missed. Press U to retry."

    def undo(self):
        if self._undo is not None and not self.table.moving:
            self.table.restore(self._undo)
            self._placing = False
            self.message = "Shot taken back"
            self.update()

    # ---------------- View maths -----------------
    def view_rect(self) -> QtCore.QRectF:
        area = QtCore.QRectF(self.rect()).adjusted(20, 56, -20, -110)
        unit = max(1.0, min(area.width() / (LENGTH + 13), area.height() / (WIDTH + 13)))
        w, h = LENGTH * unit, WIDTH * unit
        return QtCore.QRectF(area.center().x() - w / 2, area.center().y() - h / 2, w, h)

    def to_view(self, x: float, y: float) -> QtCore.QPointF:
        r = self.view_rect()
        return QtCore.QPointF(r.left() + x * r.width() / LENGTH, r.top() + y * r.width() / LENGTH)

    def to_table(self, p: QtCore.QPointF) -> tuple[float, float]:
        r = self.view_rect()
        return ((p.x() - r.left()) * LENGTH / r.width(), (p.y() - r.top()) * LENGTH / r.width())

    def _spin_centre(self) -> QtCore.QPointF:
        return QtCore.QPointF(66, self.height() - 54)

    # ---------------- Input -----------------
    def mouseMoveEvent(self, e):
        pos = QtCore.QPointF(e.pos())
        cue = self.table.cue
        if self._placing:
            x, y = self.to_table(pos)
            x = min(max(x, RADIUS), LENGTH - RADIUS)
            y = min(max(y, RADIUS), WIDTH - RADIUS)
            if self.table.is_free(x, y, ignore=0):
                cue.x, cue.y = x, y
        elif self._pull_from is not None:
            d = pos - self._pull_from
            back = -(d.x() * math.cos(self.angle) + d.y() * math.sin(self.angle))
            self.power = min(max(back / 220, 0.0), 1.0)
        elif not self.table.moving and self.view_rect().adjusted(-40, -40, 40, 40).contains(pos):
            x, y = self.to_table(pos)
            if math.hypot(x - cue.x, y - cue.y) > RADIUS:
                self.angle = math.atan2(y - cue.y, x - cue.x)
        self.update()

    def mousePressEvent(self, e):
        pos = QtCore.QPointF(e.pos())
        if e.button() == QtCore.Qt.RightButton:
            self._pull_from = None
            self.power = 0.45
        elif e.button() == QtCore.Qt.LeftButton:
            d = pos - self._spin_centre()
            if math.hypot(d.x(), d.y()) <= 38:
                self.side, self.follow = self._clamp_spin(d.x() / 34, -d.y() / 34)
            elif self._placing:
                self._placing = False
                self.message = ""
            elif not self.table.moving:
                self._pull_from = pos
                self.power = 0.0
        self.update()

    @staticmethod
    def _clamp_spin(side: float, follow: float) -> tuple[float, float]:
        size = math.hypot(side, follow)
        if size < 0.12:
            return 0.0, 0.0
        return (side / size, follow / size) if size > 1 else (side, follow)

    def mouseReleaseEvent(self, e):
        if e.button() == QtCore.Qt.LeftButton and self._pull_from is not None:
            self._pull_from = None
            if self.power >= 0.02:
                self.shoot()
            else:
                self.power = 0.45
            self.update()

    def wheelEvent(self, e):
        self.power = min(max(self.power + e.angleDelta().y() / 2400, 0.02), 1.0)
        self.update()

    def keyPressEvent(self, e):
        fine = math.radians(0.05 if e.modifiers() & QtCore.Qt.ShiftModifier else 0.25)
        actions = {
            QtCore.Qt.Key_Space: self.shoot,
            QtCore.Qt.Key_Left: lambda: setattr(self, "angle", self.angle - fine),
            QtCore.Qt.Key_Right: lambda: setattr(self, "angle", self.angle + fine),
            QtCore.Qt.Key_R: lambda: self.new_layout(physics.eight_ball(), "8-ball rack"),
            QtCore.Qt.Key_9: lambda: self.new_layout(physics.nine_ball(), "9-ball rack"),
            QtCore.Qt.Key_N: lambda: self.new_layout(physics.scatter(), "Random layout"),
            QtCore.Qt.Key_D: self.next_drill,
            QtCore.Qt.Key_U: self.undo,
            QtCore.Qt.Key_G: self._cycle_guides,
            QtCore.Qt.Key_F1: lambda: setattr(self, "show_help", not self.show_help),
            QtCore.Qt.Key_Escape: self.close,
        }
        action = actions.get(e.key())
        if action is None:
            super().keyPressEvent(e)
            return
        action()
        self.update()

    def _cycle_guides(self):
        self.guides = (self.guides + 1) % 3
        self.message = f"Guides: {GUIDE_NAMES[self.guides]}"

    def closeEvent(self, e):
        self._timer.stop()
        self.closed.emit()
        super().closeEvent(e)

    # ---------------- Painting -----------------
    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        p.fillRect(self.rect(), QtGui.QColor("#12151d"))
        r = self.view_rect()
        draw_table(p, r)
        ball_r = RADIUS * r.width() / LENGTH
        idle = not self.table.moving and not self._placing
        if idle and self.guides:
            self._paint_guides(p, ball_r)
        for b in self.table.balls:
            if not b.pocketed:
                draw_ball(p, self.to_view(b.x, b.y), ball_r, b.number)
        if idle:
            self._paint_cue(p, ball_r)
        self._paint_status(p)

    def _paint_guides(self, p: QtGui.QPainter, ball_r: float):
        cue = self.table.cue
        aim = (math.cos(self.angle), math.sin(self.angle))
        others = [b for b in self.table.balls if b.number and not b.pocketed]
        hit = geometry.first_contact((cue.x, cue.y), aim, [(b.x, b.y) for b in others], RADIUS)
        rect = geometry.inset_rect((0, 0, LENGTH, WIDTH), RADIUS)
        rails = geometry.bank_segments((cue.x, cue.y), aim, rect, 2)
        white = QtGui.QPen(QtGui.QColor(255, 255, 255, 210), 2)
        soft = QtGui.QPen(QtGui.QColor(255, 255, 255, 130), 1.6, QtCore.Qt.DashLine)
        p.setBrush(QtCore.Qt.NoBrush)
        if hit is None or (rails and geometry.dist(*rails[0]) < hit[2]):
            for i, (a, b) in enumerate(rails[: self.guides]):
                p.setPen(soft if i else white)
                p.drawLine(self.to_view(*a), self.to_view(*b))
            return
        index, ghost, _ = hit
        target = others[index]
        p.setPen(white)
        p.drawLine(self.to_view(cue.x, cue.y), self.to_view(*ghost))
        p.drawEllipse(self.to_view(*ghost), ball_r, ball_r)
        line = (target.x - ghost[0], target.y - ghost[1])
        after = geometry.cue_after_contact(aim, line, self.follow)
        if self.guides == 1:
            n = geometry.unit((0, 0), line)
            p.drawLine(self.to_view(target.x, target.y), self.to_view(target.x + n[0] * 8, target.y + n[1] * 8))
            return
        p.setPen(QtGui.QPen(QtGui.QColor("#ffd34d"), 2.2))
        for i, (a, b) in enumerate(geometry.bank_segments((target.x, target.y), line, rect, 2)):
            if i:
                p.setPen(QtGui.QPen(QtGui.QColor(255, 211, 77, 120), 1.6, QtCore.Qt.DashLine))
            drop = physics.pocket_on_path(a, b)
            p.drawLine(self.to_view(*a), self.to_view(*(drop or b)))
            if drop:
                break
        if math.hypot(*after) > 0.05:
            n = geometry.unit((0, 0), after)
            reach = 6 + 16 * math.hypot(*after)
            p.setPen(soft)
            end = geometry.clamp_to_rect((ghost[0] + n[0] * reach, ghost[1] + n[1] * reach), rect)
            p.drawLine(self.to_view(*ghost), self.to_view(*end))

    def _paint_cue(self, p: QtGui.QPainter, ball_r: float):
        cue = self.to_view(self.table.cue.x, self.table.cue.y)
        dx, dy = math.cos(self.angle), math.sin(self.angle)
        gap = ball_r * (1.5 + 8 * self.power)
        start = QtCore.QPointF(cue.x() - dx * gap, cue.y() - dy * gap)
        end = QtCore.QPointF(start.x() - dx * ball_r * 34, start.y() - dy * ball_r * 34)
        for colour, width in (("#2b1609", 0.62), ("#d9a766", 0.42)):
            p.setPen(QtGui.QPen(QtGui.QColor(colour), ball_r * width, cap=QtCore.Qt.RoundCap))
            p.drawLine(start, end)
        p.setPen(QtGui.QPen(QtGui.QColor("#4f8fd0"), ball_r * 0.42))
        p.drawLine(start, QtCore.QPointF(start.x() - dx * ball_r * 0.3, start.y() - dy * ball_r * 0.3))

    def _paint_status(self, p: QtGui.QPainter):
        font = QtGui.QFont(self.font())
        font.setPointSizeF(10.5)
        p.setFont(font)
        p.setPen(QtGui.QColor("#e8eaf0"))
        rate = f"{100 * self.pots / self.shots:.0f}%" if self.shots else "-"
        stats = (
            f"Shots {self.shots}    Potted {self.pots} ({rate})    Streak {self.streak}    Best {self.best_streak}"
            f"    Guides {GUIDE_NAMES[self.guides]}"
        )
        p.drawText(QtCore.QRectF(24, 10, self.width() - 48, 24), QtCore.Qt.AlignVCenter, stats)
        p.setPen(QtGui.QColor("#ffd34d"))
        p.drawText(QtCore.QRectF(24, 32, self.width() - 48, 22), QtCore.Qt.AlignVCenter, self.message)

        # Spin selector
        c = self._spin_centre()
        p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0, 120), 1))
        p.setBrush(QtGui.QColor(BALL_COLOURS[0]))
        p.drawEllipse(c, 34, 34)
        p.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0, 50), 1))
        p.drawLine(c - QtCore.QPointF(30, 0), c + QtCore.QPointF(30, 0))
        p.drawLine(c - QtCore.QPointF(0, 30), c + QtCore.QPointF(0, 30))
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QColor("#d0302c"))
        p.drawEllipse(c + QtCore.QPointF(self.side * 27, -self.follow * 27), 6, 6)

        # Power bar
        bar = QtCore.QRectF(120, self.height() - 40, max(160, self.width() * 0.3), 12)
        p.setBrush(QtGui.QColor(255, 255, 255, 30))
        p.drawRoundedRect(bar, 6, 6)
        grad = QtGui.QLinearGradient(bar.topLeft(), bar.topRight())
        for stop, colour in ((0, "#4cd964"), (0.6, "#ffc107"), (1, "#ff3b30")):
            grad.setColorAt(stop, QtGui.QColor(colour))
        p.setBrush(grad)
        p.drawRoundedRect(QtCore.QRectF(bar.left(), bar.top(), bar.width() * self.power, bar.height()), 6, 6)
        p.setPen(QtGui.QColor("#a9afbf"))
        p.drawText(QtCore.QPointF(bar.left(), bar.top() - 8), f"Power {self.power * 100:.0f}%")
        if self.show_help:
            font.setPointSizeF(8.5)
            p.setFont(font)
            left = bar.right() + 24
            box = QtCore.QRectF(left, self.height() - 92, self.width() - left - 16, 84)
            p.drawText(box, QtCore.Qt.AlignVCenter | QtCore.Qt.TextWordWrap, HELP)
