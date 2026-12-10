# Layout audit (09.12.2026): every main screen in portrait/landscape on phones and tablets, UA/EN;
# checks sideways overflow, clipped buttons, tiny text and untranslated text in EN, saves screenshots.
#   python3 tools/layout-audit.py <built single html>   (ONLY=p360,l740 to limit viewports)
#   ENGINE=chromium|firefox|webkit  NOBRIDGE=1 (browser mode: progress in localStorage, as the web version)
#   EMIT=p360-uk,p360-en  prints those screenshots into the log (WOWSHOT markers, JPEG) for review
import base64, io, json, sys, os
from playwright.sync_api import sync_playwright
HTML = sys.argv[1]; OUT = os.environ.get('OUT', '/tmp/layout'); os.makedirs(OUT, exist_ok=True)
ENGINE = os.environ.get('ENGINE', 'chromium'); FONT = os.environ.get('FONT')  # e.g. 'DejaVu Sans': a wide font, as some phones and the CI browsers have
EMIT = set(filter(None, os.environ.get('EMIT', '').split(',')))
KEY = 'mhp_alpha_v01_visual_preview2_progress'
PROG = {'nick':'Сова','level':2,'lang':'uk','xp':900,'visits':5,'_wowProgress':{'revision':3,'resetRevision':0}}
VPS = [('l533', 533, 300, 1.5), ('p320', 320, 640, 1.5), ('p360', 360, 740, 2), ('p412', 412, 915, 2.6), ('l740', 740, 360, 2), ('l915', 915, 412, 2.6), ('tabP', 800, 1280, 1.5), ('tabL', 1280, 800, 1.5)]
import os
if os.environ.get('ONLY'): VPS = [v for v in VPS if v[0] in os.environ['ONLY'].split(',')]
METRICS = r"""() => {
  const vw = innerWidth, vh = innerHeight, out = {hs: document.documentElement.scrollWidth > vw + 1, off: [], clip: [], tiny: [], navOverlap: false};
  const nav = document.querySelector('#nav'); const nr = nav && nav.offsetParent ? nav.getBoundingClientRect() : null;
  for (const el of document.querySelectorAll('#app *')) {
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    if (r.right > vw + 2 && !el.closest('[style*="overflow"], .ux-tabs, .scroll-x, .board-scroll')) out.off.push((el.className||el.tagName)+'').slice(0,40);
    if (/^(BUTTON|A|H1|H2|H3|LABEL)$/.test(el.tagName) && el.scrollWidth > el.clientWidth + 2 && cs.overflow !== 'visible' ) out.clip.push((el.innerText||'').slice(0,30));
    if (/^(BUTTON|A)$/.test(el.tagName) && el.closest('#stage, #nav, .topbar') && (r.height < 30 || r.width < 30) && el.innerText.trim()) out.tiny.push((el.innerText||'').slice(0,20)+' '+Math.round(r.width)+'x'+Math.round(r.height));
    const fs = parseFloat(cs.fontSize); if (el.childNodes.length && [...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()) && fs < 10.5) out.tiny.push('font '+fs+' '+(el.innerText||'').slice(0,20));
  }
  out.off = [...new Set(out.off)].slice(0,6); out.clip = [...new Set(out.clip)].slice(0,6); out.tiny=[...new Set(out.tiny)].slice(0,8);
  if (document.documentElement.lang === 'en') {
    const w = document.createTreeWalker(document.getElementById('app'), NodeFilter.SHOW_TEXT); const cy = [];
    while (w.nextNode()) { const n = w.currentNode, t = n.textContent.trim(); const el = n.parentElement;
      if (!t || !/[А-Яа-яІіЇїЄєҐґ]/.test(t) || el.closest('[lang=uk], .law-text, .law-toc, #nav .flag, .lang-menu, [data-lang]')) continue;
      const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
      cy.push(t.slice(0, 50)); }
    out.cyr = [...new Set(cy)].slice(0, 8);
  }
  out.noname = [...document.querySelectorAll('#app button, #app [role=button], #app a[href], #app input, #app select')]
    .filter(e => e.getClientRects().length && (!e.checkVisibility || e.checkVisibility()) && !(e.innerText||'').trim() && !e.getAttribute('aria-label') && !e.getAttribute('title') && !e.labels?.length && !e.getAttribute('placeholder') && !e.querySelector('img[alt]:not([alt=""])'))
    .map(e => (e.tagName + '.' + (e.className||'') + '[' + (e.dataset.act||e.dataset.nav||e.id||'') + ']').slice(0,60));
  out.noname = [...new Set(out.noname)].slice(0, 6);
  // words broken inside (a word of 4+ letters drawn on two lines), in the page and in the game frames
  const broken = [];
  const scan = (doc) => { const w = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT); const rg = doc.createRange();
    while (w.nextNode()) { const n = w.currentNode, t = n.textContent; const el = n.parentElement; if (!el || !el.getClientRects().length) continue;
      const cs = doc.defaultView.getComputedStyle(el); if (cs.visibility === 'hidden' || cs.hyphens === 'auto' || cs.webkitHyphens === 'auto') continue; // proper hyphenation (with a hyphen) is wanted in the justified texts
      for (const m of t.matchAll(/[A-Za-zА-Яа-яІіЇїЄєҐґ’']{4,}/g)) { rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length);
        const rs = [...rg.getClientRects()].filter(r => r.width > 0.5); if (rs.length > 1 && Math.abs(rs[0].top - rs[rs.length-1].top) > 2) broken.push(m[0]); } } };
  try { scan(document); for (const f of document.querySelectorAll('iframe')) { try { f.contentDocument && scan(f.contentDocument); } catch (e) {} } } catch (e) {}
  out.broken = [...new Set(broken)].slice(0, 8);
  // bottom menu: neighbouring labels must not touch («ПрактикаБібліотека»)
  const labs = [...document.querySelectorAll('#nav .tab')].map(t => { const w = document.createTreeWalker(t, NodeFilter.SHOW_TEXT); let r = null;
    while (w.nextNode()) { if (!w.currentNode.textContent.trim()) continue; const rg = document.createRange(); rg.selectNodeContents(w.currentNode); r = rg.getBoundingClientRect(); }
    return r; }).filter(Boolean);
  out.navTouch = []; for (let i = 1; i < labs.length; i++) if (labs[i].left - labs[i-1].right < 3 && Math.abs(labs[i].top - labs[i-1].top) < 4) out.navTouch.push(i);
  out.screen = document.getElementById('app').dataset.screen; out.docH = document.documentElement.scrollHeight; out.vh = vh;
  return out; }"""
def flows(pg):
    T = lambda ms=250: pg.wait_for_timeout(ms)
    def nav(x):
        close()
        for _ in range(6):
            if pg.locator(f'#nav [data-nav={x}]').is_visible(): pg.click(f'#nav [data-nav={x}]'); T(); return
            pg.evaluate('window.MHPBack && window.MHPBack()'); T(150)
            # leave-game confirmation: press the button that leaves
            pg.evaluate("(document.querySelector('#overlay [data-act=confirmExit], #overlay [data-act=leaveGame], #overlay [data-act=exitConfirm]')||document.querySelector('#overlay .danger, #overlay .primary'))?.click()"); T(150)
        pg.evaluate(f"document.querySelector('#nav [data-nav={x}]')?.click()"); T()
    def close():
        for _ in range(3):
            if not pg.evaluate("document.querySelector('#overlay')?.children.length"): break
            pg.evaluate("(document.querySelector('#overlay [data-act=cancelModal], #overlay [data-act=closeModal]')||[...document.querySelectorAll('#overlay button')].pop())?.click()"); T(150)
    def c(sel):
        el = pg.locator(sel).first
        if el.count(): el.click(); T(); close(); return True
        return False
    yield 'home', None
    nav('learn'); yield 'learn', None
    c('[data-module="0"]'); yield 'module', None
    c('[data-nav="theory"]'); yield 'theory', None
    nav('learn'); c('[data-module="0"]'); c('[data-nav="gameMenu"]'); yield 'gameMenu', None
    for g in ['quiz', 'matching', 'crossword', 'words', 'tf']:
        nav('learn'); c('[data-module="0"]'); c('[data-nav="gameMenu"]'); c(f'[data-game="{g}"]'); yield 'play-'+g, None
    nav('practice'); yield 'practice', None
    c('[data-act="caseList"]'); yield 'casePractice', None
    c('#stage [data-case-start]'); yield 'case', None
    nav('library'); yield 'library', None
    pg.evaluate("scrollTo(0, 900)"); T(); yield 'library-scrolled', None
    pg.evaluate("scrollTo(0,0)"); c('#stage [data-nav="glossary"]'); yield 'glossary', None
    c('[data-ux-tab="2"]'); yield 'glossary-ua', None
    nav('library'); c('[data-act=lawRead][data-doc="164"]'); pg.wait_for_selector('.law-toc', timeout=8000); yield 'reader-toc', None
    c('.law-ch[data-ch="2"]'); yield 'reader-chapter', None
    pg.click('#rankBtn'); T(); close(); yield 'career', None
    nav('home'); c('[data-nav="trials"]'); yield 'trials', None
    nav('arcade'); yield 'arcade', None
    c('[data-act=launchChess]'); T(1500); yield 'chess', None
    nav('arcade'); c('[data-act=launchDurak]'); T(1500); yield 'durak', None
    nav('home'); c('[data-nav="settings"]'); yield 'settings', None
res = {}
with sync_playwright() as p:
    b = getattr(p, ENGINE).launch()
    for name, w, h, dpr in VPS:
        for lang in (['uk', 'en'] if name in ('l533', 'p320', 'p360', 'l740') else ['uk']):
            prog = dict(PROG, lang=lang)
            pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=dpr, has_touch=ENGINE != 'firefox')
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            if os.environ.get('NOBRIDGE') == '1':
                pg.add_init_script("try{if(!localStorage.getItem(%s))localStorage.setItem(%s,%s)}catch(e){}" % (json.dumps(KEY), json.dumps(KEY), json.dumps(json.dumps(prog))))
            else:
                pg.add_init_script("window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};" % json.dumps(json.dumps(prog)))
            if FONT:
                pg.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='*{font-family:%s!important}';document.head.append(s)})" % json.dumps(FONT))
            pg.goto('file://' + HTML); pg.wait_for_timeout(600)
            for tag, _ in flows(pg):
                key = f'{name}-{lang}-{tag}'
                try:
                    m = pg.evaluate(METRICS)
                except Exception as e:
                    m = {'err': str(e)[:100]}
                pg.screenshot(path=f'{OUT}/{key}.png')
                if f'{name}-{lang}' in EMIT:
                    from PIL import Image
                    im = Image.open(f'{OUT}/{key}.png').convert('RGB'); im.thumbnail((480, 1000)); buf = io.BytesIO(); im.save(buf, 'JPEG', quality=62)
                    b64 = base64.b64encode(buf.getvalue()).decode()
                    print(f'WOWSHOT-BEGIN {ENGINE} {"browser" if os.environ.get("NOBRIDGE") == "1" else "app"} | {key}', flush=True)
                    for i in range(0, len(b64), 2000): print(b64[i:i + 2000])
                    print('WOWSHOT-END', flush=True)
                res[key] = m
            res[f'{name}-{lang}-errors'] = errs
            pg.close()
    b.close()
json.dump(res, open(f'{OUT}/metrics.json', 'w'), ensure_ascii=False, indent=1)
bad = {k: v for k, v in res.items() if isinstance(v, dict) and (v.get('hs') or v.get('off') or v.get('clip') or v.get('cyr') or v.get('noname') or v.get('broken') or v.get('navTouch'))}
print(len(res), 'shots;', len(bad), 'with issues')
for k, v in bad.items(): print(k, {x: v[x] for x in ('hs', 'off', 'clip', 'cyr', 'noname', 'broken', 'navTouch') if v.get(x)})
for k, v in res.items():
    if k.endswith('errors') and v: print(k, v[:3])
