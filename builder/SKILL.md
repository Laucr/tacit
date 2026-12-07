---
name: builder
description: Implement features from PRDs, implementation plans, or ad-hoc specs. Runs plumb drift pre-flight, loads project conventions and context ledger, builds cleanly, and writes a structured build report (.claude/reports/<slug>-build.md).
---

# Builder — Spec-Driven Implementation

Builds from `.claude/prds/<slug>.md` + `.claude/plans/<slug>.md` (or a standalone spec).

## Workflow
1. **Load Spec, Rules & Pre-Flight:**
   - Load plan + companion PRD (user scoping overrides take precedence).
   - Read `.claude/rules/*.md*` if present.
   - Read ledger: `python3 charter/scripts/ledger.py read` (note Blueprint rationale & prior Bailiff findings).
   - Run `python3 plumb/scripts/drift_check.py --feature <slug>`. If `STALE`, pause and confirm with the user before building against drifted artifacts.
2. **Explore & Decompose:**
   - Read files referenced in the plan's `## The Work` bullets and trace call chains/symbols before editing.
   - Break work into ordered tasks; ask when spec ambiguity has material consequences.
3. **Implement & Verify:**
   - Match existing codebase style and `.claude/rules`. Keep changes minimal and faithful to the spec; raise contradictions before deviating.
   - Run tests from the plan's `## Testing` section (and repo checks); flag any open questions or materialized trade-offs.
4. **Build Report, Validate & Ledger:**
   - Write `.claude/reports/<slug>-build.md` using `references/build-report-template.md` (set `prd_version` and `plan_version`; explain *why* for any plan deviations or trade-offs; match `Files Changed` to `git diff`).
   - Validate: `python3 .scripts/validate_artifacts.py .claude/reports/<slug>-build.md`.
   - Update ledger: `python3 charter/scripts/ledger.py update --section Builder --text "- **<slug>** (<date>, <commit>): <summary; divergences; tech debt>"`.
