"""Owner rule (07.12.2026): satire only on the Russian and Belarusian armies; Ukrainian cards are
heroic only. Guard: no Russian or Belarusian card may carry the Ukrainian flag (a blue stripe
directly above a yellow one). The scan runs in Chromium, so CI needs nothing beyond Playwright.
Calibration: the same scan must find the flag on most Ukrainian cards."""
import base64, json, os, re, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
DURAK = os.path.join(ROOT, 'web', 'games', 'durak')

SCAN = """async (src) => {
  const img = new Image(); img.src = src; await img.decode();
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d'); g.drawImage(img, 0, 0);
  const { data, width: w, height: h } = g.getImageData(0, 0, c.width, c.height);
  const hsv = i => { const r = data[i] / 255, gg = data[i + 1] / 255, b = data[i + 2] / 255;
    const mx = Math.max(r, gg, b), mn = Math.min(r, gg, b), d = mx - mn; let H = 0;
    if (d) H = mx === r ? ((gg - b) / d) % 6 : mx === gg ? (b - r) / d + 2 : (r - gg) / d + 4;
    return [(H * 60 + 360) % 360, mx ? d / mx : 0, mx]; };
  const blue = new Uint8Array(w * h), yel = new Uint8Array(w * h);
  for (let p = 0; p < w * h; p++) { const [H, S, V] = hsv(p * 4);
    blue[p] = H > 195 && H < 230 && S > 0.45 && V > 0.35; yel[p] = H > 40 && H < 62 && S > 0.55 && V > 0.55; }
  const hit = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (blue[y * w + x])
    for (let k = 2; k < 10 && y + k < h; k++) if (yel[(y + k) * w + x]) { hit[y * w + x] = 1; break; }
  let best = 0;   // densest 9x9 window of blue-over-yellow pixels
  for (let y = 4; y < h - 4; y += 2) for (let x = 4; x < w - 4; x += 2) { let s = 0;
    for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) s += hit[(y + dy) * w + x + dx];
    if (s > best) best = s; }
  return best;
}"""

def main(_path=None):
    html = open(os.path.join(DURAK, 'index.html'), encoding='utf-8').read()
    raw = re.search(r'<script id="heroArtData" type="application/json">(.*?)</script>', html, re.S).group(1)
    raw = re.sub(r'"@@WOW:datauri:(image/[a-z]+):games/durak/(img/[0-9a-f]+\.\w+)@@"', r'"\1|\2"', raw)
    art = json.loads(raw)
    ok = True
    with sync_playwright() as p:
        pg = p.chromium.launch().new_page()
        scores = {}
        for key, v in art.items():
            mime, rel = v.split('|')
            data = base64.b64encode(open(os.path.join(DURAK, rel), 'rb').read()).decode()
            scores[key] = pg.evaluate(SCAN, f'data:{mime};base64,{data}')
    ua = [k for k in scores if k.startswith('UA_') and scores[k] >= 45]
    bad = {k: s for k, s in scores.items() if not k.startswith('UA_') and s >= 45}
    print(('PASS ' if len(ua) >= 8 else 'FAIL ') + f'calibration: the scan finds the flag on {len(ua)} Ukrainian cards')
    print(('PASS ' if not bad else 'FAIL ') + 'no Ukrainian flag on Russian or Belarusian cards' + (f'  {bad}' if bad else ''))
    ok = len(ua) >= 8 and not bad
    print('ALL PASSED' if ok else 'SOME FAILED')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main(*sys.argv[1:])
