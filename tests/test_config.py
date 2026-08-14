"""Strict declared live-rig fallback plan parsing expectations."""

from __future__ import annotations

import pytest

from sparebook.config import ConfigError, load_plan
from tests.helpers import plan_text, write_plan


def test_loads_fictional_declared_items_and_fallback_links(tmp_path):
    plan_path = write_plan(tmp_path)

    plan = load_plan(plan_path)

    assert plan.source_path == plan_path.resolve()
    assert plan.context.title == "Synthetic Live Fallback Study"
    assert [(item.id, item.criticality, item.declared_pack_status) for item in plan.items] == [
        ("main-sequencer", "critical", "declared_packed"),
        ("spare-sequencer", "routine", "declared_packed"),
        ("main-mixer", "critical", "declared_packed"),
        ("spare-mixer", "routine", "declared_not_packed"),
        ("lighting", "routine", "declared_unknown"),
    ]
    assert [
        (fallback.id, fallback.primary_item_id, fallback.fallback_item_id, fallback.availability)
        for fallback in plan.fallbacks
    ] == [
        ("sequencer-backup", "main-sequencer", "spare-sequencer", "declared_available"),
        ("mixer-substitute", "main-mixer", "spare-mixer", "declared_unknown"),
    ]


def test_rejects_invalid_or_ambiguous_fallback_links(tmp_path):
    plan_path = tmp_path / "invalid-link.toml"
    plan_path.write_text(
        plan_text().replace(
            'fallback_item_id = "spare-sequencer"', 'fallback_item_id = "main-sequencer"', 1
        ),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="must name different declared items"):
        load_plan(plan_path)

    plan_path.write_text(
        plan_text().replace('id = "sequencer-backup"', 'id = "main-sequencer"', 1),
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="duplicates a declared item id"):
        load_plan(plan_path)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('criticality = "critical"', 'criticality = "observed"', "must be one of"),
        (
            'declared_pack_status = "declared_packed"',
            'declared_pack_status = "packed"',
            "must be one of",
        ),
        ('availability = "declared_available"', 'availability = "available"', "must be one of"),
        (
            'notes = "Fictional fallback declaration only."',
            'notes = "Fictional fallback declaration only."\nextra = "value"',
            "unknown field",
        ),
    ],
)
def test_rejects_invalid_or_undeclared_inputs(tmp_path, old, new, message):
    plan_path = tmp_path / "invalid-plan.toml"
    plan_path.write_text(plan_text().replace(old, new, 1), encoding="utf-8")

    with pytest.raises(ConfigError, match=message):
        load_plan(plan_path)
