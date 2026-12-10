#!/usr/bin/env python3
"""Full-text search index of the library PDFs (owner request 09.12.2026: search by words, terms,
article and order numbers inside the documents).
  python3 tools/build-search-index.py            → web/law/search/<pdf name>.json
One JSON per PDF: {"p": ["page 1 text", "page 2 text", …]} — whitespace collapsed, words broken by a
hyphen at a line end joined again. Scanned PDFs without a text layer are read by OCR when an OCR
language exists here (English: the NATO Vision Document); the Ukrainian scan (the Memorandum) has no
OCR language in this environment and stays out of the full-text search (its title is still found).
The orders No. 164 and No. 119 are searched in their reading copies (law/order-*.json), not here."""
import json, os, re, subprocess, sys, tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web', 'law')
OUT = os.path.join(ROOT, 'search')
SKIP = {'order-164-2017.pdf', 'order-119-2022.pdf'}  # searched in the reading copies
OCR = {'nato-patronage-vision-2023.pdf': 'eng'}


def clean(t):
    t = t.replace('­', '')
    t = re.sub(r'(\w)-\n(\w)', r'\1\2', t)  # «гуманітар-\nного» → «гуманітарного»
    return re.sub(r'\s+', ' ', t).strip()


def pages_text(pdf):
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
    raw = subprocess.run(['pdftotext', '-q', pdf, '-'], capture_output=True, text=True).stdout
    pages = raw.split('\f')[:n]
    pages += [''] * (n - len(pages))
    return [clean(p) for p in pages]


def ocr_pages(pdf, lang):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['pdftoppm', '-r', '200', '-png', pdf, os.path.join(d, 'p')], check=True)
        out = []
        for f in sorted(os.listdir(d)):
            txt = subprocess.run(['tesseract', os.path.join(d, f), '-', '-l', lang], capture_output=True, text=True).stdout
            out.append(clean(txt))
        return out


PART = 120_000  # bytes of text per part: a phone parses one part in a few ms, so typing stays smooth


def write_parts(stem, pages):
    """Writes the pages of one PDF as small parts <stem>.<n>.json = {s: stem, o: first page, p: pages}.
    One 2 MB file froze the WebView long enough for Android «not responding» on a 2 GB phone
    (CI emulator, Android 15); parts are loaded one after another with pauses in between."""
    names, start, cur, size = [], 0, [], 0
    def flush():
        nonlocal start, cur, size
        if not cur:
            return
        name = f'{stem}.{len(names):02d}.json'
        json.dump({'s': stem, 'o': start, 'p': cur}, open(os.path.join(OUT, name), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        names.append(name)
        start += len(cur); cur, size = [], 0
    for pg in pages:
        cur.append(pg); size += len(pg.encode('utf-8'))
        if size >= PART:
            flush()
    flush()
    return names


def main():
    os.makedirs(OUT, exist_ok=True)
    split_only = '--split' in sys.argv  # re-split the existing index without reading the PDFs again
    docs = {}
    if split_only:
        for f in sorted(os.listdir(OUT)):
            m = re.fullmatch(r'(.+?)(?:\.\d\d)?\.json', f)
            if not m or f == '_files.json':
                continue
            d = json.load(open(os.path.join(OUT, f), encoding='utf-8'))
            docs.setdefault(m.group(1), []).append((d.get('o', 0), d['p']))
        docs = {k: [p for _, ps in sorted(v) for p in ps] for k, v in docs.items()}
    else:
        for f in sorted(os.listdir(ROOT)):
            if not f.endswith('.pdf') or f in SKIP:
                continue
            pdf = os.path.join(ROOT, f)
            pages = ocr_pages(pdf, OCR[f]) if f in OCR else pages_text(pdf)
            chars = sum(len(p) for p in pages)
            if chars < 200:
                print(f'{f}: no text layer, not indexed')
                continue
            docs[f[:-4]] = pages
            print(f'{f}: {len(pages)} pages, {chars} chars' + (' (OCR)' if f in OCR else ''))
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    names = []
    for stem in sorted(docs):
        names += write_parts(stem, docs[stem])
    json.dump(names, open(os.path.join(OUT, '_files.json'), 'w'), separators=(',', ':'))
    total = sum(os.path.getsize(os.path.join(OUT, n)) for n in names)
    print('index size', total, 'documents', len(docs), 'parts', len(names))


main()
