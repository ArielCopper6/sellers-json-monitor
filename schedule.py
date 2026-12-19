#!/usr/bin/env python3
"""Decides when the automatic checks run: 06:30 and 10:00 Israel time, summer and winter.

GitHub's timer is often late and skips most attempts: in practice it wakes schedule.yml only
every 3 to 6 hours. So each time it either starts a check that is due, waits up to 5.5 hours
for the next one (a GitHub job may last 6), or does nothing. Reads recent "Update dashboard" runs as JSON on stdin and prints the
seconds to wait before starting a check, or "skip".
"""
import datetime as dt
import json
import sys
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Jerusalem")
TIMES = [dt.time(6, 30), dt.time(10, 0)]
MAX_WAIT = 330 * 60  # seconds
MAX_TRIES = 3        # failed checks per time slot


def decide(now, runs):
    """now: aware datetime. runs: [{createdAt, status, conclusion}] of full checks. -> seconds or None"""
    local = now.astimezone(TZ)
    slots = [dt.datetime.combine(local.date(), t, TZ).astimezone(dt.timezone.utc) for t in TIMES]
    past = [s for s in slots if s <= now]
    if past:
        since = [r for r in runs if dt.datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00")) >= past[-1]]
        ok = [r for r in since if r["status"] != "completed" or r["conclusion"] == "success"]
        if not ok and len(since) < MAX_TRIES:
            return 0
    for s in slots:
        wait = (s - now).total_seconds()
        if 0 < wait <= MAX_WAIT:
            return int(wait) + 5
    return None


if __name__ == "__main__":
    result = decide(dt.datetime.now(dt.timezone.utc), json.load(sys.stdin))
    print("skip" if result is None else result)
