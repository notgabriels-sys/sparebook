"""Parse declared live-rig fallback plans without claiming compatibility or readiness."""

from __future__ import annotations

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

TOP_LEVEL_FIELDS = frozenset({"plan", "items", "fallbacks"})
PLAN_FIELDS = frozenset({"title", "review_note"})
ITEM_FIELDS = frozenset({"id", "label", "category", "criticality", "declared_pack_status", "notes"})
FALLBACK_FIELDS = frozenset(
    {
        "id",
        "primary_item_id",
        "fallback_item_id",
        "declared_relationship",
        "availability",
        "notes",
    }
)
CRITICALITIES = frozenset({"routine", "critical"})
PACK_STATUSES = frozenset({"declared_packed", "declared_not_packed", "declared_unknown"})
RELATIONSHIPS = frozenset({"backup", "substitute"})
AVAILABILITIES = frozenset({"declared_available", "declared_unavailable", "declared_unknown"})


class ConfigError(ValueError):
    """Raised when a declared Sparebook plan cannot be interpreted without assumptions."""


@dataclass(frozen=True)
class PlanContext:
    """Declared plan context; it does not establish an actual show, device, or fallback state."""

    title: str
    review_note: str


@dataclass(frozen=True)
class Item:
    """One declared item row, not proof it exists, is packed, works, or is compatible."""

    id: str
    label: str
    category: str
    criticality: str
    declared_pack_status: str
    notes: str


@dataclass(frozen=True)
class Fallback:
    """One declared fallback relationship, not evidence that substitution will function."""

    id: str
    primary_item_id: str
    fallback_item_id: str
    declared_relationship: str
    availability: str
    notes: str


@dataclass(frozen=True)
class SparePlan:
    """A local set of supplied live-rig item and fallback declarations."""

    source_path: Path
    context: PlanContext
    items: tuple[Item, ...]
    fallbacks: tuple[Fallback, ...]


def load_plan(path: Path) -> SparePlan:
    """Load an exact-schema TOML plan and verify declared item references only."""

    source_path = Path(path).resolve()
    raw = _as_mapping(tomllib.loads(source_path.read_text(encoding="utf-8")), "document")
    _require_exact_fields(raw, TOP_LEVEL_FIELDS, "document")
    context = _load_context(_as_mapping(raw["plan"], "plan"))
    items = _load_items(raw["items"])
    fallbacks = _load_fallbacks(raw["fallbacks"], {item.id for item in items})
    return SparePlan(
        source_path=source_path,
        context=context,
        items=tuple(items),
        fallbacks=tuple(fallbacks),
    )


def _load_context(raw_context: Mapping[str, object]) -> PlanContext:
    """Validate the supplied title and explicit review boundary note."""

    _require_exact_fields(raw_context, PLAN_FIELDS, "plan")
    return PlanContext(
        title=_require_text(raw_context["title"], "plan.title"),
        review_note=_require_text(raw_context["review_note"], "plan.review_note"),
    )


def _load_items(value: object) -> list[Item]:
    """Validate supplied item rows and their unique IDs."""

    if not isinstance(value, list) or not value:
        raise ConfigError("items must contain at least one item table")
    items: list[Item] = []
    ids: set[str] = set()
    for index, raw_item in enumerate(value):
        location = f"items[{index}]"
        values = _as_mapping(raw_item, location)
        _require_exact_fields(values, ITEM_FIELDS, location)
        item = Item(
            id=_require_text(values["id"], f"{location}.id"),
            label=_require_text(values["label"], f"{location}.label"),
            category=_require_text(values["category"], f"{location}.category"),
            criticality=_require_status(
                values["criticality"], CRITICALITIES, f"{location}.criticality"
            ),
            declared_pack_status=_require_status(
                values["declared_pack_status"], PACK_STATUSES, f"{location}.declared_pack_status"
            ),
            notes=_require_text(values["notes"], f"{location}.notes"),
        )
        if item.id in ids:
            raise ConfigError(f"duplicate item id: {item.id!r}")
        ids.add(item.id)
        items.append(item)
    return items


def _load_fallbacks(value: object, item_ids: set[str]) -> list[Fallback]:
    """Validate fallback rows against supplied item identities without inferring compatibility."""

    if not isinstance(value, list) or not value:
        raise ConfigError("fallbacks must contain at least one fallback table")
    fallbacks: list[Fallback] = []
    ids: set[str] = set()
    for index, raw_fallback in enumerate(value):
        location = f"fallbacks[{index}]"
        values = _as_mapping(raw_fallback, location)
        _require_exact_fields(values, FALLBACK_FIELDS, location)
        fallback_id = _require_text(values["id"], f"{location}.id")
        if fallback_id in item_ids:
            raise ConfigError(f"{location}.id duplicates a declared item id: {fallback_id!r}")
        primary_item_id = _require_text(values["primary_item_id"], f"{location}.primary_item_id")
        fallback_item_id = _require_text(values["fallback_item_id"], f"{location}.fallback_item_id")
        if primary_item_id not in item_ids:
            raise ConfigError(f"{location}.primary_item_id does not reference a declared item")
        if fallback_item_id not in item_ids:
            raise ConfigError(f"{location}.fallback_item_id does not reference a declared item")
        if primary_item_id == fallback_item_id:
            raise ConfigError(f"{location} must name different declared items")
        fallback = Fallback(
            id=fallback_id,
            primary_item_id=primary_item_id,
            fallback_item_id=fallback_item_id,
            declared_relationship=_require_status(
                values["declared_relationship"], RELATIONSHIPS, f"{location}.declared_relationship"
            ),
            availability=_require_status(
                values["availability"], AVAILABILITIES, f"{location}.availability"
            ),
            notes=_require_text(values["notes"], f"{location}.notes"),
        )
        if fallback.id in ids:
            raise ConfigError(f"duplicate fallback id: {fallback.id!r}")
        ids.add(fallback.id)
        fallbacks.append(fallback)
    return fallbacks


def _require_status(value: object, allowed: frozenset[str], location: str) -> str:
    """Require one explicit supported declaration state."""

    if not isinstance(value, str) or value not in allowed:
        options = ", ".join(sorted(allowed))
        raise ConfigError(f"{location} must be one of: {options}")
    return value


def _as_mapping(value: object, location: str) -> Mapping[str, object]:
    """Require a TOML table at the stated location."""

    if not isinstance(value, Mapping):
        raise ConfigError(f"{location} must be a table")
    return value


def _require_exact_fields(
    values: Mapping[str, object], expected: frozenset[str], location: str
) -> None:
    """Reject omitted and unknown fields rather than silently inferring behavior."""

    missing = sorted(expected.difference(values))
    if missing:
        raise ConfigError(f"{location} is missing required field(s): {', '.join(missing)}")
    unknown = sorted(set(values).difference(expected))
    if unknown:
        raise ConfigError(f"{location} has unknown field(s): {', '.join(unknown)}")


def _require_text(value: object, location: str) -> str:
    """Require nonblank declared text without normalizing a supplied label."""

    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{location} must be a nonempty string")
    return value
