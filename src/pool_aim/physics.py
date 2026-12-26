"""Small pool-table physics engine (pure Python, no Qt).

Units are inches and seconds on a regulation 9 ft table (100 x 50 in playing surface, 2.25 in balls).
Each ball has a velocity ``v`` and a "roll velocity" ``s``: the speed its spin would give it if it rolled
without slipping. Cloth friction pulls the two together, which is what makes draw, follow and stun shots
behave the way they do on a real table. ``w`` is side spin (surface speed), used on cushion contact.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, replace

LENGTH, WIDTH = 100.0, 50.0
RADIUS = 1.125
GRAVITY = 386.1
MU_SLIDE, MU_ROLL = 0.20, 0.012
BALL_RESTITUTION, RAIL_RESTITUTION = 0.95, 0.78
MAX_SPEED = 260.0
DT = 1 / 480
CORNER_CAPTURE, SIDE_CAPTURE, SIDE_OFFSET = 2.7, 2.35, 0.6

POCKETS = [
    (0.0, 0.0),
    (LENGTH / 2, -SIDE_OFFSET),
    (LENGTH, 0.0),
    (0.0, WIDTH),
    (LENGTH / 2, WIDTH + SIDE_OFFSET),
    (LENGTH, WIDTH),
]


@dataclass
class Ball:
    number: int  # 0 is the cue ball
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    sx: float = 0.0
    sy: float = 0.0
    w: float = 0.0
    pocketed: bool = False

    @property
    def moving(self) -> bool:
        return not self.pocketed and (self.vx != 0 or self.vy != 0 or self.sx != 0 or self.sy != 0)


@dataclass
class Event:
    kind: str  # "ball", "rail" or "pocket"
    a: int
    b: int = -1  # other ball number, or pocket index
    speed: float = 0.0


@dataclass
class Table:
    balls: list[Ball] = field(default_factory=list)

    @property
    def cue(self) -> Ball | None:
        return next((b for b in self.balls if b.number == 0), None)

    @property
    def moving(self) -> bool:
        return any(b.moving for b in self.balls)

    def snapshot(self) -> list[Ball]:
        return [replace(b) for b in self.balls]

    def restore(self, balls: list[Ball]) -> None:
        self.balls = [replace(b) for b in balls]

    def strike(self, angle: float, power: float, follow: float = 0.0, side: float = 0.0) -> None:
        """Hit the cue ball. ``power`` 0..1, ``follow`` -1 (draw)..1 (follow), ``side`` -1 (left)..1 (right)."""
        cue = self.cue
        if cue is None or cue.pocketed:
            return
        speed = MAX_SPEED * min(max(power, 0.0), 1.0)
        dx, dy = math.cos(angle), math.sin(angle)
        cue.vx, cue.vy = dx * speed, dy * speed
        roll = min(max(follow, -1.0), 1.0) * speed * 1.1
        cue.sx, cue.sy = dx * roll, dy * roll
        cue.w = min(max(side, -1.0), 1.0) * speed * 0.6

    def step(self, dt: float = DT) -> list[Event]:
        events: list[Event] = []
        active = [b for b in self.balls if not b.pocketed]
        for b in active:
            if b.moving:
                _friction(b, dt)
                b.x += b.vx * dt
                b.y += b.vy * dt
        for i, a in enumerate(active):
            for b in active[i + 1 :]:
                if (a.vx or a.vy or b.vx or b.vy) and abs(a.x - b.x) < 2 * RADIUS and abs(a.y - b.y) < 2 * RADIUS:
                    speed = _collide(a, b)
                    if speed > 0:
                        events.append(Event("ball", a.number, b.number, speed))
        for b in active:
            if not (b.vx or b.vy):
                continue
            pocket = _pocket_at(b.x, b.y)
            if pocket is not None:
                events.append(Event("pocket", b.number, pocket, math.hypot(b.vx, b.vy)))
                b.pocketed = True
                b.vx = b.vy = b.sx = b.sy = b.w = 0.0
                continue
            speed = _cushion(b)
            if speed > 0:
                events.append(Event("rail", b.number, -1, speed))
        return events

    def advance(self, seconds: float) -> list[Event]:
        events: list[Event] = []
        for _ in range(max(1, round(seconds / DT))):
            events.extend(self.step())
        return events

    def settle(self, limit: float = 30.0) -> list[Event]:
        """Run until every ball stops (or ``limit`` seconds of table time have passed)."""
        events: list[Event] = []
        for _ in range(int(limit / DT)):
            if not self.moving:
                break
            events.extend(self.step())
        return events

    def is_free(self, x: float, y: float, ignore: int = -1) -> bool:
        if not (RADIUS <= x <= LENGTH - RADIUS and RADIUS <= y <= WIDTH - RADIUS) or _pocket_at(x, y) is not None:
            return False
        return all(
            b.pocketed or b.number == ignore or math.hypot(b.x - x, b.y - y) >= 2 * RADIUS + 0.01 for b in self.balls
        )

    def respot_cue(self) -> None:
        """Put the cue ball back on the head spot (or the nearest free place)."""
        cue = self.cue
        if cue is None:
            cue = Ball(0, 0, 0)
            self.balls.insert(0, cue)
        for i in range(200):
            x, y = LENGTH / 4 + (i // 20) * 1.5, WIDTH / 2 + (i % 20) * 1.1 * (-1 if i % 2 else 1)
            if self.is_free(x, y, ignore=0):
                cue.x, cue.y = x, y
                break
        cue.pocketed = False
        cue.vx = cue.vy = cue.sx = cue.sy = cue.w = 0.0


def _pocket_at(x: float, y: float) -> int | None:
    for i, (px, py) in enumerate(POCKETS):
        if math.hypot(x - px, y - py) < (SIDE_CAPTURE if i in (1, 4) else CORNER_CAPTURE):
            return i
    return None


def pocket_on_path(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float] | None:
    """The point where a ball rolling from ``a`` to ``b`` drops into a pocket, or None."""
    steps = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) * 4))
    for i in range(steps + 1):
        x, y = a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps
        if _pocket_at(x, y) is not None:
            return x, y
    return None


def _friction(b: Ball, dt: float) -> None:
    slip_x, slip_y = b.vx - b.sx, b.vy - b.sy
    slip = math.hypot(slip_x, slip_y)
    grip = MU_SLIDE * GRAVITY * dt
    if slip > 3.5 * grip:  # sliding: v loses 1 part while s gains 5/2 parts
        ux, uy = slip_x / slip, slip_y / slip
        b.vx -= ux * grip
        b.vy -= uy * grip
        b.sx += ux * grip * 2.5
        b.sy += uy * grip * 2.5
    else:  # rolling
        b.vx, b.vy = (5 * b.vx + 2 * b.sx) / 7, (5 * b.vy + 2 * b.sy) / 7
        speed = math.hypot(b.vx, b.vy)
        loss = MU_ROLL * GRAVITY * dt
        k = 0.0 if speed <= loss else (speed - loss) / speed
        b.vx *= k
        b.vy *= k
        b.sx, b.sy = b.vx, b.vy
    b.w *= max(0.0, 1 - 0.5 * dt)


def _collide(a: Ball, b: Ball) -> float:
    dx, dy = b.x - a.x, b.y - a.y
    d = math.hypot(dx, dy)
    if d >= 2 * RADIUS:
        return 0.0
    if d < 1e-9:
        dx, dy, d = 1.0, 0.0, 1.0
    nx, ny = dx / d, dy / d
    push = (2 * RADIUS - d) / 2
    a.x -= nx * push
    a.y -= ny * push
    b.x += nx * push
    b.y += ny * push
    closing = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny
    if closing <= 0:
        return 0.0
    j = closing * (1 + BALL_RESTITUTION) / 2
    a.vx -= j * nx
    a.vy -= j * ny
    b.vx += j * nx
    b.vy += j * ny
    return closing


def _cushion(b: Ball) -> float:
    hit = 0.0
    if (b.x < RADIUS and b.vx < 0) or (b.x > LENGTH - RADIUS and b.vx > 0):
        hit = abs(b.vx)
        inward = 1 if b.vx < 0 else -1
        b.vx *= -RAIL_RESTITUTION
        b.sx = b.vx * 0.5
        b.vy -= inward * b.w * 0.25
        b.w *= 0.6
    if (b.y < RADIUS and b.vy < 0) or (b.y > WIDTH - RADIUS and b.vy > 0):
        hit = max(hit, abs(b.vy))
        inward = 1 if b.vy < 0 else -1
        b.vy *= -RAIL_RESTITUTION
        b.sy = b.vy * 0.5
        b.vx += inward * b.w * 0.25
        b.w *= 0.6
    b.x = min(max(b.x, RADIUS), LENGTH - RADIUS)
    b.y = min(max(b.y, RADIUS), WIDTH - RADIUS)
    return hit


# ---------------- Layouts -----------------
def rack(numbers: list[int], rows: list[int]) -> list[Ball]:
    """Rack ``numbers`` in rows starting at the foot spot, plus a cue ball on the head spot."""
    balls = [Ball(0, LENGTH / 4, WIDTH / 2)]
    gap = 2 * RADIUS + 0.02
    i = 0
    for r, count in enumerate(rows):
        for k in range(count):
            x = LENGTH * 0.75 + r * gap * math.sqrt(3) / 2
            y = WIDTH / 2 + (k - (count - 1) / 2) * gap
            balls.append(Ball(numbers[i], x, y))
            i += 1
    return balls


def eight_ball() -> list[Ball]:
    return rack([1, 9, 2, 10, 8, 3, 11, 7, 14, 4, 5, 13, 15, 6, 12], [1, 2, 3, 4, 5])


def nine_ball() -> list[Ball]:
    return rack([1, 2, 3, 4, 9, 5, 6, 7, 8], [1, 2, 3, 2, 1])


def scatter(count: int = 7, seed: int | None = None) -> list[Ball]:
    rng = random.Random(seed)  # noqa: S311 - layout shuffling, not security  # nosec B311
    table = Table([Ball(0, LENGTH / 4, WIDTH / 2)])
    number = 1
    for _ in range(5000):
        if number > min(count, 15):
            break
        x, y = rng.uniform(4, LENGTH - 4), rng.uniform(4, WIDTH - 4)
        if all(math.hypot(b.x - x, b.y - y) > 4 for b in table.balls):
            table.balls.append(Ball(number, x, y))
            number += 1
    return table.balls


# name, hint, cue position, object balls
DRILLS: list[tuple[str, str, tuple[float, float], list[tuple[int, float, float]]]] = [
    ("Straight in", "Pot the 1. Stop the cue ball dead with a centre hit.", (50, 25), [(1, 75, 37.5)]),
    ("30 degree cut", "Aim at the ghost ball, not at the ball itself.", (42, 34.5), [(1, 72, 35)]),
    ("Thin cut", "Little contact, more speed.", (80.5, 19), [(1, 84, 42)]),
    ("Long pot", "Smooth stroke. Distance punishes small errors.", (14, 9), [(1, 78, 39)]),
    ("Draw back", "Hit low so the cue ball comes back to you.", (58, 30), [(1, 78, 40)]),
    ("Side pocket", "Side pockets like shallow angles.", (40, 34), [(1, 47, 14)]),
    ("Single bank", "Bank the 1 off the far rail.", (39, 43), [(1, 40, 30), (2, 49, 3)]),
    ("Traffic", "Only one pocket is open. Find it.", (30, 25), [(1, 62, 28), (2, 80, 34), (3, 57, 38), (4, 79, 15.5)]),
]


def drill(index: int) -> list[Ball]:
    _, _, cue, objects = DRILLS[index % len(DRILLS)]
    return [Ball(0, float(cue[0]), float(cue[1]))] + [Ball(n, float(x), float(y)) for n, x, y in objects]
