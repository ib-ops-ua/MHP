"""Full learner journey, in Ukrainian and in English (release check 06.12.2026).

Fresh install → intro → module 1: every theory page → all five trainings solved correctly →
module control passed → daily question → one scenario → encyclopedia search → settings survive a
reload → the encyclopedia is its own tab and the library holds documents only, no games anywhere
(chess and durak removed 11.12.2026) → language switch. Every screen is
checked for page errors and sideways scrolling. Answers are taken from window.MHP_DATA, the same
data the app shows, so the test also proves that each displayed question has exactly one key.
"""
import json, sys
from playwright.sync_api import sync_playwright

ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{str(info)[:300]}]'))
    ok = ok and bool(cond)

SOLVER = r"""
window.__q = (lang) => {
  const D = window.MHP_DATA, all = [];
  for (const m of D.modules) for (const L of m.levels) for (const k of ['quizzes', 'control', 'checkpoint']) all.push(...(L[k] || []));
  for (const l of Object.keys(D.exams)) all.push(...D.exams[l]);
  return all;
};
window.__answer = (lang) => {
  const btns = [...document.querySelectorAll('[data-answer]:not([disabled]), [data-case-answer]:not([disabled])')];
  if (!btns.length) return 'no-buttons';
  const text = document.querySelector('#stage').innerText;
  const idx = b => +(b.dataset.answer ?? b.dataset.caseAnswer);
  const label = b => (b.querySelector('span:last-child') || b).innerText.trim();
  const hits = window.__q(lang).filter(q => q.q && text.includes(q.q[lang]) && btns.every(b => q.o[idx(b)] && label(b) === q.o[idx(b)][lang].trim()));
  const keys = new Set(hits.map(q => q.a));
  if (keys.size !== 1) return 'ambiguous:' + hits.length + ':' + [...keys].join(',');
  const want = [...keys][0];
  const b = btns.find(x => idx(x) === want);
  if (!b) return 'key-not-shown';
  b.click();
  return 'ok';
};
window.__tf = (lang) => {
  const D = window.MHP_DATA, text = document.querySelector('#stage .question')?.innerText.trim();
  for (const m of D.modules) for (const L of m.levels) for (const t of L.tf) if (t.q[lang].trim() === text) {
    document.querySelector(`[data-tf="${t.a}"]`).click(); return 'ok';
  }
  return 'not-found';
};
window.__cross = (lang, mod, level) => {
  const d = window.MHP_DATA.modules[mod].levels[level - 1].crossword[lang];
  let n = 0;
  for (const inp of document.querySelectorAll('[data-cw]')) {
    const [r, c] = inp.dataset.cw.split(/[_,-]/).map(Number);
    const ch = Array.from(d.grid[r])[c];
    if (!ch || ch === '#') continue;
    inp.focus(); inp.value = ch; inp.dispatchEvent(new Event('input', { bubbles: true })); n++;
  }
  return n;
};
window.__hscroll = () => document.documentElement.scrollWidth > innerWidth + 1;
"""

def run(p, path, lang):
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 412, 'height': 860}, has_touch=True)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script("""window.__store=window.name||''; window.MHPAndroid={readProgress(){return window.__store},
      writeProgress(s){window.__store=s;window.name=s;return true}, setCanGoBack(){}, exportProgress(){return true}};""" + SOLVER)
    pg.clock.install(time=1_767_225_600)  # 2026-01-01, seconds
    pg.goto('file://' + path)
    pg.clock.run_for(600)
    T = lambda: pg.clock.run_for(250)
    scr = lambda: pg.evaluate('document.getElementById("app").dataset.screen')
    store = lambda: json.loads(pg.evaluate('window.__store') or '{}')
    hs = []
    def clear():
        for _ in range(4):
            if not pg.evaluate("document.querySelector('#overlay').children.length"): break
            pg.evaluate("(document.querySelector('#overlay [data-act=cancelModal], #overlay [data-act=closeModal], #overlay [data-act=rankOk]') || [...document.querySelectorAll('#overlay button')].pop())?.click()")
            pg.clock.run_for(150)
    def nav(x):
        clear(); pg.click(f'#nav [data-nav={x}]'); pg.clock.run_for(250)
    def look(tag):
        if pg.evaluate('window.__hscroll()'): hs.append(tag)
    # intro (choose the language on the first step when offered)
    if lang == 'en':
        pg.evaluate("document.querySelector('[data-lang=\"en\"]')?.click()"); T()
    for _ in range(2):
        pg.locator('[data-act="introNext"]').first.click(); T()
    pg.fill('#nick', 'Tester'); pg.locator('[data-act="introNext"]').first.click(); T()
    if lang == 'en' and pg.evaluate("document.documentElement.lang") != 'en':
        pg.evaluate("document.querySelector('#langBtn')?.click()"); T()
        pg.evaluate("document.querySelector('[data-lang=\"en\"]')?.click()"); T()
    check(f'[{lang}] interface language', pg.evaluate('document.documentElement.lang') == lang)
    look('home')
    # module 1 theory
    nav('learn'); look('learn')
    pg.locator('[data-module="0"]').first.click(); T(); look('module')
    pg.locator('[data-nav="theory"]').first.click(); T()
    pages = 0
    while scr() == 'theory' and pages < 80:
        pg.clock.run_for(7_000)
        look('theory')
        pg.locator('[data-act="lessonNext"]').first.click(); T(); pages += 1
    check(f'[{lang}] theory read to the end ({pages} pages)', scr() != 'theory', scr())
    # five trainings
    def to_menu():
        pg.evaluate("(document.querySelector('#stage [data-nav=gameMenu]')||document.querySelector('[data-nav=gameMenu]'))?.click()"); T()
        if scr() != 'gameMenu':
            nav('learn'); pg.locator('[data-module="0"]').first.click(); T()
            pg.locator('[data-nav="gameMenu"]').first.click(); T()
    def close_help():
        pg.evaluate("[...document.querySelectorAll('#overlay button')].pop()?.click()"); T()
    to_menu()
    for game in ['quiz', 'tf', 'matching', 'words', 'crossword']:
        pg.locator(f'[data-game="{game}"]').first.click(); T(); close_help(); look(game)
        guard = 0
        if game == 'quiz':
            while scr() == 'play' and guard < 20:
                r = pg.evaluate(f'window.__answer("{lang}")'); T()
                if r != 'ok': check(f'[{lang}] quiz question has one shown key', False, r); break
                pg.locator('[data-act="questionNext"]').first.click(); T(); guard += 1
        elif game == 'tf':
            while scr() == 'play' and guard < 20:
                if pg.locator('[data-tf]:not([disabled])').count():
                    r = pg.evaluate(f'window.__tf("{lang}")'); T()
                    if r != 'ok': check(f'[{lang}] tf statement found', False, r); break
                nx = pg.locator('[data-act="questionNext"], [data-act="tfNext"], [data-act="completeGame"]')
                if nx.count(): nx.first.click(); T()
                guard += 1
        elif game == 'matching':
            while pg.locator('[data-matchleft]:not([disabled])').count() and guard < 10:
                lid = pg.locator('[data-matchleft]:not([disabled])').first.get_attribute('data-matchleft')
                pg.locator(f'[data-matchleft="{lid}"]').click(); T()
                pg.locator(f'[data-matchright="{lid}"]').click(); T(); guard += 1
            pg.locator('[data-act="completeGame"]').first.click(); T()
        elif game == 'words':
            while scr() == 'play' and guard < 12:
                term = pg.evaluate(f"""(() => {{ const D=window.MHP_DATA, hint=document.querySelector('#stage .panel .lead')?.innerText.trim();
                    for (const m of D.modules) for (const L of m.levels) for (const w of L.words) if (w.hint['{lang}'].trim()===hint) return w.term['{lang}'];
                    return null; }})()""")
                if not term: check(f'[{lang}] words: clue found', False); break
                letters = [ch for ch in term.upper() if ch.isalpha()]
                used = set()
                for ch in letters:
                    i = pg.evaluate("""([ch, used]) => { const b=[...document.querySelectorAll('[data-wletter]')].find(x => x.innerText.trim().toUpperCase()===ch && !used.includes(+x.dataset.wletter) && !x.disabled); if(!b) return -1; b.click(); return +b.dataset.wletter; }""", [ch, list(used)])
                    used.add(i); pg.clock.run_for(40)
                T()
                nx = pg.locator('[data-act="wordNext"], [data-act="completeGame"], [data-act="questionNext"]')
                if nx.count(): nx.first.click(); T()
                guard += 1
        elif game == 'crossword':
            n = pg.evaluate(f'window.__cross("{lang}", 0, 1)'); T()
            check(f'[{lang}] crossword cells filled', n > 10, n)
            c = pg.locator('[data-act="completeGame"]')
            if c.count(): c.first.click(); T()
        look(game + '-result')
        check(f'[{lang}] {game}: finished', scr() == 'result', scr())
        to_menu()
    g = store().get('games', {})
    check(f'[{lang}] all five trainings stored as done', all(g.get(f'{k}:1:0') for k in ['quiz', 'tf', 'matching', 'words', 'crossword']), g)
    # control
    pg.locator('[data-act="control"]').first.click(); T(); close_help()
    guard = 0
    while scr() == 'play' and guard < 20:
        r = pg.evaluate(f'window.__answer("{lang}")'); T()
        if r != 'ok': check(f'[{lang}] control question has one shown key', False, r); break
        pg.locator('[data-act="questionNext"]').first.click(); T(); guard += 1
    look('control-result')
    st = store()
    check(f'[{lang}] control of module 1 passed and stored', st.get('controls', {}).get('1-0') is True, st.get('controls'))
    check(f'[{lang}] XP earned', st.get('xp', 0) > 0, st.get('xp'))
    # daily question
    nav('practice'); look('practice')
    pg.locator('[data-nav="daily"]').first.click(); T()
    pg.evaluate("document.querySelector('[data-act=startDaily]')?.click()"); T()
    if scr() == 'play':
        r = pg.evaluate(f'window.__answer("{lang}")'); T()
        check(f'[{lang}] daily question answered', r == 'ok', r)
        pg.evaluate("document.querySelector('[data-act=questionNext]')?.click()"); T()
    look('daily')
    # scenario
    nav('practice')
    pg.locator('[data-act="caseList"]').first.click(); T(); look('cases')
    pg.locator('[data-case-start]').first.click(); T()
    r = pg.evaluate(f'window.__answer("{lang}")'); T()
    check(f'[{lang}] scenario answered from the course data', r == 'ok', r)
    look('case')
    # encyclopedia
    nav('glossary'); T()
    pg.fill('#glossSearch', 'perfidy' if lang == 'en' else 'віроломство'); T()
    check(f'[{lang}] encyclopedia search', pg.locator('.ux-list .panel').count() >= 1)
    look('glossary')
    # settings survive a reload
    pg.evaluate("document.querySelector('[data-nav=settings]')?.click()"); T()
    pg.evaluate("document.querySelector('[data-setting=contrast]')?.click()"); T(); look('settings')
    pg.reload(); pg.clock.run_for(600)
    check(f'[{lang}] high contrast kept after reload', pg.evaluate("document.querySelector('.shell').classList.contains('contrast')"))
    check(f'[{lang}] language kept after reload', pg.evaluate('document.documentElement.lang') == lang)
    check(f'[{lang}] progress kept after reload', store().get('controls', {}).get('1-0') is True)
    pg.evaluate("document.querySelector('[data-nav=settings]')?.click()"); T()
    pg.evaluate("document.querySelector('[data-setting=contrast]')?.click()"); T()
    # the encyclopedia is a tab of its own; the library lists documents only; no games anywhere
    tabs = pg.evaluate("[...document.querySelectorAll('#nav [data-nav]')].map(b => b.dataset.nav)")
    check(f'[{lang}] five tabs: home, learn, practice, library, encyclopedia', tabs == ['home', 'learn', 'practice', 'library', 'glossary'], tabs)
    nav('library'); look('library')
    check(f'[{lang}] the library has no encyclopedia row (documents only)', pg.locator('#stage [data-nav="glossary"]').count() == 0)
    pg.fill('#libSearch', 'perfidy' if lang == 'en' else 'віроломств'); pg.clock.run_for(1500)
    to_enc = pg.locator('[data-act="libToEnc"]')
    check(f'[{lang}] library search points to the encyclopedia', to_enc.count() >= 1, to_enc.count())
    if to_enc.count():
        to_enc.first.click(); T()
        check(f'[{lang}] … and opens it with the same word and results', scr() == 'glossary' and pg.locator('#stage .ux-list .panel').count() > 0, (scr(), pg.input_value('#glossSearch')))
    nav('home'); look('home')
    text = pg.evaluate("document.body.innerText")
    check(f'[{lang}] no chess or durak anywhere in the interface', not any(w in text for w in ('Шахи', 'дурень', 'Chess', 'Durak')), text[:200])
    check(f'[{lang}] no game frames in the page', pg.locator('iframe').count() == 0)
    st = store()
    check(f'[{lang}] no game statistics or game awards in the stored profile', not any(k in st for k in ('wowMatchReservationsV1', 'wowPackedMatchesV1', 'wowGameAwardsV1')), [k for k in st if 'Match' in k or 'Game' in k])
    check(f'[{lang}] no page errors', not errs, errs)
    check(f'[{lang}] no sideways scroll on any visited screen', not hs, hs)
    b.close()

def audit(p, path):
    """Every tab and key sub-page at phone, small phone, landscape and desktop sizes."""
    b = p.chromium.launch()
    prog = {'nick': 'Audit', 'level': 1, 'lang': 'uk', 'xp': 120, 'visits': 3, 'controls': {'1-0': True},
            '_wowProgress': {'revision': 3, 'resetRevision': 0}}
    for lang in ['uk', 'en']:
        prog['lang'] = lang
        for w, h in [(320, 568), (360, 640), (412, 860), (780, 390), (1280, 800)]:
            pg = b.new_page(viewport={'width': w, 'height': h})
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.add_init_script("window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};" % json.dumps(json.dumps(prog)) + SOLVER)
            pg.goto('file://' + path); pg.wait_for_timeout(400)
            bad = []
            for nav, sub in [('home', None), ('learn', '[data-module="0"]'), ('glossary', None), ('library', None), ('practice', '[data-act="caseList"]'),
                             ('practice', '[data-nav="gameMenu"]'), ('home', '#rankBtn'), ('home', '[data-ux-section="awards"]'),
                             ('home', '[data-nav="settings"]'), ('home', '[data-nav="trials"]')]:
                pg.evaluate(f"document.querySelector('#nav [data-nav={nav}]')?.click()"); pg.wait_for_timeout(120)
                if pg.evaluate('window.__hscroll()'): bad.append(nav)
                if sub:
                    pg.evaluate(f"document.querySelector('{sub}')?.click()"); pg.wait_for_timeout(120)
                    if pg.evaluate('window.__hscroll()'): bad.append(sub)
            check(f'audit {lang} {w}×{h}: no sideways scroll, no errors', not bad and not errs, (bad, errs))
            pg.close()
    b.close()

if __name__ == '__main__':
    path = sys.argv[1]
    with sync_playwright() as p:
        for lang in ['uk', 'en']:
            run(p, path, lang)
        audit(p, path)
    print('ALL PASSED' if ok else 'SOME FAILED')
    sys.exit(0 if ok else 1)
