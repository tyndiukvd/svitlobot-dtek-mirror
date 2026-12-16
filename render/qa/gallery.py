#!/usr/bin/env python3
"""Рендерить 22 затверджені сценарії (JSON з dump_scen.js) у каталог; код виходу 1, якщо QA знайшов проблеми.
Використання: gallery.py scen.json out_dir"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import render
scen = json.load(open(sys.argv[1]))
res = render.render_many([(n + '.png', d) for n, d in scen.items()], sys.argv[2])
bad = {n: q['issues'] for n, q in res.items() if q['issues']}
for n, q in res.items(): print(n, q['cls'], q['issues'])
sys.exit(1 if bad else 0)
