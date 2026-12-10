"""Owner wishes on the R2 visual (06.12.2026):
1. the rank badge opens «Мій прогрес → Огляд» from any screen;
2. no «needs legal review» notice in scenario practice;
3. a larger encyclopedia with search;
4. «Знайди відповідність» supports real dragging (and still taps)."""
import json, sys
from playwright.sync_api import sync_playwright

ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{info}]'))
    ok = ok and bool(cond)

def main(path):
    prog = {'nick': 'Сова', 'level': 1, 'lang': 'uk', 'xp': 40, 'visits': 3, 'controls': {'1-0': True},
            '_wowProgress': {'revision': 3, 'resetRevision': 0}}
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 780}, has_touch=True)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script("window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};" % json.dumps(json.dumps(prog)))
        pg.goto('file://' + path); pg.wait_for_timeout(500)
        screen = lambda: pg.evaluate('document.getElementById("app").dataset.screen')
        # 1. rank badge from the games tab, from a game and from a settings sub-page
        pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(150)
        pg.click('#rankBtn'); pg.wait_for_timeout(150)
        check('rank badge: games tab → Progress', screen() == 'career')
        pg.evaluate("document.querySelector('[data-ux-section=\"details\"]')?.click()"); pg.wait_for_timeout(100)
        pg.click('#rankBtn'); pg.wait_for_timeout(150)
        check('rank badge on Progress returns to «Огляд»', 'Поточне звання'.lower() in pg.inner_text('#stage').lower())
        pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(150)
        pg.click('[data-act=launchChess]'); pg.wait_for_timeout(600)
        pg.click('.game-rank'); pg.wait_for_timeout(200)
        check('rank badge in the chess bar → Progress', screen() == 'career')
        pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(150)
        pg.click('[data-act=launchDurak]'); pg.wait_for_timeout(600)
        pg.click('.game-rank'); pg.wait_for_timeout(200)
        check('rank badge in the durak bar → Progress', screen() == 'career')
        # 2. scenario practice without the review notice
        pg.click('#nav [data-nav=practice]'); pg.wait_for_timeout(150)
        pg.click('[data-act=caseList]'); pg.wait_for_timeout(150)
        txt = pg.inner_text('#stage')
        check('scenario practice: no «needs legal review» notice', 'перевірки' not in txt and 'потребують' not in txt, txt[:200])
        # 3. encyclopedia
        pg.click('#nav [data-nav=library]'); pg.wait_for_timeout(150)
        pg.click('#stage [data-nav=glossary]'); pg.wait_for_timeout(150)
        head = pg.inner_text('.ux-heading')
        n = int(''.join(ch for ch in head.split('\n')[-1] if ch.isdigit()) or 0)
        check('encyclopedia: at least 250 entries', n >= 250, head)
        pg.fill('#glossSearch', 'віроломство'); pg.wait_for_timeout(150)
        check('encyclopedia: search finds perfidy and keeps focus', pg.locator('.ux-list .panel').count() >= 1
              and pg.evaluate('document.activeElement.id') == 'glossSearch')
        pg.evaluate("document.querySelector('[data-ux-tab=\"1\"]')?.click()"); pg.fill('#glossSearch', ''); pg.wait_for_timeout(150)
        check('encyclopedia: course terms tab is paged', pg.locator('.ux-list .panel').count() == 5 and pg.locator('.ux-pager').count() == 1)
        # 4. matching: drag 3 pairs, tap 3 pairs
        pg.click('#nav [data-nav=practice]'); pg.wait_for_timeout(150)
        pg.click('[data-nav="gameMenu"]'); pg.wait_for_timeout(150)
        pg.click('[data-game=matching]'); pg.wait_for_timeout(200)
        pg.evaluate("[...document.querySelectorAll('#overlay button')].pop()?.click()"); pg.wait_for_timeout(100)
        for k in range(3):
            left = pg.locator('[data-matchleft]:not([disabled])').first
            lid = left.get_attribute('data-matchleft')
            right = pg.locator(f'[data-matchright="{lid}"]')
            lb, rb = left.bounding_box(), right.bounding_box()
            pg.mouse.move(lb['x'] + 20, lb['y'] + 15); pg.mouse.down()
            pg.mouse.move(lb['x'] + 60, lb['y'] + 40, steps=4)
            if k == 0:
                check('drag: a ghost card follows the pointer', pg.locator('.md-ghost').count() == 1)
            pg.mouse.move(rb['x'] + 30, rb['y'] + rb['height'] / 2, steps=8)
            pg.mouse.up(); pg.wait_for_timeout(120)
        check('drag: three pairs matched by dragging', pg.locator('[data-matchleft][disabled]').count() == 3)
        # a wrong drop does not count
        left = pg.locator('[data-matchleft]:not([disabled])').first
        lid = left.get_attribute('data-matchleft')
        wrong = pg.locator(f'[data-matchright]:not([disabled]):not([data-matchright="{lid}"])').first
        lb, wb = left.bounding_box(), wrong.bounding_box()
        pg.mouse.move(lb['x'] + 20, lb['y'] + 15); pg.mouse.down(); pg.mouse.move(wb['x'] + 30, wb['y'] + 20, steps=10); pg.mouse.up()
        pg.wait_for_timeout(700)
        check('drag: a wrong drop is not counted', pg.locator('[data-matchleft][disabled]').count() == 3)
        # drag from the right column to the left also works
        rgt = pg.locator('[data-matchright]:not([disabled])').first
        rid = rgt.get_attribute('data-matchright')
        lft = pg.locator(f'[data-matchleft="{rid}"]')
        rb2, lb2 = rgt.bounding_box(), lft.bounding_box()
        pg.mouse.move(rb2['x'] + 20, rb2['y'] + 15); pg.mouse.down(); pg.mouse.move(lb2['x'] + 30, lb2['y'] + 20, steps=10); pg.mouse.up()
        pg.wait_for_timeout(150)
        check('drag: right → left works too', pg.locator('[data-matchleft][disabled]').count() == 4)
        while pg.locator('[data-matchleft]:not([disabled])').count():
            lid = pg.locator('[data-matchleft]:not([disabled])').first.get_attribute('data-matchleft')
            pg.locator(f'[data-matchleft="{lid}"]').click(); pg.wait_for_timeout(60)
            pg.locator(f'[data-matchright="{lid}"]').click(); pg.wait_for_timeout(60)
        check('taps still work and finish the exercise', pg.locator('[data-act="completeGame"]').count() == 1)
        check('no page errors', not errs, errs)
        b.close()
    print('ALL PASSED' if ok else 'SOME FAILED')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main(sys.argv[1])
