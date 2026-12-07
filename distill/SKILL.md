---
name: distill
description: Periodic cross-repo retrospective over bailiff reports on disk. Abstracts recurring findings into named failure modes with mechanically enforceable guardrails saved as bailiff-lessons-YYYY-MM-DD.md. Downstream-only; reads only bailiff reports, never audited source.
---

# Distill — Cross-Repo Bailiff Retrospective

Downstream retrospective consumer — never invoked inside the SOP loop, reads ONLY bailiff reports (never audited source), and never edits existing reports.

## Workflow
1. **Discover & extract:** scan `<root>/*/{.claude,claude}/reports/*bailiff*.md` (default root provided by user or `/root/.ai/`). Extract path, date, frontmatter versions, verdict, `## Failures` (`### F<n>`), and `## Warnings`.
2. **Cluster & abstract (Judgment):**
   - Group recurring failures into named failure modes. Preserve stable `perf-pitfall #N` identifiers from `bailiff/references/perf-pitfalls.md` when cited.
   - For each mode, write: **What happened** (citing source paths), **Why it slipped** (root cause past compile/CI), and **Guardrail** (prefer a mechanically enforceable lint, type, or test over prose).
   - Generalize without speculating beyond evidence in the reports.
3. **Synthesize workflow lessons:** write cross-cutting meta-lessons (`### L1.`, `### L2.`) supported by the corpus.
4. **Save & report:** write `<output>/bailiff-lessons-YYYY-MM-DD.md` following `references/output-format.md` (same-day overwrite is idempotent), and reply with a one-line summary (`N` categories, `M` reports, `<earliest>..<latest>`, plus any unreadable files).
