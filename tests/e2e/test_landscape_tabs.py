"""Landscape phones (tester 07.12.2026, Redmi A1 reference: about 752×336 CSS px in landscape with
the system bars): Home, Practice and Games fit the screen without scrolling; no tab scrolls
sideways; Learn keeps its list but uses two columns. The library tab (09.12.2026) replaced
Progress: it is a long list, so it scrolls, but never sideways; Progress opens from the rank badge."""
import json, sys
from playwright.sync_api import sync_playwright

ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{info}]'))
    ok = ok and bool(cond)

PROG = {'nick': 'Сова', 'level': 1, 'lang': 'uk', 'xp': 300, 'visits': 3, 'controls': {'1-0': True, '1-1': True},
        '_wowProgress': {'revision': 3, 'resetRevision': 0}}
BRIDGE = "window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};"
FIT = ['home', 'learn', 'practice', 'arcade']  # the library is a long list and scrolls

def main(path):
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in [(752, 336), (800, 360)]:
            c = b.new_context(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True, device_scale_factor=2)
            c.add_init_script(BRIDGE % json.dumps(json.dumps(PROG)))
            pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto('file://' + path); pg.wait_for_timeout(600)
            for tab in ['home', 'learn', 'practice', 'library', 'arcade']:
                pg.click(f'#nav [data-nav={tab}]'); pg.wait_for_timeout(300)
                r = pg.evaluate("[document.documentElement.scrollHeight - innerHeight, document.documentElement.scrollWidth - innerWidth]")
                check(f'{w}×{h} {tab}: no sideways scrolling', r[1] <= 0, r)
                if tab in FIT:
                    check(f'{w}×{h} {tab}: fits without scrolling', r[0] <= 0, r)
                clipped = pg.evaluate("""[...document.querySelectorAll('#stage h1, #stage h2, #stage b')].filter(e => {
                    const s = getComputedStyle(e); return s.webkitLineClamp === 'none' && e.scrollWidth > e.clientWidth + 1 && s.overflow !== 'visible'; }).map(e => e.innerText).slice(0, 3)""")
                check(f'{w}×{h} {tab}: no clipped headings', not clipped, clipped)
            # Durak on the same screen: everything visible at once, nothing cut off (tester's photos).
            pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(300); pg.click('[data-act=launchDurak]')
            pg.wait_for_function("(()=>{const f=document.querySelector('#stage iframe');try{return f.contentDocument.body.innerText.length>50}catch(e){return false}})()", timeout=30000)
            pg.wait_for_timeout(1500); fr = pg.frames[-1]
            d = fr.evaluate("""(()=>{const H=innerHeight,b=s=>document.querySelector(s).getBoundingClientRect();
              const card=document.querySelector('#tablecore .card')?.getBoundingClientRect(),core=b('#tablecore');
              return {scroll:document.documentElement.scrollHeight-H, nav:b('.nav').bottom-H, actions:b('#actions').bottom-H,
                card: card ? [card.top-core.top, core.bottom-card.bottom] : null,
                cut:[...document.querySelectorAll('.side *')].filter(e=>e.children.length===0&&e.offsetParent&&e.innerText.trim()&&e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).textOverflow==='ellipsis').map(e=>e.innerText)}})()""")
            check(f'{w}×{h} durak: whole game on one screen', d['scroll'] <= 0 and d['nav'] <= 0 and d['actions'] <= 0, d)
            check(f'{w}×{h} durak: the attack card is not cut by the table edge', d['card'] and d['card'][0] >= -2 and d['card'][1] >= -2, d['card'])
            check(f'{w}×{h} durak: no cut-off names or status', not d['cut'], d['cut'])
            pg.click('.chess-toolbar [data-nav=arcade]'); pg.wait_for_timeout(300)
            cols = pg.evaluate("(()=>{document.querySelector('#nav [data-nav=learn]').click();return new Promise(r=>setTimeout(()=>r(getComputedStyle(document.querySelector('.ux-module-grid')).gridTemplateColumns.split(' ').length),300))})()")
            check(f'{w}×{h} learn: modules in two columns', cols == 2, cols)
            c.close()
        check('no page errors', not errs, errs[:3])
        b.close()
    print('ALL PASSED' if ok else 'SOME FAILED')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main(sys.argv[1])
