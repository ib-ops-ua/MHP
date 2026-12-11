"""The «Бібліотека» tab (owner decisions, 09.12.2026; it replaced «Прогрес», which opens from the rank
badge): the encyclopedia (third tab «МГП в Україні»: national articles and the MoD glossary) and the
documents by group — the MoD Instruction (Order No. 164) and Order No. 119 read in the app, every
document opened and saved as PDF, in the interface language or labelled otherwise. Where the Instruction words a norm
differently from a treaty, the Ukrainian text gives both, the English text the IHL norm.
Runs on the single-file build (argument) and on the APK/web folder build served over HTTP."""
import functools, http.server, json, os, subprocess, sys, tempfile, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{str(info)[:300]}]'))
    ok = ok and bool(cond)

PROG = {'nick': 'Сова', 'level': 1, 'lang': 'uk', 'xp': 40, 'visits': 3, '_wowProgress': {'revision': 3, 'resetRevision': 0}}
ANDROID = "window.__s=%s; window.__calls=[]; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}%s};"
DOCS = ", openDocument(id){window.__calls.push(['open',id])}, openDocumentAt(id,p,l){window.__calls.push(['openAt',id,p,l])}, saveDocument(id){window.__calls.push(['save',id])}"

def open_tab(pg):
    pg.click('#nav [data-nav=glossary]'); pg.wait_for_timeout(120)  # its own tab since 11.12.2026
    pg.click('[data-ux-tab="2"]'); pg.wait_for_timeout(120)

def open_docs(pg):
    pg.click('#nav [data-nav=library]'); pg.wait_for_timeout(150)

def run(pg, label, android_docs):
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    screen = lambda: pg.evaluate('document.getElementById("app").dataset.screen')
    pg.click('#nav [data-nav=practice]'); pg.wait_for_timeout(120)
    check(f'{label}: Practice no longer lists the encyclopedia', pg.locator('#stage [data-nav=glossary]').count() == 0)
    check(f'{label}: bottom bar: «Бібліотека» replaced «Прогрес»', pg.locator('#nav [data-nav=library]').count() == 1
          and pg.locator('#nav [data-nav=career]').count() == 0)
    pg.click('#rankBtn'); pg.wait_for_timeout(120)
    check(f'{label}: the rank badge opens «Мій прогрес» with a Back bar', screen() == 'career' and pg.locator('.secondary-bar .back').count() == 1)
    pg.evaluate('window.MHPBack()'); pg.wait_for_timeout(100)
    open_tab(pg)
    check(f'{label}: encyclopedia opens from its own tab, that tab active', screen() == 'glossary'
          and pg.locator('#nav [data-nav=glossary].active').count() == 1)
    tabs = pg.locator('.ux-tabs button').all_inner_texts()
    check(f'{label}: third tab «МГП в Україні»', len(tabs) == 3 and 'МГП в Україні' in tabs[2], tabs)
    check(f'{label}: national articles listed and paged', pg.locator('.ux-list .panel').count() == 5 and pg.locator('.ux-pager').count() == 1)
    pg.fill('#glossSearch', 'сумірн'); pg.wait_for_timeout(120)
    art = pg.inner_text('.ux-list')
    check(f'{label}: UA proportionality gives the treaty norm and the Instruction wording',
          'конкретної і прямої військової переваги' in art and 'Інструкції' in art, art[:300])
    pg.fill('#glossSearch', ''); pg.wait_for_timeout(120)
    pg.click('[data-act=lawSet][data-set=glossary]'); pg.wait_for_timeout(120)
    check(f'{label}: MoD glossary: 123 terms, paged', '· 123' in pg.inner_text('.law-sets') and pg.locator('.ux-list .panel').count() == 5)
    pg.fill('#glossSearch', 'віроломство'); pg.wait_for_timeout(120)
    g = pg.inner_text('.ux-list')
    check(f'{label}: MoD glossary: perfidy with its AP I source', 'Віроломство' in g and 'ст. 37' in g, g[:300])
    pg.fill('#glossSearch', ''); pg.wait_for_timeout(80)
    pg.evaluate('window.MHPBack()'); pg.wait_for_timeout(100)
    check(f'{label}: Back from the encyclopedia → home', screen() == 'home')
    # governing documents
    open_docs(pg)
    full = label.startswith('folder')
    n = pg.locator('.law-doc').count()
    check(f'{label}: library: ≥ 22 documents in 4 groups; orders readable; PDFs per build', screen() == 'library'
          and n >= 22 and pg.locator('.ux-subline').count() == 4
          and pg.locator('[data-act=lawRead]').count() == 2 and pg.locator('[data-act=lawSave]').count() == (n if full else 2),
          (n, pg.locator('[data-act=lawSave]').count()))
    badges = pg.locator('.law-badge').all_inner_texts()
    check(f'{label}: an English-only treaty is labelled «англійською» in the Ukrainian library', 'англійською' in badges, badges[:4])
    gc = pg.evaluate("[...document.querySelectorAll('.law-doc')].map(e=>e.innerText)")
    gc3 = next((x for x in gc if x.startswith('III Женевська')), '')
    gc2 = next((x for x in gc if x.startswith('II Женевська')), '')
    check(f'{label}: English-only document has a Ukrainian summary «Про документ»', 'Про документ' in gc3 and 'військовополонен' in gc3, gc3[:200])
    check(f'{label}: GC II opens in Ukrainian' + (' with a link to the English original' if full else ''), 'англійською' not in gc2
          and (('Англійський оригінал' in gc2) == full), gc2[:200])
    # Since the library search (09.12.2026) a title match is listed under «Документи за назвою»;
    # the same word inside other documents is listed separately as page hits.
    pg.fill('#libSearch', 'Римський статут'); pg.wait_for_timeout(1500)
    titles = pg.evaluate("[...document.querySelectorAll('#libResults > .law-doc')].map(e=>e.innerText)")
    st = pg.inner_text('#stage')
    check(f'{label}: document search keeps focus and finds the Rome Statute', 'Документи за назвою' in st
          and any(x.startswith('Римський статут') for x in titles) and pg.evaluate('document.activeElement.id') == 'libSearch', (titles[:3], st[:200]))
    pg.fill('#libSearch', ''); pg.wait_for_timeout(400)
    # reader
    pg.click('[data-act=lawRead][data-doc="164"]')
    pg.wait_for_selector('.law-toc', timeout=8000)
    rows = pg.locator('.law-ch').count()
    check(f'{label}: Instruction contents ≥ 50 chapters', rows >= 50, rows)
    check(f'{label}: reader shows the PDF-is-official note', 'Юридичну силу має офіційний текст' in pg.inner_text('#stage'))
    pg.click('.law-ch[data-ch="2"]'); pg.wait_for_timeout(150)
    terms = pg.locator('.law-term').all_inner_texts()
    font = pg.evaluate("getComputedStyle(document.querySelector('.law-p')).fontFamily + '|' + getComputedStyle(document.querySelector('.law-p')).textAlign")
    check(f'{label}: definitions: terms in bold, Times New Roman, justified', terms[:2] == ['Анексія', 'Апартеїд'] and 'Times New Roman' in font and font.endswith('justify'), (terms[:3], font))
    pg.click('[data-act=lawToc]'); pg.wait_for_timeout(120)
    idx = pg.evaluate("[...document.querySelectorAll('.law-ch')].findIndex(b=>b.innerText.includes('Додаток 9'))")
    pg.click(f'.law-ch[data-ch="{idx}"]'); pg.wait_for_timeout(150)
    check(f'{label}: Annex 9 — the checklist before an attack', 'КОНТРОЛЬНІ ПИТАННЯ' in pg.inner_text('#stage'))
    # Order 119 changes are marked in the text
    pg.click('[data-act=lawToc]'); pg.wait_for_timeout(120)
    amended = pg.evaluate("""(async()=>{const n=document.querySelectorAll('.law-ch').length;
        for(let i=0;i<n;i++){document.querySelector(`.law-ch[data-ch="${i}"]`).click();await new Promise(x=>setTimeout(x,5));
          if(document.querySelector('.law-amended'))return document.querySelectorAll('.law-amended').length+'|'+document.querySelector('.law-amended').innerText.slice(0,3000);
          document.querySelector('[data-act=lawToc]').click();await new Promise(x=>setTimeout(x,5));}
        return ''})()""")
    check(f'{label}: changes of Order 119 marked («Національне інформаційне бюро»)', 'Редакція наказу № 119' in amended and 'Інформаційне бюро' in amended, amended)
    # back: chapter → contents → tab
    pg.evaluate('window.MHPBack()'); pg.wait_for_timeout(100)
    check(f'{label}: Back from a chapter → contents', pg.locator('.law-toc').count() == 1)
    pg.evaluate('window.MHPBack()'); pg.wait_for_timeout(100)
    check(f'{label}: Back from contents → library', screen() == 'library' and pg.locator('.law-doc').count() >= 22)
    # order 119 reader
    pg.click('[data-act=lawRead][data-doc="119"]'); pg.wait_for_selector('.law-toc', timeout=8000)
    pg.click('.law-ch[data-ch="0"]'); pg.wait_for_timeout(100)
    check(f'{label}: Order 119 readable', '531/37867' in pg.inner_text('#stage'))
    pg.evaluate('window.MHPBack()'); pg.evaluate('window.MHPBack()'); pg.wait_for_timeout(100)
    # PDF
    if android_docs:
        pg.click('[data-act=lawPdf][data-file="164.uk"]'); pg.click('[data-act=lawSave][data-file="119.uk"]')
        calls = pg.evaluate('window.__calls')
        check(f'{label}: Android opens PDFs in the app\'s own reader (page, language) and saves them through the app', calls == [['openAt', 'order-164-2017', 0, 'uk'], ['save', 'order-119-2022']], calls)
        pg.evaluate("window.WOWHostEvents.dispatch('doc','noviewer')"); pg.wait_for_timeout(80)
        check(f'{label}: no PDF viewer → a clear message', 'Немає програми для перегляду PDF' in pg.inner_text('body'))
    else:
        with pg.expect_download() as d:
            pg.click('[data-act=lawSave][data-file="164.uk"]')
        dl = d.value
        path = dl.path()
        with pg.expect_download() as d2:
            pg.click('[data-act=lawSave][data-file="gloss.uk"]')
        check(f'{label}: browser saves the MoD glossary PDF', d2.value.suggested_filename == 'glossary-ihl-mou-2026.pdf' and open(d2.value.path(), 'rb').read(5) == b'%PDF-')
        head = open(path, 'rb').read(5)
        check(f'{label}: browser saves the Instruction PDF', dl.suggested_filename == 'order-164-2017.pdf' and head == b'%PDF-', (dl.suggested_filename, head))
    # English
    pg.click('#langBtn'); pg.wait_for_timeout(80)
    pg.evaluate("[...document.querySelectorAll('[data-lang=en]')][0]?.click()"); pg.wait_for_timeout(150)
    open_docs(pg)
    t = pg.inner_text('#stage')
    docs = pg.evaluate("[...document.querySelectorAll('.law-doc')].map(e=>e.innerText)")
    o119 = next((x for x in docs if x.startswith('Amendments to the Instruction')), '')
    check(f'{label}: EN library: Order 119 ' + ('in English, marked as AI translation' if full else 'in Ukrainian in the single file'),
          ('AI translation' in o119) == full, o119[:200])
    check(f'{label}: EN library: Ukrainian-only Instruction has an English summary', any(x.startswith('Instruction on implementing IHL') and 'About:' in x for x in docs))
    check(f'{label}: EN library: titles in English, Ukrainian-only documents labelled', 'Digital library' in t and 'Geneva Convention III' in t
          and 'in Ukrainian' in pg.locator('.law-badge').all_inner_texts(), t[:200])
    open_tab(pg)
    tabs = pg.locator('.ux-tabs button').all_inner_texts()
    pg.fill('#glossSearch', 'proportion'); pg.wait_for_timeout(120)
    art = pg.inner_text('.ux-list')
    check(f'{label}: EN tab «IHL in Ukraine» gives the IHL norm only', 'IHL in Ukraine' in tabs[2] and 'concrete and direct military advantage' in art
          and 'numerical superiority' not in art, (tabs, art[:300]))
    pg.fill('#glossSearch', 'perfidy'); pg.click('[data-act=lawSet][data-set=glossary]'); pg.wait_for_timeout(120)
    g = pg.inner_text('.ux-list')
    check(f'{label}: EN MoD glossary gives the English definition', 'Perfidy' in g and 'Acts inviting the confidence' in g and 'Art. 37' in g, g[:300])
    check(f'{label}: no page errors', not errs, errs)

def main(path):
    with sync_playwright() as p:
        b = p.chromium.launch()
        # single-file build, Android bridge with document support
        pg = b.new_page(viewport={'width': 390, 'height': 780}, has_touch=True)
        pg.add_init_script(ANDROID % (json.dumps(json.dumps(PROG)), DOCS))
        pg.goto('file://' + path); pg.wait_for_timeout(500)
        run(pg, 'single file + Android', True)
        pg.close()
        # folder build (APK assets / web version) served over HTTP, plain browser
        out = tempfile.mkdtemp(prefix='wow-law-')
        subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-web.mjs'), '--dir', out], check=True, capture_output=True)
        page = open(os.path.join(out, 'index.html'), encoding='utf-8').read()
        check('folder build: law texts and PDFs are separate files', '@src:law/order-164.json' in page and 'law/order-164-2017.pdf' in page
              and 'data:application/pdf' not in page and 'law/glossary-ihl-mou-2026.pdf' in page and 'law/gc-3-1949.pdf' in page and os.path.getsize(os.path.join(out, 'law', 'order-164-2017.pdf')) > 500_000)
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=out))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        ctx = b.new_context(viewport={'width': 390, 'height': 780}, accept_downloads=True)
        pg = ctx.new_page()
        pg.add_init_script(ANDROID % (json.dumps(json.dumps(PROG)), ''))
        pg.goto(f'http://127.0.0.1:{srv.server_address[1]}/index.html'); pg.wait_for_timeout(500)
        run(pg, 'folder build + browser download', False)
        srv.shutdown()
        b.close()
    print('ALL OK' if ok else 'SOME FAILED')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]))
