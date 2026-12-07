---
name: honcho-manage
description: Administer the self-hosted Honcho long-term memory sidecar (bootstrap Docker Compose stack, check health/status, switch active session scope, inspect config, or safely delete memories across API pages).
allowed-tools: Bash(python3:*), Read, Write
---

# Honcho Manage

Run `python3 honcho-manage/scripts/honcho_manage.py <setup|status|session|forget|config> [args]`.
Run without arguments for subcommand help. Config root resolution (`HONCHO_HOME` → cwd/nearest `.claude/honcho/` → `~/.honcho/`) is handled by `_honcho_dir()` in `honcho_manage.py`.

## Scoping Judgment
- Use session `"global"` for cross-project user preferences and standing instructions.
- Use `<project-name>` for project-specific architecture decisions and context so projects do not bleed into each other.
- Confirm before bulk `forget` deletions.
