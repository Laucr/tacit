---
name: plumb
description: Read-only version drift sensor across .claude/{prds,plans,reports}/*.md. Compares frontmatter (or inferred legacy versions) to flag stale plans, builds, and bailiff verdicts. Never modifies source artifacts.
---

# Plumb — Artifact Drift Sensor

Run `python3 plumb/scripts/drift_check.py [--feature <slug>] [--strict] [--legacy-quiet] [--report] [--root <dir>]`.

See `python3 plumb/scripts/drift_check.py --help` for options. All version comparison, legacy inference (`~`), `superseded` filtering, and `--strict` exit behavior are implemented and unit-tested in `drift_check.py`.

## What to Do With Drift (Judgment)
- **`STALE` plan:** if the PRD change was minor, edit the plan in place and bump `prd_version`; if requirements moved materially, route to `pivot`.
- **`STALE` build / bailiff:** re-run `builder` or `bailiff` against the current PRD — or if the code already matches and only metadata lagged, confirm with the user before bumping `prd_version`.
- **`WARN` / `LEGACY`:** inferred from legacy body/filename without frontmatter; offer opt-in frontmatter retrofit, never auto-mutate files.
- **Read-only:** never auto-fix drift during a `plumb` run.
