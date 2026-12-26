#!/usr/bin/env python3
"""validate_artifacts.py — Validate versioned Tacit Markdown artifacts:
- YAML frontmatter schema for prd, plan, build, bailiff, inquest artifacts
- Bailiff invariant: error-severity static check or FAIL expectation forbids PASS verdict
- Mermaid flowchart constraints: double-quoted labels, <=30 nodes

Usage:
    python3 plumb/scripts/validate_artifacts.py <file.md> [...]
    python3 plumb/scripts/validate_artifacts.py --mermaid-only <file.md> [...]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REQUIRED_FM = {
    "prd": ("feature", "artifact", "version", "last_aligned", "status"),
    "plan": ("feature", "artifact", "version", "prd_version", "last_aligned", "status"),
    "build": ("feature", "artifact", "version", "prd_version", "plan_version", "last_aligned", "status"),
    "bailiff": ("feature", "artifact", "version", "prd_version", "plan_version", "last_aligned", "status"),
    "inquest": ("feature", "artifact", "mode", "version", "last_aligned", "status"),
}
VALID_STATUS = {
    "current", "stale", "superseded",
    "triaged-pass", "triaged-partial", "triaged-fail",
}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MERMAID_BLOCK_RE = re.compile(r"```mermaid\s*\n(.*?)```", re.DOTALL)
NODE_DECL_RE = re.compile(r"^\s*([a-zA-Z][a-zA-Z0-9_]*)\s*(\[\(|\[|{|\(\[|\[/)(.*?)(\)\]|\]|}|\)\]|/\])\s*$")


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text
    fm: dict[str, str] = {}
    for ln in lines[1:end]:
        if ln.startswith(" ") or ln.startswith("\t") or not ln.strip() or ln.strip().startswith("#"):
            continue
        if ":" in ln:
            k, v = ln.split(":", 1)
            v = v.strip()
            if "#" in v and not v.startswith("#"):
                v = v.split("#", 1)[0].rstrip()
            fm[k.strip()] = v.strip("\"'")
    return fm, "\n".join(lines[end + 1 :])


def check_mermaid(text: str, path: Path) -> list[str]:
    errs: list[str] = []
    for idx, match in enumerate(MERMAID_BLOCK_RE.finditer(text), 1):
        block = match.group(1)
        nodes: set[str] = set()
        for raw in block.splitlines():
            ln = raw.strip()
            if not ln or ln.startswith("%%") or ln.startswith("graph ") or ln.startswith("flowchart ") or ln.startswith("style ") or ln.startswith("subgraph") or ln == "end":
                continue
            # Check node declarations on lines without edges or split by arrows
            parts = re.split(r"--[^>]*-->|-->|-.->|==>", ln)
            for part in parts:
                part = part.strip()
                m = NODE_DECL_RE.match(part)
                if not m:
                    continue
                nid, _open, label, _close = m.groups()
                nodes.add(nid)
                if not (label.startswith('"') and label.endswith('"')):
                    errs.append(f"{path}: mermaid block #{idx} node `{nid}` label not double-quoted: {part}")
        if len(nodes) > 30:
            errs.append(f"{path}: mermaid block #{idx} has {len(nodes)} nodes (cap: 30)")
    return errs


def validate_file(path: Path, mermaid_only: bool = False) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    errs: list[str] = []
    errs.extend(check_mermaid(text, path))
    if mermaid_only:
        return errs

    fm, body = split_frontmatter(text)
    art = fm.get("artifact", "").lower()
    if art not in REQUIRED_FM:
        errs.append(f"{path}: missing or unknown artifact type in frontmatter")
    report = re.search(r"-(bailiff|build|inquest)(?:-r\d+)?\.md$", path.name)
    expected = {"prds": "prd", "plans": "plan"}.get(path.parent.name)
    if not expected and report:
        expected = report.group(1)
    if expected and art != expected:
        errs.append(f"{path}: expected artifact={expected}")
        art = expected
    if art in REQUIRED_FM:
        for key in REQUIRED_FM[art]:
            if not fm.get(key):
                errs.append(f"{path}: missing required frontmatter key `{key}` for artifact={art}")
        if fm.get("last_aligned") and not DATE_RE.match(fm["last_aligned"]):
            errs.append(f"{path}: invalid last_aligned date `{fm['last_aligned']}` (expected YYYY-MM-DD)")
        if fm.get("status") and fm["status"] not in VALID_STATUS:
            errs.append(f"{path}: invalid status `{fm['status']}`")

    if art == "bailiff":
        verdict_m = re.search(r"(?im)^\*{0,2}Verdict:?\*{0,2}\s*:?\s*\*{0,2}(PASS|PARTIAL|FAIL)\*{0,2}", body)
        if not verdict_m:
            errs.append(f"{path}: bailiff report missing Verdict (PASS|PARTIAL|FAIL)")
        else:
            verdict = verdict_m.group(1).upper()
            has_fail_row = bool(re.search(r"\|\s*(?:\*\*)?FAIL(?:\*\*)?\s*\|", body, re.IGNORECASE))
            has_error_static = bool(re.search(r"\|\s*error\s*\|", body, re.IGNORECASE))
            if verdict == "PASS" and (has_fail_row or has_error_static):
                errs.append(f"{path}: verdict is PASS despite FAIL expectation or error-severity static check")
        required_sections = ("Summary", "Static Checks", "Expectation Results", "Failures", "Warnings", "Test Files")
        for sec in required_sections:
            if not re.search(rf"(?im)^##\s+{re.escape(sec)}\b", body):
                errs.append(f"{path}: bailiff report missing required section `## {sec}`")

    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate tacit markdown artifacts")
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--mermaid-only", action="store_true")
    args = ap.parse_args(argv)

    all_errs: list[str] = []
    for f in args.files:
        if not f.is_file():
            all_errs.append(f"{f}: file not found")
            continue
        all_errs.extend(validate_file(f, mermaid_only=args.mermaid_only))

    for e in all_errs:
        print(f"validate_artifacts: ERROR: {e}", file=sys.stderr)
    if all_errs:
        return 1
    print(f"validate_artifacts: OK ({len(args.files)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
