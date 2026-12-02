"""Typed money and market data: a unit or a field collision is a hard error.

Prose is allowed to describe a number, but it is not allowed to change what the
number *is*. Every published monetary value is normalised to a base unit before
it is compared, and per-share values may only be divided by other per-share
values. A trading volume is not a price, and no amount of wording may make it one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_FACTORS = {
    "": 1.0, "unit": 1.0, "units": 1.0,
    "k": 1e3, "thousand": 1e3, "thousands": 1e3,
    "m": 1e6, "mn": 1e6, "mm": 1e6, "million": 1e6, "millions": 1e6,
    "b": 1e9, "bn": 1e9, "billion": 1e9, "billions": 1e9,
}


def _factor(scale: str) -> float:
    key = str(scale or "").strip().lower().replace("-", "_")
    if "_" in key:  # e.g. TWD_bn, JPY_m
        key = key.rsplit("_", 1)[-1]
    try:
        return _FACTORS[key]
    except KeyError as exc:
        raise ValueError(f"unknown monetary scale {scale!r}") from exc


def to_base(value: float, scale: str) -> float:
    """Base units (plain currency) for a value expressed in a named scale."""
    return float(value) * _factor(scale)


@dataclass(frozen=True)
class Money:
    value: float
    currency: str = "TWD"
    scale: str = "unit"

    @property
    def base(self) -> float:
        return to_base(self.value, self.scale)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return self.currency == other.currency and abs(self.base - other.base) <= max(
            1e-6, abs(self.base) * 1e-9
        )

    def __hash__(self) -> int:
        return hash((self.currency, round(self.base, 6)))


def within_rounding_tolerance(displayed: float, source: float) -> bool:
    """True when ``displayed`` is ``source`` rounded to its printed precision.

    ``60.5`` is not a valid display of ``60.885`` (which rounds to ``60.9``);
    a displayed value with one decimal may differ from the source by at most
    0.05. The tolerance follows the *displayed* precision, not the source's.

    A vendor statement often carries more decimals than the model row
    (``12.734`` against ``12.7398``). That is the same value, so a small
    relative allowance is added. It is deliberately smaller than a rounding
    error: ``60.5`` against ``60.885`` still fails.
    """
    text = f"{float(displayed):f}".rstrip("0")
    decimals = len(text.split(".")[1]) if "." in text else 0
    tolerance = 0.5 * 10 ** (-decimals) + 1e-9
    tolerance = max(tolerance, abs(float(source)) * 0.005)
    return abs(float(displayed) - float(source)) <= tolerance


# Only an explicit conversion claim is checked. "or" and "approximately" were
# removed: they matched ordinary lists ("no splits, bonus issues or rights
# issues") and ranges, producing far more false findings than real ones.
_CONVERSION_TRIGGER = re.compile(
    r"\b(?:equivalent\s+to|i\.e\.|converted\s+to)(?=\W|$)",
    re.IGNORECASE,
)
# The leading lookbehind also rejects a partial match inside scientific
# notation ("3.58321e+06thousand" must not be read as "06 thousand").
_AMOUNT = re.compile(
    r"(?<![\d.,eE+\-])(\d[\d,]*(?:\.\d+)?)\s*"
    r"(billion|billions|bn|b|million|millions|mn|mm|m|thousand|thousands|k)\b",
    re.IGNORECASE,
)


def _money(match: re.Match) -> Money:
    return Money(float(match.group(1).replace(",", "")), scale=match.group(2))


def check_conversion_claims(text: str) -> list[str]:
    """Money described as equivalent in one clause must actually be equivalent.

    This is deliberately narrow: it only looks near an explicit conversion
    phrase, at the amount immediately before and after it, within a short
    window. Ellipses and abbreviations ("i.e.") must not break the pair apart;
    broad inference over unmarked prose produced far more false findings than
    real ones.
    """
    body = str(text or "")
    amounts = list(_AMOUNT.finditer(body))
    reasons: list[str] = []
    window = 120
    for trigger in _CONVERSION_TRIGGER.finditer(body):
        before = [
            match for match in amounts
            if match.end() <= trigger.start() and trigger.start() - match.end() <= window
        ]
        after = [
            match for match in amounts
            if match.start() >= trigger.end() and match.start() - trigger.end() <= window
        ]
        if not before or not after:
            continue
        left, right = _money(before[-1]), _money(after[0])
        # A range ("28.0bn or 30.0bn") is not a unit conversion. Only compare
        # amounts expressed in *different* scale families, which is the actual
        # failure class ("764m, i.e. 7.64bn"). Aliases ("m"/"mn", "b"/"bn")
        # belong to the same family.
        if _factor(left.scale) == _factor(right.scale):
            continue
        largest = max(abs(left.base), abs(right.base))
        if largest and abs(left.base - right.base) > max(1e-6, largest * 0.01):
            reasons.append(
                f"{left.value:g}{left.scale} is not equivalent to "
                f"{right.value:g}{right.scale}"
            )
    return reasons


class _TypedValue:
    """An incompatible arithmetic operation is a hard error, not a warning.

    A fair value divided by a trading volume, or a percentage by a market cap,
    is never meaningful. Refusing it at the type boundary is what stops a
    volume from silently producing an "expected return".
    """

    def __truediv__(self, other: object) -> float:
        raise TypeError(
            f"{type(self).__name__} / {type(other).__name__} is not a defined "
            "operation; convert both operands to the same unit and type first"
        )


@dataclass(frozen=True)
class SharePrice(_TypedValue):
    value: float
    currency: str = "TWD"

    @property
    def unit(self) -> str:
        return "TWD_per_share"


@dataclass(frozen=True)
class EPS(_TypedValue):
    value: float
    currency: str = "TWD"

    @property
    def unit(self) -> str:
        return "TWD_per_share"


@dataclass(frozen=True)
class FairValue(_TypedValue):
    value: float
    currency: str = "TWD"

    @property
    def unit(self) -> str:
        return "TWD_per_share"


@dataclass(frozen=True)
class TradingVolume(_TypedValue):
    value: float
    unit: str = "shares"


@dataclass(frozen=True)
class Percentage(_TypedValue):
    """A percentage point value: ``12.5`` means 12.5%, i.e. a 0.125 fraction."""

    value: float

    @property
    def fraction(self) -> float:
        return float(self.value) / 100.0


@dataclass(frozen=True)
class BasisPoints(_TypedValue):
    """A basis-point value: ``300`` means 300bp, i.e. a 0.03 fraction."""

    value: float

    @property
    def fraction(self) -> float:
        return float(self.value) / 10000.0


@dataclass(frozen=True)
class MarketCap(_TypedValue):
    value: float
    currency: str = "TWD"


_PER_SHARE = (SharePrice, EPS, FairValue)


def expected_return(fair_value: object, current_price: object) -> float:
    """Divide only compatible per-share values; a volume is never a price."""
    if isinstance(fair_value, TradingVolume) or isinstance(current_price, TradingVolume):
        raise TypeError("trading volume is not a per-share value; cannot compute expected return")
    if not isinstance(fair_value, _PER_SHARE) or not isinstance(current_price, _PER_SHARE):
        raise TypeError("expected return needs a FairValue and a SharePrice")
    if fair_value.unit != current_price.unit:
        raise TypeError("incompatible per-share units")
    if current_price.value <= 0:
        raise ValueError("a non-positive share price has no expected return")
    return fair_value.value / current_price.value - 1


_VOLUME = re.compile(
    r"\b(?:on\s+)?([\d,]+)\s*(?:-|\s)?shares?\b", re.IGNORECASE
)


def find_volume(text: str) -> float | None:
    """A share-count figure anywhere in the text (for collision checks)."""
    matches = _VOLUME.findall(str(text or ""))
    if not matches:
        return None
    try:
        return max(float(match.replace(",", "")) for match in matches)
    except ValueError:
        return None


_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_TRIGGER_WORD = re.compile(
    r"\b(?:above|below|at|through|over|under)\b", re.IGNORECASE
)
_SHARE_WORD = re.compile(r"^\s*(?:-|–)?\s*shares?\b|\bshares?\b", re.IGNORECASE)


def parse_trigger_price(
    text: str, current_price: float | None = None, volume: float | None = None
) -> float | None:
    """The first price-like number attached to a trigger word, never a volume.

    Numbers followed by "shares"/"-share", indicator periods (<= 100) and
    numbers more than ten times the current price are not triggers. A volume
    passed by the caller is an explicit collision check: a "trigger" equal to
    it is rejected outright.
    """
    best: float | None = None
    for match in _NUMBER.finditer(str(text or "")):
        raw = match.group(0)
        value = float(raw.replace(",", ""))
        preceding = str(text or "")[max(0, match.start() - 60):match.start()]
        following = str(text or "")[match.end():match.end() + 14]
        if not _TRIGGER_WORD.search(preceding):
            continue
        if _SHARE_WORD.search(following):
            continue
        if value <= 100:  # 10 EMA, 50-day, 200 SMA
            continue
        if current_price is not None and value > current_price * 10:
            continue
        if volume is not None and abs(value - volume) <= max(1.0, volume * 0.01):
            raise ValueError(f"possible price-volume field collision: {value:,.0f}")
        best = value
        break
    return best
