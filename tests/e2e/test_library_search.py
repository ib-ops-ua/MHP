"""Library search (owner request 09.12.2026): one box finds words, terms, article and order numbers
in the encyclopedia, in the reading copies of Orders No. 164 / 119 and in the text of every library PDF;
results open the chapter or the page. Runs on the folder build (APK assets / web version) over HTTP
and on the single file (no PDF full text there, said plainly). Also proves the course is untouched:
the learning data, modules and rank rules are byte-identical to the commit before the search work."""
import functools, hashlib, http.server, json, os, subprocess, sys, tempfile, threading, time
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{str(info)[:300]}]')); ok = ok and bool(cond)

PROG = {'nick': 'Сова', 'level': 2, 'lang': 'uk', 'xp': 900, 'visits': 5, '_wowProgress': {'revision': 3, 'resetRevision': 0}}
INIT = "window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};" % json.dumps(json.dumps(PROG))

# The course must not change because of the library search: these files are compared with the
# commit before the search work (3c3c9b4). The only allowed difference is the owner's removal of
# chess and durak (11.12.2026): it is applied to the old text below, edit by edit, and the result
# must be byte-identical to the file now, so nothing else in the course can have changed.
AWARDS_TAIL = """  /** Announces learning awards earned by the last write (game awards were removed 11.12.2026). */
  function earnedAwardIds(p) {
    return new Set(wowAwardCatalog(p).filter(x => x.earned).map(x => x.id));
  }
  function announceNewAwards(before, p = P) {
    if (S.teacher) return;
    const fresh = wowAwardCatalog(p).filter(x => x.earned && !before.has(x.id));
    if (fresh.length)
      setToast(
        (S.lang === 'uk' ? '🏅 Нова нагорода: ' : '🏅 New award: ') +
          fresh.map(x => (S.lang === 'uk' ? x.uk : x.en)).join(', '),
        4500,
        'award',
      );
  }
"""
GAMES_REMOVED = {
    'web/src/app/08-progress-rules.js': [('    wowMatchLedger.prune();\n', '')],
    'web/src/app/10b-learn-practice.js': [("${tile('data-nav=\"arcade\"','nav_games',uxL('Ігри','Games'),uxL('Шахи · дурень','Chess · Durak'))}",
                                          "${tile('data-nav=\"glossary\"','glossary',uxL('Енцикло\\u00adпедія','Encyclo\\u00adpedia'),uxL('Терміни · МГП в Україні','Terms · IHL in Ukraine'))}")],
    'web/src/app/14-awards.js': [("      .join('')}</section>${gameAwardsSection()}`;\n  }\n\n", "      .join('')}</section>`;\n  }\n\n" + AWARDS_TAIL)],
}
COURSE = ['web/src/data/mhp-data.js', 'web/src/app/08-progress-rules.js', 'web/src/app/10b-learn-practice.js',
          'web/src/app/12-trainers.js', 'web/src/app/14-awards.js', 'web/src/app/13-case-practice.js']
check('game awards removed with the games (owner decision 11.12.2026)', not os.path.exists(os.path.join(ROOT, 'web/src/app/14c-game-awards.js')))
for f in COURSE:
    base = subprocess.run(['git', '-C', ROOT, 'show', f'3c3c9b4:{f}'], capture_output=True).stdout
    if not base and os.path.exists(os.path.join(ROOT, 'prev', 'v26', f)):  # snapshot repository without history
        base = open(os.path.join(ROOT, 'prev', 'v26', f), 'rb').read()
    text = base.decode('utf-8')
    for old, new in GAMES_REMOVED.get(f, []):
        text = text.replace(old, new, 1) if text.count(old) == 1 else text + '\n<edit not found>'
    now = open(os.path.join(ROOT, f), 'rb').read()
    check(f'course unchanged{" except the games removal" if f in GAMES_REMOVED else ""}: {f}', base and hashlib.sha256(text.encode('utf-8')).digest() == hashlib.sha256(now).digest())

def search(pg, q, wait_full=True):
    pg.fill('#libSearch', q)
    pg.wait_for_timeout(450)  # typing debounce is 250 ms
    for _ in range(80):
        pg.wait_for_timeout(150)
        busy = pg.locator('#stage [aria-busy=true]').count()
        if not busy or not wait_full:
            break
    return pg.inner_text('#stage')

def run(pg, label, full):
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.click('#nav [data-nav=library]'); pg.wait_for_timeout(200)
    t = search(pg, 'комбатант')
    check(f'{label}: «комбатант» → points to the encyclopedia (its own tab since 11.12.2026)', 'Також в Енциклопедії' in t and pg.locator('[data-act=libToEnc]').count() > 0, t[:200])
    check(f'{label}: «комбатант» → paragraphs of the Instruction', 'Інструкція № 164 і наказ № 119' in t, t[:300])
    if full:
        check(f'{label}: «комбатант» → pages of documents (Melzer, MoD package…)', 'У текстах документів' in t and 'Міжнародне гуманітарне право. Загальний курс' in t, t[:300])
    else:
        check(f'{label}: single file says where the full-text search is', 'Пошук у текстах PDF є в застосунку Android' in t)
    t = search(pg, 'ст. 51')
    enc = pg.locator('[data-act=libToEnc]')
    if enc.count():
        enc.first.click(); pg.wait_for_timeout(300)
        t2 = pg.inner_text('#stage')
        pg.click('#nav [data-nav=library]'); pg.wait_for_timeout(200)
    else:
        t2 = ''
    check(f'{label}: «ст. 51» finds the proportionality article by its source (through the encyclopedia link)', 'пропорційності' in t2, (t[:200], t2[:200]))
    t = search(pg, '164')
    check(f'{label}: «164» finds the Instruction by its number', 'Документи за назвою' in t and 'Інструкція про порядок виконання норм МГП у ЗСУ' in t)
    t = search(pg, 'Інформаційне бюро')
    check(f'{label}: phrase «Інформаційне бюро» → the amended paragraphs', pg.locator('[data-act=libOpenPara]').count() >= 2, t[:200])
    pg.locator('[data-act=libOpenPara]').first.click(); pg.wait_for_timeout(300)
    check(f'{label}: a paragraph hit opens the chapter with the words marked', pg.locator('.law-text mark').count() >= 1 and 'Інформаційне бюро' in pg.inner_text('.law-text'))
    pg.evaluate('window.MHPBack()'); pg.wait_for_timeout(200)
    check(f'{label}: Back returns to the search results, query kept', pg.input_value('#libSearch') == 'Інформаційне бюро' and pg.locator('[data-act=libOpenPara]').count() >= 2)
    if full:
        t = search(pg, 'non-refoulement')
        check(f'{label}: English term finds the refugee texts', 'У текстах документів' in t, t[:200])
        t = search(pg, 'віроломство')
        rows = pg.locator('[data-act=libOpenPage]')
        check(f'{label}: page hits listed with page numbers', rows.count() >= 1 and 'Сторінка' in rows.first.inner_text())
        rows.first.click(); pg.wait_for_timeout(500)
        txt = pg.inner_text('#stage')
        check(f'{label}: a page hit opens the page text with the word marked and a PDF button', pg.locator('.lib-page mark').count() >= 1
              and pg.locator('[data-act=lawPdf]').count() == 1 and '/' in pg.inner_text('.ux-pager span'), txt[:200])
        pg.locator('.ux-pager button').nth(1).click(); pg.wait_for_timeout(300)
        check(f'{label}: next page in the page reader', pg.locator('.lib-page').count() == 1)
        pg.evaluate('window.MHPBack()'); pg.wait_for_timeout(200)
        check(f'{label}: Back from a page returns to the results', pg.input_value('#libSearch') == 'віроломство' and pg.locator('[data-act=libOpenPage]').count() >= 1)
        t0 = time.time(); search(pg, 'полонен'); dt = time.time() - t0
        check(f'{label}: a full-text search over all documents answers fast (< 3 s here)', dt < 3, dt)
    t = search(pg, 'жжжхщ')
    check(f'{label}: nothing found → a clear hint', 'Нічого не знайдено' in t, t[:120])
    pg.fill('#libSearch', ''); pg.wait_for_timeout(300)
    check(f'{label}: empty search → the document groups again', pg.locator('.law-doc').count() >= 22)
    check(f'{label}: no page errors', not errs, errs[:3])

with sync_playwright() as p:
    b = p.chromium.launch()
    html = os.path.abspath(sys.argv[1])
    pg = b.new_page(viewport={'width': 412, 'height': 900}); pg.add_init_script(INIT)
    pg.goto('file://' + html); pg.wait_for_timeout(500)
    run(pg, 'single file', False); pg.close()
    out = tempfile.mkdtemp(prefix='wow-search-')
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-web.mjs'), '--dir', out], check=True, capture_output=True)
    sd = os.path.join(out, 'law', 'search'); parts = json.load(open(os.path.join(sd, '_files.json')))
    stems = {json.load(open(os.path.join(sd, n)))['s'] for n in parts}
    big = max(os.path.getsize(os.path.join(sd, n)) for n in parts)
    check('folder build: search index copied (23 documents in small parts, each < 200 KB)', len(stems) == 23
          and len(os.listdir(sd)) == len(parts) + 1 and big < 200_000, (len(stems), len(parts), big))
    # served with the Content-Security-Policy of the Android app (AssetOrigin.CSP), as on a phone
    java = open(os.path.join(ROOT, 'android/app/src/main/java/ua/mhp/traininggame/AssetOrigin.java'), encoding='utf-8').read()
    import re as _re
    CSP = ''.join(_re.findall(r'"([^"]*)"', java[java.index('static final String CSP'):java.index(';', java.index('form-action'))]))
    check('Android CSP read from AssetOrigin.java (workers from blob: allowed)', "worker-src 'self' blob:" in CSP, CSP)
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def end_headers(self):
            self.send_header('Content-Security-Policy', CSP)
            super().end_headers()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=out))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    pg = b.new_page(viewport={'width': 412, 'height': 900}); pg.add_init_script(INIT)
    pg.goto(f'http://127.0.0.1:{srv.server_address[1]}/index.html'); pg.wait_for_timeout(500)
    run(pg, 'folder build', True)
    check('folder build: the full-text search runs in a background worker', len(pg.workers) >= 1, len(pg.workers))
    # a browser without workers: the in-page search (sliced) still finds the pages
    pf = b.new_page(viewport={'width': 412, 'height': 900}); pf.add_init_script(INIT + 'delete window.Worker;')
    pf.goto(f'http://127.0.0.1:{srv.server_address[1]}/index.html'); pf.wait_for_timeout(500); pf.click('#nav [data-nav=library]')
    search(pf, 'віроломство')
    check('no workers: the in-page search finds document pages', pf.locator('[data-act=libOpenPage]').count() >= 1 and not pf.workers)
    pf.locator('[data-act=libOpenPage]').first.click(); pf.wait_for_timeout(500)
    check('no workers: a page hit opens the page text', pf.locator('.lib-page mark').count() >= 1)
    pf.close()
    url = f'http://127.0.0.1:{srv.server_address[1]}/index.html'
    # English interface: same search, English labels, no Cyrillic UI labels around the hits
    en = dict(PROG, lang='en')
    pe = b.new_page(viewport={'width': 412, 'height': 900})
    pe.add_init_script("window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};" % json.dumps(json.dumps(en)))
    pe.goto(url); pe.wait_for_timeout(500); pe.click('#nav [data-nav=library]'); pe.wait_for_timeout(200)
    t = search(pe, 'combatant')
    check('EN: «combatant» → «Also in the encyclopedia» and document pages', 'Also in the encyclopedia' in t and pe.locator('[data-act=libToEnc]').count() > 0 and 'In the documents' in t, t[:300])
    check('EN: search box labelled in English', pe.get_attribute('#libSearch', 'aria-label') == 'Search the library')
    pe.close()
    # Weak phone: CPU 6x slower (about a 2 GB Android Go device); the full-text search must still answer
    pw = b.new_page(viewport={'width': 360, 'height': 740}); pw.add_init_script(INIT)
    cdp = pw.context.new_cdp_session(pw); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 6})
    pw.goto(url); pw.wait_for_timeout(1500); pw.click('#nav [data-nav=library]'); pw.wait_for_timeout(500)
    # typing letter by letter while the index loads and the search runs: no lost or reordered letters,
    # no long freeze (the CI emulator showed «not responding» and «moc» before the scan was sliced)
    pw.evaluate("window.__lt=0; new PerformanceObserver(l=>l.getEntries().forEach(e=>{window.__lt=Math.max(window.__lt,e.duration)})).observe({type:'longtask',buffered:false})")
    pw.click('#libSearch'); pw.keyboard.type('combatant', delay=180)
    for _ in range(60):
        pw.wait_for_timeout(250)
        if pw.locator('[data-act=libOpenPage]').count() and not pw.locator('#stage [aria-busy=true]').count(): break
    lt = pw.evaluate('window.__lt')
    print(f'INFO weak CPU: longest blocking task while typing and searching {lt:.0f} ms')
    check('weak CPU: typed letters arrive in order and focus stays in the box', pw.input_value('#libSearch') == 'combatant'
          and pw.evaluate('document.activeElement.id') == 'libSearch', pw.input_value('#libSearch'))
    check('weak CPU: no freeze while typing (longest task < 500 ms)', lt < 500, lt)
    check('weak CPU: page hits found after typing', pw.locator('[data-act=libOpenPage]').count() >= 1)
    t0 = time.time(); search(pw, 'полонен'); first = time.time() - t0
    t0 = time.time(); search(pw, 'цивільн'); again = time.time() - t0
    print(f'INFO weak CPU: first search (loads index) {first:.1f} s, next search {again:.1f} s')
    check('weak CPU: first full-text search < 12 s, next < 5 s', first < 12 and again < 5, (first, again))
    pw.close()
    srv.shutdown(); b.close()
print('ALL PASSED' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
