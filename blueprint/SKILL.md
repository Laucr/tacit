---
name: blueprint
description: Create, amend, or review a versioned PRD and implementation plan for complex changes or when a durable specification is requested. Use for requirements changes that affect existing plans and verification. Ordinary implementation can proceed directly.
---

# Blueprint

Choose the mode from the request. Work from the project root and resolve script paths against the installed skills directory. Read `python3 plumb/scripts/ledger.py read` for prior decisions when available. Keep implementation separate from design unless the user requested both.

## Create

- Trace the relevant behavior, contracts, tests and constraints in the repository. Identify assumptions that could materially affect scope or compatibility. Ask only about unresolved decisions.
- Use the [PRD](references/prd-template.md) and [plan](references/plan-template.md) for `.claude/prds/<slug>.md` and `.claude/plans/<slug>.md`. Use kebab-case slugs, stable §N.M identifiers and testable acceptance criteria. Preserve user constraints and omit irrelevant sections.
- Tie plan items to requirements, concrete paths, interfaces, tests and trade-offs. Set `prd_version` to the PRD version. Respect requested approval points without repeating settled questions.

## Amend

1. Read the existing spec, plan, prior amendments and drift output from `python3 plumb/scripts/drift_check.py --feature <slug>`. Identify the old and new behavior and affected §IDs.
2. Append the next [amendment](references/amendment-template.md) at `.claude/amendments/<slug>-r<N>.md`. Never overwrite a prior amendment. Link it in the PRD's Amendments section. Preserve section IDs, mark removals in place and assign fresh IDs for additions.
3. For wording-only clarifications keep the version and downstream validity. For additive behavior increment the minor version. For breaking changes increment the major version and reset the minor to zero. Update the PRD date, displayed version and `last_aligned`.
4. On behavioral changes mark affected current plans, builds and verdicts `status: stale` with `stale_since` set to the new version. Retain report bodies and superseded history. For legacy files without metadata, flag drift explicitly. Revise a plan when requested, increment its version and align its PRD reference. Never represent earlier builds or verdicts as newly verified.

## Review

Review read-only. Compare requirements with the plan and actual interfaces. Report contradictions, missing tests, unstated assumptions and stale dependencies with §IDs and file locations. Identify what is already covered. Propose changes separately.

## Check and hand off

Validate PRDs and plans with `python3 plumb/scripts/validate_artifacts.py <paths...>` and recheck drift. Explain stale results after amendments. On create or amend record decisions using `python3 plumb/scripts/ledger.py update --section Blueprint --text "<slug, decisions, open issues>"`.

For implementation against a versioned spec, use the [build report template](references/build-report-template.md). For a requested architecture report, the [analysis template](references/analysis-template.md) and `bash blueprint/scripts/collect_metrics.sh [--scope <subpath>]` are optional. Only metrics need `tokei`.
