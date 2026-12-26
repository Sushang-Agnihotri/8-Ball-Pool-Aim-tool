"""Record desktop-engine results for the Android tests, so both apps are proven to agree.

Run ``python tools/make_parity.py`` after changing geometry.py or physics.py, then port the change to Kotlin.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from pool_aim import geometry, physics  # noqa: E402

OUT = ROOT / "android/app/src/test/resources/parity.csv"


def build() -> str:
    rng = random.Random(7)  # noqa: S311 - fixed test data
    lines = []
    for i in range(24):
        spec = [
            i % len(physics.DRILLS),
            rng.uniform(-3.1, 3.1),
            rng.uniform(0.1, 0.8),
            rng.uniform(-1, 1),
            rng.uniform(-1, 1),
        ]
        table = physics.Table(physics.drill(spec[0]))
        table.strike(*spec[1:])
        table.settle()
        result = [f"{b.x:.6f},{b.y:.6f},{int(b.pocketed)}" for b in table.balls]
        lines.append(",".join(["shot", *map(repr, spec), *result]))
    rect = (0.0, 0.0, 1000.0, 500.0)
    for _ in range(40):
        cue, obj, blocker = ((round(rng.uniform(20, 980), 3), round(rng.uniform(20, 480), 3)) for _ in range(3))
        best = geometry.best_pocket(cue, obj, rect, 12.5, obstacles=[blocker]) or (-1, -1.0)
        banks = geometry.bank_to_pocket(obj, (0.0, 0.0), geometry.inset_rect(rect, 12.5))
        end = geometry.bank_segments(cue, (obj[0] - cue[0], obj[1] - cue[1]), rect, 3)[-1][1]
        values = [*cue, *obj, *blocker, *best, len(banks), banks[0][0] if banks else -1.0, *end]
        lines.append(",".join(["aim", *map(repr, values)]))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(), encoding="utf-8", newline="\n")
    print("wrote", OUT.relative_to(ROOT))
