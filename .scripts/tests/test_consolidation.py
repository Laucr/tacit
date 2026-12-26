"""Exercise installed skill entry points from a separate target project."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.project = Path(workspace.name)
        self.env = os.environ.copy()
        for key in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE"):
            self.env.pop(key, None)

    def execute(self, *args, stdin="", status=0):
        result = subprocess.run(args, cwd=self.project, env=self.env, input=stdin, text=True, capture_output=True)
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        return result.stdout

    def stub(self, name, script):
        cmd = self.project / name
        cmd.write_text("#!/bin/sh\n" + script + "\n")
        cmd.chmod(0o755)
        self.env["PATH"] = str(self.project) + os.pathsep + self.env["PATH"]

    def test_bailiff_runs_every_checker_after_findings(self):
        self.stub("node", 'echo "${1##*/}:$2"\ncase "$1" in *local_paths.js) exit 1 ;; esac')
        script = ROOT / "bailiff/scripts/check_all.sh"
        self.assertEqual(self.execute("bash", script, "sample file.go", status=1).splitlines(), [
            "check_local_paths.js:", "check_secrets.js:", "check_prethink.js:",
            "check_logging.js:sample file.go", "check_errors.js:sample file.go",
            "check_context.js:sample file.go", "check_defer.js:sample file.go",
        ])

    def test_metrics_scope_without_positional_target(self):
        self.stub("tokei", """[ "$1" = "./src dir" ] || exit 1
echo '{"Go":{"code":3,"reports":[{}]}}'""")
        (self.project / "src dir").mkdir()
        script = ROOT / "blueprint/scripts/collect_metrics.sh"
        result = json.loads(self.execute("bash", script, "--scope", "src dir"))
        self.assertEqual(result["total_code"], 3)
        self.execute("bash", script, "--scope", status=2)

    def test_scout_decisions_and_legacy_reports(self):
        parser = ROOT / "scout/scripts/parse_report.js"
        report = self.project / "report.md"
        decisions = "- [ ] [PLANNED] A\n- [x] [UPDATE] B\n- [ ] [SMELL] C\n"
        for heading in ("## Recommendations\n", "## Recommendations for Charter\n"):
            report.write_text(heading + decisions)
            data = json.loads(self.execute("node", parser, report))
            self.assertEqual([data[k][0]["action"] for k in ("planned", "updates", "smells")], ["A", "B", "C"])
            self.assertEqual(len(data["updates"]), 1)
            report.write_text(heading + "- [ ] legacy\n- [ ] [OTHER] foo\n")
            data = json.loads(self.execute("node", parser, report, status=1))
            self.assertEqual(len(data["undecided"]), 2)
            report.write_text("**Status:** APPLIED\n" + heading + decisions)
            self.execute("node", parser, report, status=1)
        for empty in ("Missing section\n", "## Recommendations\n"):
            report.write_text(empty)
            self.execute("node", parser, report, status=1)
        report.write_text("## Recommendations\nNo actionable recommendations.\n")
        self.execute("node", parser, report)

    def test_scout_compaction_preserves_pending_and_latest_applied(self):
        pending = self.project / "main-abc1234-20260101T1000.md"
        pending.write_text("## Recommendations\n- [ ] [DECIDE] Review\n")
        for i, branch in enumerate(("z", "b", "a"), 2):
            latest = self.project / f"{branch}-def4567-2026010{i}T1000.md"
            latest.write_text("**Status:** APPLIED\n**Commit:** def4567\n")
        result = self.execute("node", ROOT / "scout/scripts/compact_history.js", ".", "--threshold", "2")
        self.assertEqual(json.loads(result)["compacted"], 2)
        self.assertTrue(pending.exists())
        self.assertTrue(latest.exists())

    def test_new_go_package_requires_review(self):
        scripts = ROOT / "scout/scripts/go"
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.execute("git", "init", "-q")
        self.env.update(GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
                        GIT_AUTHOR_EMAIL="test@example.org", GIT_COMMITTER_EMAIL="test@example.org")
        self.execute("git", "commit", "-qm", "base", "--allow-empty")
        pkg = self.project / "sample package"
        pkg.mkdir()
        (pkg / "file.go").write_text("package demo\n")
        self.execute("git", "add", ".")
        self.execute("git", "commit", "-qm", "new package")
        findings = self.execute("node", scripts / "detect_structural.js", "HEAD^", "HEAD", status=1)
        self.assertEqual(json.loads(findings)["type"], "package_added")
        report = self.execute("node", scripts / "severity_filter.js", stdin=findings, status=1)
        (self.project / "report.md").write_text(report)
        parsed = self.execute("node", scripts.parent / "parse_report.js", "report.md", status=1)
        self.assertEqual(len(json.loads(parsed)["undecided"]), 1)
