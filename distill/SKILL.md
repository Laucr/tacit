---
name: distill
description: Review recurring failures across historical Bailiff reports and propose enforceable guardrails. Use for a retrospective across features or repositories when enough independent evidence exists.
---

# Distill

Read only Bailiff reports under the requested project roots (`.claude/reports/` or legacy `claude/reports/`). Default to the current project. Include numbered revisions. Preserve source files.

1. Group revisions by repository and feature. Trace each finding to its latest disposition. Exclude rejected findings and count repeated copies of one incident once. Distinguish resolved history from open problems.
2. Require independent occurrences before calling a pattern recurring. With sparse evidence, summarize individual observations and limitations. Never invent a trend to fill a template.
3. For each pattern cite reports and finding IDs, explain the missed check, and propose a specific test, lint or contract. Preserve existing performance pitfall numbers.
4. Write the [dated digest](references/output-format.md) to the requested folder or `.claude/reports/`. List coverage, excluded and unreadable reports. Keep generated digests out of future input sets.
