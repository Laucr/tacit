"""Run from skill directory: python -m unittest discover -s tests -v"""
from __future__ import annotations

import datetime as dt
import importlib.util
import sys
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "digest_freshness.py"
SPEC = importlib.util.spec_from_file_location("digest_freshness", MODULE_PATH)
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)

NOW = dt.datetime(2026, 12, 5, 1, 30, tzinfo=dt.timezone.utc)  # ~09:30 HKT


class DigestFreshnessTests(unittest.TestCase):
    def test_fresh_post_within_24h_passes(self):
        post = {
            "id": "1",
            "username": "karpathy",
            "text": "new model note",
            "created_at": (NOW - dt.timedelta(hours=3)).isoformat(),
        }
        MOD.assert_citable_for_today(post, now=NOW)
        fresh, rejected = MOD.filter_digest_posts([post], now=NOW)
        self.assertEqual(len(fresh), 1)
        self.assertEqual(rejected, [])

    def test_old_post_cannot_pass_as_today(self):
        old = {
            "id": "2",
            "username": "karpathy",
            "text": "related older take",
            "created_at": (NOW - dt.timedelta(hours=48)).isoformat(),
        }
        with self.assertRaises(ValueError) as ctx:
            MOD.assert_citable_for_today(old, now=NOW)
        self.assertIn("not citable", str(ctx.exception))
        fresh, rejected = MOD.filter_digest_posts([old], now=NOW)
        self.assertEqual(fresh, [])
        self.assertEqual(rejected[0]["_reject_reason"], "older_than_briefing_window")

    def test_since_prior_run_window(self):
        prior = NOW - dt.timedelta(hours=12)
        in_window = {
            "id": "3",
            "created_at": (NOW - dt.timedelta(hours=6)).isoformat(),
            "text": "after prior",
        }
        before_prior = {
            "id": "4",
            "created_at": (NOW - dt.timedelta(hours=18)).isoformat(),
            "text": "before prior",
        }
        fresh, rejected = MOD.filter_digest_posts(
            [in_window, before_prior], now=NOW, prior_run_at=prior
        )
        self.assertEqual([p["id"] for p in fresh], ["3"])
        self.assertEqual([p["id"] for p in rejected], ["4"])

    def test_unparseable_timestamp_not_evidence(self):
        post = {"id": "5", "created_at": "sometime last week", "text": "???"}
        with self.assertRaises(ValueError):
            MOD.assert_citable_for_today(post, now=NOW)


if __name__ == "__main__":
    unittest.main()
