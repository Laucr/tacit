---
name: pivot
description: Handle a mid-flight requirements change. Logs an append-only amendment (.claude/amendments/<slug>-r<N>.md), bumps the PRD in place while preserving §id handles, marks downstream plan/build/bailiff artifacts stale, and optionally re-emits the plan. Never edits code or runs builder/bailiff.
---

# Pivot — Mid-Flight Requirements Change

Standalone, legacy-tolerant spec reconciler. Never edits implementation/test code, never auto-runs `builder`/`bailiff`, and never edits prior `.claude/amendments/<slug>-r*.md` files.

## Workflow
1. **Triage change class:**
   - **Clarification** (no behavioral change): edit PRD in place (optional patch bump), sync `prd_version` without invalidating downstream.
   - **Additive** (minor bump `X.Y → X.(Y+1)`): new requirement; existing behavior intact.
   - **Pivot** (major bump `X.Y → (X+1).0`): breaking change to existing spec/design.
2. **Inspect current state:** run `python3 plumb/scripts/drift_check.py --feature <slug>` and read the PRD, plan, reports, and existing sorted `.claude/amendments/<slug>-r*.md`.
3. **Log amendment (append-only):** write `.claude/amendments/<slug>-r<N>.md` (next sequential `N`) from `references/amendment-template.md` capturing old → new behavior, affected `§id`s, and downstream impact.
4. **Update PRD in place:**
   - Bump `version`, refresh `last_aligned` (offer opt-in frontmatter retrofit if legacy).
   - Preserve existing `§N.M` handles: strike removed ones (`~~§3.2 (removed in v<new>)~~`), assign fresh IDs to new sections, never recycle IDs.
   - Append a row to `## Amendments` linking `../amendments/<slug>-r<N>.md`.
5. **Mark downstream stale (metadata only — never edit report bodies):**
   - For Additive/Pivot, set `status: stale` + `stale_since: <new>` in frontmatter of existing plan/build/bailiff reports (or prepend a single `> **Stale since PRD v<new>**` notice if no frontmatter).
6. **Optional plan re-emit:** ask before re-emitting `.claude/plans/<slug>.md` (if re-emitted, mark prior plan `status: superseded`, preserve unaffected phases).
7. **Verify & Ledger:**
   - Re-run `python3 plumb/scripts/drift_check.py --feature <slug>` and `python3 .scripts/validate_artifacts.py .claude/prds/<slug>.md`.
   - Update Blueprint section via `python3 charter/scripts/ledger.py update --section Blueprint ...`.
