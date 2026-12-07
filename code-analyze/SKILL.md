---
name: code-analyze
description: Architectural code analysis with interactive scoping (project/API/module/function), quick or deep depth, tokei metrics, and Mermaid visualizations. Outputs reports to .claude/analyses/.
allowed-tools: Read, Grep, Glob, Bash, Write, AskUserQuestion
---

# Code Analyze — Architectural Analysis

Gate each phase with user confirmation before proceeding. Cite real `file:line` references; never speculate beyond observed code.

## Workflow
1. **Prerequisites:** run `bash code-analyze/scripts/check_prerequisites.sh` (verifies `tokei` and detects stack `go|generic`).
2. **Scoping:** ask user for Level (`project|api|module|function`), Target path/symbol, and Depth (`quick` = trace depth 2, no Mermaid; `deep` = trace depth 5, with Mermaid).
3. **Discovery:** map entry points, dependencies, schemas/protos, and classify directories into core vs supporting. Confirm scope summary with user.
4. **Metrics:** run `bash code-analyze/scripts/collect_metrics.sh [--scope <subpath>]` and embed its markdown table directly in the report.
5. **Analysis:** trace request/data flows, state mutations, error paths, external dependencies, and observability up to the chosen depth limit.
6. **Write & validate report:**
   - Save to `.claude/analyses/YYYYMMDD_<level>_<target-slug>.md` using `references/report-template.md` (include `Structure` only for `project`/`module`; include `Visualizations` only in `deep` mode).
   - For Mermaid flowcharts: use `flowchart TD`, camelCase node IDs, double-quoted labels (`id["..."]`), `fill:#f96` for external services, and ≤30 nodes.
   - Validate Mermaid syntax/limits: `python3 .scripts/validate_artifacts.py --mermaid-only <report.md>`.
7. **Present & review:** summarize 3–5 concrete findings/hotspots and offer Accept / Revise / Drill deeper.
