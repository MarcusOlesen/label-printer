"""The user's settings, kept between runs in a small JSON file (see
``system.data_dir``). A missing or damaged file just means the defaults."""

import json
from pathlib import Path

from .layouts import DEFAULT_LAYOUT, LAYOUTS
from .system import data_dir

DEFAULTS = {
    # The layout chosen last, used again next time
    "default_layout": DEFAULT_LAYOUT,
    # One label per piece (STK) instead of one per row
    "per_stk": False,
    # A dashed line across the middle of each page
    "cut_line": False,
    # "dark", "light" or "system": as the computer is set
    "appearance": "system",
}
ALLOWED_VALUES = {"default_layout": set(LAYOUTS), "appearance": {"system", "dark", "light"}}


def settings_path() -> Path:
    return data_dir() / "settings.json"


def is_allowed(key: str, value) -> bool:
    return (
        key in DEFAULTS
        and isinstance(value, type(DEFAULTS[key]))
        and value in ALLOWED_VALUES.get(key, {value})
    )


def load_settings() -> dict:
    try:
        saved = json.loads(settings_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    saved = saved if isinstance(saved, dict) else {}
    return DEFAULTS | {key: value for key, value in saved.items() if is_allowed(key, value)}


def save_settings(settings: dict) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2), encoding="utf-8")


def default_layout() -> str:
    return load_settings()["default_layout"]
