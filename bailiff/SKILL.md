---
name: bailiff
description: Spec-driven verification with independent contract-level testing. Enforces what a PRD, plan, or spec promises against actual implementation code. Use when the user asks to verify an implementation, audit code against a spec, or check if a feature was built as specified.
---

# Bailiff — Adversarial Spec Verification

Verifies implementation against spec. Adversarial stance: enforce what the spec promises, not what the code happens to do.

## Output & Transport
- Write `.claude/reports/<slug>-bailiff.md` (subsequent rounds: `-r<N>.md`; mark prior rounds `status: superseded`).
- Under subagent transport (`.agents/bailiff.md`), record ambiguities as `WARN` (never prompt) and return the one-line contract only.

## Workflow

1. **Pre-flight & Ledger** — resolve helper paths from the installed skills directory.
   - Run `python3 plumb/scripts/drift_check.py --feature <slug>`. If `STALE`, flag before verifying.
   - Read context ledger: `python3 plumb/scripts/ledger.py read`.

2. **Phase 1 — Expectation Checklist (Spec-First, Code-Second)**
   - Read PRD, plan, and build report ONLY — do NOT read implementation bodies yet.
   - Extract concrete, testable expectations (happy path, error/edge cases, state/side effects, Trade-offs, Not Doing) with PRD `§id` citations.
   - If the spec involves DB/Mongo/Kafka/Spark/Rainbow or hot-path retry/concurrency budgets, read `references/perf-pitfalls.md` and add matching pitfalls (`### F<n>: perf-pitfall #<N> — <short title>`).
   - Resolve material ambiguities before testing. Use established acceptance criteria directly.

3. **Phase 1.5 — Static Checks**
   - From the target project run `bash bailiff/scripts/check_all.sh [changed.go ...]` using the installed script path. This runs all common checks over tracked files and harness directories, plus all four Go checks when given changed Go paths. Review every JSON line. Exit 1 indicates findings. Investigate checker errors before issuing a verdict.
   - Any `error`-severity static finding blocks `PASS` (enforced by `plumb/scripts/validate_artifacts.py`). Never echo raw secret literals in the report.

4. **Phase 2 — Contract Tests**
   - Read ONLY contract surfaces (protos, OpenAPI, exported signatures, existing test fixtures/helpers) — never implementation bodies.
   - Write independent black-box tests from the expectation checklist. Mark genuinely non-automatable items `SKIP` with reason.
   - If tests fail to compile due to minor naming mismatch, fix the test call site; if a required symbol is missing, mark `FAIL`.

5. **Phase 3 — Run, Diagnose & Residue Check**
   - Run contract tests; now read implementation code to diagnose each failure as `Missing implementation | Wrong behavior | Spec ambiguity | Test issue`.
   - Audit diff coverage for unmentioned dead paths or semantic pre-thinking residue that `check_prethink.js` misses.

6. **Phase 4 — Verdict, Validate & Ledger**
   - Write report using `references/bailiff-report-template.md`.
   - Verdict: `PASS` (0 `FAIL`, 0 `error` static), `PARTIAL` (core works, some failures), `FAIL` (critical/majority unmet).
   - Validate: `python3 plumb/scripts/validate_artifacts.py <report>`.
   - Update ledger: `python3 plumb/scripts/ledger.py update --section Bailiff --text "- **<slug>** (<date>, <commit>): <verdict> — <key findings>"`.
