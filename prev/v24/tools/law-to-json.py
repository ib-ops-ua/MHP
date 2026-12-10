#!/usr/bin/env python3
"""Readable in-app text of MoD Order No. 164 (Instruction on IHL in the Armed Forces of Ukraine),
made from the official PDF with `pdftotext -layout`, with the amendments of Order No. 119 of
16.05.2022 applied. Output: web/law/order-164.json — parts → chapters → paragraphs.
The official PDFs ship next to it; the app says the PDF is the authoritative text.
Usage: python3 tools/law-to-json.py web/law/order-164-2017.pdf web/law/order-164.json"""
import json, re, subprocess, sys

src, out = sys.argv[1], sys.argv[2]
raw = subprocess.run(['pdftotext', '-layout', src, '-'], capture_output=True, text=True, check=True).stdout
paras, cur = [], None
for page in raw.split('\f'):
    for line in page.split('\n'):
        if not line.strip() or re.fullmatch(r'\s*\d{1,3}\s*', line):
            continue  # blank line or page number
        indent = len(line) - len(line.lstrip(' '))
        text = re.sub(r'\s+', ' ', line).strip()
        if indent >= 12 and cur and len(cur['t']) < 200 and not cur['t'].endswith(('.', ';', ':')):
            cur['t'] += ' ' + text  # second line of a centred heading
        elif indent >= 2 or cur is None:
            if cur: paras.append(cur)
            cur = {'t': text, 'ind': indent}
        else:
            cur['t'] += ' ' + text
if cur: paras.append(cur)
for p in paras:
    p['t'] = re.sub(r'(\w)- (\w)', r'\1-\2', p['t']).replace(' ,', ',')

# chapter headings that are not followed by a numbered point
KNOWN_CHAPTERS = ['4. Особливості застосування норм МГП у неміжнародних', '7. Обов’язки військово-медичного персоналу',
                  '5. Особливості організації та ведення воєнних дій під час зміни військ']
PART = re.compile(r'^(І|ІІ|ІІІ|ІV|V|VІ|VII)\. ')
AMEND = [  # Order No. 119 of 16.05.2022 (registered 18.05.2022 No. 531/37867)
    ('Національні довідкові бюро і Центральне', 'Національне інформаційне бюро (далі – Інформаційне бюро) і Центральне'),
    ('створюються офіційне Інформаційне Бюро, яке:', None),
    ('Національного довідкового бюро.', 'Інформаційного бюро.'),
]
done = 0
for p in paras:
    for old, new in AMEND:
        if old in p['t']:
            if new is None:  # whole first sentence of II.11.2 in the new wording
                p['t'] = re.sub(r'^2\. .*?яке:', '2. З початком конфлікту і в усіх випадках окупації створюється Інформаційне бюро, яке:', p['t'])
            else:
                p['t'] = p['t'].replace(old, new)
            p['amended'] = True
            done += 1
assert done == 3, f'expected 3 amendments, applied {done}'

# structure: the order itself, then parts (І…VII) and annexes; chapters inside parts are
# numbered headings followed by a paragraph starting with "1."
doc = {'title': 'Наказ Міністерства оборони України від 23.03.2017 № 164', 'parts': []}
part = {'title': 'Наказ', 'chapters': [{'title': 'Наказ № 164 від 23.03.2017', 'paras': []}]}
doc['parts'].append(part)
for i, p in enumerate(paras):
    t = p['t']
    nxt = paras[i + 1]['t'] if i + 1 < len(paras) else ''
    if PART.match(t) and p['ind'] >= 2 and len(t) < 260:
        part = {'title': t, 'chapters': []}; doc['parts'].append(part); continue
    ma = re.match(r'^(.{0,40}?)(Додаток (\d+)) до Інструкції.*?Збройних Силах України\s*(\([^)]*\))?\s*(.*)$', t)
    if ma:
        if ma.group(1).strip():
            part['chapters'][-1]['paras'].append({'t': ma.group(1).strip()})
        part = {'title': ma.group(2), 'chapters': [{'title': ma.group(2) + (' ' + ma.group(4) if ma.group(4) else ''), 'paras': []}]}
        doc['parts'].append(part)
        if ma.group(5).strip():
            part['chapters'][-1]['paras'].append({'t': ma.group(5).strip()})
        continue
    if any(t.startswith(h) for h in KNOWN_CHAPTERS):
        part['chapters'].append({'title': t, 'paras': []}); continue
    m = re.match(r'^(\d{1,2})\. (.+)$', t)
    if m and m.group(1) != '1' and nxt.startswith('1. ') and not t.endswith((';', ',')) and len(t) < 260 or (m and m.group(1) == '1' and nxt.startswith('1. ') and len(t) < 200 and not t.endswith('.')):
        part['chapters'].append({'title': re.sub(r'\s\d{1,3}$', '', t), 'paras': []}); continue
    if not part['chapters']:
        part['chapters'].append({'title': part['title'], 'paras': []})
    part['chapters'][-1]['paras'].append({'t': t, **({'a': 1} if p.get('amended') else {})})
for part in doc['parts']:
    part['chapters'] = [c for c in part['chapters'] if c['paras']]
json.dump(doc, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
n = sum(len(c['paras']) for pt in doc['parts'] for c in pt['chapters'])
print(f"{len(doc['parts'])} parts, {sum(len(pt['chapters']) for pt in doc['parts'])} chapters, {n} paragraphs, {len(open(out,encoding='utf-8').read())} chars")
for pt in doc['parts']:
    print(pt['title'][:70], '|', len(pt['chapters']), [c['title'][:40] for c in pt['chapters']][:3])
