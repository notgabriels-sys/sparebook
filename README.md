# Sparebook

Offline, declaration-only fallback coverage and packing-review packets for hardware-live planning.

Sparebook reads a TOML plan of declared live-rig items and declared fallback links. It organizes
which critical primary rows have a supplied fallback link that is marked available and whose
fallback item is marked packed. That is a narrow declaration-state comparison, not a claim that a
spare exists, fits, works, or can recover a performance.

**Every result remains deliberately unverified:**

`DECLARED — FALLBACK, PACKING, DEVICE, AND PERFORMANCE STATUS UNVERIFIED`

## What it calculates

For each declared fallback link, Sparebook labels `declared_coverage = yes` only when both supplied
conditions are true:

```text
fallback.availability == "declared_available"
fallback_item.declared_pack_status == "declared_packed"
```

It then emits declaration-review labels for:

- A fallback link not marked `declared_available`.
- A fallback item not marked `declared_packed`.
- A critical primary item without any available-and-packed fallback declaration.
- One supplied fallback item declared against more than one critical primary item.

The last label is a manual-review prompt, not an assertion that shared use is wrong or impossible.
Sparebook never changes a plan, a device, an inventory record, or any real packing state.

## What it does not do

This is not a redundancy test, technical compatibility check, maintenance check, stage plan, or
performance-ready gate. A `yes` result is not proof that a fallback is present, works, matches the
primary, has current data/configuration, can be connected in time, or is safe.

Sparebook does not verify devices, firmware/software, data, patches, cables, power, charging,
batteries, venue resources, compatibility, configuration, availability, packing, ownership,
maintenance, recovery timing, safety, or performance state.

## Install

Sparebook needs Python 3.11 or newer and has no runtime dependencies.

```bash
python -m pip install sparebook
```

For a local checkout:

```bash
python -m pip install -e .
```

## Try the fictional example

The example is entirely synthetic. It is not a real equipment list, backup plan, packing record,
or show recommendation.

```bash
sparebook check examples/synthetic-sparebook.toml
sparebook build examples/synthetic-sparebook.toml --output ./sparebook-packet
```

`check` reports supplied/derived declaration counts without writing output. `build` creates a new
folder and refuses to overwrite an existing one.

## Plan format

```toml
[plan]
title = "Synthetic live fallback study"
review_note = "Fictional declarations only; evidence is still required."

[[items]]
id = "primary-device"
label = "Synthetic primary device"
category = "instrument"
criticality = "critical" # either "critical" or "routine"
declared_pack_status = "declared_packed"
notes = "Fictional item declaration only."

[[items]]
id = "backup-device"
label = "Synthetic backup device"
category = "instrument"
criticality = "routine"
declared_pack_status = "declared_packed"
notes = "Fictional item declaration only."

[[fallbacks]]
id = "primary-backup"
primary_item_id = "primary-device"
fallback_item_id = "backup-device"
declared_relationship = "backup" # either "backup" or "substitute"
availability = "declared_available"
notes = "Fictional fallback declaration only."
```

The schema is deliberately strict:

- `plan` needs `title` and `review_note`.
- Each `items` row needs `id`, `label`, `category`, `criticality`, `declared_pack_status`, and
  `notes`.
- Each `fallbacks` row needs `id`, `primary_item_id`, `fallback_item_id`,
  `declared_relationship`, `availability`, and `notes`.
- IDs must be nonblank and unique across both item and fallback rows.
- Every fallback link must reference two different declared items.
- `criticality` is exactly `critical` or `routine`.
- Pack status is exactly `declared_packed`, `declared_not_packed`, or `declared_unknown`.
- Fallback availability is exactly `declared_available`, `declared_unavailable`, or
  `declared_unknown`.
- Unknown or missing fields are rejected instead of silently assumed.

## Generated packet

`build` creates exactly four files in a new directory:

| File | Contents |
| --- | --- |
| `SPARE_MANIFEST.md` | State label, source-plan filename/SHA-256, output hashes, boundary |
| `SPARE_ITEMS.csv` | Item rows with calculated fallback-link counts and warning labels |
| `SPARE_FALLBACKS.csv` | Links, declaration states, and calculated `yes`/`no` labels |
| `SPARE_PLAN.md` | Human-readable review, labels, and strong boundary |

The plan is read only. The manifest records its filename rather than an absolute local path.

## Development

```bash
python -m pytest -q
python -m ruff check src tests
python -m ruff format --check src tests
python -m build --no-isolation
```

## License

MIT. See [LICENSE](LICENSE).

---

---

<!-- funnel-footer -->
Part of the Gabriel Tools + Code catalog — [browse all tools, products, repositories, and services](https://gabriel-tools-and-code.notgabriels960914.chatgpt.site/).

Free and open source: [theme-contrast](https://github.com/notgabriels-sys/theme-contrast) (WCAG contrast checking for colour themes) · [htmlshot](https://github.com/notgabriels-sys/htmlshot) (HTML → exact-size PNG/PDF) · [50 dark themes for Claude Code](https://github.com/notgabriels-sys/claude-code-50-dark-themes).

Hologram People soundware and Gabriel audio/product work are linked from the master catalog above.

Mixing and mastering enquiries — [public preview](https://gabriel-mixing-and-mastering-d1dmyt.v2.appdeploy.ai/).
