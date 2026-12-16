#!/usr/bin/env python3
"""Регресія: рендерить 22 затверджені сценарії (JSON з dump_scen.js) і порівнює з еталонними PNG.
Використання: regress.py scen.json etalon_dir out_dir"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import render
from PIL import Image, ImageChops
scen = json.load(open(sys.argv[1])); et, out = sys.argv[2], sys.argv[3]
jobs = [(n + '.png', d) for n, d in scen.items()]
res = render.render_many(jobs, out)
bad = 0
for n, qa in res.items():
    a, b = Image.open(os.path.join(out, n)).convert('RGB'), Image.open(os.path.join(et, n)).convert('RGB')
    if a.size != b.size: diff = f'РОЗМІР {a.size} vs {b.size}'; bad += 1
    else:
        bb = ImageChops.difference(a, b).getbbox(); diff = 'ідентично' if not bb else f'відмінності {bb}'
        if bb: bad += 1
    print(n, a.size, diff, qa['issues'])
print('ПРОБЛЕМ:', bad)
