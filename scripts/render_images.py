#!/usr/bin/env python3
"""Рендер картинок графіка для черги GPV2.1 з data/history/*.json у каталог OUT.

Що рендериться (ім'я файлу = ключ від ВМІСТУ, див. render/render.py; тому кеш raw.githubusercontent
не може віддати «чужу» картинку: інший графік = інше ім'я):
  g-<дата>-<k>.png            поточний графік на кожну дату >= вчора
  c-<дата>-<kold>-<knew>.png  «Зміни» від кожного з 5 останніх попередніх графіків цієї дати до поточного;
                              зеброю показано ВСЕ, що було відключенням у будь-якій версії за день, а тепер зі світлом
Ідемпотентно: уже наявні файли не перемальовуються (крім «Змін», у яких відтоді змінилась зебра); зайві PNG видаляються (але лише коли є що рендерити —
порожні/биті дані ніколи не стирають наявні картинки). Картинка з проблемами автоперевірки (QA) не
публікується: бот тоді шле текст.
Код виходу: 0 — усе гаразд, 2 — частину картинок не вдалося зробити (решта працює), 1 — збій.
Використання: render_images.py OUT [--group 2.1] [--keep-transitions 3]"""
import argparse, json, os, re, sys
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "render"))
import render  # noqa: E402

HIST = os.path.join(ROOT, "data", "history")
KYIV = ZoneInfo("Europe/Kyiv")
HALF = {"yes": "00", "no": "11", "first": "10", "second": "01", "mfirst": "20", "msecond": "02"}
MAX_BYTES = 4_000_000   # Telegram: фото до 10 МБ; тримаємо запас


def halves_of(slots):
    """{'1':'yes',...,'24':'no'} -> 48 символів 0/1/2 (як halvesFromIntervals у боті)."""
    if not isinstance(slots, dict):
        return None
    h = "".join(HALF.get(slots.get(str(i), "yes"), "00") for i in range(1, 25))
    return h if render.HALVES_RE.match(h) else None


def ever_off(versions):
    """Півгодини, що були відключенням (1) хоча б в одній із версій графіка: 48 символів 0/1."""
    return "".join("1" if "1" in col else "0" for col in zip(*versions))


def needs_draw(name, data, existing, redraw, drawn_zebra):
    """Чи малювати файл. Ім'я «Змін» не містить усієї історії дня: якщо графік повернувся до тієї самої пари
    (А→Б→В→А→Б), зебра вже інша, і старий файл із таким ім'ям показав би неповну історію."""
    return redraw or name not in existing or drawn_zebra.get(name) != data.get("old")


def upd_label(source_update):
    m = re.match(r"^(\d{2})\.(\d{2})\.\d{4} (\d{2}:\d{2})$", source_update or "")
    return f"{m.group(1)}.{m.group(2)} о {m.group(3)}" if m else ""


def plan(group, keep_transitions, today):
    """Повертає [(ім'я, DATA)] за history."""
    jobs, seen = [], set()
    yesterday = (today - timedelta(days=1)).isoformat()
    for fn in sorted(os.listdir(HIST)) if os.path.isdir(HIST) else []:
        m = re.match(r"^(\d{4}-\d{2}-\d{2})\.json$", fn)
        if not m or m.group(1) < yesterday:
            continue
        date = m.group(1)
        try:
            doc = json.load(open(os.path.join(HIST, fn), encoding="utf-8"))
        except Exception as e:  # биттий файл історії не повинен валити решту
            print(f"! {fn}: {e}", file=sys.stderr); continue
        seq = []  # послідовність РІЗНИХ графіків: [(halves, upd)]
        for rev in doc.get("revisions", []):
            h = halves_of((rev.get("groups") or {}).get("GPV" + group))
            if h is None:
                continue
            if not seq or seq[-1][0] != h:
                seq.append((h, upd_label(rev.get("sourceUpdate"))))
        if not seq:
            continue
        cur, upd = seq[-1]
        jobs.append((render.graph_name(date, cur), render.graph_data(date, cur, upd)))
        # Зебра показує всю історію дня (23.12): кожне відключення, яке було в будь-якій версії, а тепер прибране,
        # навіть якщо його додали вже після першого графіка. Проміжні пости «Змін» бот видаляє.
        # Ім'я лишається парою «попередній-поточний»: за ним бот шукає файл.
        history = ever_off([h for h, _ in seq[:-1]]) if len(seq) > 1 else cur
        # «Зміни» з кожного з останніх попередніх графіків до поточного: бот міг пропустити проміжну версію,
        # тоді він порівнює свій збережений графік із поточним — картинка для цієї пари теж має бути.
        for old, _ in seq[:-1][-keep_transitions:]:
            if render.changes_supported(old, cur):
                jobs.append((render.change_name(date, old, cur), render.change_data(date, history, cur, upd)))
    uniq = []
    for n, d in jobs:
        if n not in seen:
            seen.add(n); uniq.append((n, d))
    return uniq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--group", default="2.1"); ap.add_argument("--keep-transitions", type=int, default=5)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    today = datetime.now(timezone.utc).astimezone(KYIV).date()
    jobs = plan(a.group, a.keep_transitions, today)
    existing = {f for f in os.listdir(a.out) if f.endswith(".png")}
    wanted = {n for n, _ in jobs}
    changed, failed = False, []
    try:
        prev = json.load(open(os.path.join(a.out, "manifest.json"), encoding="utf-8"))
        old_design, drawn_zebra = prev.get("design"), dict(prev.get("zebra") or {})
    except Exception:
        old_design, drawn_zebra = None, {}
    redraw = old_design != render.DESIGN  # нове оформлення: перемальовуємо все (старі файли лишаються, доки нові не готові)
    todo = [(n, d) for n, d in jobs if needs_draw(n, d, existing, redraw, drawn_zebra)]
    if todo:
        tmp = os.path.join(a.out, ".tmp"); os.makedirs(tmp, exist_ok=True)
        res = render.render_many(todo, tmp)
        for n, qa in res.items():
            p = os.path.join(tmp, n)
            size = os.path.getsize(p)
            if qa["issues"] or size > MAX_BYTES:
                failed.append({"name": n, "issues": qa["issues"][:5], "bytes": size}); os.remove(p); continue
            os.replace(p, os.path.join(a.out, n)); changed = True
            drawn_zebra[n] = dict(todo)[n].get("old")
        os.rmdir(tmp)
    if wanted:  # прибираємо старе лише коли дані живі
        for f in existing - wanted:
            os.remove(os.path.join(a.out, f)); changed = True
    files = sorted(f for f in os.listdir(a.out) if f.endswith(".png"))
    if changed or redraw or not os.path.exists(os.path.join(a.out, "manifest.json")):
        man = {"schemaVersion": 1, "design": render.DESIGN, "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "group": a.group, "files": {f: os.path.getsize(os.path.join(a.out, f)) for f in files},
               "zebra": {f: drawn_zebra[f] for f in files if drawn_zebra.get(f)}, "failed": failed}
        json.dump(man, open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        changed = True
    print(json.dumps({"changed": changed, "files": len(files), "rendered": len(todo) - len(failed), "failed": failed}, ensure_ascii=False))
    if changed:
        open(os.path.abspath(a.out).rstrip("/") + ".changed", "w").close()
    sys.exit(2 if failed else 0)


if __name__ == "__main__":
    main()
