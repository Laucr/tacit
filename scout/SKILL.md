---
name: scout
description: Establish a project's convention baseline, inspect changes since a recorded Git commit, or apply reviewed drift decisions. Supports any stack with extra detectors for Go. Use for persistent convention tracking and drift reviews.
---

# Scout

Choose `init`, `inspect` or `apply`. Default to inspect for a drift request. Run from the target project, resolving script paths against the installed skills directory. Store project state under `.claude/`. All `memory/`, `analyses/` and `rules/` paths below are relative to that directory. Never advance the baseline during inspection.

## Init — establish a baseline

When asked to onboard for convention tracking, identify entry points, languages, package boundaries, interfaces, test patterns and dependencies. Sample representative code and cite real paths and lines. Distinguish enforced conventions from incidental examples. For Go include error handling, logging, context, cleanup, naming and types.

Record the branch, date, full HEAD hash and structure in `memory/current.md`. Capture actionable conventions with matching globs in `rules/<project>-dev-conventions.mdc`. Preserve existing user rules and never reset an existing baseline without authorization. Keep detailed examples in `analyses/conventions.md` and a structure map in `analyses/repo_structure.md` only when useful.

## Inspect — report only

- Read the baseline and convention files. If missing, suggest `scout init`. Resolve the old commit and current HEAD, check ancestry and report unavailable history or a divergent branch. Distinguish working-tree edits from committed drift.
- Review `git diff --name-status <old>..<head>` and relevant patches for structural, convention, dependency and public interface changes. Use the project's native tests or tooling as appropriate. For Go, supplement this with [the detector commands](references/go.md). If the commits match, report that there is no committed drift.
- Read `python3 plumb/scripts/ledger.py read` to identify intentional changes. Save only a new report under `memory/history/drift/<safe-branch>-<short-head>-<YYYYMMDDTHHMM>.md`. Use a filename-safe branch name and never overwrite a report.
- Include `**Branch:**`, `**Previous:**` and `**Commit:**` with the compared hashes, date, evidence and severity. Under `## Recommendations` write rows like `- [ ] [DECIDE] Update the documented error convention in …`. Mark documented intentional changes `[PLANNED]`. When no decisions are needed write `No actionable recommendations.` under the heading. Present the report for review. Resolve remaining choices as `[UPDATE]` (revise rules), `[SMELL]` (log a concern) or `[PLANNED]` (no action).

## Apply — authorized decisions only

1. Require the owner's selection or approval of the specific report and decisions. Check the previous hash against the saved baseline and the reviewed commit against HEAD. If they diverge, inspect again before applying. Record explicit decisions in the report, including decisions for untagged legacy rows. Run `node scout/scripts/parse_report.js <report.md>`. Stop on parse errors, unresolved choices or an already applied report.
2. Apply only approved updates to the rules, examples and structure notes. Append approved smells under Known Smells, highlighting recurring concerns. Skip planned items. Validate the ledger with `python3 plumb/scripts/ledger.py validate`.
3. After successful synchronization, advance `current.md` to the reviewed commit and prepend `**Status:** APPLIED`, actor and timestamp to the report. For requested compaction run `node scout/scripts/compact_history.js .claude/memory/history/drift`. Keep pending reports intact.
