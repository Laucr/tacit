---
name: warmup
description: Codebase onboarding for Go repositories. Explores structure, extracts actual coding conventions, and distills them into a prescriptive .claude/rules/{project}-dev-conventions.mdc file. Gate each phase with user sign-off.
allowed-tools: Read, Grep, Glob, Bash, Write, AskUserQuestion
---

# Warmup — Codebase Onboarding

3-phase gated onboarding producing one artifact per phase; confirm each phase with the user before advancing.

## Phase 1 — Map the Terrain
- Inspect top-level directories, `cmd/` / `main.go` entrypoints, `go.mod` dependencies, and execution paths.
- Classify directories into core vs supporting and infer architectural layering/data flow.
- Write `.claude/analyses/repo_structure.md`.

## Phase 2 — Extract Conventions
- Sample representative packages across 7 areas: **Type definitions, Error handling, API design, Constants, Logging, Context, Data access**.
- Cite real repo `file:line` paths and short Go snippets for every observed convention; phrase rules prescriptively.
- Write `.claude/analyses/conventions.md`.

## Phase 3 — Distill Rules
- Distill `.claude/analyses/conventions.md` into a terse, actionable `.claude/rules/<project>-dev-conventions.mdc` with frontmatter (`description`, `globs: "**/*.go"`), two sections (`## Where to Work`, `## How to Work`), and a pointer comment to `.claude/analyses/conventions.md`.
- Prefer concrete, prescriptive directives over prose background.
