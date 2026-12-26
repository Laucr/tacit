---
name: plumb
description: Read-only version drift sensor across .claude/{prds,plans,reports}/*.md. Compares frontmatter (or inferred legacy versions) to flag stale plans, builds, and bailiff verdicts. Never modifies source artifacts.
---

# Plumb — Artifact Drift Sensor

From the target project, resolve scripts against the installed skills directory. Run `python3 plumb/scripts/drift_check.py [--feature <slug>] [--strict] [--legacy-quiet] [--report] [--root <dir>]`.

See `python3 plumb/scripts/drift_check.py --help` for options. All version comparison, legacy inference (`~`), `superseded` filtering, and `--strict` exit behavior are implemented and unit-tested in `drift_check.py`.

## What to Do With Drift (Judgment)
- **`STALE` plan:** if the PRD change was minor, recommend reconciling the plan and its `prd_version`. For a requirements change, suggest `blueprint amend`.
- **`STALE` build / bailiff:** recommend rebuilding or verifying against the current PRD. Preserve historical evidence.
- **`WARN` / `LEGACY`:** inferred from legacy body/filename without frontmatter; offer opt-in frontmatter retrofit, never auto-mutate files.
- **Read-only:** never auto-fix drift during a `plumb` run.

## Shared project utilities

Other workflows use `plumb/scripts/ledger.py` (read, update with automatic archival, validate) and `plumb/scripts/validate_artifacts.py` (validate one or more versioned artifacts, or `--mermaid-only` for diagrams). These run independently of drift checks. Only the explicit `--report` option writes a drift summary.
