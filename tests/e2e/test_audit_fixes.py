"""R2 audit fixes (07.12.2026):
ranks on a 15-step scale with every step reachable in course order; scenario answers shuffled
on every start with one way back to the list; «Далі» always on screen; result picture inside
its frame; exam strip without sideways scrolling and exam result with actions first; crossword
clue above the grid; matching cards of one height; true/false re-queue shown; a side rail for
phones in landscape and a full bottom bar on tablets and desktops."""
import json, sys
from playwright.sync_api import sync_playwright

ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{info}]'))
    ok = ok and bool(cond)

SOLVE = open(__file__.replace('test_audit_fixes.py', 'test_full_journey.py')).read().split('SOLVER = r"""')[1].split('"""')[0]

def progress(controls=8, exams=0, lang='uk'):
    c = {}
    for n in range(controls):
        c[f'{n // 8 + 1}-{n % 8}'] = True
    e = {str(l): {'passed': True, 'correct': 14, 'percent': 88} for l in range(1, exams + 1)}
    return {'nick': 'Сова', 'level': 1, 'lang': lang, 'xp': 300, 'visits': 3, 'controls': c, 'exams': e,
            '_wowProgress': {'revision': 3, 'resetRevision': 0}}

def open_page(b, path, w, h, prog, errs):
    pg = b.new_page(viewport={'width': w, 'height': h}, has_touch=True)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script("window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};"
                       % (json.dumps(json.dumps(prog)) if prog else '""') + SOLVE)
    pg.goto('file://' + path); pg.wait_for_timeout(400)
    return pg

def main(path):
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        # 1. ranks
        cases = [((0, 0), 'Солдат'), ((8, 1), 'Старший сержант'), ((16, 2), 'Майстер-сержант'),
                 ((24, 2), 'Головний майстер-сержант'), ((24, 3), 'Молодший лейтенант'), ((28, 3), 'Лейтенант'),
                 ((32, 3), 'Старший лейтенант'), ((32, 4), 'Капітан'), ((32, 0), 'Сержант')]
        for (c, e), name in cases:
            pg = open_page(b, path, 390, 780, progress(c, e), errs)
            pg.click('#rankBtn'); pg.wait_for_timeout(150)
            got = pg.evaluate("document.querySelector('.ux-profile h2')?.innerText.trim()")
            check(f'rank: {c} controls + {e} exams → {name}', got == name, got)
            if (c, e) == (32, 4):
                pg.evaluate("document.querySelector('[data-ux-section=\"ranks\"]')?.click()"); pg.wait_for_timeout(150)
                pager = pg.inner_text('.ux-pager')
                cur = pg.evaluate("document.querySelector('.ux-rank-catalog .current')?.innerText")
                check('rank gallery opens on the current rank: Captain marked, Major for instructors, 3 pages of 6',
                      '3/3' in pager.replace(' ', '') and 'Капітан' in (cur or '')
                      and 'Режим викладача' in pg.inner_text('.ux-rank-catalog'), f'{pager} {cur}')
            pg.close()
        pg = open_page(b, path, 360, 640, progress(), errs)
        ev = pg.evaluate
        def nav(x):
            for _ in range(3):
                if ev("document.getElementById('app').dataset.screen") != 'play': break
                ev("window.MHPBack()"); pg.wait_for_timeout(150)
                ev("document.querySelector('#overlay [data-act=confirmExit]')?.click()"); pg.wait_for_timeout(150)
            ev("[...document.querySelectorAll('#overlay [data-act=cancelModal]')].pop()?.click()")
            ev(f"document.querySelector('#nav [data-nav={x}]')?.click()"); pg.wait_for_timeout(150)
        close = lambda: (ev("[...document.querySelectorAll('#overlay button')].pop()?.click()"), pg.wait_for_timeout(120))
        def game(g):
            nav('practice'); ev("document.querySelector('[data-nav=gameMenu]').click()"); pg.wait_for_timeout(150)
            ev(f"document.querySelector('[data-game={g}]').click()"); pg.wait_for_timeout(200); close()
        # 2. scenario practice: a new answer order on each start, one way back
        orders = []
        for _ in range(2):
            nav('practice'); ev("document.querySelector('[data-act=caseList]').click()"); pg.wait_for_timeout(150)
            ev("document.querySelector('[data-case-start]').click()"); pg.wait_for_timeout(150)
            orders.append(ev("[...document.querySelectorAll('[data-case-answer]')].map(b=>b.dataset.caseAnswer).join('')"))
        check('cases: answer order changes between starts', orders[0] != orders[1], orders)
        ev("document.querySelector('[data-case-answer]').click()"); pg.wait_for_timeout(150)
        labels = ev("[...document.querySelectorAll('#stage .result-actions button')].map(b=>b.innerText.trim())")
        check('cases: «Наступна ситуація» and one way back to the list', len(labels) == 2
              and any('Наступна' in x for x in labels) and any('переліку' in x for x in labels), labels)
        # 3. quiz: wrong answer keeps «Далі» on screen, the reveal is a tick only
        game('quiz')
        ev("""(()=>{const D=window.MHP_DATA,t=document.querySelector('#stage').innerText;for(const m of D.modules)for(const L of m.levels)for(const q of L.quizzes)if(t.includes(q.q.uk)){[...document.querySelectorAll('[data-answer]')].find(b=>+b.dataset.answer!==q.a).click();return}})()""")
        pg.wait_for_timeout(400)
        r = ev("(()=>{const b=document.querySelector('[data-act=questionNext]').getBoundingClientRect();return [b.top,b.bottom,innerHeight]})()")
        check('quiz: «Далі» stays inside the screen after a wrong answer', r[0] >= 0 and r[1] <= r[2], r)
        check('quiz: the right answer is marked by a tick only',
              ev("getComputedStyle(document.querySelector('.choice.reveal'),'::after').content") == '"✓"')
        for _ in range(6):
            ev("document.querySelector('[data-act=questionNext]')?.click()"); pg.wait_for_timeout(100)
            ev("document.querySelector('[data-answer]:not([disabled])')?.click()"); pg.wait_for_timeout(100)
        pg.wait_for_timeout(200)
        over = ev("""(()=>{const a=document.querySelector('.result-ico').getBoundingClientRect(),b=document.querySelector('.result-card h1').getBoundingClientRect();return !(a.bottom<=b.top||b.bottom<=a.top)})()""")
        check('result: the picture does not run under the title', not over)
        # 4. true/false re-queue
        game('tf')
        ev("""(()=>{const D=window.MHP_DATA,t=document.querySelector('.question').innerText;for(const m of D.modules)for(const L of m.levels)for(const q of (L.tf||L.truth||[]))if(t.includes(q.q.uk)){document.querySelector('[data-tf='+(q.a?'false':'true')+']').click();return}})()""")
        pg.wait_for_timeout(200)
        check('true/false: a wrong answer says it comes back', '+1 на повтор' in (ev("document.querySelector('.requeue')?.innerText") or ''))
        # 5. crossword: the active clue sits above the grid
        game('crossword')
        r = ev("[document.querySelector('.clue.sel').getBoundingClientRect().bottom, document.querySelector('.cw-grid').getBoundingClientRect().top]")
        check('crossword: the active clue is above the grid', r[0] <= r[1], r)
        # 6. matching: one card height
        game('matching')
        rows = ev("""(()=>{const L=[...document.querySelectorAll('[data-matchleft]')],R=[...document.querySelectorAll('[data-matchright]')];
          return L.map((l,i)=>{const a=l.getBoundingClientRect(),b=R[i].getBoundingClientRect();return [Math.round(a.top-b.top),Math.round(a.height-b.height)]})})()""")
        check('matching: the two cards of each row line up', all(r == [0, 0] for r in rows), rows)
        area = ev("(()=>{const r=document.querySelector('.match-area').getBoundingClientRect();return [r.height, innerHeight]})()")
        check('matching: the board is compact (fits well inside a 360×640 screen)', area[0] <= 400, area)
        # 7. exam: strip wraps, result shows actions first and folds the review
        nav('home'); ev("document.querySelector('[data-nav=trials]')?.click()"); pg.wait_for_timeout(200)
        ev("document.querySelector('[data-game=exam]')?.click()"); pg.wait_for_timeout(200)
        ev("document.querySelector('#overlay .bigbutton, #overlay [data-act]')?.click()"); pg.wait_for_timeout(200)
        sw = ev("[document.documentElement.scrollWidth, innerWidth, document.querySelector('.exam-nav').scrollWidth, document.querySelector('.exam-nav').clientWidth]")
        check('exam: no sideways scrolling at 360 px', sw[0] <= sw[1] and sw[2] <= sw[3], sw)
        n = ev("document.querySelectorAll('[data-qjump]').length")
        for i in range(n):
            ev(f"document.querySelector('[data-qjump=\"{i}\"]').click()"); pg.wait_for_timeout(60)
            ev("document.querySelector('[data-answer]:not([disabled])')?.click()"); pg.wait_for_timeout(60)
        ev("document.querySelector('[data-act=submitExam]').click()"); pg.wait_for_timeout(200)
        ev("document.querySelector('#overlay [data-act=confirmSubmit], #overlay .bigbutton')?.click()"); pg.wait_for_timeout(300)
        order = ev("""(()=>{const a=document.querySelector('#stage .result-actions'),r=document.querySelector('#stage details.review-fold');if(!a||!r)return null;return [!!(a.compareDocumentPosition(r)&Node.DOCUMENT_POSITION_FOLLOWING), r.open]})()""")
        check('exam result: actions first, answer review folded', order == [True, False], order)
        pg.close()
        # 8. navigation on wide and landscape screens
        for w, h, rail in [(740, 360, True), (915, 412, True), (1024, 768, False), (1280, 800, False)]:
            pg = open_page(b, path, w, h, progress(), errs)
            r = pg.evaluate("(()=>{const n=document.querySelector('#nav').getBoundingClientRect();return [n.width,n.height,innerHeight,document.documentElement.scrollWidth>innerWidth]})()")
            good = (r[0] < 120 and r[1] >= r[2] - 1) if rail else (r[0] > 400 and r[1] < 90)
            check(f'navigation at {w}×{h}: ' + ('side rail' if rail else 'full bottom bar'), good and not r[3], r)
            if w == 740:
                pg.click('#rankBtn'); pg.wait_for_timeout(150)
                check('landscape: rail buttons work', pg.evaluate("document.getElementById('app').dataset.screen") == 'career')
            pg.close()
        # 9. owner's phone photos (07.12.2026): durak table in landscape, chess fits, intro fills a tall screen
        pg = open_page(b, path, 873, 393, progress(), errs)
        pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(200)
        pg.click('[data-act=launchDurak]'); pg.wait_for_timeout(2500)
        fr = pg.frames[-1]
        t = fr.evaluate("(()=>{const r=document.getElementById('tablecore').getBoundingClientRect();return [r.height, innerWidth]})()")
        check('landscape phone: durak table is usable (not a strip) and the game uses the full width', t[0] >= 100 and t[1] >= 800, t)
        pg.close()
        pg = open_page(b, path, 873, 393, progress(), errs)
        pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(200)
        pg.click('[data-act=launchChess]'); pg.wait_for_timeout(2500)
        fr = pg.frames[-1]
        c = fr.evaluate("[document.documentElement.scrollHeight, innerHeight]")
        check('landscape phone: chess board and all buttons fit without scrolling', c[0] <= c[1] + 2, c)
        pg.close()
        pg = open_page(b, path, 393, 873, None, errs)
        r = pg.evaluate("(()=>{const c=document.querySelector('.intro').getBoundingClientRect();return [c.bottom, innerHeight, document.documentElement.scrollHeight]})()")
        check('tall phone: the intro card fills the screen without scrolling', r[0] >= r[1] - 60 and r[2] <= r[1], r)
        pg.close()
        # 10. award banner sits at the top
        pg = open_page(b, path, 360, 640, progress(), errs)
        top = pg.evaluate("(()=>{const d=document.createElement('div');d.className='toast award';d.textContent='x';document.body.append(d);return d.getBoundingClientRect().top})()")
        check('award banner sits at the top of the screen', top < 40, top)
        check('no page errors', not errs, errs[:3])
        b.close()
    print('ALL PASSED' if ok else 'SOME FAILED')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main(sys.argv[1])
