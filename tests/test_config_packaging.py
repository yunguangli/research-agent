"""Packaged, cwd-independent configuration and genuine runtime overrides.

A clean installation must load the same validation controls as a source
checkout, from the package's own resources rather than from the working
directory. No ticker, company, market number or sector threshold is hardcoded in
production code: those belong in the version-controlled JSON files.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tradingagents import config, default_config


def test_every_packaged_config_loads_from_another_working_directory(tmp_path, monkeypatch):
    """importlib.resources resolves beside the package, never via os.getcwd()."""
    monkeypatch.chdir(tmp_path)
    loaded = config.load_all()

    assert set(loaded) == set(config.CONFIG_FILES)
    assert all(isinstance(data, dict) and data for data in loaded.values())
    assert config.validate_all() == []


def test_required_keys_are_declared_in_each_config_file():
    assert config.validate_all() == []


def test_a_fresh_interpreter_loads_every_config_from_outside_the_repository(tmp_path):
    """A clean-install-style check: a new process, cwd outside the repo."""
    import os
    import subprocess
    import sys

    repo = str(Path(__file__).resolve().parents[1])
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = repo
    code = (
        "import json\n"
        "from tradingagents import config\n"
        "assert config.validate_all() == []\n"
        "print(json.dumps({k: bool(v) for k, v in config.load_all().items()}))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert '"controls": true' in result.stdout
    assert '"markets": true' in result.stdout
    assert '"sectors": true' in result.stdout


def test_pyproject_declares_the_config_files_as_package_data():
    """Without this entry an installed wheel silently loses every control."""
    pyproject = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(
        encoding="utf-8"
    )
    assert "tradingagents = [\"config/*.json\"]" in pyproject


def test_default_config_is_seeded_from_the_packaged_controls():
    """A clean install and a source checkout start from identical defaults."""
    controls = config.controls()
    built = default_config.build_default_config()

    assert built["consensus_min_contributors"] == controls["consensus"]["min_contributors"]
    assert built["consensus_providers"] == controls["consensus"]["providers"]
    assert built["base_case_rule"] == controls["conflicts"]["base_case_rule"]
    assert built["conflict_tolerance"] == controls["conflicts"]["tolerance"]
    assert built["price_second_source_required"] == controls["price"]["second_source_required"]


def test_a_genuine_runtime_override_changes_only_its_own_scalar(monkeypatch):
    monkeypatch.setenv("TRADINGAGENTS_BASE_CASE_RULE", "median_fair_value")
    monkeypatch.setenv("TRADINGAGENTS_MIN_CONSENSUS_CONTRIBUTORS", "5")
    monkeypatch.setenv("TRADINGAGENTS_PRICE_SECOND_SOURCE_REQUIRED", "false")

    built = default_config.build_default_config()

    assert built["base_case_rule"] == "median_fair_value"
    assert built["consensus_min_contributors"] == 5
    assert built["price_second_source_required"] is False
    # Config files stay authoritative for everything not explicitly overridden.
    assert built["consensus_providers"] == config.controls()["consensus"]["providers"]


def test_an_invalid_runtime_boolean_fails_loudly(monkeypatch):
    monkeypatch.setenv("TRADINGAGENTS_PRICE_SECOND_SOURCE_REQUIRED", "treu")
    with pytest.raises(ValueError, match="PRICE_SECOND_SOURCE_REQUIRED"):
        default_config.build_default_config()


def test_unknown_market_or_sector_falls_back_to_the_neutral_default():
    """No market or sector key is a special case in code."""
    default_market = config.market_rules()
    unknown_market = config.market_rules("ZZ_NO_SUCH_MARKET")
    default_sector = config.sector_rules()
    unknown_sector = config.sector_rules("no_such_sector")

    assert unknown_market["daily_limit_pct"] == default_market["daily_limit_pct"]
    assert unknown_sector["base_case_rule"] == default_sector["base_case_rule"]
    # A calendar/limit is never invented for an unknown market.
    assert default_market["daily_limit_pct"] is None


def test_all_config_files_are_plain_data_without_company_identifiers():
    """Config is universal: no ticker-like token, no company or product name."""
    forbidden = ("2383", "4062", "6857", "TWD", "NVIDIA", "TSMC")
    for name in config.CONFIG_FILES:
        text = json.dumps(config.load(name))
        for token in forbidden:
            assert token not in text, f"{name}.json contains {token!r}"
