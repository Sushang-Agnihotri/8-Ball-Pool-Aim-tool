"""Named table profiles (one JSON file each, next to the main config)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import config

MAX_PROFILES = 50
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,39}")
_RESERVED = {"con", "prn", "aux", "nul", *(f"{p}{i}" for p in ("com", "lpt") for i in range(1, 10))}


def folder() -> Path:
    return config.default_config_path().with_name("profiles")


def clean_name(name: str) -> str | None:
    """Return a safe file name, or ``None`` when ``name`` cannot be used (this also blocks path tricks)."""
    name = name.strip()
    return name if _NAME.fullmatch(name) and name.lower() not in _RESERVED else None


def names() -> list[str]:
    try:
        found = [p.stem for p in folder().glob("*.json") if clean_name(p.stem)]
    except OSError:
        return []
    return sorted(found, key=str.lower)[:MAX_PROFILES]


def _path(name: str) -> Path:
    safe = clean_name(name)
    if safe is None:
        raise ValueError("Use letters, digits, spaces, - or _ (40 characters at most)")
    return folder() / f"{safe}.json"


def save(name: str, cfg: dict[str, Any]) -> None:
    path = _path(name)
    if not path.exists() and len(names()) >= MAX_PROFILES:
        raise ValueError(f"No more than {MAX_PROFILES} profiles")
    config.save(cfg, path)


def load(name: str) -> dict[str, Any]:
    return config.load(_path(name))


def delete(name: str) -> None:
    _path(name).unlink(missing_ok=True)
