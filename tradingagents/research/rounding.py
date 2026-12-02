"""One display-rounding and zero-comparison policy for research outputs.

Computation keeps full precision. Display rounding is a single explicit step so
a 0.004 impact cannot become an apparent zero in one module and a real move in
another. Comparisons use a relative tolerance against the pre-shock level; an
explicit zero is still zero.
"""

from __future__ import annotations

DISPLAY_DECIMALS = 2
REL_TOL = 1e-9


def round_display(value: float | None, decimals: int = DISPLAY_DECIMALS) -> float | None:
    return None if value is None else round(float(value), decimals)


def fmt(value: float | None, decimals: int = DISPLAY_DECIMALS, signed: bool = True) -> str:
    if value is None:
        return "—"
    sign = "+" if signed else ""
    return f"{float(value):{sign},.{decimals}f}"


def changed(delta: float | None, base: float | None,
            rel_tol: float = REL_TOL) -> bool:
    """Whether ``delta`` is a real move against ``base`` at full precision."""
    if delta is None:
        return False
    try:
        value = float(delta)
    except (TypeError, ValueError):
        return False
    try:
        scale = abs(float(base)) if base is not None else 0.0
    except (TypeError, ValueError):
        scale = 0.0
    return abs(value) > max(1e-12, scale * rel_tol)
