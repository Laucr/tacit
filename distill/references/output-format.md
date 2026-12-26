# Retrospective digest

Save `bailiff-lessons-YYYY-MM-DD.md` in the requested folder or the current project’s `.claude/reports/`. Refresh the same day's digest only for the same corpus. Use relative paths with a repository name so links stay unambiguous across projects.

```markdown
# Bailiff Lessons — Recurring Failure Modes and Guardrails (YYYY-MM-DD)

**Review date:** YYYY-MM-DD
**Cadence:** <first review or follow-up>
**Corpus window:** <date range, repositories, reports and independent incidents>

## Sources

- <repo>/.claude/reports/<feature>-bailiff-r2.md — <date and disposition>
- <excluded or unreadable reports and why>

---

## 1. <Recurring failure>

**What happened.** <Cite independent incidents by report and finding ID.>
**Why it slipped through.** <Identify the missing check and supporting evidence.>
**Guardrail.** <Name a test, contract or lint and how to verify it catches this failure.>

## Cross-cutting bailiff-workflow lessons

### L1. <A lesson supported by multiple incidents>

<Explain what to change and where.>
```

Use the report date, marking inferred dates. If evidence is sparse, replace the numbered patterns and lessons with observations and limitations.
