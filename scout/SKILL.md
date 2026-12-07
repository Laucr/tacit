---
name: scout
description: Read-only Go codebase drift detector. Compares git diff and Go sources since the last recorded commit in .claude/memory/current.md against stored conventions and writes a drift report for user review. Never modifies rules or memory.
allowed-tools: Read, Grep, Glob, Bash, Write
---

# Scout — Codebase Drift Detection

Detects structural, convention, dependency, and interface drift since `.claude/memory/current.md`. Writes ONLY to `.claude/memory/history/drift/<branch>-<hash>-<YYYYMMDDTHHMM>.md` (and bootstraps `current.md` if missing). Never modifies `.claude/rules/` or existing reports.

## Workflow
1. **Prerequisites & anchor:** verify `.claude/rules/*-dev-conventions.mdc` exists (else tell user to run `warmup`). Read commit hash from `.claude/memory/current.md`; stop if `stored == HEAD`.
2. **Run detectors in parallel** (all accept `<old-hash> <new-hash>` or git args — see script headers):
   - `node scout/scripts/go/detect_structural.js`
   - `node scout/scripts/go/detect_conventions.js`
   - `node scout/scripts/go/detect_dependencies.js`
   - `node scout/scripts/go/detect_interfaces.js`
3. **Read context ledger:** `python3 charter/scripts/ledger.py read` — cross-check Blueprint decisions to mark intentional changes `[PLANNED]` instead of `[DECIDE]`.
4. **Filter & emit report:** pipe findings into `node scout/scripts/go/severity_filter.js --branch <branch> --hash <short-head> --old-hash <old-hash> --date <YYYY-MM-DD>` and save to `.claude/memory/history/drift/<branch>-<hash>-<YYYYMMDDTHHMM>.md`.
5. **User review gate:** present findings so the user can tag each `[DECIDE]` item `[UPDATE]`, `[SMELL]`, or `[PLANNED]`. Never mutate rules yourself — hand off to `charter`.
