#!/usr/bin/env python3
"""Запасной источник графика для зеркала: outage-data-ua (uapowerguardkit), файл data/odesa.json.

Зачем: DTEK (Incapsula) иногда не пускает раннер GitHub часами. Тогда картинки графика не из чего
строить, хотя бот уже берёт текст из запасного источника. Скрипт кладёт график из outage-data-ua
в data/history/ (ту же историю, из которой render_images.py рисует картинки), а data/odesa.json
НЕ трогает: это снимок именно DTEK, бот использует его как первый источник.

Формат fact у outage-data-ua такой же, как у DTEK: {data: {epoch дня: {GPVx.y: {"1".."24": yes/no/...}}}}.
Запускается только когда забор с DTEK не удался и последний успех старше --min-age минут.
Код выхода: 0 записано/уже актуально, 3 источник недоступен/устарел/некорректен (ничего не меняем).
"""
import argparse, json, os, re, sys, urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch  # noqa: E402

BASE = "https://raw.githubusercontent.com/uapowerguardkit/outage-data-ua/main/"
DATA_URL = BASE + "data/odesa.json"
STATUS_URL = BASE + "STATUS.md"
ROW_RE = re.compile(r"^\|\s*\[Одеська область\]\(images/odesa/\)\s*\|\s*(\d{2})\.(\d{2})\.(\d{4}) (\d{2}):(\d{2}):(\d{2})\s*\|", re.M)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "svitlobot-mirror"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse_status_age_min(md, now):
    """Минуты с последнего успешного парсинга Одессы по STATUS.md (время Киев) или None, если формат не узнан."""
    m = ROW_RE.search(md)
    if not m:
        return None
    d, mo, y, h, mi, s = map(int, m.groups())
    t = datetime(y, mo, d, h, mi, s, tzinfo=fetch.KYIV)
    return (now - t).total_seconds() / 60


def source_update_label(last_updated_iso):
    """'2026-12-30T07:06:15.325Z' -> '30.12.2026 09:06' (Киев): так sourceUpdate выглядит у DTEK."""
    t = datetime.fromisoformat(last_updated_iso.replace("Z", "+00:00")).astimezone(fetch.KYIV)
    return t.strftime("%d.%m.%Y %H:%M")


def apply(doc, now_iso):
    """Кладёт fact из doc в историю. Возвращает True, если что-то записано."""
    fact = doc.get("fact")
    fetch.validate({"data": (fact or {}).get("data"), "update": "x"})
    label = source_update_label(doc["lastUpdated"])
    before = {f: os.path.getmtime(os.path.join(fetch.HIST, f)) for f in os.listdir(fetch.HIST)} if os.path.isdir(fetch.HIST) else {}
    fetch.update_history({"data": fact["data"], "update": label}, now_iso)
    after = {f: os.path.getmtime(os.path.join(fetch.HIST, f)) for f in os.listdir(fetch.HIST)} if os.path.isdir(fetch.HIST) else {}
    return before != after


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-status-age", type=int, default=60, help="не брать, если парсинг у источника старше N минут")
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    try:
        age = parse_status_age_min(get(STATUS_URL), now)
        if age is None or age > a.max_status_age:
            print(f"источник не свежий или STATUS.md не распознан (age={age})", file=sys.stderr); return 3
        doc = json.loads(get(DATA_URL))
        changed = apply(doc, now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    except Exception as e:  # noqa: BLE001
        print("запасной источник недоступен:", str(e)[:300], file=sys.stderr); return 3
    print("запасной источник: история обновлена" if changed else "запасной источник: без изменений")
    return 0


if __name__ == "__main__":
    sys.exit(main())
