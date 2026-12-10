"""Graphics profiles Lite / Повний (manager decision 07.12.2026): auto-detected, switchable by hand,
kept after a reload, passed on to both games; Lite drops only costly decoration."""
import json, sys
from playwright.sync_api import sync_playwright

ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{info}]'))
    ok = ok and bool(cond)

PROG = {'nick': 'Сова', 'level': 1, 'lang': 'uk', 'xp': 300, 'visits': 3, 'controls': {'1-0': True},
        '_wowProgress': {'revision': 3, 'resetRevision': 0}}
REDMI_UA = 'Mozilla/5.0 (Linux; Android 12; 220733SG Build/SP1A.210812.016; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0 Mobile Safari/537.36'
BRIDGE = "window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};"

def page(b, errs, **ctx):
    c = b.new_context(**ctx)
    c.add_init_script(BRIDGE % json.dumps(json.dumps(PROG)))
    pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    return pg

def open_game(pg, act):
    pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(300)
    pg.click(f'[data-act={act}]')
    pg.wait_for_function("(()=>{const f=document.querySelector('#stage iframe');try{return f.contentDocument.body.innerText.length>50}catch(e){return false}})()", timeout=30000)
    pg.wait_for_timeout(800)
    fr = pg.frames[-1]
    pg_back = lambda: (pg.click('.chess-toolbar [data-nav=arcade]'), pg.wait_for_timeout(300))
    return fr, pg_back

def main(path):
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        url = 'file://' + path
        # Desktop-class device → Повний, identical to R2.
        pg = page(b, errs, viewport={'width': 390, 'height': 844})
        pg.goto(url); pg.wait_for_timeout(500)
        check('desktop-class device → auto = Повний', pg.evaluate("document.documentElement.dataset.gfx") == 'full')
        # Redmi A1-like phone: Android, 720 px wide screen, 4 cores.
        lite = page(b, errs, viewport={'width': 360, 'height': 720}, device_scale_factor=2, screen={'width': 360, 'height': 800},
                    user_agent=REDMI_UA, is_mobile=True, has_touch=True)
        lite.add_init_script("Object.defineProperty(navigator,'hardwareConcurrency',{get:()=>4});Object.defineProperty(navigator,'deviceMemory',{get:()=>2});")
        lite.goto(url); lite.wait_for_timeout(500)
        check('Redmi A1-like phone → auto = Lite', lite.evaluate("document.documentElement.dataset.gfx") == 'lite')
        # Auto-detection matrix (08.12.2026): Lite only when BOTH ≤2 GB and ≤4 cores are reported;
        # never from the screen size alone or from one approximate value.
        def auto(mem, cores, w=360, h=800, dpr=2):
            cx = b.new_context(viewport={'width': w, 'height': h - 80}, device_scale_factor=dpr, screen={'width': w, 'height': h},
                               user_agent=REDMI_UA, is_mobile=True, has_touch=True)
            cx.add_init_script(BRIDGE % json.dumps(json.dumps(PROG)))
            cx.add_init_script("Object.defineProperty(navigator,'hardwareConcurrency',{get:()=>%s});Object.defineProperty(navigator,'deviceMemory',{get:()=>%s});"
                               % (json.dumps(cores), 'undefined' if mem is None else json.dumps(mem)))
            pp = cx.new_page(); pp.goto(url); pp.wait_for_timeout(300)
            r = pp.evaluate("document.documentElement.dataset.gfx"); cx.close(); return r
        for label, args, want in [
            ('Redmi A1 (3 GB → reported 2, 4 cores, 720 px)', (2, 4), 'lite'),
            ('Galaxy A34 class (6 GB → 8, 8 cores)', (8, 8, 412, 915, 2.625), 'full'),
            ('Galaxy A36 class (8 cores, 4+)', (4, 8, 412, 915, 2.625), 'full'),
            ('Galaxy S20–S22 class (8 GB, 8 cores)', (8, 8, 360, 800, 3), 'full'),
            ('720 px screen alone does not mean Lite', (4, 8, 360, 800, 2), 'full'),
            ('4 cores alone does not mean Lite', (8, 4), 'full'),
            ('2 GB alone does not mean Lite', (2, 8), 'full'),
            ('memory not reported → no Lite', (None, 4), 'full'),
        ]:
            got = auto(*args)
            check('auto: ' + label + ' → ' + want, got == want, got)
        bf = lite.evaluate("getComputedStyle(document.querySelector('#nav')).backdropFilter")
        check('Lite: no backdrop blur', bf in ('none', ''), bf)
        fr, back = open_game(lite, 'launchChess')
        check('Lite reaches chess (short animation, no sparks)', fr.evaluate('LOWEND') is True)
        back()
        fr, back = open_game(lite, 'launchDurak')
        check('Lite reaches durak (effects off by default)', fr.evaluate("!!document.querySelector('.wow-calm')"))
        back()
        # Manual switch: auto → Lite → Повний → auto, kept after a reload.
        pg.evaluate("document.querySelector('[data-nav=settings]')?.click()"); pg.wait_for_timeout(200)
        row = lambda: pg.inner_text('#gfxRow').replace('\n', ' ')
        check('settings show the profile', 'Графіка' in row() and 'Авто' in row() and 'Повний' in row(), row())
        pg.click('#gfxRow'); pg.wait_for_timeout(150)
        check('switch to Lite by hand', pg.evaluate("document.documentElement.dataset.gfx") == 'lite' and 'Lite' in row(), row())
        pg.reload(); pg.wait_for_timeout(500)
        check('Lite kept after a reload', pg.evaluate("document.documentElement.dataset.gfx") == 'lite')
        fr, back = open_game(pg, 'launchChess')
        check('manual Lite reaches chess', fr.evaluate('LOWEND') is True)
        back()
        pg.evaluate("document.querySelector('[data-nav=settings]')?.click()"); pg.wait_for_timeout(200)
        pg.click('#gfxRow'); pg.wait_for_timeout(150)
        check('switch to Повний by hand', pg.evaluate("document.documentElement.dataset.gfx") == 'full' and 'Повний' in row(), row())
        fr, back = open_game(pg, 'launchChess')
        check('Повний reaches chess (full animation)', fr.evaluate('LOWEND') is False)
        back()
        lite.evaluate("document.querySelector('[data-nav=settings]')?.click()"); lite.wait_for_timeout(200)
        lite.click('#gfxRow'); lite.click('#gfxRow'); lite.wait_for_timeout(150)
        check('budget phone can still choose Повний', lite.evaluate("document.documentElement.dataset.gfx") == 'full')
        stored = json.loads(pg.evaluate('window.__s'))
        check('choice stored in progress', stored['settings']['gfx'] == 'full', stored['settings'].get('gfx'))
        check('no page errors', not errs, errs[:3])
        b.close()
    print('ALL PASSED' if ok else 'SOME FAILED')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main(sys.argv[1])
