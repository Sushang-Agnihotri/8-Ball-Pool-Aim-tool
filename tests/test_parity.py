"""The Android tests replay results recorded from this engine. Fail when that recording is out of date."""

import importlib.util
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parent.parent / "tools/make_parity.py"


def test_recording_is_up_to_date():
    spec = importlib.util.spec_from_file_location("make_parity", TOOL)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    recorded = tool.OUT.read_text(encoding="utf-8").splitlines()
    fresh = tool.build().splitlines()
    assert len(recorded) == len(fresh)
    for old, new in zip(recorded, fresh):
        kind, *values = new.split(",")
        assert old.split(",")[0] == kind
        assert [float(v) for v in old.split(",")[1:]] == pytest.approx([float(v) for v in values], abs=1e-3)
