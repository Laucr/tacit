---
name: honcho-remember
description: Extract and save durable user preferences, project facts, architectural decisions, and standing instructions into the active Honcho session as atomic observations. Always get user consent before saving.
allowed-tools: Bash(python3:*)
---

# Honcho Remember

Pipe a JSON string array into `python3 honcho-remember/scripts/honcho_remember.py`:
```bash
echo '["User prefers stdlib-only Python scripts", "INSTRUCTION: Never auto-run live smoke tests"]' | python3 honcho-remember/scripts/honcho_remember.py
```

## Extraction Judgment
- **Consent first:** always confirm with the user before persisting memories.
- **Atomic & self-contained:** one fact per string; no dangling pronouns; use absolute dates (`YYYY-MM-DD`), never relative terms ("yesterday", "last week").
- **Attribute clearly:** prefix user prefs/facts with `User ...` and standing directives with `INSTRUCTION: ...`.
- **Match tone & filter noise:** mirror the user's register; skip transient debugging details and facts already in repo code.
