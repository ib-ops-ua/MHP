#!/usr/bin/env python3
"""Replace the CSS «inset» shorthand (Chrome/WebView 87+) by top/right/bottom/left, which every engine
knows: on WebView 80–86 (Android 10–11 without updates) «inset» is ignored and overlays collapse
(compat run 09.12.2026). Usage: python3 tools/expand-inset.py <files…>   (idempotent)"""
import re, sys

PROP = re.compile(r'(?<![\w-])inset\s*:\s*([^;}"\'\n]+?)\s*(!important)?\s*(?=[;}"\'\n])')

def expand(m):
    v = m.group(1).split()
    imp = ' !important' if m.group(2) else ''
    if len(v) == 1: t = r = b = l = v[0]
    elif len(v) == 2: t, r = v; b, l = t, r
    elif len(v) == 3: t, r, b = v; l = r
    else: t, r, b, l = v[:4]
    return f'top:{t}{imp};right:{r}{imp};bottom:{b}{imp};left:{l}{imp}'

for f in sys.argv[1:]:
    s = open(f, encoding='utf-8').read()
    n = len(PROP.findall(s))
    s2 = PROP.sub(expand, s)
    if s2 != s:
        open(f, 'w', encoding='utf-8').write(s2)
    print(f, n)
