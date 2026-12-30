#!/usr/bin/env python3
"""Картинки «на вимогу»: бот перейшов на запасне джерело й просить намалювати ПОТОЧНІ ДАНІ, які він прочитав.

Вхід (аргументи, перевіряються): дата YYYY-MM-DD, new = 48 символів 0/1/2 (графік), upd = «16.12 о 22:03» або порожній,
old = 48 символів (необов'язково): тоді додатково малюється «Зміни» old -> new.
Ім'я файлу = ключ від вмісту (render.graph_name / render.change_name), тож бот знаходить файл за тими самими halves.
Код виходу: 0 готово, 1 некоректні дані, 2 картинку не вдалося зробити або не пройшла автоперевірка.
"""
import argparse, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "render"))
import render  # noqa: E402

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
UPD_RE = re.compile(r"^(\d{2}\.\d{2} о \d{2}:\d{2})?$")


def build_jobs(date, new, old, upd):
    if not DATE_RE.match(date or ""):
        raise ValueError("date")
    import datetime
    datetime.date.fromisoformat(date)
    if not render.HALVES_RE.match(new or ""):
        raise ValueError("new")
    if old and not render.HALVES_RE.match(old):
        raise ValueError("old")
    if not UPD_RE.match(upd or ""):
        raise ValueError("upd")
    jobs = [(render.graph_name(date, new), render.graph_data(date, new, upd))]
    if old and render.changes_supported(old, new):
        jobs.append((render.change_name(date, old, new), render.change_data(date, old, new, upd)))
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--date"); ap.add_argument("--new"); ap.add_argument("--old", default="")
    ap.add_argument("--upd", default="")
    a = ap.parse_args()
    try:
        jobs = build_jobs(a.date, a.new, a.old, a.upd)
    except ValueError as e:
        print("некоректний вхід:", e, file=sys.stderr); return 1
    os.makedirs(a.out, exist_ok=True)
    res = render.render_many(jobs, a.out)
    bad = {n: qa["issues"] for n, qa in res.items() if qa["issues"]}
    for n in bad:
        os.remove(os.path.join(a.out, n))
    print({n: ("QA: %s" % bad[n]) if n in bad else "ok" for n in res})
    return 2 if bad or len(res) != len(jobs) else 0


if __name__ == "__main__":
    sys.exit(main())
