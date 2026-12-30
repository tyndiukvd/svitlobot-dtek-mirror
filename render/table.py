"""Рендер «простої таблиці» (DTEK-стиль, дві колонки 00–12 / 12–24), затверджено 18.12.

Шапка й підвал беруться з шаблону card.html (дата, «оновлено»), правий верхній кут приглушується
масками mute-mask.png (по пікселях), таблиця малюється шаблоном table.html. Колір відключень — один
параметр RED у table.html (клас N<RED>, зараз «y» = яскравіший неон-контур).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
SHELL_RED = 'n'


def foot_text(upd):
    """Підпис у підвалі. Запасне джерело часу оновлення може не давати: тоді без «оновлено» (30.12 вийшло «оновлено» і порожньо)."""
    return 'за даними ДТЕК' + (' · оновлено ' + upd if upd else '')


def halves_to_iv(h):
    out, a = [], None
    for i, ch in enumerate(h + '#'):
        if ch == '1' and a is None: a = i
        elif ch != '1' and a is not None: out.append([a / 2, i / 2]); a = None
    return out


def dur(h):
    t = round(h * 60); H, M = divmod(t, 60)
    return (f'{H} год' if H else '') + (' ' if H and M else '') + (f'{M} хв' if M else '')


def _mute(png):
    import numpy as np
    from PIL import Image
    C = np.array([6, 16, 26.6]); S = .45
    a = np.asarray(Image.open(png).convert('RGB')).astype(float)
    M = np.zeros(a.shape[:2]); M[0:560, 520:1080] = np.asarray(Image.open(os.path.join(HERE, 'mute-mask.png'))).astype(float) / 255
    al = (S * M)[..., None]; out = np.round(a * (1 - al) + C * al)
    t = a.mean(2) > 150
    for dy in range(-3, 4):  # захищаємо текст (розширена маска, коло r=3)
        pass
    m = t.copy()
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            if dx * dx + dy * dy <= 9: m |= np.roll(np.roll(t, dy, 0), dx, 1)
    Image.fromarray(np.where(m[..., None], a, out).astype(np.uint8)).save(png)


def make_shell(browser, base, data, out):
    """Фон з шапкою/підвалом без таблиці: PNG 1080×1350."""
    d = {**base, **data, 'cards': [], 'segs': [dict(a=0, b=1440, k='on')], 'light': [[0, 1440]], 'adapt': False}
    page = browser.new_page(viewport={'width': 1080, 'height': 1350}, device_scale_factor=1)
    try:
        page.add_init_script('window.DATA=' + json.dumps(d, ensure_ascii=False))
        page.goto('file://' + os.path.join(HERE, 'card.html'))
        page.wait_for_function('window.__over!==undefined||window.__err', timeout=20000)
        page.wait_for_timeout(250)
        page.evaluate(open(os.path.join(HERE, 'inject.js'), encoding='utf-8').read(), 'B2M')
        page.wait_for_timeout(150)
        page.evaluate("""(foot)=>{const c=document.getElementById('c');c.classList.add('c2');
          [...document.querySelector('.z').children].forEach(e=>{if(!e.classList.contains('g1')&&!e.classList.contains('foot'))e.style.visibility='hidden'});
          const f=document.querySelector('.foot');f.querySelector('.logo').style.display='none';
          f.style.cssText+=';position:absolute;left:0;right:0;bottom:-12px;padding-top:18px;margin:0';
          f.querySelector('.brand span').textContent=foot;}""", foot_text(data.get('upd')))
        page.wait_for_timeout(80)
        sg = page.evaluate("""()=>{const R=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]};const d=document.querySelector('.date'),s=document.querySelector('.brand span');
          return {date:R(d),dateOver:d.scrollWidth-d.clientWidth,span:R(s),spanOver:s.scrollWidth-s.clientWidth,b:R(document.querySelector('.brand b')),link:R(document.querySelector('.link')),
          fs:[...document.querySelectorAll('.g1 *,.foot *')].filter(e=>e.children.length==0&&e.textContent.trim()&&getComputedStyle(e).display!='none').map(e=>parseFloat(getComputedStyle(e).fontSize))}}""")
        page.locator('#c').screenshot(path=out)
    finally:
        page.close()
    _mute(out)
    return sg


def render_table(browser, base, data, out, tmpdir):
    """data: graph_data/change_data + 'halves' (+ 'old'). Повертає {'issues': [...]} як qa.js."""
    sys_path = os.path.join(HERE, 'qa')
    import sys
    if sys_path not in sys.path: sys.path.insert(0, sys_path)
    import qa_table
    os.makedirs(tmpdir, exist_ok=True)
    shell = os.path.join(tmpdir, 'shell-%s.png' % abs(hash((data.get('date'), data.get('upd'), data.get('kicker')))))
    sg = make_shell(browser, base, data, shell)
    page = browser.new_page(viewport={'width': 1080, 'height': 1350}, device_scale_factor=1)
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    try:
        payload = {'halves': data['halves'], 'shell': 'file://' + shell, 'fix': True, 'red': SHELL_RED}
        if data.get('old'): payload['old'] = data['old']
        page.add_init_script('window.DATA=' + json.dumps(payload))
        page.goto('file://' + os.path.join(HERE, 'table.html'))
        page.wait_for_function('window.__done||window.__err', timeout=20000)
        if page.evaluate('window.__err||null'): raise RuntimeError('таблиця: ' + page.evaluate('window.__err'))
        page.wait_for_timeout(100)
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        page.locator('#c').screenshot(path=out)
        g = page.evaluate('window.__geom()')
    finally:
        page.close()
    zp = None
    if data.get('old'):  # знімок без зебри: перевірка, що зебра не торкається зеленого контуру
        zp = out + '.nz.png'
        page = browser.new_page(viewport={'width': 1080, 'height': 1350}, device_scale_factor=1)
        try:
            page.add_init_script('window.DATA=' + json.dumps({**payload, 'css': '.chg{display:none!important}'}))
            page.goto('file://' + os.path.join(HERE, 'table.html'))
            page.wait_for_function('window.__done||window.__err', timeout=20000); page.wait_for_timeout(100)
            page.locator('#c').screenshot(path=zp)
        finally:
            page.close()
    labels = [dur(b - a) for a, b in halves_to_iv(data['halves'])]
    issues = qa_table.check(out, g, sg, labels, zp, 2)
    issues += qa_table.check_layout(out, g, data['halves'], data.get('old'))
    if zp: os.remove(zp)
    if errs: issues.append('pageerror: ' + '; '.join(errs))
    return {'issues': issues}
