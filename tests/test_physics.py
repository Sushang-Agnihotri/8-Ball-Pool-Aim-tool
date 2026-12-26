import math

import pytest

from pool_aim import geometry
from pool_aim import physics as ph


def shot(cue, obj, angle, power, follow=0.0):
    t = ph.Table([ph.Ball(0, *cue), ph.Ball(1, *obj)])
    t.strike(angle, power, follow)
    return t


def run_until_contact(t):
    for _ in range(5000):
        if any(e.kind == "ball" for e in t.step()):
            return
    raise AssertionError("no contact")


def test_stun_shot_leaves_along_the_tangent_line():
    t = shot((40, 25), (44, 26.2), 0, 0.5)
    run_until_contact(t)
    cue, obj = t.balls
    cosine = (cue.vx * obj.vx + cue.vy * obj.vy) / (math.hypot(cue.vx, cue.vy) * math.hypot(obj.vx, obj.vy))
    assert abs(math.degrees(math.acos(cosine)) - 90) < 6


def test_follow_goes_forward_and_draw_comes_back():
    ends = {}
    for follow in (-1.0, 1.0):
        t = shot((40, 25), (50, 25), 0, 0.3, follow)
        run_until_contact(t)
        x = t.cue.x
        t.advance(0.6)
        ends[follow] = t.cue.x - x
    assert ends[-1.0] < -1 and ends[1.0] > 1


def test_collision_conserves_momentum():
    a, b = ph.Ball(0, 10, 10, vx=100), ph.Ball(1, 12, 10.5)
    ph._collide(a, b)
    assert a.vx + b.vx == pytest.approx(100) and a.vy + b.vy == pytest.approx(0)


def test_straight_in_drill_pots_the_ball():
    t = ph.Table(ph.drill(0))
    cue, obj = t.balls
    t.strike(math.atan2(obj.y - cue.y, obj.x - cue.x), 0.45)
    events = t.settle()
    assert obj.pocketed and any(e.kind == "pocket" and e.a == 1 and e.b == 5 for e in events)


@pytest.mark.parametrize("angle", [0.0, 0.03, -0.02])
def test_break_settles_with_everything_on_the_table(angle):
    t = ph.Table(ph.eight_ball())
    t.strike(angle, 1.0)
    t.settle()
    assert not t.moving
    live = [b for b in t.balls if not b.pocketed]
    for i, b in enumerate(live):
        assert ph.RADIUS - 1e-6 <= b.x <= ph.LENGTH - ph.RADIUS + 1e-6
        assert ph.RADIUS - 1e-6 <= b.y <= ph.WIDTH - ph.RADIUS + 1e-6
        assert all(math.hypot(b.x - c.x, b.y - c.y) > 2 * ph.RADIUS - 0.05 for c in live[i + 1 :])


def test_layouts():
    assert len(ph.eight_ball()) == 16 and len({b.number for b in ph.eight_ball()}) == 16
    assert len(ph.nine_ball()) == 10
    assert len(ph.scatter(7, seed=1)) == 8
    for i in range(len(ph.DRILLS)):
        t = ph.Table(ph.drill(i))
        assert all(t.is_free(b.x, b.y, ignore=b.number) for b in t.balls)


def test_respot_and_snapshot():
    t = ph.Table(ph.eight_ball())
    saved = t.snapshot()
    t.strike(0, 0.8)
    t.settle()
    t.restore(saved)
    assert t.balls == saved
    t.cue.pocketed = True
    t.respot_cue()
    assert not t.cue.pocketed and t.is_free(t.cue.x, t.cue.y, ignore=0)


def test_side_spin_changes_the_rebound():
    ends = []
    for side in (-1.0, 0.0, 1.0):
        t = ph.Table([ph.Ball(0, 90, 25)])
        t.strike(0, 0.3, side=side)
        t.advance(0.4)
        ends.append(t.cue.y)
    assert ends[1] == pytest.approx(25) and ends[0] < 25 < ends[2]  # right side goes right


def open_pockets(index):
    """Pocket number -> cut angle for every direct shot that no ball blocks."""
    cue, obj, *others = [(b.x, b.y) for b in ph.drill(index)]
    found = {}
    for number, pocket in enumerate(ph.POCKETS, 1):
        ghost = geometry.ghost_ball(obj, pocket, ph.RADIUS)
        cut = geometry.cut_angle(cue, obj, pocket, ph.RADIUS)
        if cut < 78 and not any(
            geometry.path_blocked(a, b, others, ph.RADIUS) for a, b in ((cue, ghost), (obj, pocket))
        ):
            found[number] = cut
    return found


def test_drills_match_their_description():
    assert min(open_pockets(0).values()) < 3  # straight in
    assert 25 < min(open_pockets(1).values()) < 35  # 30 degree cut
    assert 55 < min(open_pockets(2).values()) < 65  # thin cut
    assert min(open_pockets(6).values()) > 60  # no easy direct pot in the bank drill
    assert len(open_pockets(7)) == 1  # traffic: one open pocket


def test_bank_drill_can_be_banked():
    table = ph.Table(ph.drill(6))
    target = table.balls[1]
    table.strike(math.atan2(target.y - table.cue.y, target.x - table.cue.x) - 0.004, 0.4)
    events = table.settle()
    before = events[: next(i for i, e in enumerate(events) if e.kind == "pocket" and e.a == 1)]
    assert sum(e.kind == "rail" and e.a == 1 for e in before) == 1


def test_pocket_on_path():
    assert ph.pocket_on_path((72, 35), (98.875, 48.6)) is not None  # rolls into the corner jaws
    assert ph.pocket_on_path((72, 35), (98.875, 25)) is None  # reaches the rail
