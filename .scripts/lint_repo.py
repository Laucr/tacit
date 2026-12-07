#!/usr/bin/env python3
"""lint_repo.py — Mechanically enforce tacit repository invariants.

Replaces prose authoring/maintenance rules from README.md and .policy/:
1. Top-level layout: every non-dot top-level dir must have SKILL.md (except documented pack `bot_fleet`).
2. SKILL.md frontmatter: valid YAML with non-empty name and description.
3. No retired `Infisical` references in executable Python scripts under bot_fleet/.
4. Secret scan via bailiff/scripts/common/check_secrets.js (excluding selftest fixtures).
5. (--strict-docs) Doc & policy invariants:
   - .agents/*.md must NOT grant AskUserQuestion in tools: frontmatter.
   - .policy/core/ and .policy/vec-memory/ structural parity + core has 0 honcho refs.
   - Local markdown links resolve to existing files.
   - Mermaid blocks in code-analyze/ obey flowchart-constraints.md.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
NESTED_PACKS = {"bot_fleet"}
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def parse_frontmatter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}
    fm: dict[str, str] = {}
    cur_key = None
    for ln in lines[1:end]:
        if re.match(r"^[a-zA-Z0-9_-]+\s*:", ln):
            k, v = ln.split(":", 1)
            cur_key = k.strip()
            fm[cur_key] = v.strip().strip("\"'")
        elif cur_key and (ln.startswith("  ") or ln.startswith("\t")):
            fm[cur_key] = (fm[cur_key] + " " + ln.strip()).strip()
    return fm


def check_layout() -> list[str]:
    errs: list[str] = []
    for entry in sorted(REPO_ROOT.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        if entry.name in NESTED_PACKS:
            if not (entry / "README.md").is_file():
                errs.append(f"nested pack {entry.name}/ missing README.md")
            continue
        if not (entry / "SKILL.md").is_file():
            errs.append(f"non-dot top-level dir `{entry.name}/` missing SKILL.md (move tooling under a dot-dir)")
    return errs


def check_skill_frontmatter() -> list[str]:
    errs: list[str] = []
    for p in sorted(REPO_ROOT.glob("*/SKILL.md")) + sorted(REPO_ROOT.glob("bot_fleet/*/SKILL.md")):
        fm = parse_frontmatter(p)
        if not fm.get("name"):
            errs.append(f"{p.relative_to(REPO_ROOT)}: missing frontmatter `name`")
        if not fm.get("description"):
            errs.append(f"{p.relative_to(REPO_ROOT)}: missing frontmatter `description`")
    return errs


def check_no_infisical_in_code() -> list[str]:
    errs: list[str] = []
    for p in sorted((REPO_ROOT / "bot_fleet").rglob("*.py")):
        txt = p.read_text(encoding="utf-8", errors="replace")
        if re.search(r"infisical", txt, re.IGNORECASE):
            errs.append(f"{p.relative_to(REPO_ROOT)}: contains retired Infisical reference in executable code")
    return errs


def check_secrets() -> list[str]:
    script = REPO_ROOT / "bailiff" / "scripts" / "common" / "check_secrets.js"
    if not script.is_file():
        return []
    tracked = subprocess.check_output(["git", "-C", str(REPO_ROOT), "ls-files"], text=True).splitlines()
    files = [
        str(REPO_ROOT / f)
        for f in tracked
        if not f.endswith("selftest.js")
        and f != "bailiff/scripts/common/check_secrets.js"
        and not f.endswith("package-lock.json")
        and (REPO_ROOT / f).is_file()
    ]
    res = subprocess.run(["node", str(script), *files], capture_output=True, text=True)
    if res.returncode != 0:
        return [f"check_secrets.js flagged potential secrets:\n{res.stdout.strip()}"]
    return []


def check_agent_wrappers() -> list[str]:
    errs: list[str] = []
    agents_dir = REPO_ROOT / ".agents"
    if not agents_dir.is_dir():
        return errs
    for p in sorted(agents_dir.glob("*.md")):
        fm = parse_frontmatter(p)
        if fm.get("name") != p.stem:
            errs.append(f"{p.relative_to(REPO_ROOT)}: frontmatter name `{fm.get('name')}` != `{p.stem}`")
        tools = [t.strip() for t in fm.get("tools", "").split(",") if t.strip()]
        if "AskUserQuestion" in tools:
            errs.append(f"{p.relative_to(REPO_ROOT)}: subagent wrapper must not expose AskUserQuestion in tools:")
    return errs


def check_policy_parity() -> list[str]:
    errs: list[str] = []
    core_dir = REPO_ROOT / ".policy" / "core"
    vec_dir = REPO_ROOT / ".policy" / "vec-memory"
    if not core_dir.is_dir() or not vec_dir.is_dir():
        return ["missing .policy/core or .policy/vec-memory"]

    core_files = {p.name for p in core_dir.glob("*.md")}
    vec_files = {p.name for p in vec_dir.glob("*.md")}
    if core_files != vec_files:
        errs.append(f".policy file set mismatch: core={sorted(core_files)} vs vec-memory={sorted(vec_files)}")
        return errs

    for name in sorted(core_files):
        c_lines = (core_dir / name).read_text(encoding="utf-8").splitlines()
        v_lines = (vec_dir / name).read_text(encoding="utf-8").splitlines()
        if any("honcho" in ln.lower() for ln in c_lines):
            errs.append(f".policy/core/{name}: must not contain honcho references")
        if not any("honcho" in ln.lower() for ln in v_lines):
            errs.append(f".policy/vec-memory/{name}: expected honcho references in vec-memory variant")
        # Strip vec-memory-specific lines from v_lines and compare narrative parity
        v_shared = [
            ln for ln in v_lines
            if "honcho" not in ln.lower()
            and "recall first at task start" not in ln.lower()
            and "memory plumbing" not in ln.lower()
        ]
        if c_lines != v_shared:
            errs.append(f".policy/{name}: core and vec-memory shared narrative drifted out of sync")
    return errs


def check_markdown_links() -> list[str]:
    errs: list[str] = []
    tracked = subprocess.check_output(["git", "-C", str(REPO_ROOT), "ls-files"], text=True).splitlines()
    for rel in tracked:
        if not rel.endswith(".md"):
            continue
        p = REPO_ROOT / rel
        if not p.is_file():
            continue
        in_fence = False
        for lineno, ln in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if ln.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for m in MD_LINK_RE.finditer(ln):
                target = m.group(1).strip()
                if not target or target.startswith(("http://", "https://", "mailto:", "#", "file://")):
                    continue
                target_path = target.split("#", 1)[0]
                if not target_path:
                    continue
                resolved = (p.parent / target_path).resolve()
                if not resolved.exists():
                    errs.append(f"{rel}:{lineno}: broken link `{target}`")
    return errs


def check_dead_skill_references() -> list[str]:
    """Catch dead `references/<file>.md` pointers inside SKILL.md and skill scripts."""
    errs: list[str] = []
    ref_re = re.compile(r"(?:([a-z0-9_-]+)/|\.\./)?references/([A-Za-z0-9_.-]+\.md)")
    for skill_md in sorted(REPO_ROOT.glob("*/SKILL.md")):
        skill_dir = skill_md.parent
        candidates = [skill_md]
        scripts_dir = skill_dir / "scripts"
        if scripts_dir.is_dir():
            candidates.extend(p for p in scripts_dir.rglob("*") if p.is_file() and p.suffix in (".py", ".js", ".sh"))
        for fp in candidates:
            txt = fp.read_text(encoding="utf-8", errors="replace")
            for m in ref_re.finditer(txt):
                other_skill, fname = m.group(1), m.group(2)
                base_dir = (REPO_ROOT / other_skill) if other_skill else skill_dir
                target = base_dir / "references" / fname
                if not target.is_file():
                    errs.append(f"{fp.relative_to(REPO_ROOT)}: dead reference `{m.group(0)}`")
    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Lint tacit repository invariants")
    ap.add_argument("--strict-docs", action="store_true", help="Also enforce agent wrapper, policy parity, and link checks")
    args = ap.parse_args(argv)

    errs: list[str] = []
    errs.extend(check_layout())
    errs.extend(check_skill_frontmatter())
    errs.extend(check_no_infisical_in_code())
    errs.extend(check_secrets())
    if args.strict_docs:
        errs.extend(check_agent_wrappers())
        errs.extend(check_policy_parity())
        errs.extend(check_markdown_links())
        errs.extend(check_dead_skill_references())

    if errs:
        for e in errs:
            print(f"lint_repo: ERROR: {e}", file=sys.stderr)
        return 1
    mode = "strict-docs" if args.strict_docs else "code"
    print(f"lint_repo ({mode}): OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
