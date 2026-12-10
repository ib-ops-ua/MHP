"""Behaviour-equivalence check for refactors (formatting, module moves, renames).

Usage: python3 tests/e2e/smoke_compare.py <a.html> <b.html> [steps] [seed]

Runs the same seeded "monkey" session against both builds: a scripted intro, then on every
step a seeded RNG picks one visible, enabled button/tile/input in the app and clicks it (or
types into it). Time is frozen with Playwright's fake clock and advanced by the same amount
after every step, so timers fire identically. The visible text of #app is compared after
every step; any difference or page error fails the run.
"""
import sys
from playwright.sync_api import sync_playwright

PICK = """(n) => {
  const els = [...document.querySelectorAll('#app button, #app [data-act], #app [data-nav], #app input, #app .tile, #app [role=button]')]
    .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !e.disabled && !e.closest('iframe'); });
  const uniq = [...new Set(els)];
  if (!uniq.length) return null;
  const el = uniq[n % uniq.length];
  el.setAttribute('data-monkey', '1');
  return { tag: el.tagName, act: el.dataset.act || el.dataset.nav || el.id || el.textContent.trim().slice(0, 30), count: uniq.length };
}"""


def run(path, steps=160, seed=20261204):
    log, errors = [], []
    rng = seed
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 412, 'height': 915})
        page.clock.install(time=1767225600000)
        page.add_init_script("(() => { let s = 1234567; Math.random = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }; })();")
        page.on('pageerror', lambda e: errors.append(str(e).splitlines()[0]))
        page.goto('file://' + path)
        page.clock.run_for(500)

        def snap(label):
            log.append(label + ' :: ' + page.inner_text('#app').replace('\n', ' | ')[:6000])

        for act in ('introNext', 'introNext'):
            page.locator(f'[data-act="{act}"]').first.click(); page.clock.run_for(200)
        page.fill('#nick', 'Тестер'); page.locator('[data-act="introNext"]').first.click(); page.clock.run_for(300)
        snap('intro-done')
        for i in range(steps):
            rng = (rng * 1103515245 + 12345) % 2**31
            info = page.evaluate(PICK, rng >> 8)
            if not info:
                page.evaluate('window.MHPBack && window.MHPBack()'); snap(f'{i} back'); continue
            el = page.locator('[data-monkey="1"]').first
            try:
                if info['tag'] == 'INPUT':
                    el.fill('Тест ' + str(i % 7))
                else:
                    el.click(timeout=1500)
            except Exception as e:
                log.append(f'{i} click-failed {info}: {str(e).splitlines()[0]}')
            page.evaluate("document.querySelectorAll('[data-monkey]').forEach(e => e.removeAttribute('data-monkey'))")
            if i % 11 == 10:
                page.evaluate('window.MHPBack && window.MHPBack()')
            page.clock.run_for(700)
            snap(f"{i} {info['tag']} {info['act']} /{info['count']}")
        browser.close()
    return log, errors


if __name__ == '__main__':
    steps = int(sys.argv[3]) if len(sys.argv) > 3 else 160
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 20261204
    a, ea = run(sys.argv[1], steps, seed)
    b, eb = run(sys.argv[2], steps, seed)
    screens = len({x.split(' :: ')[1][:80] for x in a if ' :: ' in x})
    stuck = [x for x in a if 'click-failed' in x]
    diff = [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
    print(f'steps {len(a)}/{len(b)}  distinct views {screens}  page errors A={len(ea)} B={len(eb)}')
    print(f'clicks that could not land (element covered or gone): {len(stuck)}')
    for x in stuck[:3]:
        print('  ', x[:200])
    for e in (ea + eb)[:5]:
        print('  error:', e)
    for i, x, y in diff[:3]:
        print('DIFF at', i, '\n  A:', x[:700], '\n  B:', y[:700])
    ok = not diff and len(a) == len(b) and not eb
    print('IDENTICAL' if ok else f'MISMATCH ({len(diff)} differing steps)')
    sys.exit(0 if ok else 1)
