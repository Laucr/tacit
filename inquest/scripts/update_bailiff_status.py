#!/usr/bin/env python3
"""inquest/scripts/update_bailiff_status.py — Deterministically update a bailiff report's
YAML frontmatter status and findings_status map without touching the report body.

Replaces ~70 lines of error-prone prose rules in inquest/SKILL.md Step B5:
- Preserves existing findings_status keys (merge, never delete; no duplicate keys).
- Validates outcome enum values.
- Computes triaged status (triaged-pass | triaged-partial | triaged-fail).
- Falls back to a single prepended notice when frontmatter is absent (never modifies body).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

VALID_OUTCOMES = {
    "CONFIRMED_FIXED",
    "CONFIRMED_DEFERRED",
    "REJECTED_NOT_REAL",
    "REJECTED_SPEC",
    "REJECTED_ENV",
}
RESOLVED_OUTCOMES = {"CONFIRMED_FIXED", "REJECTED_NOT_REAL", "REJECTED_SPEC", "REJECTED_ENV"}


def compute_status(findings_status: dict[str, str]) -> str:
    if not findings_status:
        return "triaged-pass"
    vals = set(findings_status.values())
    if vals <= RESOLVED_OUTCOMES:
        return "triaged-pass"
    if vals == {"CONFIRMED_DEFERRED"}:
        return "triaged-fail"
    return "triaged-partial"


def split_frontmatter(text: str) -> tuple[list[str] | None, str]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return [ln.rstrip("\r\n") for ln in lines[1:i]], "".join(lines[i + 1 :])
    return None, text


def parse_existing_findings(fm_lines: list[str]) -> tuple[list[str], dict[str, str]]:
    kept: list[str] = []
    existing: dict[str, str] = {}
    in_map = False
    for ln in fm_lines:
        if re.match(r"^findings_status\s*:\s*$", ln):
            in_map = True
            continue
        if in_map:
            m = re.match(r"^\s+([A-Za-z0-9_-]+)\s*:\s*(\S+)", ln)
            if m:
                existing[m.group(1)] = m.group(2).strip("\"'")
                continue
            in_map = False
        kept.append(ln)
    return kept, existing


def update_report(
    bailiff_path: Path,
    updates: dict[str, str],
    inquest_ref: str,
    triaged_at: str | None = None,
) -> tuple[str, bool]:
    for fid, outcome in updates.items():
        if outcome not in VALID_OUTCOMES:
            raise ValueError(f"invalid outcome for {fid}: {outcome}")

    text = bailiff_path.read_text(encoding="utf-8")
    fm_lines, body = split_frontmatter(text)
    ts = triaged_at or dt.date.today().isoformat()

    if fm_lines is None:
        status = compute_status(updates)
        notice = f"> **Triaged ({ts})**: status=`{status}` via `{inquest_ref}`\n\n"
        if not text.startswith("> **Triaged"):
            bailiff_path.write_text(notice + text, encoding="utf-8")
        return status, True  # retrofit_gap = True

    kept, existing = parse_existing_findings(fm_lines)
    merged = dict(existing)
    merged.update(updates)
    new_status = compute_status(merged)

    out_fm: list[str] = []
    seen_keys: set[str] = set()
    for ln in kept:
        if re.match(r"^status\s*:", ln):
            out_fm.append(f"status: {new_status}")
            seen_keys.add("status")
        elif re.match(r"^triaged_by\s*:", ln):
            out_fm.append(f"triaged_by: {inquest_ref}")
            seen_keys.add("triaged_by")
        elif re.match(r"^triaged_at\s*:", ln):
            out_fm.append(f"triaged_at: {ts}")
            seen_keys.add("triaged_at")
        else:
            out_fm.append(ln)

    if "status" not in seen_keys:
        out_fm.append(f"status: {new_status}")
    if "triaged_by" not in seen_keys:
        out_fm.append(f"triaged_by: {inquest_ref}")
    if "triaged_at" not in seen_keys:
        out_fm.append(f"triaged_at: {ts}")

    if merged:
        out_fm.append("findings_status:")
        for fid in sorted(merged.keys()):
            out_fm.append(f"  {fid}: {merged[fid]}")

    new_text = "---\n" + "\n".join(out_fm) + "\n---\n" + body
    bailiff_path.write_text(new_text, encoding="utf-8")
    return new_status, False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Update bailiff report frontmatter after inquest triage")
    ap.add_argument("bailiff_report", type=Path)
    ap.add_argument("--inquest-ref", required=True, help="Relative path to inquest report")
    ap.add_argument("--findings-json", required=True, help="JSON object mapping finding IDs to outcomes")
    ap.add_argument("--date", default=None, help="Override YYYY-MM-DD date")
    args = ap.parse_args(argv)

    try:
        updates = json.loads(args.findings_json)
        if not isinstance(updates, dict):
            raise ValueError("--findings-json must be a JSON object")
        status, retrofit_gap = update_report(args.bailiff_report, updates, args.inquest_ref, triaged_at=args.date)
    except Exception as exc:
        print(f"update_bailiff_status: {exc}", file=sys.stderr)
        return 1

    print(json.dumps({"status": status, "retrofit_gap": retrofit_gap}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
