"""Declared live-rig fallback coverage behavior."""

from __future__ import annotations

from sparebook.assess import assess_plan
from sparebook.config import load_plan
from tests.helpers import plan_text, write_plan


def test_calculates_declared_coverage_only_from_available_and_packed_rows(tmp_path):
    worksheet = assess_plan(load_plan(write_plan(tmp_path)))

    assert worksheet.status == "declared_fallback_packing_device_performance_unverified"
    assert [
        (
            assessment.fallback.id,
            assessment.primary_item.id,
            assessment.fallback_item.id,
            assessment.declared_coverage,
        )
        for assessment in worksheet.assessments
    ] == [
        ("sequencer-backup", "main-sequencer", "spare-sequencer", True),
        ("mixer-substitute", "main-mixer", "spare-mixer", False),
    ]
    assert [item.id for item in worksheet.critical_items_without_declared_coverage] == [
        "main-mixer"
    ]
    assert worksheet.warnings == (
        "fallback_not_declared_available:mixer-substitute",
        "fallback_item_not_declared_packed:mixer-substitute",
        "critical_item_without_declared_available_packed_fallback:main-mixer",
    )


def test_flags_one_declared_fallback_item_used_for_multiple_critical_primaries(tmp_path):
    plan_path = tmp_path / "shared-fallback.toml"
    plan_path.write_text(
        plan_text()
        + """
[[fallbacks]]
id = "mixer-shared-backup"
primary_item_id = "main-mixer"
fallback_item_id = "spare-sequencer"
declared_relationship = "backup"
availability = "declared_available"
notes = "Fictional shared fallback declaration only."
""",
        encoding="utf-8",
    )

    worksheet = assess_plan(load_plan(plan_path))

    assert [item.id for item in worksheet.critical_items_without_declared_coverage] == []
    assert (
        "declared_fallback_item_covers_multiple_critical_items:spare-sequencer"
        in worksheet.warnings
    )
