# dev-routes.md — standard development routes

Maps task types to **tacit-skills** under [`CLAUDE.md`](./CLAUDE.md).

## Route table

| Intent | Route | Notes |
|---|---|---|
| Retrieve or save durable context | `honcho` | Recall relevant context. Remember only with consent. |
| Bug fix, refactor or ordinary feature | Implement directly | Explore as needed, run relevant tests and report the outcome. |
| Complex or tracked feature | `blueprint create` → implementation → `bailiff` | Reuse approved specs. Use `blueprint review` for a read-only plan check. |
| Requirements change | `blueprint amend` → `plumb` | Preserve section IDs, record amendments and check downstream drift. |
| Build, refine, or audit a frontend UI | `ui-antislop` | Apply within scope. Audit read-only and implement only selected fixes. |
| Verify against a spec | `bailiff` | Supports subagent transport via `.agents/bailiff.md`. |
| Runtime failure or finding triage | `inquest` | Diagnose first. Scope fixes to authorized findings. Supports `.agents/inquest.md`. |
| Track project conventions | `scout init` → `scout inspect` → review → `scout apply` | Only apply approved decisions. |
| Architecture analysis | Explore directly | Optional `blueprint/references/analysis-template.md` and `blueprint/scripts/collect_metrics.sh`. |
| Share reports | `herald` | Render locally by default. |
| Learn from prerequisites | `ladder` | Use on request (`/ladder <question>`) or when a missing prerequisite clearly blocks understanding. |
| Derive JSON Schema | `json-to-schema` | Generate and validate against the sample. |
| Retrospective | `distill` | Group recurring findings across independent reports. |

## Implementing a versioned plan

Run these commands from the project using paths relative to the installed skills directory. Use the same project-local `.claude/` artifact paths across clients.

1. Read `python3 plumb/scripts/ledger.py read` and run `python3 plumb/scripts/drift_check.py --feature <slug>`. Reconcile a stale plan before relying on it. A stale build or verdict indicates work to repeat.
2. Implement and test against the agreed requirements. Record version pins, files changed, test evidence and deviations in `.claude/reports/<slug>-build.md` using `blueprint/references/build-report-template.md`.
3. Run `python3 plumb/scripts/validate_artifacts.py <report>`. Update the existing implementation section with `python3 plumb/scripts/ledger.py update --section Builder --text "<slug, result, deviations>"`. Preserve the ledger section name for compatibility.
