#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""记录各组件状态到 static/uptime-history.json（多状态 v3）"""
import json
import urllib.request
import datetime
import os

API = "https://tinky.instatus.com/v3/components.json"
HISTORY = "static/uptime-history.json"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

MAP = {
    "OPERATIONAL": "ok",
    "DEGRADEDPERFORMANCE": "deg",
    "UNDERMAINTENANCE": "maint",
    "PARTIALOUTAGE": "bad",
    "MAJOROUTAGE": "bad",
}
RANK = {"ok": 0, "maint": 1, "deg": 2, "bad": 3}


def main():
    print("recorder v3")
    req = urllib.request.Request(API, headers={
        "User-Agent": UA,
        "Accept": "application/json,text/plain,*/*",
    })
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
    except Exception as e:
        print("fetch failed, skip:", e)
        return

    # GitHub Actions 跑在 UTC，加 8 小时才是北京时间
    today = (datetime.datetime.now(datetime.timezone.utc)
             + datetime.timedelta(hours=8)).strftime("%Y-%m-%d")

    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    try:
        with open(HISTORY, encoding="utf-8") as f:
            hist = json.load(f)
    except Exception:
        hist = {}

    for c in data.get("components", []):
        if c.get("isParent") or c.get("children"):
            continue
        name = c.get("name")
        if not name:
            continue
        state = MAP.get(c.get("status"), "bad")
        slot = hist.setdefault(name, {})
        old = slot.get(today, "ok")
        if RANK[state] >= RANK.get(old, 0):  # 同一天留最严重的
            slot[today] = state

    with open(HISTORY, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("saved:", hist)


if __name__ == "__main__":
    main()
