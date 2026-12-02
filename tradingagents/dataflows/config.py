import threading
from contextlib import contextmanager
from contextvars import Context, ContextVar, copy_context
from copy import deepcopy

import tradingagents.default_config as default_config

# Use default config but allow it to be overridden
_config: dict | None = None

# The config of the run in progress. A graph binds its own for the length of a
# run, so the data tools it calls read that graph's vendors even when several
# graphs share a process. LangGraph carries the context into tool calls.
_run_config: ContextVar[dict | None] = ContextVar("tradingagents_run_config", default=None)

# Actual vendors that served a call in the current run. One dict per run
# context; the router records only successful calls. A child tool context
# inherits the same dict object, so concurrent analysts append to one record.
_vendor_use: ContextVar[dict[str, set[str]] | None] = ContextVar(
    "tradingagents_vendor_use", default=None
)
_vendor_lock = threading.Lock()


def record_vendor_use(method: str, vendor: str) -> None:
    """Record that ``vendor`` answered ``method`` successfully."""
    current = _vendor_use.get()
    if current is None:
        current = {}
        _vendor_use.set(current)
    with _vendor_lock:
        current.setdefault(str(method), set()).add(str(vendor))


def vendor_usage() -> dict[str, list[str]]:
    """Successful vendors by method for this run, sorted for stable output."""
    current = _vendor_use.get() or {}
    with _vendor_lock:
        return {
            str(method): sorted(str(vendor) for vendor in vendors)
            for method, vendors in current.items()
        }


def reset_vendor_usage() -> None:
    """Clear the run's provenance record (used by tests and process boundaries)."""
    _vendor_use.set(None)


def initialize_config():
    """Initialize the configuration with default values."""
    global _config
    if _config is None:
        _config = deepcopy(default_config.DEFAULT_CONFIG)


def _merge(base: dict, config: dict) -> dict:
    """Merge ``config`` into ``base``: dict-valued keys one level deep, scalars replaced."""
    for key, value in deepcopy(config).items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            base[key].update(value)
        else:
            base[key] = value
    return base


def set_config(config: dict):
    """Update the configuration with custom values.

    Dict-valued keys (e.g. ``data_vendors``) are merged one level deep so a
    partial update like ``{"data_vendors": {"core_stock_apis": "alpha_vantage"}}``
    keeps the other nested keys from the default; scalar keys are replaced.
    """
    initialize_config()
    _merge(_config, config)


@contextmanager
def run_config(config: dict):
    """Serve ``config``, over the defaults, to every read made inside the block."""
    token = _run_config.set(_merge(deepcopy(default_config.DEFAULT_CONFIG), config))
    vendor_token = _vendor_use.set({})
    try:
        yield
    finally:
        _vendor_use.reset(vendor_token)
        _run_config.reset(token)


def run_config_context(config: dict) -> Context:
    """A context serving ``config``, over the defaults, to every read run in it.

    For a run that yields between steps, where a ``run_config`` block would
    stay open in the caller's context while it holds the results.
    """
    context = copy_context()
    context.run(_run_config.set, _merge(deepcopy(default_config.DEFAULT_CONFIG), config))
    context.run(_vendor_use.set, {})
    return context


def get_config() -> dict:
    """Get the configuration of the run in progress, else the process-wide one."""
    scoped = _run_config.get()
    if scoped is not None:
        return deepcopy(scoped)
    if _config is None:
        initialize_config()
    return deepcopy(_config)


initialize_config()
