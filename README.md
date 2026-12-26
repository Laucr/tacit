# tacit-skills

English | [简体中文](./README-CN.md)

A cohesive toolkit of AI-powered skills—and their companion app bundles—for taking software from first inspection through design, implementation, verification, and durable project memory.

## Overview

Tacit includes **11 skills**. Ten belong to `core`. The optional `vec-memory` group adds long-term memory.

- **[blueprint](./blueprint/SKILL.md)** — Create, amend or review versioned requirements and implementation plans.
- **[scout](./scout/SKILL.md)** — Record project conventions, inspect drift and apply reviewed decisions across stacks. Extra detectors are available for Go.
- **[plumb](./plumb/SKILL.md)** — Find stale plans, builds and verdicts by comparing artifact versions.
- **[bailiff](./bailiff/SKILL.md)** — Verify implementation against requirements with traceable findings and static checks.
- **[inquest](./inquest/SKILL.md)** — Investigate runtime failures and triage findings before fixing them.
- **[distill](./distill/SKILL.md)** — Find recurring problems across independent verification reports and propose preventive checks.
- **[herald](./herald/SKILL.md)** — Render reports as HTML with local assets. Automatic diagram rendering stays local. Kroki requires explicit selection.
- **[ui-antislop](./ui-antislop/SKILL.md)** — Build, refine or audit frontend interfaces in any stack.
- **[ladder](./ladder/SKILL.md)** — Explain a topic by working back to the learner’s missing prerequisites.
- **[json-to-schema](./json-to-schema/SKILL.md)** — Infer JSON Schema from samples and validate the result.

### Long-term Memory: Honcho

- **[honcho](./honcho/SKILL.md)** — Unified long-term memory skill backed by a self-hosted Honcho sidecar, routing internally across the full memory loop:
  - **recall** — Retrieve stored knowledge via semantic search (with recent fallback) or recent-memory listing, scoped to the active session so project contexts do not bleed into one another.
  - **remember** — Turn user preferences, project facts, decisions, and standing instructions into validated, atomic observations saved to the active session (always with user consent).
  - **manage** (`setup`, `status`, `session`, `forget`, `config`) — Bootstrap and build the Docker Compose stack, wait for readiness, inspect health and session details, switch session scopes, and safely clean up memories across every API page.

For a fully self-hosted stack, this skill works especially well with **[Laucr/honcho](https://github.com/Laucr/honcho)**, a Honcho fork that includes a self-hosted embedding service. The pairing keeps memory storage and embedding inference under your control while preserving the same manage → remember → recall workflow.

Together with **Memboard** in [`.pkg/memboard`](./.pkg/memboard/), it provides both agent-native workflows and a human-friendly web control surface for browsing, searching, and deleting stored memories.

## Quick Start Workflow

For everyday fixes and small features, implement directly and verify the affected behavior. Use a formal workflow when the project needs a durable record.

- For tracked work, use `blueprint create` or reuse an approved plan. Check versions with `plumb`, implement, record [build evidence](./blueprint/references/build-report-template.md) and verify with `bailiff`. Use `blueprint review` for a read-only review.
- When requirements change, use `blueprint amend` to append an amendment, preserve requirement IDs and flag stale work.
- For ongoing convention tracking, run `scout init` once, then `scout inspect`. Review the recommendations before `scout apply` advances the baseline.

### Upgrading from 16 skills

| Previous skill | Use now |
|---|---|
| `warmup` | Explore directly, or use `scout init` to save a baseline. |
| `charter` | `scout apply` for reviewed changes and optional history compaction. |
| `pivot` | `blueprint amend`. |
| `builder` | Implement directly. The [development routes](./.policy/core/dev-routes.md) preserve version checks, build evidence and ledger updates for tracked work. |
| `code-analyze` | Explore directly. The [analysis template](./blueprint/references/analysis-template.md) and [metrics script](./blueprint/scripts/collect_metrics.sh) are optional. Only the script needs `tokei`. |

Run `bash .scripts/install.sh --dry-run` to preview the upgrade. Back up local changes to managed copies before syncing. Rerun the installer to remove retired skills, refresh copies and update routes.

For long-term memory (routed inside `honcho`):

```
1. honcho setup / session → Setup and administer memory sidecar
2. honcho remember        → Save preferences, decisions, context
3. honcho recall          → Retrieve stored knowledge
```

The `honcho` skill resolves its home from `HONCHO_HOME` first, then the current project (nearest `.honcho/`, agent-local `.<agent>/honcho/`, or Compose root), and finally Honcho's global `~/.honcho/` convention. Default peer/workspace IDs (`HONCHO_WORKSPACE=default`, `HONCHO_OBSERVER=agent`, `HONCHO_OBSERVED=user`) are agent-agnostic so Claude Code, Codex, Grok Build, Antigravity, and Memboard share one memory store out of the box (override via `.env` or environment variables).

## Companion bundles (`.pkg`)

Skills are the agent-facing interface; `.pkg/` contains the optional software that makes selected skills feel like a complete product. These bundles are deliberately kept under a hidden top-level directory so coding-agent skill loaders do not mistake them for standalone skills.

### Memboard

**[Memboard](./.pkg/memboard/)** is the web companion to the `honcho` memory skill. It turns the same Honcho v3 API used by the skill into a compact control panel where a person can:

- see service health and memory counts;
- browse all memories or filter them by session;
- run semantic searches;
- delete an individual memory or wipe a session with confirmation; and
- use the UI locally through Vite or ship it as a small containerized bundle.

Memboard is a standalone Vite + React application. By default its development server proxies `/api` to Honcho at `http://localhost:8787`; workspace, observer, observed peer, base path, and API location remain configurable through the documented `VITE_*` and `HONCHO_BASE_URL` environment variables in the app source.

## Cross-Skill Memory

Scout tracks the baseline in `.claude/memory/current.md` and stores drift reports under `.claude/memory/history/drift/`. Only applied reports qualify for compaction.

The [ledger utility](./plumb/scripts/ledger.py) maintains `.claude/memory/context-ledger.md`. Each update replaces one section and archives its previous contents. The `Builder` section still records implementation results so existing projects need no migration. The [artifact validator](./plumb/scripts/validate_artifacts.py) ships alongside the ledger in every core install.

## Installation

Wire this repo's skills into one or more coding-CLI vendor directories with the bundled installer:

```bash
bash .scripts/install.sh                                 # interactive first-install / sync
bash .scripts/install.sh --dry-run                       # preview actions, change nothing
bash .scripts/install.sh --yes --wired claude,codex,agy --groups core  # select all three
bash .scripts/install.sh --enable-group vec-memory       # add long-term memory skills later
bash .scripts/install.sh --check                         # exit 0 if a rerun would be a no-op
bash .scripts/install.sh --uninstall                     # remove everything and delete config
```

By default the installer **symlinks** each skill dir into `<vendor>/skills/`, so `git pull` in this repo propagates skill *content* changes to every wired vendor instantly. Reruns of `install.sh` are for changes to the skill *set* (a skill added/removed upstream) and for re-emitting the policy and agent-wrapper files. Use `--mode copy` on filesystems without symlink support — in copy mode a rerun also updates the skill content itself, so the installed version tracked in `installer.yaml` matters.

`--check` reports what a rerun would change: dangling or missing symlinks in symlink mode; content and version drift in copy mode; and missing, outdated, or conflicting policies and routes in either mode. It also reports agent wrapper conflicts. Exit 0 = in sync (nothing to do), non-zero = a rerun would resolve something.

### Policies and routes

| Vendor | Skills directory | Global instructions | Agent wrapper directory |
|---|---|---|---|
| `claude` | `~/.claude/skills` | `~/.claude/CLAUDE.md` | `~/.claude/agents` |
| `codex` | `~/.codex/skills` | `~/.codex/AGENTS.md` | `~/.codex/agents` |
| `agy` (alias `antigravity`) | `~/.gemini/config/skills` | `~/.gemini/GEMINI.md` | Disabled by default |

Every vendor gets `dev-routes.md` beside its instructions. Claude and custom vendors keep the original two files. For [Codex](https://developers.openai.com/codex/guides/agents-md/) and [Antigravity](https://antigravity.google/docs/rules/), the installer also embeds the route table in the global instructions so the agent can select skills immediately. Both use skills directly and share the same project-local `.claude/` artifacts as Claude.

New Codex installs honor `CODEX_HOME`. Saved paths take precedence on subsequent runs. A nonempty `AGENTS.override.md` takes precedence over `AGENTS.md`. Antigravity uses the [shared skills directory](https://antigravity.google/docs/customization-discovery/?tab=cli) for its CLI, app, and IDE.

Run `bash .scripts/install.sh --dry-run` to preview an upgrade. A sync retires the old Tacit-managed `CLAUDE.md` in Codex and Antigravity policy directories after writing the native files. The installer refuses to replace foreign policies. Use `--no-policy` to skip them or `--force` to back up and replace conflicting files. To change the vendor selection, pass the complete list to `--wired`, including any custom vendors you want to keep.

Agent wrappers (`.agents/*.md`) use Claude's subagent format. Skip them with `--no-agents`.

Add custom vendors interactively (`[a]` at the prompt) or via `--add-vendor NAME=PATH` (repeatable). Set a policy dir with `--policy-dir NAME=PATH` and an agents dir with `--agents-dir NAME=PATH` (empty PATH = skip that class for that vendor). See `bash .scripts/install.sh --help` for the full flag set.

Every install/upgrade/uninstall action appends a JSON-Lines record to `~/.local/state/tacit-skills/install.log`.

### Cutting a release

Maintainers cut a version tag with:

```bash
bash .scripts/release.sh patch          # v0.3.0 -> v0.3.1 (annotated tag, no push)
bash .scripts/release.sh minor --push   # tag and push to origin
bash .scripts/release.sh --dry-run patch
```

Preflight refuses to tag on a dirty tree or an already-tagged HEAD unless `--force` is passed. No CHANGELOG.md is maintained; the annotated tag carries `git log --oneline` between releases.

### Editing policy files

`.policy/` holds two variants of the standard policy files:

- `.policy/core/` — the base narrative, no long-term-memory references.
- `.policy/vec-memory/` — the same narrative with long-term-memory rules and route entries woven in. Currently backed by the `honcho` skill; the `vec-memory` name is deliberately capability-scoped so the underlying tool can change without a rename.

The installer picks the variant based on the enabled group set (`--groups core,vec-memory` → `vec-memory`, otherwise `core`). Both files must stay in step for the shared narrative — enforced mechanically by `python3 .scripts/lint_repo.py --strict-docs` (run via `bash .scripts/run_checks.sh --strict-docs`).

Legacy: `--groups honcho` and `--enable-group honcho` still work and silently alias to `vec-memory`.

## Configuration

Skill-local config files (the per-skill YAML/JSON a Setup stage writes) live under a single XDG-style root:

```
~/.config/tacit-skills/<skill-name>.yaml
```

Currently registered:
- `~/.config/tacit-skills/installer.yaml` — installer state (wired vendors, enabled groups, last-installed version). Written by `.scripts/install.sh`; safe to hand-edit if you follow the flat schema (see the file's `# tacit-skills installer.yaml v1` header for the version marker).
- `~/.config/tacit-skills/herald.yaml` — herald output/index/mermaid config (auto-created on first run; legacy `~/.config/.herald.yaml` is migrated automatically).

Resolution order for runtime values:
1. Environment variables
2. `~/.config/tacit-skills/<skill-name>.yaml` (skill-local config)
3. `.claude/settings.json` (project-level harness settings)
4. `~/.claude/settings.json` (user-level harness settings)

> The `honcho` skill intentionally uses `~/.honcho/` — that path is Honcho's own product convention, not a tacit-skills config and is not relocated.

### Migrating from older layouts

If you upgraded from a version of tacit-skills that wrote configs elsewhere (e.g. `~/.config/.herald.yaml`), run the bundled migrator once:

```bash
python .scripts/migrate-configs.py            # perform the migration
python .scripts/migrate-configs.py --dry-run  # preview what would move
python .scripts/migrate-configs.py --check    # exit 0 if everything is already migrated
```

The script is **idempotent** — re-running it after a clean migration is a no-op. If both a legacy file and a new file exist for the same skill, the migrator refuses to overwrite and prints both paths so you can resolve the conflict by hand. Per-skill scripts (e.g. `herald/scripts/render.py`) also perform the same migration on first run, so the standalone migrator is a convenience for "do everything at once" / batch upgrades.

To register a new legacy mapping, append a tuple to `LEGACY_MAPPINGS` in `.scripts/migrate-configs.py`.

## Skill authoring conventions

Constraints every new skill must follow if it needs to **persist anything in the user's filesystem**:

1. **One file per skill, under the unified root.** Write to exactly one path: `~/.config/tacit-skills/<skill-name>.<ext>` (use `.yaml` for structured config, `.json` only if you genuinely need JSON, `.env` for shell-sourced env files). Do **not** invent per-skill subdirectories, and do **not** write into the skill's own directory inside the repo — repo dirs are read-only artifacts that get overwritten on update.
2. **Never write to `$CWD`, `~/.claude/`, or arbitrary `~/<dotdir>/` locations.** The only sanctioned exception is when a skill wraps a third-party product that owns its own config root (e.g. Honcho's `~/.honcho/`); in that case, document it explicitly in `SKILL.md` and the README's "Configuration" section, and do **not** mirror it under `tacit-skills/`.
3. **Auto-create with sensible defaults.** On first run, if `~/.config/tacit-skills/<skill>.<ext>` is missing, write it with documented defaults (parent dir created via `mkdir -p`) and tell the user on stderr where it landed. The user must never be left guessing where their config lives.
4. **Keep parsing dependency-free.** Prefer a tiny `key: value` YAML subset parsed with stdlib (see `herald/scripts/render.py:load_config`) over PyYAML; reach for a real YAML parser only if the schema genuinely needs nesting/lists. JSON is fine via `json.stdlib`.
5. **Provide a migration path when you change the location.** If you rename or move a config file in a later version, register the old → new mapping in `.scripts/migrate-configs.py` (`LEGACY_MAPPINGS`), and add a one-time auto-migration in the skill's own scripts (mirror the `LEGACY_CONFIG_PATH` + `ensure_config()` pattern in `herald/scripts/render.py`). Never silently break existing users.
6. **Document the path.** Every skill that persists config must mention the exact path in its `SKILL.md` Setup section, and the README's "Configuration / Currently registered" list must be updated in the same change.
7. **No secrets in the config file.** Tokens, passwords, API keys, etc. belong in env vars (or a user-managed `auth.env_file` reference); the YAML/JSON in `~/.config/tacit-skills/` should be safe to back up to a personal git repo without leaking credentials.

Stateless skills should leave `~/.config/tacit-skills/` untouched.

## Repository layout

Each skill is one directory at the repo root containing `SKILL.md` plus optional `scripts/` and `references/` subdirectories. **The Claude Code skill loader treats every non-dotfile top-level directory as a skill candidate**, so any repo-wide tooling lives under a hidden directory:

- `.scripts/` — repo-wide tools (`install.sh`, `release.sh`, `migrate-configs.py`, `test-install.sh`, `lint_repo.py`, `validate_artifacts.py`, `run_checks.sh`)
- `.policy/` — policy variants (`core/`, `vec-memory/`) rendered into each vendor's `policy_dir` by the installer
- `.agents/` — agent wrappers (`bailiff.md`, `inquest.md`) rendered into each vendor's `agents_dir` by the installer
- `.pkg/` — optional companion applications and distributable bundles attached to specific skills; currently includes Honcho's Memboard web UI
- `.claude/` — harness state and permissions

Don't add new non-dot top-level directories unless they're a real skill with a `SKILL.md`.
