import math

import pytest

QtWidgets = pytest.importorskip("PyQt5.QtWidgets")
from PyQt5 import QtCore, QtGui, QtTest  # noqa: E402

from pool_aim import legal, physics, profiles  # noqa: E402


@pytest.fixture(autouse=True)
def _config(monkeypatch, tmp_path):
    monkeypatch.setenv("POOL_AIM_CONFIG", str(tmp_path / "config.json"))


@pytest.fixture
def overlay(qapp):
    from pool_aim.app import Overlay

    w = Overlay(animate=False)
    w.resize(1200, 800)
    yield w
    w.close()


def click(w, x, y, button=QtCore.Qt.LeftButton):
    QtTest.QTest.mouseClick(w, button, pos=QtCore.QPoint(int(x), int(y)))


def test_blockers_undo_redo(overlay):
    click(overlay, 600, 400, QtCore.Qt.RightButton)
    assert len(overlay.blockers) == 1
    overlay.undo()
    assert overlay.blockers == []
    overlay.redo()
    assert len(overlay.blockers) == 1
    click(overlay, 600, 400, QtCore.Qt.RightButton)
    assert overlay.blockers == []


def test_escape_puts_a_carried_ball_back(overlay):
    start = QtCore.QPointF(overlay.p1)
    click(overlay, start.x(), start.y())
    assert overlay.carrying == "p1"
    overlay.p1 = QtCore.QPointF(500, 300)
    QtTest.QTest.keyClick(overlay, QtCore.Qt.Key_Escape)
    assert overlay.carrying is None and overlay.p1 == start


def test_profiles_roundtrip(overlay):
    overlay.flags["solver"] = True
    overlay.follow = 0.5
    overlay.toggle_blocker(QtCore.QPointF(500, 400))
    overlay.profile_box.setEditText("Living room")
    overlay.save_profile()
    assert profiles.names() == ["Living room"]
    overlay.reset_all()
    overlay.flags["solver"] = False
    overlay.use_profile()
    assert overlay.flags["solver"] and overlay.follow == 0.5 and len(overlay.blockers) == 1
    overlay.grab()
    overlay.delete_profile()
    assert profiles.names() == []


@pytest.mark.parametrize("name", ["", "../evil", "a/b", "C:\\x", "con", "x" * 41, ".hidden", "a\n"])
def test_profile_names_cannot_escape_the_folder(name):
    if name == "a\n":
        assert profiles.clean_name(name) == "a"
        return
    assert profiles.clean_name(name) is None
    with pytest.raises(ValueError):
        profiles.save(name, {})


def test_click_through_can_always_be_left(overlay):
    overlay.show()
    overlay.enter_click_through()
    assert overlay.windowFlags() & QtCore.Qt.WindowTransparentForInput and overlay._pill.isVisible()
    overlay._pill.click()
    assert not overlay.windowFlags() & QtCore.Qt.WindowTransparentForInput
    assert overlay._pill is None and overlay.menu_button.isVisible()


def test_every_flag_combination_paints(overlay):
    overlay.p1, overlay.p2 = QtCore.QPointF(300, 600), QtCore.QPointF(700, 400)
    for name in overlay.flags:
        overlay.set_flag(name, not overlay.flags[name])
        assert not overlay.grab().isNull()


def test_notice_needs_both_boxes_and_is_remembered(qapp):
    assert not legal.accepted()
    d = legal.NoticeDialog()
    assert not d.accept_button.isEnabled()
    d.fair.setChecked(True)
    assert not d.accept_button.isEnabled()
    d.risk.setChecked(True)
    assert d.accept_button.isEnabled()
    legal.record_acceptance()
    assert legal.accepted()
    legal.consent_path().write_text('{"notice_version": 0}')
    assert not legal.accepted()


def test_practice_shot_undo_and_drill(qapp):
    from pool_aim.practice import PracticeWindow

    w = PracticeWindow()
    w.next_drill()
    w.guides = 2
    assert not w.grab().isNull()
    before = w.table.snapshot()
    w.power = 0.45
    w.shoot()
    w._timer.stop()
    w._handle(w.table.settle())
    w._finish_shot()
    assert (w.shots, w.pots, w.streak) == (1, 1, 1)
    w.undo()
    assert w.table.balls == before
    w._scratch = True
    w._finish_shot()
    assert w._placing and w.streak == 0
    x, y = w.to_table(w.to_view(20, 20))
    assert math.isclose(x, 20) and math.isclose(y, 20)
    for balls in (physics.eight_ball(), physics.nine_ball(), physics.scatter(9, 3)):
        w.new_layout(balls, "")
        assert not w.grab().isNull()
    w.close()


def test_practice_returns_to_overlay(overlay):
    overlay.show()
    overlay.open_practice()
    assert not overlay.isVisible() and overlay.practice.isVisible()
    overlay.practice.close()
    assert overlay.isVisible()


def test_theme_swatches_have_valid_styles(overlay):
    swatch = next(b for b in overlay.panel.findChildren(QtWidgets.QPushButton) if b.toolTip() == "Neon Green")
    assert "}}" not in swatch.styleSheet()
    overlay.panel.show()
    colour = QtGui.QColor(swatch.grab().toImage().pixel(12, 12))
    assert colour.green() > 200 and colour.blue() < 90


def test_switching_layout_mid_shot_still_counts_the_shot(qapp):
    from pool_aim.practice import PracticeWindow

    window = PracticeWindow()
    window.new_layout(physics.drill(0), "straight in", 0)
    window.power = 0.45
    window.shoot()
    assert window.table.moving
    window.next_drill()
    assert (window.shots, window.pots) == (1, 1)
    assert not window.table.moving and window.drill_index == 1
    window.close()
