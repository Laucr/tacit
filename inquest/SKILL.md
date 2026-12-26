---
name: inquest
description: Diagnose a runtime failure against a specification or independently triage Bailiff findings. Use for smoke investigations, review-only triage and authorized fixes.
---

# Inquest — Post-Deploy Diagnosis & Bailiff Triage

Run from the target project, resolving helper scripts against the installed skills directory. Reports always stack at `.claude/reports/<slug>-inquest-r<N>.md` (never overwrite).

Under subagent transport, follow `.agents/inquest.md` (one-line return contract, log missing trigger details under `Unknowns`).

## Step 0 — Context & Mode Selection
- Read ledger: `python3 plumb/scripts/ledger.py read`.
- Pick mode:
  - **Mode A (Smoke):** runtime/staging/prod failure observed against spec. Diagnosis only — do not edit code.
  - **Mode B (Triage):** bailiff report path provided (stop on superseded reports and reconcile stale evidence before updating status). Independently verify every `F<n>`/`W<n>`/`S<n>` finding.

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
   - `CONFIRMED_DEFERRED` — real bug outside authorized scope or unsuitable for an immediate fix
   - `REJECTED_NOT_REAL` — false positive or already fixed at HEAD
   - `REJECTED_SPEC` — code matches reality, spec is wrong/stale
   - `REJECTED_ENV` — environment/tooling artifact
3. **Scope and verification:** For a review-only request, report findings in chat and stop here without modifying code, reports or ledger. Otherwise fix only authorized, independently confirmed issues. Defer unresolved design or compatibility decisions. Reproduce the failure and rerun the relevant tests after the fix, including broader suites when warranted.
4. Write and validate a new triage report using `references/inquest-triage-template.md`. Then update only the source report’s triage metadata with the final outcomes:
   `python3 inquest/scripts/update_bailiff_status.py <bailiff-report> --inquest-ref <inquest-path> --findings-json '<json>'`

## Finalize (Both Modes)
- Validate: `python3 plumb/scripts/validate_artifacts.py <inquest-report>`.
- Update ledger: `python3 plumb/scripts/ledger.py update --section Inquest --text "- **<slug>** (<date>, <commit>): <mode> — <outcome>"`.
