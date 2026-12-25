# dev-routes.md — standard development routes

Maps task types to **tacit-skills** under [`CLAUDE.md`](./CLAUDE.md).
Recall first at task start, save memory at the end with consent.

## Route table

| Intent | Route | Notes |
|---|---|---|
| Before / after any task | `honcho` (`recall` / `remember`) | Pull context upfront; persist durable facts with consent (`setup`/`status`/`session`/`forget`/`config` to administer). |
| First time on a repo | `warmup` | Extract conventions into `.claude/rules/` + `current.md`. |
| New feature | `blueprint` → `builder` → `bailiff` (→ `herald`) | Run `plumb` pre-flight on in-flight work; use `charter/scripts/ledger.py` inside the loop. |
| Build, refine, or audit a frontend UI | `ui-antislop` | Apply the checklist within scope. Audit read-only and implement only selected fixes. |
| Mid-flight spec change | `plumb` → `pivot` | Bumps PRD, logs `.claude/amendments/<slug>-r<N>.md`, marks downstream stale. |
| Verify existing code | `bailiff` (→ `herald`) | Supports subagent transport via `.agents/bailiff.md`. |
| Post-deploy failure / bailiff triage | `inquest` | Smoke mode (3-way diff) or triage mode (scoped fixes + status flip). Supports `.agents/inquest.md`. |
| Codebase drift sync | `scout` → (user review) → `charter` | Only `charter` mutates `.claude/rules/` and `current.md`. |
| Architecture doc | `code-analyze` (→ `herald`) | Outputs `.claude/analyses/YYYYMMDD_<level>_<target>.md`. |
| Learn from prerequisites | `ladder` | Use on request (`/ladder <question>`) or when a missing prerequisite clearly blocks understanding. |
| Derive JSON Schema | `json-to-schema` | Runs `generate_schema.js` + `validate_schema.js`. |
| Periodic retrospective | `distill` | Downstream-only rollup of `.claude/reports/*bailiff*.md`. |

## Cross-skill state
- `.claude/memory/context-ledger.md` — managed via `charter/scripts/ledger.py` (overwrite + archive).
- `.claude/{prds,plans,reports}/` — version-checked by `plumb/scripts/drift_check.py`, schema-checked by `.scripts/validate_artifacts.py`.
- `.claude/amendments/` — append-only; never edit prior `-r<N>.md`.
