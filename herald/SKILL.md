---
name: herald
description: Render bailiff, build, scout drift, or code-analyze markdown reports into self-contained single-file HTML styled with nothing-design tokens (inline CSS, zero external requests). Supports single-report and multi-report bundle modes.
---

# Herald — Markdown Report Renderer

Renders supported markdown reports (`bailiff`, `build`, `drift`, `analysis`) to self-contained HTML via `herald/scripts/render.py`.

## Usage
- Config setup/check: `python3 herald/scripts/setup.py [--check|--print|--force]` (config at `~/.config/tacit-skills/herald.yaml`).
- Render: `python3 herald/scripts/render.py <report.md...> [--bundle] [--index|--no-index] [--out <path>] [--mermaid auto|mmdc|kroki|none]`
- Run `python3 herald/scripts/render.py --help` for full CLI flags.

## Judgment Rules
1. **Ask before emitting `index.html` in bundle mode:** default is per-file HTML (`emit_index: false`). Only pass `--index` if the user asks for an offline single-file/email bundle or confirms.
2. **Fix the script, never write an ad-hoc renderer:** if a report kind or layout glitches, patch `herald/scripts/render.py` and add a test to `.scripts/tests/test_suite.py` (enforces zero emoji UI, zero remote fetches/CDNs, `--nd-*` tokens).
3. **Read-only on source markdown:** never edit or reinterpret report content; if `detect_kind()` refuses a file, tell the user it is unsupported rather than forcing a render.
4. **Handoff:** report the output HTML path (and mention `python3 -m http.server` if the user is on a remote box).
