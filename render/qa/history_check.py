#!/usr/bin/env python3
"""Перевірка зебри «Змін» без браузера: вона має показувати всю історію дня, а не лише останню зміну.
Кожен сценарій — послідовність графіків на дату, від першого до поточного. Код виходу 1, якщо є проблеми."""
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
    ok("прибране з першого графіка", zebra(last([base, day((8, 10.5))])) == day((10.5, 14)))
    ok("додали й прибрали протягом дня", zebra(last([base, day((8, 14), (21, 22.5)), base])) == day((21, 22.5)))
    ok("прибране раніше лишається видимим",
       zebra(last([day((8, 14), (17, 21)), base, day((8, 10.5))])) == day((10.5, 14), (17, 21)))
    ok("прибрали й повернули: зебри немає", zebra(last([base, day((8, 10)), base])) == day())
    ok("лише додали: зебри немає", zebra(last([base, day((8, 16))])) == day())
    ok("усе скасували", zebra(last([base, day((17, 19)), day()])) == day((8, 14), (17, 19)))
    ok("один графік: лише g-", [n[0] for n in plan([base])] == ["g"])

    a, b, c = base, day((8, 12)), day((18, 20))
    n1 = render.change_name(DATE, a, b)
    d1, d2 = plan([a, b])[n1], plan([a, b, c, a, b])[n1]
    ok("та сама пара, довша історія: зебра інша", zebra(d1) != zebra(d2))
    ok("та сама пара, довша історія: перемалювати", ri.needs_draw(n1, d2, {n1}, False, {n1: d1["old"]}))
    ok("нічого не змінилось: не малювати", not ri.needs_draw(n1, d1, {n1}, False, {n1: d1["old"]}))
    g = render.graph_name(DATE, b)
    ok("звичайний графік без змін: не малювати", not ri.needs_draw(g, plan([a, b])[g], {g}, False, {}))

    rnd = random.Random(1)
    for k in range(300):
        seq = []
        while len(seq) < rnd.randint(2, 9):
            h = "".join(rnd.choice("01") * rnd.randint(1, 8) for _ in range(48))[:48]
            if not seq or seq[-1] != h:
                seq.append(h)
        want = "".join("1" if seq[-1][i] == "0" and any(h[i] == "1" for h in seq) else "0" for i in range(48))
        jobs = plan(seq)
        changes = [d for n, d in jobs.items() if n[0] == "c"]
        ok(f"випадкова історія {k}", changes and all(zebra(d) == want for d in changes))

    print("історія дня: проблем", len(bad), *bad[:10], sep="\n  " if bad else " ")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
