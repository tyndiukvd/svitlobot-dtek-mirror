#!/usr/bin/env python3
"""Пишет heartbeat.json: время последней УСПЕШНОЙ проверки DTEK (UTC и Киев).
Запускается только после успешного забора. Файл публикуется в отдельную ветку heartbeat
(каждый раз один новый коммит с force-push), чтобы не раздувать историю main.
Использование: heartbeat.py <куда писать>"""
import json, os, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
snap = json.load(open(os.path.join(root, "data", "odesa.json"), encoding="utf-8"))
now = datetime.now(timezone.utc)
doc = {
    "schemaVersion": 1,
    "lastCheckUtc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "lastCheckKyiv": now.astimezone(ZoneInfo("Europe/Kyiv")).strftime("%Y-%m-%d %H:%M:%S"),
    "lastCheckEpoch": int(now.timestamp()),
    "sourceUpdate": snap.get("sourceUpdate"),
    "contentHash": snap.get("contentHash"),
}
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=1)
    f.write("\n")
