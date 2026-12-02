"""Corpus fingerprints must detect additions, deletions and modifications."""

from __future__ import annotations

from pathlib import Path

import pytest

from tradingagents.dataflows.vendors.research_corpus import (
    CorpusError,
    corpus_fingerprint,
)


def _corpus(tmp_path: Path) -> Path:
    root = tmp_path / "corpus"
    root.mkdir()
    (root / "a.txt").write_text("alpha", encoding="utf-8")
    (root / "b.md").write_text("beta", encoding="utf-8")
    return root


def test_a_fingerprint_lists_the_evidence_files_and_a_digest(tmp_path):
    root = _corpus(tmp_path)

    fingerprint = corpus_fingerprint(root, "TEST.TW")

    assert set(fingerprint.files) == {"a.txt", "b.md"}
    assert all(value.startswith("sha256:") for value in fingerprint.files.values())
    assert fingerprint.digest.startswith("sha256:")
    assert fingerprint.unreadable == []


def test_adding_a_file_changes_the_digest_and_is_reported(tmp_path):
    root = _corpus(tmp_path)
    before = corpus_fingerprint(root, "TEST.TW")

    (root / "c.pdf").write_bytes(b"gamma")
    after = corpus_fingerprint(root, "TEST.TW")

    assert after.digest != before.digest
    assert after.diff_files(before.files) == {
        "added": ["c.pdf"],
        "removed": [],
        "modified": [],
    }


def test_modifying_a_file_changes_the_digest_and_is_reported(tmp_path):
    root = _corpus(tmp_path)
    before = corpus_fingerprint(root, "TEST.TW")

    (root / "a.txt").write_text("alpha changed", encoding="utf-8")
    after = corpus_fingerprint(root, "TEST.TW")

    assert after.digest != before.digest
    assert after.diff_files(before.files) == {
        "added": [],
        "removed": [],
        "modified": ["a.txt"],
    }


def test_deleting_a_file_changes_the_digest_and_is_reported(tmp_path):
    root = _corpus(tmp_path)
    before = corpus_fingerprint(root, "TEST.TW")

    (root / "b.md").unlink()
    after = corpus_fingerprint(root, "TEST.TW")

    assert after.digest != before.digest
    assert after.diff_files(before.files) == {
        "added": [],
        "removed": ["b.md"],
        "modified": [],
    }


def test_unsupported_hidden_subdirectory_and_report_outputs_are_not_evidence(tmp_path):
    root = _corpus(tmp_path)
    before = corpus_fingerprint(root, "TEST.TW")

    (root / "image.png").write_bytes(b"not supported")
    (root / ".hidden.txt").write_text("hidden", encoding="utf-8")
    (root / "sub").mkdir()
    (root / "sub" / "nested.txt").write_text("nested", encoding="utf-8")
    (root / "reports").mkdir()
    (root / "reports" / "run.md").write_text("generated", encoding="utf-8")
    (root / "complete_report.md").write_text("generated", encoding="utf-8")
    after = corpus_fingerprint(root, "TEST.TW")

    assert after.digest == before.digest


def test_manifest_overrides_are_part_of_the_fingerprint(tmp_path):
    root = _corpus(tmp_path)
    before = corpus_fingerprint(root, "TEST.TW")

    (root / "_corpus_manifest.json").write_text(
        '{"version": 2, "overrides": {"a.txt": {"published_at": "2026-01-01"}}}',
        encoding="utf-8",
    )
    after = corpus_fingerprint(root, "TEST.TW")

    assert after.digest != before.digest
    assert after.overrides_digest != before.overrides_digest


def test_a_missing_corpus_raises_instead_of_hashing_nothing(tmp_path):
    with pytest.raises(CorpusError):
        corpus_fingerprint(tmp_path / "missing", "TEST.TW")
