---
name: herald
description: Render Bailiff, build, Scout drift and architecture analysis reports as local HTML. Use for a single report or a browsable bundle with an optional index.
---

# Herald

Run from the project and resolve script paths against the installed skills directory.

- Render one report with `python3 herald/scripts/render.py <report.md> [--out <file>]`.
- Render a directory with `python3 herald/scripts/render.py --bundle <directory> [--out <directory>] [--index|--no-index]`. Honor the configured default unless the user requests an index or per-file output.
- Check settings with `python3 herald/scripts/setup.py --check`. Config lives at `~/.config/tacit-skills/herald.yaml`.

Preserve source Markdown. Report unsupported inputs and the output path. Include any companion SVG files when sharing HTML. Use `--mermaid auto` for local `mmdc` with a source-text fallback or `--mermaid none` to keep source. Use `--mermaid kroki` only with authorization to send diagram content externally.
