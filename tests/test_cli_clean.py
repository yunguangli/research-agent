"""Per-stock `--clean` is scoped, recoverable and refuses unsafe roots."""

from __future__ import annotations

from pathlib import Path

import pytest

from cli import clean, main as cli_main


def _config(tmp_path: Path) -> dict:
    return {
        "results_dir": str(tmp_path / "logs"),
        "data_cache_dir": str(tmp_path / "cache"),
    }


def _make_tree(config: dict) -> None:
    logs = Path(config["results_dir"])
    cache = Path(config["data_cache_dir"])
    (logs / "reports" / "TEST.TW_20260101_000000" / "1_analysts").mkdir(parents=True)
    (logs / "reports" / "TEST.TW_20260101_000000" / "1_analysts" / "fundamentals.md").write_text(
        "report", encoding="utf-8"
    )
    (logs / "reports" / "OTHER_20260101_000000").mkdir(parents=True)
    (logs / "TEST.TW" / "reports" / "2026-11-27").mkdir(parents=True)
    (logs / "TEST.TW" / "run.log").write_text("run", encoding="utf-8")
    (logs / "TEST.TW" / "TradingAgentsStrategy_logs").mkdir()
    (logs / "OTHER" / "run.log").parent.mkdir(parents=True)
    (logs / "OTHER" / "run.log").write_text("run", encoding="utf-8")
    (logs / "notes.txt").write_text("keep", encoding="utf-8")
    (cache / "fundamentals" / "TEST.TW").mkdir(parents=True)
    (cache / "fundamentals" / "TEST.TW" / "2026-11-27.json").write_text("{}", encoding="utf-8")
    (cache / "fundamentals" / "OTHER").mkdir(parents=True)
    (cache / "models").mkdir(parents=True)
    for suffix in (".json", ".meta.json", ".v2.json", ".failed.json"):
        (cache / "models" / f"TEST.TW{suffix}").write_text("{}", encoding="utf-8")
    (cache / "models" / "OTHER.json").write_text("{}", encoding="utf-8")
    (cache / "checkpoints").mkdir(parents=True)
    for suffix in (".db", ".db-wal", ".db-shm"):
        (cache / "checkpoints" / f"TEST.TW{suffix}").write_text("", encoding="utf-8")
    (cache / "checkpoints" / "OTHER.db").write_text("", encoding="utf-8")


def test_the_plan_is_scoped_to_one_ticker(tmp_path):
    config = _config(tmp_path)
    _make_tree(config)

    plan = clean.build_plan(config, "TEST.TT")

    names = {path.name for path in plan.targets}
    assert "TEST.TW_20260101_000000" in names
    assert "TEST.TW" in names
    assert "OTHER_20260101_000000" not in names
    assert "OTHER" not in names
    assert [path.name for path in plan.cache_targets] == ["TEST.TW"]
    assert {path.name for path in plan.model_targets} == {
        "TEST.TW.json",
        "TEST.TW.meta.json",
        "TEST.TW.v2.json",
        "TEST.TW.failed.json",
    }
    assert {path.name for path in plan.checkpoint_targets} == {
        "TEST.TW.db",
        "TEST.TW.db-wal",
        "TEST.TW.db-shm",
    }


def test_execute_moves_only_the_scoped_artifacts(tmp_path):
    config = _config(tmp_path)
    _make_tree(config)
    plan = clean.build_plan(config, "TEST.TT")

    code = clean.execute(plan, yes=True)

    assert code == 0
    logs = Path(config["results_dir"])
    cache = Path(config["data_cache_dir"])
    assert not (logs / "reports" / "TEST.TW_20260101_000000").exists()
    assert (logs / "reports" / "OTHER_20260101_000000").is_dir()
    assert not (logs / "TEST.TW").exists()
    assert (logs / "OTHER" / "run.log").is_file()
    assert (logs / "notes.txt").is_file()
    assert not (cache / "fundamentals" / "TEST.TW").exists()
    assert (cache / "fundamentals" / "OTHER").is_dir()
    assert not (cache / "models" / "TEST.TW.json").exists()
    assert not (cache / "models" / "TEST.TW.meta.json").exists()
    assert (cache / "models" / "OTHER.json").is_file()
    assert not (cache / "checkpoints" / "TEST.TW.db").exists()
    assert not (cache / "checkpoints" / "TEST.TW.db-wal").exists()
    assert (cache / "checkpoints" / "OTHER.db").is_file()
    trash = logs / "_trash"
    assert any(trash.iterdir())


def test_a_dry_run_changes_nothing(tmp_path):
    config = _config(tmp_path)
    _make_tree(config)
    plan = clean.build_plan(config, "TEST.TT")

    assert clean.execute(plan, dry_run=True) == 0
    assert (Path(config["results_dir"]) / "TEST.TW").is_dir()
    assert (Path(config["data_cache_dir"]) / "fundamentals" / "TEST.TW").is_dir()
    assert (Path(config["data_cache_dir"]) / "models" / "TEST.TW.json").is_file()
    assert (Path(config["data_cache_dir"]) / "checkpoints" / "TEST.TW.db").is_file()


def test_a_declined_confirmation_moves_nothing(tmp_path):
    config = _config(tmp_path)
    _make_tree(config)
    plan = clean.build_plan(config, "TEST.TT")

    assert clean.execute(plan, confirm=lambda prompt: False) == 1
    assert (Path(config["results_dir"]) / "TEST.TW").is_dir()


def test_purge_removes_the_new_trash(tmp_path):
    config = _config(tmp_path)
    _make_tree(config)
    plan = clean.build_plan(config, "TEST.TT")

    assert clean.execute(plan, yes=True, purge=True) == 0
    assert not (Path(config["results_dir"]) / "_trash").exists()


def test_keep_cache_leaves_the_fundamentals_cache(tmp_path):
    config = _config(tmp_path)
    _make_tree(config)
    plan = clean.build_plan(config, "TEST.TT", keep_cache=True)

    assert plan.cache_targets == []
    clean.execute(plan, yes=True)
    assert (Path(config["data_cache_dir"]) / "fundamentals" / "TEST.TW").is_dir()


def test_keep_model_leaves_the_internal_model_cache(tmp_path):
    config = _config(tmp_path)
    _make_tree(config)
    plan = clean.build_plan(config, "TEST.TT", keep_model=True)

    assert plan.model_targets == []
    clean.execute(plan, yes=True)
    assert (Path(config["data_cache_dir"]) / "models" / "TEST.TW.json").is_file()
    assert (Path(config["data_cache_dir"]) / "models" / "TEST.TW.meta.json").is_file()
    assert not (Path(config["data_cache_dir"]) / "checkpoints" / "TEST.TW.db").exists()


def test_an_unsafe_results_root_is_refused(tmp_path, monkeypatch):
    config = _config(tmp_path)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: Path(config["results_dir"])))
    Path(config["results_dir"]).mkdir(parents=True)

    with pytest.raises(ValueError, match="user's home"):
        clean.build_plan(config, "TEST.TT")


def test_more_than_one_ticker_is_refused(tmp_path):
    config = _config(tmp_path)
    _make_tree(config)

    with pytest.raises(ValueError, match="one ticker"):
        clean.build_plan(config, "TEST.TT,OTHER")


def test_the_cli_parses_clean_followed_by_a_ticker(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    config = _config(tmp_path)
    _make_tree(config)
    monkeypatch.setattr(cli_main, "DEFAULT_CONFIG", config)

    result = CliRunner().invoke(
        cli_main.app, ["--clean", "TEST.TT", "--clean-dry-run"]
    )

    assert result.exit_code == 0, result.output
    assert "TEST.TW" in result.output
    assert (Path(config["results_dir"]) / "TEST.TW").is_dir()
