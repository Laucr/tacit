---
name: inquest
description: Post-deploy failure investigator OR bailiff finding triager. Two modes — smoke (three-way diff PRD ↔ code ↔ smoke; diagnosis only) and triage (independently verify each bailiff finding, fix real scoped bugs in place, reject false positives, flip bailiff status). Never invokes other skills.
---

# Inquest — Post-Deploy Diagnosis & Bailiff Triage

Standalone investigator. Never invokes `pivot`, `bailiff`, or `builder`. Reports always stack at `.claude/reports/<slug>-inquest-r<N>.md` (never overwrite).

Under subagent transport, follow `.agents/inquest.md` (one-line return contract, log missing trigger details under `Unknowns`).

## Step 0 — Context & Mode Selection
- Read ledger: `python3 charter/scripts/ledger.py read`.
- Pick mode:
  - **Mode A (Smoke):** runtime/staging/prod failure observed against spec. Diagnosis only — do not edit code.
  - **Mode B (Triage):** bailiff report path provided (abort if `status: superseded`). Independently verify every `F<n>`/`W<n>`/`S<n>` finding.

## Mode A — Smoke Investigation
1. Anchor on failure: slug, observed behavior, expected behavior, environment (`smoke|staging|prod|code-review`).
2. Run `python3 plumb/scripts/drift_check.py --feature <slug>` and load PRD, plan, build report, and latest bailiff report.
3. Trace current code paths at HEAD (`file:line`), checking guards and silent fallbacks.
4. Build three-way diff (`PRD says (§id)` ↔ `Code does (file:line)` ↔ `Smoke saw`) and classify:
   - `code-bug` — code contradicts PRD
   - `spec-stale` — PRD contradicts current real behavior/requirements
   - `spec-gap` — PRD silent on the failing edge case
   - `environment` — config, credentials, or external infra
   - `inconclusive` — insufficient evidence
5. Write report using `references/inquest-report-template.md`.

## Mode B — Bailiff Triage
1. Parse every finding (`F<n>`, `W<n>`, `S<n>`) from the target bailiff report; reload cited PRD `§id` and HEAD `file:line`.
2. Independently verify each finding (re-run command/grep/read) and classify:
   - `CONFIRMED_FIXED` — real bug, scoped fix applied & locally re-verified
   - `CONFIRMED_DEFERRED` — real bug, too wide to fix safely in triage
   - `REJECTED_NOT_REAL` — false positive or already fixed at HEAD
   - `REJECTED_SPEC` — code matches reality, spec is wrong/stale
   - `REJECTED_ENV` — environment/tooling artifact
3. **Mechanical triage guardrails (no exceptions):**
   - Downgrade to `CONFIRMED_DEFERRED` if fix touches `>3` files, adds dependencies, changes exported interfaces, or lacks a concrete `file:line`/repro.
   - Edit ONLY files/functions named by `CONFIRMED_FIXED` findings; run local targeted re-verification only (never the full test suite).
4. Flip bailiff frontmatter cleanly (never edit bailiff body):
   `python3 inquest/scripts/update_bailiff_status.py <bailiff-report> --inquest-ref <inquest-path> --findings-json '<json>'`
5. Write report using `references/inquest-triage-template.md`.

## Finalize (Both Modes)
- Validate: `python3 .scripts/validate_artifacts.py <inquest-report>`.
- Update ledger: `python3 charter/scripts/ledger.py update --section Inquest --text "- **<slug>** (<date>, <commit>): <mode> — <outcome>"`.
