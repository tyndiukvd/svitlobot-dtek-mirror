#!/usr/bin/env python3
"""Зеркало графика DTEK (Одеса): забирает DisconSchedule.fact и обновляет data/.

Файлы:
  data/odesa.json              текущий снимок (fact + нормализованные интервалы)
  data/history/YYYY-MM-DD.json история ревизий графика на конкретную дату
Правила: при ошибке старые данные не затираются (меняется только статус);
пустой/подозрительный ответ - ошибка; коммит только если изменился contentHash.
"""
import hashlib, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import attention  # noqa: E402
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

URL = "https://www.dtek-oem.com.ua/ua/shutdowns"
HOME_URL = "https://www.dtek-oem.com.ua/ua"
NEWS_URL = "https://www.dtek-oem.com.ua/ua/news"
JS_ATTENTION = "[...document.querySelectorAll('.m-attention__text')].map(e => e.innerText)"
JS_NEWS = ("[...document.querySelectorAll('.news__item')].map(e => ({"
           "date: (e.querySelector('.news__date') || {}).textContent || '', "
           "title: (e.querySelector('.news__subtitle') || {}).textContent || ''}))")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data", "odesa.json")
HIST = os.path.join(ROOT, "data", "history")
DEBUG = os.path.join(ROOT, "debug")
KEEP_DAYS = 60            # сколько дней истории хранить
MAX_REVISIONS = 150       # максимум ревизий на один день (зебра «Змін» показывает всю историю дня; реально бывает до 15)
KYIV = ZoneInfo("Europe/Kyiv")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")
GROUP_RE = re.compile(r"^GPV\d+\.\d+$")
# слот часа -> (первые 30 мин, вторые 30 мин); off = нет света, maybe = возможное отключение
HALVES = {"yes": ("on", "on"), "no": ("off", "off"), "first": ("off", "on"),
          "second": ("on", "off"), "mfirst": ("maybe", "on"), "msecond": ("on", "maybe")}


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate(fact):
    if not isinstance(fact, dict) or not fact.get("data") or not fact.get("update"):
        raise ValueError("fact пустой или без data/update")
    if not any(GROUP_RE.match(g) and len(s) == 24
               for day in fact["data"].values() for g, s in day.items()):
        raise ValueError("в fact нет ни одной группы GPVx.y с 24 слотами")


def content_hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]


def halves(slots):
    out = []
    for h in range(1, 25):
        out += HALVES.get(slots.get(str(h), "yes"), ("on", "on"))
    return out  # 48 значений


def intervals(slots):
    """Нормализация: [{start,end,possible,minutes}], точность 30 мин, end 24:00 допустим."""
    hh, res, start, kind = halves(slots), [], None, None
    fmt = lambda n: f"{n // 2:02d}:{30 * (n % 2):02d}"
    for i, st in enumerate(hh + ["end"]):
        if start is not None and st != kind:
            res.append({"start": fmt(start), "end": fmt(i), "possible": kind == "maybe", "minutes": (i - start) * 30})
            start = None
        if start is None and st in ("off", "maybe"):
            start, kind = i, st
    return res


def day_key(epoch):
    return datetime.fromtimestamp(int(epoch), KYIV).strftime("%Y-%m-%d")


def normalize(fact):
    days = {}
    for ep, groups in fact["data"].items():
        days[day_key(ep)] = {g: intervals(s) for g, s in groups.items() if GROUP_RE.match(g) and len(s) == 24}
    return days


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return None


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def update_history(fact, fetched_at):
    for ep, groups in fact["data"].items():
        date = day_key(ep)
        path = os.path.join(HIST, date + ".json")
        doc = load(path) or {"schemaVersion": 1, "date": date, "epoch": int(ep), "revisions": []}
        raw = {g: s for g, s in groups.items() if GROUP_RE.match(g)}
        h = content_hash(raw)
        if doc["revisions"] and doc["revisions"][-1]["hash"] == h:
            continue
        doc["revisions"].append({"seenAt": fetched_at, "sourceUpdate": fact["update"], "hash": h, "groups": raw})
        if len(doc["revisions"]) > MAX_REVISIONS:  # першу ревізію зберігаємо завжди: з неї починається історія дня
            doc["revisions"] = doc["revisions"][:1] + doc["revisions"][-(MAX_REVISIONS - 1):]
        dump(path, doc)
    # ограничить размер истории
    files = sorted(f for f in os.listdir(HIST) if re.match(r"\d{4}-\d{2}-\d{2}\.json$", f)) if os.path.isdir(HIST) else []
    for f in files[:-KEEP_DAYS]:
        os.remove(os.path.join(HIST, f))


def read_list(page, url, marker, js):
    """Список с дополнительной страницы; None = прочитать не удалось (в т.ч. страница-заглушка без marker)."""
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=20000)
        page.wait_for_selector(marker, state="attached", timeout=10000)
        return page.evaluate(js)
    except Exception as e:  # noqa: BLE001
        print(f"[notice] {url}: {str(e)[:150]}", file=sys.stderr)
        return None


def read_notice(page):
    """Плашка на главной и новости об экстренных. Только запись: сбой не влияет на забор графика."""
    # .media-list (блок новостей) есть на настоящей главной всегда, даже когда плашки нет
    return attention.site_notice(read_list(page, HOME_URL, ".media-list", JS_ATTENTION),
                                 read_list(page, NEWS_URL, ".news__item", JS_NEWS))


def fetch_fact():
    from playwright.sync_api import sync_playwright
    last = None
    for attempt in range(3):
        try:
            with sync_playwright() as p:
                b = p.chromium.launch()
                ctx = b.new_context(user_agent=UA, locale="uk-UA", timezone_id="Europe/Kyiv")
                page = ctx.new_page()
                try:
                    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_function("typeof DisconSchedule !== 'undefined' && !!DisconSchedule.fact", timeout=30000)
                    fact = page.evaluate("DisconSchedule.fact")
                    validate(fact)
                    try:  # объявления страницы: ошибка чтения блока не должна ронять забор графика
                        texts = page.evaluate(JS_ATTENTION)
                    except Exception:  # noqa: BLE001
                        texts = None
                    return fact, (attention.summarize(texts) if texts is not None else None), read_notice(page)
                except Exception:
                    os.makedirs(DEBUG, exist_ok=True)
                    try:
                        html = page.content()
                        print(f"[debug] title={page.title()!r} url={page.url} html_len={len(html)}", file=sys.stderr)
                        print("[debug] html head:", re.sub(r"\s+", " ", html[:600]), file=sys.stderr)
                        for m in list(re.finditer(r"DisconSchedule", html))[:6]:
                            print("[debug] ctx:", re.sub(r"\s+", " ", html[max(0, m.start() - 60):m.start() + 160]), file=sys.stderr)
                        print("[debug] typeof:", page.evaluate("typeof DisconSchedule + ' ' + (typeof DisconSchedule !== 'undefined' ? Object.keys(DisconSchedule).join(',') : '')"), file=sys.stderr)
                        print("[debug] маркеры:", {k: (k in html) for k in ("Incapsula", "_Incapsula_Resource", "DisconSchedule", "captcha")}, file=sys.stderr)
                        open(os.path.join(DEBUG, "debug.html"), "w", encoding="utf-8").write(page.content())
                        page.screenshot(path=os.path.join(DEBUG, "debug.png"))
                    except Exception:  # noqa: BLE001
                        pass
                    raise
                finally:
                    b.close()
        except Exception as e:  # noqa: BLE001
            last = e
            print(f"попытка {attempt + 1} не удалась: {e}", file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(str(last)[:300])


def main():
    now = now_iso()
    old = load(OUT)
    try:
        fact, attn, notice = fetch_fact()
    except Exception as e:  # noqa: BLE001
        err = str(e)[:300]
        print("ОШИБКА:", err, file=sys.stderr)
        if not old:
            return 1
        if old.get("lastUpdateStatus") == "error" and old.get("lastError") == err:
            return 2  # та же ошибка: не коммитим повторно
        old.update(lastUpdateStatus="error", lastError=err, fetchedAt=now)
        dump(OUT, old)
        return 2
    h = content_hash(fact)
    if old and old.get("contentHash") == h and old.get("lastUpdateStatus") == "ok" and old.get("attention") == attn \
            and old.get("siteNotice") == notice:
        print("без изменений"); return 0
    doc = {"schemaVersion": 1, "source": "dtek-oem.com.ua", "fetchedAt": now, "lastSuccessAt": now,
           "lastUpdateStatus": "ok", "lastError": None, "sourceUpdate": fact["update"],
           "contentHash": h, "attention": attn, "siteNotice": notice, "intervals": normalize(fact), "fact": fact}
    dump(OUT, doc)
    update_history(fact, now)
    print("обновлено:", fact["update"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
