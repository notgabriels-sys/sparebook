"""Fictional fallback-plan fixtures used only to test Sparebook behavior."""

from __future__ import annotations

from pathlib import Path


def plan_text() -> str:
    """Return one entirely fictional declared fallback and packing plan."""

    return """[plan]
title = "Synthetic Live Fallback Study"
review_note = "Fictional declarations only; all fallback and performance status remains unverified."

[[items]]
id = "main-sequencer"
label = "Synthetic primary sequencer"
category = "sequencer"
criticality = "critical"
declared_pack_status = "declared_packed"
notes = "Fictional item declaration only."

[[items]]
id = "spare-sequencer"
label = "Synthetic spare sequencer"
category = "sequencer"
criticality = "routine"
declared_pack_status = "declared_packed"
notes = "Fictional item declaration only."

[[items]]
id = "main-mixer"
label = "Synthetic primary mixer"
category = "mixer"
criticality = "critical"
declared_pack_status = "declared_packed"
notes = "Fictional item declaration only."

[[items]]
id = "spare-mixer"
label = "Synthetic spare mixer"
category = "mixer"
criticality = "routine"
declared_pack_status = "declared_not_packed"
notes = "Fictional item declaration only."

[[items]]
id = "lighting"
label = "Synthetic lighting device"
category = "lighting"
criticality = "routine"
declared_pack_status = "declared_unknown"
notes = "Fictional item declaration only."

[[fallbacks]]
id = "sequencer-backup"
primary_item_id = "main-sequencer"
fallback_item_id = "spare-sequencer"
declared_relationship = "backup"
availability = "declared_available"
notes = "Fictional fallback declaration only."

[[fallbacks]]
id = "mixer-substitute"
primary_item_id = "main-mixer"
fallback_item_id = "spare-mixer"
declared_relationship = "substitute"
availability = "declared_unknown"
notes = "Fictional fallback declaration only."
"""


def write_plan(tmp_path: Path, name: str = "sparebook.toml") -> Path:
    """Write a fictional plan fixture and return its path."""

    path = tmp_path / name
    path.write_text(plan_text(), encoding="utf-8")
    return path
