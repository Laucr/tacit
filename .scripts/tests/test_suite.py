"""Comprehensive unit test suite for tacit executable scripts.

Run: python3 -m unittest discover -s .scripts/tests -v
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_module(name: str, rel_path: str):
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class PlumbTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plumb = load_module("plumb_drift_check", "plumb/scripts/drift_check.py")

    def test_drift_matrix_and_strict_and_readonly(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".claude" / "prds").mkdir(parents=True)
            (root / ".claude" / "plans").mkdir(parents=True)
            (root / ".claude" / "reports").mkdir(parents=True)

            (root / ".claude" / "prds" / "auth.md").write_text(
                "---\nfeature: auth\nartifact: prd\nversion: 2.0\nlast_aligned: 2026-07-01\nstatus: current\n---\n# Auth\n"
            )
            (root / ".claude" / "plans" / "auth.md").write_text(
                "---\nfeature: auth\nartifact: plan\nversion: 1.0\nprd_version: 1.0\nlast_aligned: 2026-06-01\nstatus: current\n---\n# Plan\n"
            )
            (root / ".claude" / "reports" / "auth-bailiff.md").write_text(
                "---\nfeature: auth\nartifact: bailiff\nversion: 1.0\nprd_version: 1.0\nplan_version: 1.0\nlast_aligned: 2026-06-01\nstatus: superseded\n---\n# Old\n"
            )
            (root / ".claude" / "reports" / "auth-bailiff-r2.md").write_text(
                "---\nfeature: auth\nartifact: bailiff\nversion: 2.0\nprd_version: 2.0\nplan_version: 1.0\nlast_aligned: 2026-07-01\nstatus: current\n---\n# New\n"
            )

            before = {p: p.read_bytes() for p in root.rglob("*.md")}
            feats = self.plumb.discover(root)
            self.assertIn("auth", feats)
            drifts = self.plumb.judge(feats["auth"])
            self.assertEqual(drifts["plan"].severity, "STALE")
            self.assertEqual(drifts["bailiff"].severity, "CURRENT")

            rc = self.plumb.main(["--root", str(root), "--strict"])
            self.assertEqual(rc, 1)
            # Read-only guarantee
            after = {p: p.read_bytes() for p in root.rglob("*.md")}
            self.assertEqual(before, after)

    def test_legacy_inference_softens_stale_to_warn(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".claude" / "prds").mkdir(parents=True)
            (root / ".claude" / "plans").mkdir(parents=True)
            (root / ".claude" / "prds" / "pay_v2.0.md").write_text("# Pay PRD\n**Version:** 2.0\n")
            (root / ".claude" / "plans" / "pay_v1.0.md").write_text("# Pay Plan\n**PRD Version:** 1.0\n")
            feats = self.plumb.discover(root)
            drifts = self.plumb.judge(feats["pay"])
            self.assertEqual(drifts["plan"].severity, "WARN")


class HeraldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render = load_module("herald_render", "herald/scripts/render.py")
        cls.setup = load_module("herald_setup", "herald/scripts/setup.py")

    def test_setup_and_render_default_config_parity(self):
        cfg = self.setup.parse(self.setup.DEFAULT_CONFIG)
        self.assertEqual(cfg.get("output_dir"), self.render.DEFAULT_OUTPUT_DIR)
        self.assertEqual(cfg.get("emit_index"), "false")
        self.assertEqual(cfg.get("mermaid"), self.render.DEFAULT_MERMAID)

    def test_render_all_four_kinds_no_emoji_no_cdn(self):
        emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
        samples = {
            "demo-bailiff.md": "---\nfeature: demo\nartifact: bailiff\nversion: 1.0\nprd_version: 1.0\nplan_version: 1.0\nlast_aligned: 2026-07-01\nstatus: current\n---\n# Bailiff Report: demo\n**Verdict:** PASS\n\n## Static Checks\nNo findings.\n\n## Summary\nAll good.\n",
            "demo-build.md": "---\nfeature: demo\nartifact: build\nversion: 1.0\nprd_version: 1.0\nplan_version: 1.0\nlast_aligned: 2026-07-01\nstatus: current\n---\n# Build Report: demo\n\n## Summary\nImplemented feature.\n\n## Deviations from Plan\nNone.\n",
            "main-abc1234-20260701T1200.md": "# Drift Report\n**Severity:** minor\n\n## Convention Drift\n### [UPDATE] logging\nUse structured logger.\n",
            "20260701_module_demo.md": "# Analysis: demo\n**Level:** module\n**Depth:** quick\n\n## Overview\nClean module.\n",
        }
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_dir = root / "html"
            out_dir.mkdir()
            for fname, content in samples.items():
                md = root / fname
                md.write_text(content, encoding="utf-8")
                out_html = out_dir / (md.stem + ".html")
                self.render.render_one(md, out_html, mermaid_mode="none")
                html = out_html.read_text(encoding="utf-8")
                self.assertIn("<!doctype html>", html.lower())
                self.assertIn("--nd-", html)
                self.assertNotIn("https://cdn.", html)
                self.assertNotIn("fonts.googleapis.com", html)
                self.assertIsNone(emoji_re.search(html), f"emoji found in rendered {fname}")

    def test_auto_is_local_and_kroki_requires_selection(self):
        with mock.patch.object(self.render, "_render_mmdc", return_value=None), \
                mock.patch.object(self.render, "_render_kroki", return_value="<svg/>") as remote:
            self.assertEqual(self.render._render_mermaid_svg("diagram", "auto"), (None, "fallback"))
            remote.assert_not_called()
            self.assertEqual(self.render._render_mermaid_svg("diagram", "kroki"), ("<svg/>", "kroki"))
            remote.assert_called_once_with("diagram")

    def test_find_reports_discovers_all_four_kinds(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".claude/reports").mkdir(parents=True)
            (root / ".claude/analyses").mkdir(parents=True)
            (root / ".claude/memory/history/drift").mkdir(parents=True)
            (root / ".claude/reports/a-bailiff.md").write_text("# Bailiff\n")
            (root / ".claude/reports/a-build.md").write_text("# Build\n")
            (root / ".claude/analyses/20260701_module_x.md").write_text("# Analysis\n")
            (root / ".claude/memory/history/drift/main-abc1234-20260701T1200.md").write_text("# Drift\n")
            revised = root / ".claude/reports/a-bailiff-r2.md"
            revised.write_text("# Revised report\n")
            found = self.render.find_reports(root / ".claude")
            self.assertIn(revised, found)
            self.assertEqual(self.render.detect_kind(revised), "bailiff")
            self.render.render_one(revised, root / "revision.html", mermaid_mode="none")
            kinds = {self.render.detect_kind(p) for p in found}
            self.assertEqual(kinds, {"bailiff", "build", "analysis", "drift"})


class LedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = load_module("tacit_ledger", "plumb/scripts/ledger.py")

    def test_overwrite_archives_and_enforces_caps(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.ledger.update_section(root, "Blueprint", ["- **auth** (2026-07-01): chose JWT"], now="2026-07-01T00:00:00Z")
            self.ledger.update_section(root, "Blueprint", ["- **auth** (2026-07-02): switched to OAuth"], now="2026-07-02T00:00:00Z")
            arch = self.ledger.archive_path(root).read_text(encoding="utf-8")
            self.assertIn("chose JWT", arch)
            self.assertEqual(self.ledger.main(["--root", str(root), "validate"]), 0)
            with self.assertRaises(ValueError):
                self.ledger.update_section(root, "Bailiff", [f"- line {i}" for i in range(11)])


class InquestStatusUpdaterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.upd = load_module("inquest_updater", "inquest/scripts/update_bailiff_status.py")

    def test_merge_preserves_prior_keys_and_body(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "demo-bailiff.md"
            body = "\n# Bailiff Report\nBody must remain byte-identical.\n"
            p.write_text(
                "---\nfeature: demo\nartifact: bailiff\nversion: 1.0\nstatus: current\nfindings_status:\n  F1: CONFIRMED_FIXED\n---\n" + body,
                encoding="utf-8",
            )
            status, gap = self.upd.update_report(p, {"F2": "CONFIRMED_DEFERRED"}, ".claude/reports/demo-inquest-r1.md", triaged_at="2026-07-01")
            self.assertEqual(status, "triaged-partial")
            self.assertFalse(gap)
            updated = p.read_text(encoding="utf-8")
            self.assertIn("F1: CONFIRMED_FIXED", updated)
            self.assertIn("F2: CONFIRMED_DEFERRED", updated)
            self.assertTrue(updated.endswith(body))


class ValidateArtifactsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.va = load_module("validate_artifacts", ".scripts/validate_artifacts.py")

    def test_bailiff_pass_blocked_by_error_static_and_missing_sections(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad-bailiff.md"
            p.write_text(
                "---\nfeature: x\nartifact: bailiff\nversion: 1.0\nprd_version: 1.0\nplan_version: 1.0\nlast_aligned: 2026-07-01\nstatus: current\n---\n**Verdict:** PASS\n| 1 | a.go | 10 | defer | error | leak |\n"
            )
            errs = self.va.validate_file(p)
            self.assertTrue(any("verdict is PASS" in e for e in errs))
            self.assertTrue(any("missing required section `## Failures`" in e for e in errs))
            self.assertTrue(any("missing required section `## Test Files`" in e for e in errs))

    def test_missing_or_misleading_metadata_cannot_bypass_verdict_checks(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "demo-bailiff-r2.md"
            for header in ("", "---\nartifact: typo\n---\n", "---\nartifact: build\n---\n"):
                p.write_text(header + "**Verdict:** PASS\n| endpoint | FAIL |\n")
                errs = self.va.validate_file(p)
                self.assertTrue(any("expected artifact=bailiff" in e for e in errs))
                self.assertTrue(any("verdict is PASS" in e for e in errs))

    def test_mermaid_quoting_lint(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "m.md"
            p.write_text("```mermaid\ngraph TD\n  a[Unquoted Label] --> b[\"Quoted\"]\n```\n")
            errs = self.va.validate_file(p, mermaid_only=True)
            self.assertTrue(any("not double-quoted" in e for e in errs))


class JsonToSchemaTests(unittest.TestCase):
    def test_generate_and_validate_schema_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            sample = Path(td) / "order_payload.json"
            schema = Path(td) / "order_payload_schema.json"
            sample.write_text(json.dumps({
                "id": 1,
                "created_at": "2026-07-01T10:00:00Z",
                "billing": {"city": "NYC", "zip": "10001", "country": "US"},
                "shipping": {"city": "LA", "zip": "90001", "country": "US"},
            }))
            r1 = subprocess.run(
                ["node", str(REPO_ROOT / "json-to-schema/scripts/generate_schema.js"), str(sample), "--out", str(schema)],
                capture_output=True, text=True,
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)
            out = json.loads(schema.read_text())
            self.assertIn("definitions", out)
            self.assertNotIn("required", out)
            r2 = subprocess.run(
                ["node", str(REPO_ROOT / "json-to-schema/scripts/validate_schema.js"), str(schema), str(sample)],
                capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)


class HonchoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.honcho = load_module("honcho_cli", "honcho/scripts/honcho.py")

    def test_honcho_dir_precedence(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            explicit = root / "explicit"
            with mock.patch.dict(os.environ, {"HONCHO_HOME": str(explicit)}):
                self.assertEqual(Path(self.honcho._honcho_dir()), explicit)

            # Agent-neutral .honcho beats harness-specific dirs and docker-compose.yml
            proj = root / "proj"
            (proj / ".honcho").mkdir(parents=True)
            (proj / ".claude" / "honcho").mkdir(parents=True)
            (proj / "docker-compose.yml").write_text("services: {}\n")
            sub = proj / "nested" / "dir"
            sub.mkdir(parents=True)
            with mock.patch.dict(os.environ, {"HONCHO_HOME": ""}):
                with mock.patch("os.getcwd", return_value=str(sub)):
                    self.assertEqual(Path(self.honcho._honcho_dir()), proj / ".honcho")

            # Harness-specific dirs (.codex/honcho, .grok/honcho, .agy/honcho, etc.) work too
            for rel in (".codex/honcho", ".grok/honcho", ".agy/honcho", ".claude/honcho"):
                p2 = root / f"proj_{rel.replace('/', '_')}"
                target = p2 / rel
                target.mkdir(parents=True)
                with mock.patch.dict(os.environ, {"HONCHO_HOME": ""}):
                    with mock.patch("os.getcwd", return_value=str(p2)):
                        self.assertEqual(Path(self.honcho._honcho_dir()), target)

    def test_agent_agnostic_defaults_and_memboard_parity(self):
        env_clean = {
            k: v for k, v in os.environ.items()
            if k not in ("HONCHO_WORKSPACE", "HONCHO_OBSERVER", "HONCHO_OBSERVED")
        }
        with mock.patch.dict(os.environ, env_clean, clear=True):
            self.assertEqual(self.honcho._workspace(), "default")
            self.assertEqual(self.honcho._observer(), "agent")
            self.assertEqual(self.honcho._observed(), "user")

        skill_md = (REPO_ROOT / "honcho/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("claude-code", skill_md.lower())
        self.assertNotIn("allowed-tools:", skill_md)

        memboard_api = (REPO_ROOT / ".pkg/memboard/src/api.ts").read_text(encoding="utf-8")
        self.assertIn("|| 'default'", memboard_api)
        self.assertIn("|| 'agent'", memboard_api)
        memboard_list = (REPO_ROOT / ".pkg/memboard/src/components/MemoryList.tsx").read_text(encoding="utf-8")
        self.assertNotIn("Claude Code", memboard_list)

    def test_routing_recall_remember_and_manage_alias(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td).resolve()
            with mock.patch.dict(os.environ, {"HONCHO_HOME": str(home)}):
                # session map via manage alias
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = self.honcho.main(["manage", "session", "map", "demo-proj"])
                self.assertEqual(rc, 0)
                self.assertEqual(self.honcho.get_active_session(), "demo-proj")

                # recall semantic search
                def fake_api(method, path, body=None):
                    if path.endswith("/conclusions/query"):
                        return [{"content": "User prefers uv", "id": "c1", "session_id": "demo-proj", "created_at": "2026-07-01T00:00:00Z"}]
                    if path.endswith("/conclusions"):
                        return [{"id": "c2"}]
                    if path == "/health":
                        return {"status": "ok"}
                    if "/conclusions/list" in path:
                        return {"total": 1, "items": [{"id": "c1", "content": "User prefers uv"}]}
                    return {}

                with mock.patch.object(self.honcho, "_api", side_effect=fake_api):
                    buf = io.StringIO()
                    with redirect_stdout(buf):
                        rc = self.honcho.main(["recall", "python tooling"])
                    self.assertEqual(rc, 0)
                    self.assertIn("User prefers uv", buf.getvalue())

                    buf = io.StringIO()
                    with mock.patch("sys.stdin", io.StringIO('["User prefers stdlib-only scripts"]')):
                        with redirect_stdout(buf):
                            rc = self.honcho.main(["remember"])
                    self.assertEqual(rc, 0)
                    self.assertIn("Saved 1 observation(s) to session 'demo-proj'", buf.getvalue())

                    buf = io.StringIO()
                    with redirect_stdout(buf):
                        rc = self.honcho.main(["manage", "status"])
                    self.assertEqual(rc, 0)
                    self.assertIn("Honcho API: HEALTHY", buf.getvalue())
                    self.assertIn("Active session: demo-proj", buf.getvalue())

    def test_unknown_command_and_no_legacy_skill_refs(self):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = self.honcho.main(["does-not-exist"])
        self.assertEqual(rc, 1)
        src = (REPO_ROOT / "honcho/scripts/honcho.py").read_text(encoding="utf-8")
        for legacy in ("honcho-manage", "honcho-recall", "honcho-remember"):
            self.assertNotIn(legacy, src)


if __name__ == "__main__":
    unittest.main()
