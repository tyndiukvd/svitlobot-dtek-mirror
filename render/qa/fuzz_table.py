#!/usr/bin/env python3
"""Випадкові графіки та «Зміни» через table.html: ті самі автоперевірки, що й у робочому рендері (qa_table.py).
Плюс самоперевірка: навмисно зіпсовані картинки мають бути відхилені.
Використання: fuzz_table.py [кількість=60] [seed=1]  → код 1, якщо є проблеми."""
import json, os, random, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import render, table, qa_table  # noqa: E402

BREAK = {  # опис: CSS, який псує картинку
    'смуги зебри починаються заново в кожній клітинці': '.chg.rm{background-size:auto!important;background-position:0 0!important}',
    'лінія зміщена': '.gl{margin-top:4px}', 'лінія товща': '.gl{outline:1px solid #2eaa7a}', 'лінія не доходить до бірюзової': '.gl{transform:scaleX(.96)}',
    'лінія налазить на бірюзову': '.gl{z-index:9!important;transform:scaleX(1.04)}', 'лінії зникли': '.gl{display:none}', 'рамки клітинок повернулись': '#c.HL .cell.l2{box-shadow:inset 0 0 0 2px #3ddc84!important}',
    'зебра зміщена': '.chg.rm{margin-top:9px}', 'зебра зникла': '.chg.rm{display:none!important}', 'червоний блок зміщений': '.blk{margin-top:9px}', 'блискавка зникла': '.blk .ico{display:none!important}', 'блискавка зміщена': '.blk .ico{margin-top:14px}', 'блискавка завелика': '.blk .ico{width:200px;height:200px}',
    'підсвітку годин прибрано': '#c .row .hl{background:rgba(34,230,242,.1)!important}', 'підсвічено цілу годину замість половини': '#c .row:has(i.o) .hl{background:rgba(248,56,90,.3)!important}',
    'червоне на бірюзовій': '.blk{margin-left:-4px!important}'}

def rnd(r):
    """Випадковий рядок із 48 півгодин блоками різної довжини."""
    h = ''; v = r.random() < .3
    while len(h) < 48: h += ('1' if v else '0') * r.choice([1, 1, 2, 3, 4, 5, 7, 9, 12]); v = not v
    return h[:48]

def shoot(browser, shell, halves, old, tmp, css=''):
    d = {'halves': halves, 'shell': 'file://' + shell, 'fix': True, 'red': table.SHELL_RED}
    if old: d['old'] = old
    out = []
    for i, extra in enumerate([css] + ([css + '.chg{display:none!important}'] if old else [])):
        p = browser.new_page(viewport={'width': 1080, 'height': 1350}); f = os.path.join(tmp, f'{os.getpid()}-{i}.png')
        p.add_init_script('window.DATA=' + json.dumps({**d, 'css': extra})); p.goto('file://' + os.path.join(HERE, '..', 'table.html'))
        p.wait_for_function('window.__done||window.__err'); assert not p.evaluate('window.__err||null')
        p.locator('#c').screenshot(path=f); out.append(f)
        if i == 0: g = p.evaluate('window.__geom()')
        p.close()
    lab = [table.dur(b - a) for a, b in table.halves_to_iv(halves)]
    return qa_table.check(out[0], g, None, lab, out[1] if old else None, 2) + qa_table.check_layout(out[0], g, halves, old)

def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    from playwright.sync_api import sync_playwright
    r = random.Random(seed); bad = 0; tmp = tempfile.mkdtemp()
    with sync_playwright() as pw:
        b = render._launch(pw); shell = os.path.join(tmp, f'shell{seed}.png')
        table.make_shell(b, render.BASE, render.change_data('2026-12-18', '1' * 48, '0' * 48, '18.12 о 21:30'), shell)
        for i in range(n):
            h, o = rnd(r), (rnd(r) if i % 4 else None); iss = shoot(b, shell, h, o, tmp)
            if iss: bad += 1; print('ПРОБЛЕМА', h, o, '|', '; '.join(iss[:3]))
        o, h = '0' * 5 + '1' + '0' * 10 + '1' * 8 + '0' * 5 + '1' * 4 + '0' * 4 + '1' * 5 + '0' * 6, '0' * 16 + '1' * 5 + '0' * 8 + '1' + '0' * 8 + '1' * 3 + '0' * 7
        assert not shoot(b, shell, h, o, tmp), 'еталон самоперевірки має бути чистим'
        for name, css in BREAK.items():
            if not shoot(b, shell, h, o, tmp, css): bad += 1; print('НЕ ПОМІЧЕНО:', name)
        b.close()
    print(f'випадкових графіків {n} (seed {seed}), зламаних навмисно {len(BREAK)}, проблем {bad}'); sys.exit(1 if bad else 0)

if __name__ == '__main__': main()
