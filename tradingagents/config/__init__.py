"""Version-controlled, per-market/per-sector configuration, loaded from the package.

The files in this package are data, not code. They are read through
``importlib.resources`` so an installed wheel and a source checkout see the same
values, and so no reader depends on the process working directory. Production code
never keys on a company, ticker or product: ``market_rules`` and ``sector_rules``
merge an explicit key over a neutral ``default`` and fall back cleanly when the
key is unknown.

Only genuine runtime overrides belong in ``default_config._ENV_OVERRIDES``;
everything else is edited here and shipped as package data.
"""

from __future__ import annotations

import copy
import json
from importlib import resources

CONFIG_FILES = ("controls", "markets", "sectors")

_REQUIRED_KEYS = {
    "controls": (
        "consensus", "conflicts", "price", "status", "renderer", "units",
    ),
    "markets": ("default", "markets"),
    "sectors": ("default", "sectors"),
}


def load(name: str) -> dict:
    """One packaged config file as a dict; raises when a required file is missing."""
    if name not in CONFIG_FILES:
        raise KeyError(f"unknown config file {name!r}; expected one of {CONFIG_FILES}")
    resource = resources.files(__package__).joinpath(f"{name}.json")
    data = json.loads(resource.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"config {name}.json must contain a JSON object")
    return data


def load_all() -> dict[str, dict]:
    """Every packaged config, keyed by name (used by the clean-install test)."""
    return {name: load(name) for name in CONFIG_FILES}


def validate_all() -> list[str]:
    """Structural check: every required key is present in every packaged file."""
    problems: list[str] = []
    for name, keys in _REQUIRED_KEYS.items():
        data = load(name)
        for key in keys:
            if key not in data:
                problems.append(f"{name}.json is missing required key {key!r}")
    return problems


def controls() -> dict:
    """A fresh copy of the universal validation controls."""
    return copy.deepcopy(load("controls"))


def _merge_rules(name: str, section: str, key: str) -> dict:
    """``default`` merged with an optional market/sector entry, or default alone."""
    data = load(name)
    merged = copy.deepcopy(data.get("default") or {})
    entries = data.get(section) or {}
    override = entries.get(str(key or "").strip().lower())
    if isinstance(override, dict):
        merged.update(copy.deepcopy(override))
    merged["_key"] = str(key or "default")
    return merged


def market_rules(market: str = "") -> dict:
    """Rules for a generic market/exchange key, with a neutral default."""
    return _merge_rules("markets", "markets", market)


def sector_rules(sector: str = "") -> dict:
    """Rules for a generic sector key, with a neutral default."""
    return _merge_rules("sectors", "sectors", sector)


__all__ = [
    "CONFIG_FILES",
    "controls",
    "load",
    "load_all",
    "market_rules",
    "sector_rules",
    "validate_all",
]
