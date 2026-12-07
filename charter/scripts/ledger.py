#!/usr/bin/env python3
"""charter/scripts/ledger.py — Read, update, archive, and validate .claude/memory/context-ledger.md.

Replaces prose ledger rules with executable invariants:
- Fixed section ownership: Blueprint (<=15 lines), Builder (<=10), Bailiff (<=10), Inquest (<=10).
- Overwrite-on-update with automatic archive of previous content to .claude/memory/history/ledger-archive.md.
- Strict header and line-cap validation.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

SECTION_CAPS: dict[str, int] = {
    "Blueprint": 15,
    "Builder": 10,
    "Bailiff": 10,
    "Inquest": 10,
}
SECTION_ORDER = ("Blueprint", "Builder", "Bailiff", "Inquest")


def ledger_path(root: Path) -> Path:
    return root / ".claude" / "memory" / "context-ledger.md"


def archive_path(root: Path) -> Path:
    return root / ".claude" / "memory" / "history" / "ledger-archive.md"


def parse_ledger(text: str) -> tuple[str, dict[str, list[str]]]:
    header = ""
    sections: dict[str, list[str]] = {s: [] for s in SECTION_ORDER}
    current: str | None = None
    for raw in text.splitlines():
        m = re.match(r"^##\s+(\w+)\s*$", raw)
        if m and m.group(1) in sections:
            current = m.group(1)
            continue
        if current is None:
            if raw.startswith("Last updated:"):
                header = raw
            continue
        sections[current].append(raw)
    for k in sections:
        while sections[k] and not sections[k][0].strip():
            sections[k].pop(0)
        while sections[k] and not sections[k][-1].strip():
            sections[k].pop()
    return header, sections


def render_ledger(updated_by: str, sections: dict[str, list[str]], now: str | None = None) -> str:
    ts = now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = ["# Context Ledger", "", f"Last updated: {ts} by {updated_by}", ""]
    for name in SECTION_ORDER:
        out.append(f"## {name}")
        body = sections.get(name) or []
        if body:
            out.extend(body)
        else:
            out.append("- (none)")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def content_lines(lines: list[str]) -> list[str]:
    return [ln for ln in lines if ln.strip() and ln.strip() != "- (none)"]


def validate_sections(sections: dict[str, list[str]]) -> list[str]:
    errors: list[str] = []
    for name, cap in SECTION_CAPS.items():
        n = len(content_lines(sections.get(name, [])))
        if n > cap:
            errors.append(f"section {name} has {n} content lines (cap: {cap})")
    return errors


def update_section(root: Path, section: str, new_lines: list[str], now: str | None = None) -> list[str]:
    if section not in SECTION_CAPS:
        raise ValueError(f"unknown section: {section} (expected one of {SECTION_ORDER})")
    cleaned = [ln.rstrip() for ln in new_lines if ln.strip()]
    if len(cleaned) > SECTION_CAPS[section]:
        raise ValueError(f"section {section} exceeds cap of {SECTION_CAPS[section]} lines ({len(cleaned)})")

    lp = ledger_path(root)
    if lp.is_file():
        _, sections = parse_ledger(lp.read_text(encoding="utf-8"))
    else:
        sections = {s: [] for s in SECTION_ORDER}

    ts = now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    prev = content_lines(sections.get(section, []))
    if prev:
        ap = archive_path(root)
        ap.parent.mkdir(parents=True, exist_ok=True)
        entry = f"\n## Entry: {section} @ {ts}\n" + "\n".join(prev) + "\n"
        with ap.open("a", encoding="utf-8") as fh:
            fh.write(entry)

    sections[section] = cleaned
    lp.parent.mkdir(parents=True, exist_ok=True)
    lp.write_text(render_ledger(section, sections, now=ts), encoding="utf-8")
    return prev


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Read, update, and validate .claude/memory/context-ledger.md")
    ap.add_argument("--root", default=".", help="Project root (default: cwd)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_read = sub.add_parser("read", help="Print ledger or one section")
    p_read.add_argument("--section", choices=SECTION_ORDER, default=None)

    p_upd = sub.add_parser("update", help="Overwrite one section (archiving prior content)")
    p_upd.add_argument("--section", choices=SECTION_ORDER, required=True)
    p_upd.add_argument("--text", default=None, help="New section text (reads stdin if omitted)")

    sub.add_parser("validate", help="Validate ledger schema and line caps")

    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    lp = ledger_path(root)

    if args.cmd == "read":
        if not lp.is_file():
            return 0
        text = lp.read_text(encoding="utf-8")
        if not args.section:
            sys.stdout.write(text)
            return 0
        _, sections = parse_ledger(text)
        sys.stdout.write("\n".join(sections[args.section]) + ("\n" if sections[args.section] else ""))
        return 0

    if args.cmd == "update":
        raw = args.text if args.text is not None else sys.stdin.read()
        try:
            update_section(root, args.section, raw.splitlines())
        except ValueError as exc:
            print(f"ledger: {exc}", file=sys.stderr)
            return 1
        return 0

    if args.cmd == "validate":
        if not lp.is_file():
            print("ledger: missing (nothing to validate)")
            return 0
        header, sections = parse_ledger(lp.read_text(encoding="utf-8"))
        errs = validate_sections(sections)
        if not header:
            errs.append("missing 'Last updated:' header")
        if errs:
            for e in errs:
                print(f"ledger: ERROR: {e}", file=sys.stderr)
            return 1
        print("ledger: OK")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
