#!/usr/bin/env python3
"""Apply English translation fixes (JSON from the review) to web/src/data/mhp-data.js.

Each fix: {"path": "...", "old": "<current en>", "new": "<corrected en>"}. Paths come from the
review dump: "<obj with uk/en>", "<...>.reading.en[i].<field>", "<...>.crossword.en.entries[i]" (clue).
A fix is applied only when the current text equals "old"; everything else is reported.
Usage: python3 tools/apply-en-fixes.py fixes-part1.json [...]
"""
import json, re, sys

DATA = 'web/src/data/mhp-data.js'
src = open(DATA, encoding='utf-8').read()
head, tail = src[: src.index('{')], src[src.rindex('}') + 1 :]
data = json.loads(src[src.index('{') : src.rindex('}') + 1])

def walk(path):
    node = data
    for name, idx in re.findall(r'([^.\[\]]+)|\[(\d+)\]', path):
        node = node[int(idx)] if idx else node[name]
    return node

applied = skipped = 0
problems = []
for f in sys.argv[1:]:
    fixes = json.load(open(f, encoding='utf-8')).get('fixes', [])
    for fx in fixes:
        path, old, new = fx['path'], fx['old'], fx['new']
        try:
            if '.crossword.en.entries[' in path:
                obj, key = walk(path), 'clue'
            elif re.search(r'\.reading\.en\[\d+\]\.\w+$', path):
                parent, key = path.rsplit('.', 1)
                obj = walk(parent)
            else:
                obj, key = walk(path), 'en'
            if obj.get(key) == new:
                continue
            if obj.get(key) != old:
                problems.append((f, path, 'current text differs'))
                skipped += 1
                continue
            obj[key] = new
            applied += 1
        except Exception as e:  # noqa
            problems.append((f, path, repr(e)))
            skipped += 1

open(DATA, 'w', encoding='utf-8').write(head + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + tail)
print(f'applied {applied}, skipped {skipped}')
for p in problems[:40]:
    print('  !', *p)
