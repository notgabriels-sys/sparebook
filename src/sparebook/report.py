"""Write declared fallback packets without asserting availability, compatibility, or readiness."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from sparebook.assess import FallbackAssessment, SpareWorksheet
from sparebook.config import Item

STATE_LABEL = "DECLARED — FALLBACK, PACKING, DEVICE, AND PERFORMANCE STATUS UNVERIFIED"


@dataclass(frozen=True)
class OutputBundle:
    """The four generated files for one declared Sparebook worksheet."""

    output_dir: Path
    manifest: Path
    items_csv: Path
    fallbacks_csv: Path
    plan_markdown: Path

    def files(self) -> tuple[Path, Path, Path, Path]:
        """Return generated packet files in a stable order."""

        return (self.manifest, self.items_csv, self.fallbacks_csv, self.plan_markdown)


def write_bundle(worksheet: SpareWorksheet, output_dir: Path) -> OutputBundle:
    """Write a new declaration packet while refusing any existing output directory."""

    destination = Path(output_dir)
    if destination.exists():
        raise FileExistsError(f"output directory already exists: {destination}")
    items_csv = _render_items_csv(worksheet)
    fallbacks_csv = _render_fallbacks_csv(worksheet)
    plan_markdown = _render_plan_markdown(worksheet)
    generated_hashes = {
        "SPARE_ITEMS.csv": _sha256_bytes(items_csv.encode("utf-8")),
        "SPARE_FALLBACKS.csv": _sha256_bytes(fallbacks_csv.encode("utf-8")),
        "SPARE_PLAN.md": _sha256_bytes(plan_markdown.encode("utf-8")),
    }
    manifest = _render_manifest(worksheet, generated_hashes)

    destination.mkdir(parents=True, exist_ok=False)
    manifest_path = destination / "SPARE_MANIFEST.md"
    items_path = destination / "SPARE_ITEMS.csv"
    fallbacks_path = destination / "SPARE_FALLBACKS.csv"
    plan_path = destination / "SPARE_PLAN.md"
    manifest_path.write_text(manifest, encoding="utf-8")
    items_path.write_text(items_csv, encoding="utf-8")
    fallbacks_path.write_text(fallbacks_csv, encoding="utf-8")
    plan_path.write_text(plan_markdown, encoding="utf-8")
    return OutputBundle(
        output_dir=destination,
        manifest=manifest_path,
        items_csv=items_path,
        fallbacks_csv=fallbacks_path,
        plan_markdown=plan_path,
    )


def _render_items_csv(worksheet: SpareWorksheet) -> str:
    """Render each supplied item with only calculated declared fallback-link counts."""

    warning_map = _warning_map(worksheet.warnings)
    link_counts, covered_counts = _item_link_counts(worksheet.assessments)
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream,
        fieldnames=(
            "id",
            "label",
            "category",
            "criticality",
            "declared_pack_status",
            "declared_fallback_link_count",
            "declared_available_packed_fallback_link_count",
            "notes",
            "warnings",
        ),
        lineterminator="\n",
    )
    writer.writeheader()
    for item in worksheet.plan.items:
        writer.writerow(
            {
                "id": item.id,
                "label": item.label,
                "category": item.category,
                "criticality": item.criticality,
                "declared_pack_status": item.declared_pack_status,
                "declared_fallback_link_count": link_counts.get(item.id, 0),
                "declared_available_packed_fallback_link_count": covered_counts.get(item.id, 0),
                "notes": item.notes,
                "warnings": "; ".join(warning_map.get(item.id, ())),
            }
        )
    return stream.getvalue()


def _render_fallbacks_csv(worksheet: SpareWorksheet) -> str:
    """Render supplied fallback relationships and their narrow declared-coverage result."""

    warning_map = _warning_map(worksheet.warnings)
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream,
        fieldnames=(
            "id",
            "primary_item_id",
            "fallback_item_id",
            "declared_relationship",
            "availability",
            "fallback_item_declared_pack_status",
            "declared_coverage",
            "notes",
            "warnings",
        ),
        lineterminator="\n",
    )
    writer.writeheader()
    for assessment in worksheet.assessments:
        fallback = assessment.fallback
        writer.writerow(
            {
                "id": fallback.id,
                "primary_item_id": fallback.primary_item_id,
                "fallback_item_id": fallback.fallback_item_id,
                "declared_relationship": fallback.declared_relationship,
                "availability": fallback.availability,
                "fallback_item_declared_pack_status": assessment.fallback_item.declared_pack_status,
                "declared_coverage": _yes_no(assessment.declared_coverage),
                "notes": fallback.notes,
                "warnings": "; ".join(warning_map.get(fallback.id, ())),
            }
        )
    return stream.getvalue()


def _render_plan_markdown(worksheet: SpareWorksheet) -> str:
    """Render a human-readable declaration review without presenting a rig as resilient or ready."""

    context = worksheet.plan.context
    link_counts, covered_counts = _item_link_counts(worksheet.assessments)
    return (
        "# Declared fallback review\n\n"
        f"**State:** `{STATE_LABEL}`\n\n"
        "## Declared context\n\n"
        f"- Title: {_markdown_cell(context.title)}\n"
        f"- Review note: {_markdown_cell(context.review_note)}\n\n"
        "## Declared coverage rule\n\n"
        "A fallback link is labelled `yes` only when its supplied availability is "
        "`declared_available` and its supplied fallback item pack status is `declared_packed`. "
        "This is a declaration-state comparison only. It is not a compatibility, presence, "
        "condition, connection, recovery, or performance check.\n\n"
        "## Declared item rows\n\n"
        "| Item | Category | Criticality | Declared pack status | Fallback links | "
        "Available + packed links | Notes |\n"
        "| --- | --- | --- | --- | ---: | ---: | --- |\n"
        f"{_render_item_rows(worksheet.plan.items, link_counts, covered_counts)}\n\n"
        "## Declared fallback links\n\n"
        "| Fallback ID | Primary item | Fallback item | Relationship | Availability | "
        "Fallback item pack status | Declared coverage | Notes |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        f"{_render_fallback_rows(worksheet.assessments)}\n\n"
        "## Warnings needing evidence\n\n"
        f"{_render_warning_list(worksheet.warnings)}"
        "## Boundary\n\n"
        "This packet organizes supplied fallback and packing declarations. It does not establish "
        "that a fallback setup is present or will work, that a device is available, packed, "
        "compatible, configured, charged, connected, maintained, safe, or suitable, or that a "
        "performance is ready.\n"
    )


def _render_item_rows(
    items: tuple[Item, ...], link_counts: dict[str, int], covered_counts: dict[str, int]
) -> str:
    """Render supplied item rows in source-plan order."""

    return "\n".join(
        (
            f"| {_markdown_cell(item.label)} | {_markdown_cell(item.category)} | "
            f"{_markdown_cell(item.criticality)} | {_markdown_cell(item.declared_pack_status)} | "
            f"{link_counts.get(item.id, 0)} | {covered_counts.get(item.id, 0)} | "
            f"{_markdown_cell(item.notes)} |"
        )
        for item in items
    )


def _render_fallback_rows(assessments: tuple[FallbackAssessment, ...]) -> str:
    """Render supplied fallback links in source-plan order."""

    return "\n".join(
        (
            f"| {_markdown_cell(assessment.fallback.id)} | "
            f"{_markdown_cell(assessment.primary_item.label)} | "
            f"{_markdown_cell(assessment.fallback_item.label)} | "
            f"{_markdown_cell(assessment.fallback.declared_relationship)} | "
            f"{_markdown_cell(assessment.fallback.availability)} | "
            f"{_markdown_cell(assessment.fallback_item.declared_pack_status)} | "
            f"{_yes_no(assessment.declared_coverage)} | "
            f"{_markdown_cell(assessment.fallback.notes)} |"
        )
        for assessment in assessments
    )


def _render_warning_list(warnings: tuple[str, ...]) -> str:
    """Render a stable none-observed line or exact declaration warning labels."""

    if not warnings:
        return "No fallback warning labels were calculated from supplied declarations.\n\n"
    return "".join(f"- {_markdown_cell(warning)}\n" for warning in warnings) + "\n"


def _render_manifest(worksheet: SpareWorksheet, generated_hashes: dict[str, str]) -> str:
    """Render source-plan provenance and a strong no-readiness/no-safety boundary."""

    source_hash = _sha256_file(worksheet.plan.source_path)
    critical_count = sum(item.criticality == "critical" for item in worksheet.plan.items)
    uncovered_critical_count = len(worksheet.critical_items_without_declared_coverage)
    covered_critical_count = critical_count - uncovered_critical_count
    return (
        "# Sparebook manifest\n\n"
        f"**State:** `{STATE_LABEL}`\n\n"
        "## Declared source plan\n\n"
        f"- Plan file name: `{worksheet.plan.source_path.name}`\n"
        f"- Plan SHA-256: `{source_hash}`\n"
        f"- Declared item rows: `{len(worksheet.plan.items)}`\n"
        f"- Declared fallback links: `{len(worksheet.assessments)}`\n"
        f"- Declared critical item rows: `{critical_count}`\n"
        f"- Critical rows with an available + packed declaration: `{covered_critical_count}`\n"
        f"- Critical rows without that declaration: `{uncovered_critical_count}`\n\n"
        "## Boundary\n\n"
        "This packet calculates supplied declaration states only. It does not establish that a "
        "fallback setup is present or will work, is compatible, available, packed, configured, "
        "charged, connected, maintained, safe, complete, or ready. It does not verify devices, "
        "software, data, cables, power, venue resources, recovery timing, or performance "
        "status.\n\n"
        "## Generated files\n\n"
        f"- `SPARE_ITEMS.csv` — SHA-256 `{generated_hashes['SPARE_ITEMS.csv']}`\n"
        f"- `SPARE_FALLBACKS.csv` — SHA-256 `{generated_hashes['SPARE_FALLBACKS.csv']}`\n"
        f"- `SPARE_PLAN.md` — SHA-256 `{generated_hashes['SPARE_PLAN.md']}`\n"
    )


def _item_link_counts(
    assessments: tuple[FallbackAssessment, ...],
) -> tuple[dict[str, int], dict[str, int]]:
    """Count supplied fallback links and available-plus-packed states per primary item."""

    link_counts: dict[str, int] = {}
    covered_counts: dict[str, int] = {}
    for assessment in assessments:
        primary_id = assessment.primary_item.id
        link_counts[primary_id] = link_counts.get(primary_id, 0) + 1
        if assessment.declared_coverage:
            covered_counts[primary_id] = covered_counts.get(primary_id, 0) + 1
    return link_counts, covered_counts


def _warning_map(warnings: tuple[str, ...]) -> dict[str, tuple[str, ...]]:
    """Group warning labels by their trailing globally unique item or fallback identifier."""

    grouped: dict[str, list[str]] = {}
    for warning in warnings:
        label, separator, identifier = warning.partition(":")
        if not separator or not identifier:
            continue
        grouped.setdefault(identifier, []).append(f"{label}:{identifier}")
    return {identifier: tuple(labels) for identifier, labels in grouped.items()}


def _yes_no(value: bool) -> str:
    """Render a calculated boolean without promoting it to a real-world state claim."""

    return "yes" if value else "no"


def _markdown_cell(value: object) -> str:
    """Keep supplied text in Markdown without letting it change table structure."""

    return (
        str(value)
        .replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r\n", "<br>")
        .replace("\n", "<br>")
    )


def _sha256_file(path: Path) -> str:
    """Hash a local source plan without changing it."""

    return _sha256_bytes(path.read_bytes())


def _sha256_bytes(data: bytes) -> str:
    """Return a lowercase SHA-256 digest."""

    return sha256(data).hexdigest()
