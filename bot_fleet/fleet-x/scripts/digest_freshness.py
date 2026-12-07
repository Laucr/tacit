"""Digest freshness filter for Cooper briefings (fleet-x skill).

Skill rule: only cite posts inside the briefing window (~last 24h / since the
prior run). Do not backfill older "related" posts as evidence for today's takes.
"""
from __future__ import annotations

import datetime as dt
from email.utils import parsedate_to_datetime
from typing import Any

DEFAULT_WINDOW = dt.timedelta(hours=24)


def parse_created_at(raw: str | None, *, default_tz: dt.tzinfo = dt.timezone.utc) -> dt.datetime | None:
    if not raw:
        return None
    raw = str(raw).strip()
    # ISO first
    try:
        if raw.endswith("Z"):
            raw_iso = raw[:-1] + "+00:00"
        else:
            raw_iso = raw
        ts = dt.datetime.fromisoformat(raw_iso)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=default_tz)
        return ts.astimezone(dt.timezone.utc)
    except ValueError:
        pass
    try:
        ts = parsedate_to_datetime(raw)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=default_tz)
        return ts.astimezone(dt.timezone.utc)
    except Exception:
        return None


def briefing_cutoff(
    *,
    now: dt.datetime | None = None,
    prior_run_at: dt.datetime | None = None,
    window: dt.timedelta = DEFAULT_WINDOW,
) -> dt.datetime:
    """Cutoff for digest evidence.

    - If prior_run_at is set, use it (since the prior run).
    - Else use now − ~24h.
    Both are compared in UTC.
    """
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=dt.timezone.utc)
    now = now.astimezone(dt.timezone.utc)
    if prior_run_at is not None:
        pr = prior_run_at
        if pr.tzinfo is None:
            pr = pr.replace(tzinfo=dt.timezone.utc)
        return pr.astimezone(dt.timezone.utc)
    return now - window


def filter_digest_posts(
    posts: list[dict[str, Any]],
    *,
    now: dt.datetime | None = None,
    prior_run_at: dt.datetime | None = None,
    window: dt.timedelta = DEFAULT_WINDOW,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split posts into (fresh_enough_to_cite, rejected).

    Rejected includes older-than-window posts and posts with unparseable
    timestamps (cannot prove freshness → not digest evidence).
    """
    cutoff = briefing_cutoff(now=now, prior_run_at=prior_run_at, window=window)
    fresh: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for p in posts:
        ts = parse_created_at(p.get("created_at"))
        if ts is None:
            rejected.append({**p, "_reject_reason": "unparseable created_at"})
            continue
        if ts < cutoff:
            rejected.append({**p, "_reject_reason": "older_than_briefing_window", "_cutoff": cutoff.isoformat()})
            continue
        fresh.append(p)
    return fresh, rejected


def assert_citable_for_today(
    post: dict[str, Any],
    *,
    now: dt.datetime | None = None,
    prior_run_at: dt.datetime | None = None,
    window: dt.timedelta = DEFAULT_WINDOW,
) -> None:
    """Raise ValueError if this post must not be used as today's digest evidence."""
    fresh, rejected = filter_digest_posts(
        [post], now=now, prior_run_at=prior_run_at, window=window
    )
    if not fresh:
        reason = rejected[0].get("_reject_reason") if rejected else "rejected"
        raise ValueError(
            f"fleet-x digest freshness: post is not citable for today's take ({reason})"
        )
