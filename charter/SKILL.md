---
name: charter
description: Memory sync companion to scout. Applies user-approved [UPDATE] and [SMELL] decisions from a drift report to .claude/memory/current.md and .claude/rules/, compacts drift history, and marks the report APPLIED.
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

# Charter — Approved Drift & Memory Sync

The only skill that mutates `.claude/memory/current.md` and `.claude/rules/*-dev-conventions.mdc`. Applies one reviewed `scout` drift report per run.

## Workflow
1. **Parse & validate report:** find the latest non-compacted drift report in `.claude/memory/history/drift/` without `**Status:** APPLIED`, and run:
   `node charter/scripts/parse_report.js <report.md>`
   - Exits non-zero if any `[DECIDE]` items remain unresolved or report is already `APPLIED`. Confirm the parsed update/smell summary with the user before mutating files.
2. **Apply `[UPDATE]` items (Judgment):**
   - Update `current.md` header (`Commit`, `Full hash`, `Date`, `Branch`) and package/structure notes.
   - Edit `.claude/rules/*-dev-conventions.mdc` and `.claude/analyses/conventions.md` in **prescriptive voice** ("always do X", not "some files do X"), updating code examples to match HEAD.
   - Skip noisy patch bumps or routine `file_modified` entries unless they change coding patterns.
3. **Log `[SMELL]` items:** append to `## Known Smells` in `current.md`. If the same smell recurs across 3+ reports, escalate it to the user (propose refactor or deliberate rule change).
4. **Compact history & archives:**
   - Run `node charter/scripts/compact_history.js .claude/memory/history/drift` (threshold 10, keeps newest 20%).
   - If `current.md` exceeds 200 lines, archive oldest `Known Smells` rows beyond 20 into `.claude/memory/history/smells-archive.md`.
   - Validate ledger: `python3 charter/scripts/ledger.py validate`.
5. **Mark applied:** prepend `**Status:** APPLIED`, `**Applied by:** charter`, `**Applied at:** <ISO-8601>` to the processed report.
