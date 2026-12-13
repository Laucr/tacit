---
name: honcho
description: Unified self-hosted Honcho long-term memory skill. Routes internally across recall (semantic search or recent listing — invoke proactively at the start of substantive tasks), remember (save durable user preferences, project facts, architectural decisions, and standing instructions with user consent), and manage (bootstrap Docker Compose sidecar, check health/status, switch active session scope, inspect config, or delete memories).
---

# Honcho — Long-Term Memory

Single entrypoint: `python3 <skill-dir>/scripts/honcho.py <command> [args]` (resolve `<skill-dir>` to the directory containing this `SKILL.md`).
Run without arguments (or `--help`) for full CLI usage.

## Internal Routing

Pick the route matching the user's intent (or proactive lifecycle trigger):

| Intent | Route | Command |
|---|---|---|
| Retrieve preferences, prior decisions, project context | **Recall** | `python3 <skill-dir>/scripts/honcho.py recall "<query>"` or `recall --list` |
| Save durable facts, preferences, standing instructions | **Remember** | `echo '["..."]' \| python3 <skill-dir>/scripts/honcho.py remember` |
| Bootstrap sidecar, health, sessions, config, deletions | **Manage** | `python3 <skill-dir>/scripts/honcho.py <setup\|status\|session\|forget\|config> [args]` |

(`manage <subcommand> [args]` is also accepted as an alias for any admin command.)

## Route: Recall
- Run `python3 <skill-dir>/scripts/honcho.py recall "<query>"` (semantic search with recent fallback) or `recall --list` (recent memories in the active session).
- **Proactive recall:** run at the start of substantive tasks, before proposing tooling/architecture, or when the user references prior decisions.
- **Integrate silently:** apply recalled context naturally without dumping raw memory lists unless asked.
- **Current chat wins:** if current instructions contradict a stale memory, obey current chat and offer to remove the stale entry via `honcho forget`.

## Route: Remember
- Pipe a JSON string array into `python3 <skill-dir>/scripts/honcho.py remember`:
  ```bash
  echo '["User prefers stdlib-only Python scripts", "INSTRUCTION: Never auto-run live smoke tests"]' | python3 <skill-dir>/scripts/honcho.py remember
  ```
- **Consent first:** always confirm with the user before persisting memories.
- **Atomic & self-contained:** one fact per string; no dangling pronouns; use absolute dates (`YYYY-MM-DD`), never relative terms ("yesterday", "last week").
- **Attribute clearly:** prefix user prefs/facts with `User ...` and standing directives with `INSTRUCTION: ...`.
- **Match tone & filter noise:** mirror the user's register; skip transient debugging details and facts already in repo code.

## Route: Manage
- Subcommands: `setup`, `status`, `session <map|list|show>`, `forget <id|--query|--session>`, `config <show|set>`.
- **Config root:** resolved by `_honcho_dir()` in `scripts/honcho.py` (`HONCHO_HOME` → nearest project `.honcho/`, agent-local `.<agent>/honcho/`, or `docker-compose.yml` → `~/.honcho/`, Honcho's own product convention).
- **Environment defaults:** `HONCHO_BASE_URL=http://localhost:8787`, `HONCHO_WORKSPACE=default`, `HONCHO_OBSERVER=agent`, `HONCHO_OBSERVED=user` (override via env vars or `.env` in your Honcho directory to share or isolate workspaces across agents).
- **Scoping judgment:** use session `"global"` for cross-project user preferences and standing instructions; use `<project-name>` for project-specific architecture decisions and context so projects do not bleed into each other.
- **Destructive ops:** always confirm before bulk `forget` deletions.
