"""Run Sparebook locally without treating declared fallback coverage as operational readiness."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from sparebook.assess import SpareWorksheet, assess_plan
from sparebook.config import ConfigError, load_plan
from sparebook.report import STATE_LABEL, write_bundle


def build_parser() -> argparse.ArgumentParser:
    """Create the small explicit command surface for local declaration packets."""

    parser = argparse.ArgumentParser(
        prog="sparebook",
        description="Review declared live-rig fallback and packing states locally.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="Read a plan and print a non-writing summary.")
    check.add_argument("plan", type=Path, help="Path to a declared Sparebook TOML plan.")
    build = commands.add_parser("build", help="Write a new declared fallback review packet.")
    build.add_argument("plan", type=Path, help="Path to a declared Sparebook TOML plan.")
    build.add_argument(
        "--output",
        type=Path,
        required=True,
        help="New output directory for the packet; it must not already exist.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the selected declaration check or packet write and return a shell-safe status."""

    arguments = build_parser().parse_args(argv)
    try:
        worksheet = assess_plan(load_plan(arguments.plan))
        if arguments.command == "check":
            _write_check_summary(worksheet)
            return 0
        bundle = write_bundle(worksheet, arguments.output)
    except (ConfigError, FileExistsError, OSError, TypeError, ValueError) as error:
        print(f"Sparebook error: {error}", file=sys.stderr)
        return 1
    print(f"Wrote declared fallback review packet: {bundle.output_dir}")
    return 0


def _write_check_summary(worksheet: SpareWorksheet) -> None:
    """Print declaration counts and labels without writing a packet."""

    critical_count = sum(item.criticality == "critical" for item in worksheet.plan.items)
    uncovered_count = len(worksheet.critical_items_without_declared_coverage)
    covered_count = critical_count - uncovered_count
    print(STATE_LABEL)
    print(f"Declared item rows: {len(worksheet.plan.items)}")
    print(f"Declared fallback links: {len(worksheet.assessments)}")
    print(f"Declared critical item rows: {critical_count}")
    print(f"Critical rows with available + packed fallback declarations: {covered_count}")
    print(f"Critical rows without that declaration: {uncovered_count}")
    print(f"Fallback warning labels: {len(worksheet.warnings)}")
    print("No packet was written.")


if __name__ == "__main__":  # pragma: no cover - exercised through the console entry point
    raise SystemExit(main())
