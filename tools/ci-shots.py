"""Screenshots from a job log (WOWSHOT markers) → JPEG files and contact sheets for review.

    python3 tools/ci-shots.py <log file> <out dir> [cols]

Every screenshot keeps its name («<device> | <screen>»); the METRIC line printed next to it (blank,
sideways scroll, clipped text, page errors) is written under the picture on the sheet.
"""
import base64, io, json, os, re, sys
from PIL import Image, ImageDraw

log, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
os.makedirs(out, exist_ok=True)
shots, cur, buf, metrics = [], None, [], {}
for raw in open(log, encoding='utf-8', errors='replace'):
    line = re.sub(r'^\S*\s?\d{4}-\d\d-\d\dT[\d:.]+Z ', '', raw.rstrip('\n'))  # strip the GitHub log time stamp
    line = line.split('\t')[-1]
    if line.startswith('WOWSHOT-BEGIN '):
        cur, buf = line[len('WOWSHOT-BEGIN '):].strip(), []
    elif line.startswith('WOWSHOT-END') and cur:
        try:
            im = Image.open(io.BytesIO(base64.b64decode(''.join(buf)))).convert('RGB')
            name = re.sub(r'[^\w.-]+', '_', cur)[:120]
            im.save(os.path.join(out, name + '.jpg'), quality=90)
            shots.append((cur, im))
        except Exception as e:
            print('bad shot', cur, e)
        cur = None
    elif cur is not None:
        buf.append(line.strip())
    elif line.startswith('METRIC '):
        k, _, j = line[7:].partition(' ')
        try:
            metrics[k] = json.loads(j)
        except Exception:
            pass
print(len(shots), 'screenshots')
W = 300
for n in range(0, len(shots), cols * 2):
    part = shots[n:n + cols * 2]
    tiles = []
    for name, im in part:
        im = im.copy(); im.thumbnail((W, 700))
        t = Image.new('RGB', (W, im.height + 34), 'black'); t.paste(im, (0, 17))
        d = ImageDraw.Draw(t); d.text((3, 2), name[-48:], fill='yellow')
        m = metrics.get(name.split('| ')[-1], {})
        note = ' '.join(f'{k}:{m[k]}' for k in ('blank', 'hs', 'clip', 'cyr') if m.get(k))
        if note:
            d.text((3, im.height + 19), note[:60], fill='red')
        tiles.append(t)
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    sheet = Image.new('RGB', (cols * W, sum(max(t.height for t in r) for r in rows)), 'white')
    y = 0
    for r in rows:
        for i, t in enumerate(r):
            sheet.paste(t, (i * W, y))
        y += max(t.height for t in r)
    sheet.save(os.path.join(out, f'sheet-{n // (cols * 2):02d}.jpg'), quality=85)
