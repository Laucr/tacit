---
name: honcho-recall
description: Retrieve stored long-term user preferences, past decisions, and project context from Honcho via semantic search or recent listing, scoped to the active session. Invoke proactively at the start of substantive tasks.
allowed-tools: Bash(python3:*)
---

# Honcho Recall

Run `python3 honcho-recall/scripts/honcho_recall.py "<query>"` (semantic search with recent fallback) or `--list` (recent memories in active session).

## Judgment Rules
- **Proactive recall:** run at the start of substantive tasks, before proposing tooling/architecture, or when user references prior decisions.
- **Integrate silently:** apply recalled context naturally without dumping raw memory lists unless asked.
- **Current chat wins:** if current instructions contradict a stale memory, obey current chat and offer to remove the stale entry via `honcho-manage forget`.
