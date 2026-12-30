#!/usr/bin/env python3
"""Рендер картинок графіка «Варіант 1 · мобільний» (HTML + Playwright/Chromium).

Вхід — рядки «halves»: 48 символів (по півгодини доби), як у боті: 0 = світло, 1 = відключення, 2 = «можливо».
Картинка — чиста функція від halves (і підпису «оновлено»), тому її ім'я = ключ від вмісту.

Імена файлів:
  g-<дата>-<k>.png        графік на дату, k = sha1(halves)[:10]
  c-<дата>-<kold>-<knew>.png   зміни old -> new

Використання (як модуль): render_many(jobs, outdir)
CLI:  render.py graph  --date 2026-12-17 --halves <48> --upd "16.12 о 22:03" -o out.png
      render.py change --date 2026-12-17 --old <48> --new <48> --upd "..." -o out.png
"""
import argparse, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))

DN = ['Неділя', 'Понеділок', 'Вівторок', 'Середа', 'Четвер', 'Пʼятниця', 'Субота']  # індекс = JS getUTCDay (0 = неділя)
MONTHS = ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня', 'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня']
HALVES_RE = re.compile(r'^[012]{48}$')

# Параметри затвердженого варіанту (як у mkscen.sh: ADAPT=1 LFS=26 TG=split XV=B2M SW=lightcards OPT=1 HT=1350 IC=6 DV=z0 NOCAP=1)
BASE = dict(variant='J', bg='q4', p='p1', fx=1350, tk='p', sw='lightcards', opt=1, dv='z0', nocap=True, ic='6',
            maxp=0, tg='split', lfs=26, adapt=True, minh=0, keep=0)


# Версія оформлення: змінюйте при правці шаблону, щоб наявні картинки перемалювались (імена ті самі).
# 2 — 17.12: підвал «ДТЕК · оновлено …» з відступом від кнопки; висота 1080×1350 (4:5): з довгим підписом
#     Telegram не додає бічних полів (3:4 давало розмиті поля, перевірено в тест-каналі).
#     3 — 18.12: «проста таблиця» (DTEK-стиль, render/table.py). Відкат: STYLE='card' + DESIGN=4 (старий шаблон card.html лишається).
#     5 — 19.12: зебра «Змін» не накриває зелені лінії годин (розрив 7px), прозорість −⅓.
#     6 — 23.12: лише горизонтальні зелені лінії 4px впритул до бірюзових; зебра = різниця з першим графіком дати.
#     7 — 23.12: зебра «Змін» знову лише остання зміна (попередній графік → поточний), без історії дня.
#     8 — 23.12: смуги зебри продовжуються через зелені лінії (єдиний візерунок на колонку).
#     9 — 30.12: години відключення підсвічені червоним, заливка посилюється до блока (варіант Г3).
STYLE = 'table'
DESIGN = 9 if STYLE == 'table' else 4


def key(halves):
    return hashlib.sha1(halves.encode()).hexdigest()[:10]


def graph_name(date, halves):
    return f'g-{date}-{key(halves)}.png'


def change_name(date, old, new):
    return f'c-{date}-{key(old)}-{key(new)}.png'


def date_label(date):
    import datetime
    d = datetime.date.fromisoformat(date)
    return f'{DN[(d.weekday() + 1) % 7]}, {d.day} {MONTHS[d.month - 1]}'


def runs(halves, kind):
    """Інтервали [початок, кінець) у хвилинах для символу kind."""
    out, a = [], None
    for i, ch in enumerate(halves + '#'):
        if ch == kind and a is None:
            a = i
        elif ch != kind and a is not None:
            out.append([a * 30, i * 30]); a = None
    return out


def dur(m):
    h, mm = divmod(m, 60)
    return (f'{h} год' if h else '') + (' ' if h and mm else '') + (f'{mm} хв' if mm else '')


def light_of(blocked):
    L, t = [], 0
    for a, b in sorted(blocked):
        if a > t: L.append([t, a])
        t = max(t, b)
    if t < 1440: L.append([t, 1440])
    return L


def graph_data(date, halves, upd):
    offs, maybe = runs(halves, '1'), runs(halves, '2')
    allr = sorted([(r, 'off') for r in offs] + [(r, 'maybe') for r in maybe], key=lambda x: x[0][0])
    segs, t = [], 0
    for r, k in allr:
        if r[0] > t: segs.append(dict(a=t, b=r[0], k='on'))
        segs.append(dict(a=r[0], b=r[1], k=k)); t = r[1]
    if t < 1440: segs.append(dict(a=t, b=1440, k='on'))
    return dict(kicker='Графік відключень', date=date_label(date), upd=upd, cardsTitle='Світла не буде', segs=segs,
                cards=[dict(k=k, r=r) for r, k in allr], light=light_of([r for r, _ in allr]), halves=halves)


def change_data(date, old_halves, new_halves, upd):
    olds, news = runs(old_halves, '1'), runs(new_halves, '1')
    def st(m):
        o = any(a <= m < b for a, b in olds); n = any(a <= m < b for a, b in news)
        return 'same' if o and n else 'added' if n else 'removed' if o else 'on'
    segs = []
    for m in range(0, 1440, 30):
        k = st(m)
        if segs and segs[-1]['k'] == k: segs[-1]['b'] = m + 30
        else: segs.append(dict(a=m, b=m + 30, k=k))
    cards = []
    for n in news:
        ov = [o for o in olds if o[0] < n[1] and o[1] > n[0]]
        if not ov: cards.append(dict(k='added', tag='НОВЕ', r=n)); continue
        o = ov[0]
        if o == n and len(ov) == 1: cards.append(dict(k='off', r=n)); continue
        d2 = (n[1] - n[0]) - (o[1] - o[0])
        if d2 > 0: cards.append(dict(k='added', tag='ПОДОВЖЕНО', old=o, r=n, pill='+' + dur(d2)))
        elif d2 < 0: cards.append(dict(k='short', tag='СКОРОЧЕНО', old=o, r=n, pill='−' + dur(-d2)))
        else: cards.append(dict(k='added', tag='ЗМІЩЕНО', old=o, r=n))
    for o in olds:
        if not any(o[0] < n[1] and n[0] < o[1] for n in news):
            cards.append(dict(k='removed', tag='ПРИБРАНО', r=o, pill=' '))
    cards.sort(key=lambda c: c['r'][0])
    return dict(kicker='Зміни у графіку', date=date_label(date), upd=upd, cardsTitle='Світла не буде', segs=segs,
                cards=cards, light=light_of(news), halves=new_halves, old=old_halves)


def changes_supported(old, new):
    """Картинка «Зміни» будується лише за відключеннями (1); якщо вони не різняться — картинки немає."""
    return HALVES_RE.match(old) and HALVES_RE.match(new) and runs(old, '1') != runs(new, '1')


def _launch(pw):
    exe = os.environ.get('CHROMIUM_PATH') or None
    return pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])


def render_data(browser, data, out):
    """Рендерить один сценарій (словник DATA) у PNG. Повертає звіт автоперевірки ({'issues': [...]})."""
    # «Можливо» (2) таблиця не показує і окремого запасного шаблону для них немає (рішення 18.12): рахуються лише відключення (1)
    if STYLE == 'table' and data.get('halves'):
        import table
        return table.render_table(browser, BASE, data, out, os.path.join(__import__('tempfile').gettempdir(), 'svitlobot-shell'))
    return render_card(browser, data, out)


def render_card(browser, data, out):
    page = browser.new_page(viewport={'width': 1080, 'height': BASE['fx']}, device_scale_factor=1)
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    try:
        page.add_init_script('window.DATA=' + json.dumps({**data, **BASE}, ensure_ascii=False))
        page.goto('file://' + os.path.join(HERE, 'card.html'))
        page.wait_for_function('window.__over!==undefined||window.__err', timeout=20000)
        err = page.evaluate('window.__err')
        if err: raise RuntimeError('шаблон: ' + err)
        page.wait_for_timeout(250)
        # inject.js — «голе» тіло функції XV=>{...} із затвердженого noic.js (варіант B2M)
        page.evaluate(open(os.path.join(HERE, 'inject.js'), encoding='utf-8').read(), 'B2M')
        page.wait_for_timeout(150)
        qa = page.evaluate('(' + open(os.path.join(HERE, 'qa', 'qa.js'), encoding='utf-8').read().replace('module.exports=', '', 1).rstrip().rstrip(';') + ')()')
        over = page.evaluate('window.__ov||0')
        if over: qa['issues'].append(f'переповнення {over}px')
        if errs: qa['issues'].append('pageerror: ' + '; '.join(errs))
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        page.locator('#c').screenshot(path=out)
        return qa
    finally:
        page.close()


def render_many(jobs, outdir):
    """jobs: [(filename, data)] -> {filename: qa}. Падає, якщо автоперевірка знайшла проблеми."""
    from playwright.sync_api import sync_playwright
    res = {}
    with sync_playwright() as pw:
        b = _launch(pw)
        try:
            for name, data in jobs:
                res[name] = render_data(b, data, os.path.join(outdir, name))
        finally:
            b.close()
    return res


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    g = sub.add_parser('graph'); g.add_argument('--date', required=True); g.add_argument('--halves', required=True)
    c = sub.add_parser('change'); c.add_argument('--date', required=True); c.add_argument('--old', required=True); c.add_argument('--new', required=True)
    for p in (g, c):
        p.add_argument('--upd', default=''); p.add_argument('-o', required=True)
    a = ap.parse_args()
    if a.cmd == 'graph':
        assert HALVES_RE.match(a.halves); data = graph_data(a.date, a.halves, a.upd)
    else:
        assert changes_supported(a.old, a.new); data = change_data(a.date, a.old, a.new, a.upd)
    r = render_many([(os.path.basename(a.o), data)], os.path.dirname(os.path.abspath(a.o)))
    print(json.dumps(r, ensure_ascii=False)); sys.exit(1 if any(v['issues'] for v in r.values()) else 0)


if __name__ == '__main__':
    main()
