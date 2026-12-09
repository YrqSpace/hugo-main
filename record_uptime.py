#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每天记录一次各组件状态到 static/uptime-history.json"""
import json
import urllib.request
import datetime
import os

API = "https://tinky.instatus.com/v3/components.json"
HISTORY = "static/uptime-history.json"


def main():
    with urllib.request.urlopen(API, timeout=20) as r:
        data = json.load(r)

    # 北京时间当天
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=8)).strftime("%Y-%m-%d")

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
        ok = c.get("status") == "OPERATIONAL"
        slot = hist.setdefault(name, {})
        # 同一天多次采样：只要有一次异常就记异常
        slot[today] = slot.get(today, True) and ok

    with open(HISTORY, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2, sort_keys=True)


if __name__ == "__main__":
    main()
