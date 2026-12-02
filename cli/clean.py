"""Safe, per-stock deletion of old run artifacts.

`--clean 2383.TT` touches only that stock: its report folders, its run/log
folder, its fundamentals report cache, its internal forecast-model cache and
its checkpoints. It never deletes the whole reports tree, another stock's
history, the corpus or the memory log. Artifacts are moved to a timestamped
trash folder unless `--purge` is given. `--keep-model` preserves the internal
model cache for users who deliberately want to reuse it.
"""

from __future__ import annotations

import shutil
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tradingagents.dataflows.symbols import canonical_ticker, safe_ticker_component

TRASH_DIR_NAME = "_trash"
RUN_MARKERS = ("run.log", "message_tool.log", "reports", "TradingAgentsStrategy_logs")


@dataclass
class CleanPlan:
    results_dir: Path
    ticker: str
    targets: list[Path] = field(default_factory=list)
    skipped: list[Path] = field(default_factory=list)
    cache_targets: list[Path] = field(default_factory=list)
    model_targets: list[Path] = field(default_factory=list)
    checkpoint_targets: list[Path] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        return (
            not self.targets
            and not self.cache_targets
            and not self.model_targets
            and not self.checkpoint_targets
        )

    def describe(self) -> list[str]:
        lines = [f"Ticker: {self.ticker}", f"Results directory: {self.results_dir}"]
        if self.targets:
            lines.append(f"Report/log folders: {len(self.targets)}")
            lines.extend(f"  {path}" for path in self.targets)
        if self.cache_targets:
            lines.append(f"Fundamentals cache folders: {len(self.cache_targets)}")
            lines.extend(f"  {path}" for path in self.cache_targets)
        if self.model_targets:
            lines.append(f"Internal model cache files: {len(self.model_targets)}")
            lines.extend(f"  {path}" for path in self.model_targets)
        if self.checkpoint_targets:
            lines.append(f"Checkpoint files: {len(self.checkpoint_targets)}")
            lines.extend(f"  {path}" for path in self.checkpoint_targets)
        if self.skipped:
            lines.append(f"Skipped (not a known run artifact): {len(self.skipped)}")
            lines.extend(f"  {path}" for path in self.skipped)
        if self.empty:
            lines.append("Nothing to clean.")
        return lines


def _unsafe_reason(path: Path) -> str:
    if path.is_symlink():
        return "the results directory is a symlink"
    if path == Path(path.anchor):
        return "the results directory is a filesystem root"
    if path == Path.home().resolve():
        return "the results directory is the user's home"
    if path == Path.cwd().resolve():
        return "the results directory is the current working directory"
    return ""


def _looks_like_run_dir(path: Path) -> bool:
    return any((path / marker).exists() for marker in RUN_MARKERS)


def _ticker_names(ticker: str) -> list[str]:
    raw = str(ticker or "").strip().upper()
    canonical = canonical_ticker(raw)
    names = [name for name in (canonical, raw) if name]
    return list(dict.fromkeys(names))


def build_plan(
    config: Mapping[str, Any],
    ticker: str,
    *,
    keep_cache: bool = False,
    keep_model: bool = False,
) -> CleanPlan:
    """Locate one stock's known run artifacts without touching anything."""
    raw = str(ticker or "").strip().upper()
    if not raw or "," in raw:
        raise ValueError("--clean takes one ticker at a time, e.g. --clean 2383.TT")
    canonical = canonical_ticker(raw) or raw
    names = _ticker_names(raw)
    raw_results = Path(str(config.get("results_dir") or "")).expanduser()
    if raw_results.is_symlink():
        raise ValueError(
            f"Refusing to clean {raw_results}: the results directory is a symlink"
        )
    results_dir = raw_results.resolve()
    plan = CleanPlan(results_dir=results_dir, ticker=canonical)
    reason = _unsafe_reason(results_dir)
    if reason:
        raise ValueError(f"Refusing to clean {results_dir}: {reason}")
    if not results_dir.is_dir():
        return plan

    reports = results_dir / "reports"
    if reports.is_dir() and not reports.is_symlink():
        for child in sorted(reports.iterdir()):
            if child.is_symlink():
                plan.skipped.append(child)
                continue
            if child.is_dir() and any(
                child.name == name or child.name.startswith(f"{name}_") for name in names
            ):
                plan.targets.append(child)
    elif reports.exists():
        plan.skipped.append(reports)

    for name in names:
        run_dir = results_dir / name
        if run_dir.is_symlink():
            plan.skipped.append(run_dir)
        elif run_dir.is_dir() and _looks_like_run_dir(run_dir):
            plan.targets.append(run_dir)
        elif run_dir.exists():
            plan.skipped.append(run_dir)

    cache_dir = Path(
        str(config.get("data_cache_dir") or (Path.home() / ".tradingagents" / "cache"))
    ).expanduser().resolve()
    if not keep_cache:
        for name in names:
            fundamentals = cache_dir / "fundamentals" / name
            if fundamentals.is_symlink():
                plan.skipped.append(fundamentals)
            elif fundamentals.is_dir():
                plan.cache_targets.append(fundamentals)
            elif fundamentals.exists():
                plan.skipped.append(fundamentals)
    if not keep_model:
        models_dir = cache_dir / "models"
        suffixes = (".json", ".meta.json", ".v2.json", ".v2.meta.json", ".failed.json")
        seen_models: set[Path] = set()
        for name in names:
            safe = safe_ticker_component(name)
            for suffix in suffixes:
                candidate = models_dir / f"{safe}{suffix}"
                if candidate in seen_models:
                    continue
                seen_models.add(candidate)
                if candidate.is_symlink():
                    plan.skipped.append(candidate)
                elif candidate.is_file():
                    plan.model_targets.append(candidate)
    checkpoints_dir = cache_dir / "checkpoints"
    seen_checkpoints: set[Path] = set()
    for name in names:
        safe = safe_ticker_component(name).upper()
        for suffix in (".db", ".db-wal", ".db-shm"):
            candidate = checkpoints_dir / f"{safe}{suffix}"
            if candidate in seen_checkpoints:
                continue
            seen_checkpoints.add(candidate)
            if candidate.is_symlink():
                plan.skipped.append(candidate)
            elif candidate.is_file():
                plan.checkpoint_targets.append(candidate)
    return plan


def _confirm(prompt: str) -> bool:
    if not sys.stdin.isatty():
        return False
    try:
        import typer

        return bool(typer.confirm(prompt, default=False))
    except Exception:  # noqa: BLE001 - a terminal that cannot prompt means no
        return False


def _move(target: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(target), str(destination))


def execute(
    plan: CleanPlan,
    *,
    trash_root: Path | None = None,
    purge: bool = False,
    dry_run: bool = False,
    yes: bool = False,
    confirm: Callable[[str], bool] | None = None,
) -> int:
    """Move the planned artifacts to trash, or print them in a dry run."""
    if plan.empty:
        return 0
    if dry_run:
        return 0
    if not yes:
        ask = confirm or _confirm
        if not ask(
            f"Move {len(plan.targets)} report/log folder(s), "
            f"{len(plan.cache_targets)} cache folder(s), "
            f"{len(plan.model_targets)} internal model file(s) and "
            f"{len(plan.checkpoint_targets)} checkpoint file(s) to trash?"
        ):
            return 1

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    trash = (trash_root or (plan.results_dir / TRASH_DIR_NAME)) / stamp
    moved = 0
    failed = 0
    for target in plan.targets:
        try:
            relative = target.relative_to(plan.results_dir)
        except ValueError:
            relative = Path(target.name)
        destination = trash / "results" / relative
        try:
            _move(target, destination)
            moved += 1
        except OSError:
            failed += 1
    for target in plan.cache_targets:
        try:
            _move(target, trash / "cache" / target.name)
            moved += 1
        except OSError:
            failed += 1
    for target in plan.model_targets:
        try:
            _move(target, trash / "models" / target.name)
            moved += 1
        except OSError:
            failed += 1
    for target in plan.checkpoint_targets:
        try:
            _move(target, trash / "checkpoints" / target.name)
            moved += 1
        except OSError:
            failed += 1

    if purge and trash.exists():
        parent = trash.parent
        shutil.rmtree(trash, ignore_errors=True)
        if parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
    return 1 if failed else (0 if moved else 1)
