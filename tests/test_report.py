"""Generated Sparebook packet behavior for declared fallback plans."""

from __future__ import annotations

import csv
from hashlib import sha256

import pytest

from sparebook.assess import assess_plan
from sparebook.config import load_plan
from sparebook.report import STATE_LABEL, write_bundle
from tests.helpers import write_plan


def _sha256(path):
    return sha256(path.read_bytes()).hexdigest()


def test_writes_declared_fallback_packet_without_changing_the_source_plan(tmp_path):
    plan_path = write_plan(tmp_path)
    source_before = plan_path.read_bytes()
    worksheet = assess_plan(load_plan(plan_path))

    bundle = write_bundle(worksheet, tmp_path / "packet")

    assert plan_path.read_bytes() == source_before
    assert {path.name for path in bundle.files()} == {
        "SPARE_FALLBACKS.csv",
        "SPARE_ITEMS.csv",
        "SPARE_MANIFEST.md",
        "SPARE_PLAN.md",
    }
    manifest = bundle.manifest.read_text(encoding="utf-8")
    assert STATE_LABEL in manifest
    assert str(plan_path.resolve()) not in manifest
    assert "does not establish that a fallback setup is present or will work" in manifest
    assert f"`SPARE_ITEMS.csv` — SHA-256 `{_sha256(bundle.items_csv)}`" in manifest
    assert f"`SPARE_FALLBACKS.csv` — SHA-256 `{_sha256(bundle.fallbacks_csv)}`" in manifest
    assert f"`SPARE_PLAN.md` — SHA-256 `{_sha256(bundle.plan_markdown)}`" in manifest

    with bundle.items_csv.open(encoding="utf-8", newline="") as handle:
        item_rows = list(csv.DictReader(handle))
    assert [
        (row["id"], row["declared_available_packed_fallback_link_count"], row["warnings"])
        for row in item_rows
    ] == [
        ("main-sequencer", "1", ""),
        ("spare-sequencer", "0", ""),
        (
            "main-mixer",
            "0",
            "critical_item_without_declared_available_packed_fallback:main-mixer",
        ),
        ("spare-mixer", "0", ""),
        ("lighting", "0", ""),
    ]

    with bundle.fallbacks_csv.open(encoding="utf-8", newline="") as handle:
        fallback_rows = list(csv.DictReader(handle))
    assert [(row["id"], row["declared_coverage"], row["warnings"]) for row in fallback_rows] == [
        ("sequencer-backup", "yes", ""),
        (
            "mixer-substitute",
            "no",
            "fallback_not_declared_available:mixer-substitute; "
            "fallback_item_not_declared_packed:mixer-substitute",
        ),
    ]
    plan_markdown = bundle.plan_markdown.read_text(encoding="utf-8")
    assert "Synthetic primary sequencer" in plan_markdown
    assert "main-mixer" in plan_markdown
    assert str(plan_path.resolve()) not in plan_markdown


def test_refuses_to_overwrite_an_existing_packet(tmp_path):
    worksheet = assess_plan(load_plan(write_plan(tmp_path)))
    output_dir = tmp_path / "packet"

    write_bundle(worksheet, output_dir)

    with pytest.raises(FileExistsError, match="already exists"):
        write_bundle(worksheet, output_dir)
