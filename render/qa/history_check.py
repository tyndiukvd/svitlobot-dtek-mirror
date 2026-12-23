#!/usr/bin/env python3
"""Перевірка зебри «Змін» без браузера: вона має показувати лише останню зміну — що було відключенням у попередньому
графіку і стало світлом у поточному. Кожен сценарій — послідовність графіків на дату. Код виходу 1, якщо є проблеми."""
import datetime, json, os, random, sys, tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path[:0] = [os.path.join(ROOT, "scripts"), os.path.join(ROOT, "render")]
import render  # noqa: E402
import render_images as ri  # noqa: E402

DATE = "2026-12-22"
CODE = {v: k for k, v in ri.HALF.items()}


def day(*spans):
    """day((8, 10.5)) -> 48 півгодин."""
    return "".join("1" if any(a <= i / 2 < b for a, b in spans) else "0" for i in range(48))


def slots(h):
    return {str(i + 1): CODE[h[2 * i:2 * i + 2]] for i in range(24)}


def plan(seq):
    with tempfile.TemporaryDirectory() as tmp:
        revs = [{"sourceUpdate": "22.12.2026 10:00", "groups": {"GPV2.1": slots(h)}} for h in seq]
        json.dump({"revisions": revs}, open(os.path.join(tmp, DATE + ".json"), "w"))
        old, ri.HIST = ri.HIST, tmp
        try:
            return dict(ri.plan("2.1", 5, datetime.date.fromisoformat(DATE)))
        finally:
            ri.HIST = old


def zebra(data):
    return "".join("1" if o == "1" and n != "1" else "0" for o, n in zip(data["old"], data["halves"]))


def main():
    bad = []

    def ok(name, cond):
        if not cond:
            bad.append(name)

    def last(seq):
        return plan(seq)[render.change_name(DATE, seq[-2], seq[-1])]

    base = day((8, 14))
    ok("прибране з попереднього графіка", zebra(last([base, day((8, 10.5))])) == day((10.5, 14)))
    ok("раніше прибране не показується", zebra(last([day((8, 14), (17, 21)), base, day((8, 10.5))])) == day((10.5, 14)))
    ok("додали й прибрали: лише останнє", zebra(last([base, day((8, 14), (21, 22.5)), base])) == day((21, 22.5)))
    ok("лише додали: зебри немає", zebra(last([base, day((8, 16))])) == day())
    ok("усе скасували", zebra(last([base, day((17, 19)), day()])) == day((17, 19)))
    ok("один графік: лише g-", [n[0] for n in plan([base])] == ["g"])
    a, b = base, day((8, 12))
    n1 = render.change_name(DATE, a, b)
    ok("нічого не змінилось: не малювати", not ri.needs_draw(n1, {n1}, False))
    ok("немає файлу: малювати", ri.needs_draw(n1, set(), False))
    ok("нове оформлення: малювати", ri.needs_draw(n1, {n1}, True))

    rnd = random.Random(1)
    for k in range(300):
        seq = []
        while len(seq) < rnd.randint(2, 9):
            h = "".join(rnd.choice("01") * rnd.randint(1, 8) for _ in range(48))[:48]
            if not seq or seq[-1] != h:
                seq.append(h)
        jobs = plan(seq)
        for old in seq[:-1][-5:]:
            if not render.changes_supported(old, seq[-1]):
                continue
            d = jobs[render.change_name(DATE, old, seq[-1])]
            want = "".join("1" if old[i] == "1" and seq[-1][i] != "1" else "0" for i in range(48))
            ok(f"випадкова історія {k}", zebra(d) == want)

    print("зебра «Змін»: проблем", len(bad), *bad[:10], sep="\n  " if bad else " ")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
