---
name: blueprint
description: Pre-implementation design workflow. Explores the codebase, drafts a versioned PRD (.claude/prds/<slug>.md) and Carmack-style implementation plan (.claude/plans/<slug>.md), and updates the context ledger without writing implementation code.
---

# Blueprint — Design-First PRD & Plan

Never writes implementation code. Outputs `.claude/prds/<slug>.md` and `.claude/plans/<slug>.md` (kebab-case `<slug>`).

## Workflow
1. **Context & Triage:**
   - Read ledger: `python3 charter/scripts/ledger.py read` (factor prior Bailiff rejections and Builder debt into the design).
   - Triage user input: vague intent → explore first and surface inferences; constraint-heavy → preserve every constraint verbatim; detailed spec → validate against actual codebase.
2. **Explore & Draft PRD:**
   - Trace analogous features, call chains, protos/APIs, and existing conventions before drafting.
   - Write `.claude/prds/<slug>.md` from `references/prd-template.md` using stable `§N.M` section IDs (never recycle removed IDs). Skip optional sections that don't apply.
   - Present inferences and open design questions (batched); iterate with user until approved. For mid-flight pivots on an already-implemented PRD, route to `pivot`.
3. **Deep Exploration & Plan:**
   - Inspect exact types, function signatures, test patterns, and config files.
   - Write `.claude/plans/<slug>.md` from `references/plan-template.md` (Carmack style: direct problem statement, rejected alternatives, `*`/`+`/`-` work items citing real file paths and PRD `§id`s, honest trade-offs, testing plan, Not Doing).
   - Iterate with user until approved.
4. **Validate & Update Ledger:**
   - Validate artifacts: `python3 .scripts/validate_artifacts.py .claude/prds/<slug>.md .claude/plans/<slug>.md`.
   - Update ledger: `python3 charter/scripts/ledger.py update --section Blueprint --text "- **<slug>** (<date>, <commit>): <key decisions & deferred items>"`.
   - Handoff to `builder`.
