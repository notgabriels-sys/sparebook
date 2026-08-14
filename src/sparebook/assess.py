"""Assess supplied fallback declarations without asserting that a fallback will work."""

from __future__ import annotations

from dataclasses import dataclass

from sparebook.config import Fallback, Item, SparePlan


@dataclass(frozen=True)
class FallbackAssessment:
    """One fallback link and its narrow declared-coverage result from supplied states."""

    fallback: Fallback
    primary_item: Item
    fallback_item: Item
    declared_coverage: bool


@dataclass(frozen=True)
class SpareWorksheet:
    """A declaration review worksheet; all fallback and performance status remains unverified."""

    plan: SparePlan
    assessments: tuple[FallbackAssessment, ...]
    critical_items_without_declared_coverage: tuple[Item, ...]
    warnings: tuple[str, ...]
    status: str


def assess_plan(plan: SparePlan) -> SpareWorksheet:
    """Calculate only supplied fallback-link state combinations and coverage labels."""

    items_by_id = {item.id: item for item in plan.items}
    assessments = tuple(
        _assess_fallback(
            fallback, items_by_id[fallback.primary_item_id], items_by_id[fallback.fallback_item_id]
        )
        for fallback in plan.fallbacks
    )
    covered_critical_ids = {
        assessment.primary_item.id
        for assessment in assessments
        if assessment.primary_item.criticality == "critical" and assessment.declared_coverage
    }
    uncovered_critical_items = tuple(
        item
        for item in plan.items
        if item.criticality == "critical" and item.id not in covered_critical_ids
    )
    return SpareWorksheet(
        plan=plan,
        assessments=assessments,
        critical_items_without_declared_coverage=uncovered_critical_items,
        warnings=_warnings(assessments, uncovered_critical_items, plan.items),
        status="declared_fallback_packing_device_performance_unverified",
    )


def _assess_fallback(
    fallback: Fallback, primary_item: Item, fallback_item: Item
) -> FallbackAssessment:
    """Apply the narrow declared-coverage rule without judging compatibility or availability."""

    return FallbackAssessment(
        fallback=fallback,
        primary_item=primary_item,
        fallback_item=fallback_item,
        declared_coverage=(
            fallback.availability == "declared_available"
            and fallback_item.declared_pack_status == "declared_packed"
        ),
    )


def _warnings(
    assessments: tuple[FallbackAssessment, ...],
    uncovered_critical_items: tuple[Item, ...],
    items: tuple[Item, ...],
) -> tuple[str, ...]:
    """Emit declaration-review labels, not operational failure, suitability, or safety results."""

    warnings: list[str] = []
    for assessment in assessments:
        if assessment.fallback.availability != "declared_available":
            warnings.append(f"fallback_not_declared_available:{assessment.fallback.id}")
        if assessment.fallback_item.declared_pack_status != "declared_packed":
            warnings.append(f"fallback_item_not_declared_packed:{assessment.fallback.id}")
    warnings.extend(
        f"critical_item_without_declared_available_packed_fallback:{item.id}"
        for item in uncovered_critical_items
    )
    coverage_by_fallback_item = _covered_critical_primaries_by_fallback_item(assessments)
    for item in items:
        if len(coverage_by_fallback_item.get(item.id, ())) > 1:
            warnings.append(f"declared_fallback_item_covers_multiple_critical_items:{item.id}")
    return tuple(warnings)


def _covered_critical_primaries_by_fallback_item(
    assessments: tuple[FallbackAssessment, ...],
) -> dict[str, tuple[str, ...]]:
    """Group declared-covered critical primaries by one supplied fallback item identifier."""

    grouped: dict[str, list[str]] = {}
    for assessment in assessments:
        if assessment.primary_item.criticality != "critical" or not assessment.declared_coverage:
            continue
        grouped.setdefault(assessment.fallback_item.id, []).append(assessment.primary_item.id)
    return {item_id: tuple(primary_ids) for item_id, primary_ids in grouped.items()}
