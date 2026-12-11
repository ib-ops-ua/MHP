"""Security audit 11.12.2026 (P1-05): a hostile progress file through the Android import path.

Run: python3 tests/e2e/test_security_import.py <built index.html>

The import arrives exactly as MainActivity sends it after the file picker
(window.WOWHostEvents.dispatch("import", text)). Checked:
  - malformed JSON, a non-object, a file over the size limit and a file without progress fields
    are refused and nothing is written;
  - "__proto__" / "constructor" keys do not pollute Object.prototype;
  - every string in a real profile replaced by HTML/script payloads: after the import is
    confirmed, every tab and the settings are opened and no payload runs, no element from a
    payload appears in the page and there are no page errors;
  - the bridge is only called with the expected methods (no unexpected host call).
"""
import json
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from test_step1_host import FAKE_BRIDGE  # same fake bridge as MainActivity

PAYLOADS = [
    '<img src=x onerror="window.__xss=(window.__xss||0)+1">',
    '"><svg onload="window.__xss=(window.__xss||0)+1">',
    "'><script>window.__xss=(window.__xss||0)+1</script>",
    'javascript:window.__xss=1',
    '</textarea><iframe srcdoc="<script>parent.__xss=1</script>">',
]
failures = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:300] if detail and not cond else ''))
    if not cond:
        failures.append(name)


def poison(v, i=[0]):
    if isinstance(v, str):
        i[0] += 1
        return PAYLOADS[i[0] % len(PAYLOADS)]
    if isinstance(v, dict):
        out = {k: poison(x) for k, x in v.items()}
        # payloads in map keys too: controls, games, exams, best, achievements… (independent audit)
        out[PAYLOADS[i[0] % len(PAYLOADS)]] = True
        i[0] += 1
        return out
    if isinstance(v, list):
        return [poison(x) for x in v]
    return v


def main(path):
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 412, 'height': 915})
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        # every bridge method name the page touches is logged (independent audit 11.12.2026)
        pg.add_init_script(FAKE_BRIDGE % json.dumps('') +
                           "window.__touched = new Set(); window.MHPAndroid = new Proxy(window.MHPAndroid, {get(t, k) { if (typeof k === 'string') window.__touched.add(k); return t[k]; }});" +
                           "if (!sessionStorage.getItem('__k')) { localStorage.clear(); sessionStorage.setItem('__k','1'); }")
        pg.goto('file://' + path)
        pg.wait_for_timeout(500)
        for _ in range(2):
            pg.locator('[data-act="introNext"]').first.click()
        pg.fill('#nick', 'Безпека')
        pg.locator('[data-act="introNext"]').first.click()
        pg.wait_for_timeout(300)
        saved = json.loads(pg.evaluate('window.__store'))
        prof = saved.get('progress', saved) if isinstance(saved.get('progress'), dict) else saved
        prof = {k: v for k, v in prof.items() if k != '_wowProgress'}

        def try_import(text):
            before = pg.evaluate('window.__store')
            pg.evaluate('(t) => window.WOWHostEvents.dispatch("import", t)', text)
            pg.wait_for_timeout(200)
            asked = pg.locator('[data-act="confirmImport"]').count() == 1
            if asked:
                pg.locator('[data-act="cancelModal"]').first.click()
                pg.wait_for_timeout(100)
            return asked, pg.evaluate('window.__store') == before

        for name, text in [
            ('malformed JSON', '{"nick": "x", '),
            ('a JSON array', '[1,2,3]'),
            ('a JSON string', '"hello"'),
            ('an object without progress fields', json.dumps({'a': 1, 'b': 2, 'c': 3})),
            ('a file over the size limit', json.dumps({**prof, 'pad': 'x' * 2_100_000})),
        ]:
            asked, same = try_import(text)
            check(f'refused: {name} (no confirmation, nothing written)', not asked and same)

        proto = dict(prof)
        text = json.dumps(proto)[:-1] + ', "__proto__": {"polluted": 1}, "constructor": {"prototype": {"polluted2": 1}}}'
        pg.evaluate('(t) => window.WOWHostEvents.dispatch("import", t)', text)
        pg.wait_for_timeout(200)
        if pg.locator('[data-act="confirmImport"]').count():
            pg.locator('[data-act="confirmImport"]').click()
            pg.wait_for_timeout(300)
        check('no prototype pollution from "__proto__" / "constructor" keys',
              pg.evaluate('({}).polluted === undefined && ({}).polluted2 === undefined'))

        hostile = poison(prof)
        hostile['xp'] = prof.get('xp', 0)
        pg.evaluate('(t) => window.WOWHostEvents.dispatch("import", t)', json.dumps(hostile))
        pg.wait_for_timeout(300)
        asked = pg.locator('[data-act="confirmImport"]').count() == 1
        if asked:
            pg.locator('[data-act="confirmImport"]').click()
            pg.wait_for_timeout(400)
        stored = pg.evaluate('window.__store') or ''
        check('the hostile profile was accepted and stored (so the screens below really render it)',
              asked and any(x[:12] in stored for x in PAYLOADS), (asked, stored[:200]))
        visited = []
        for tab in pg.evaluate("[...document.querySelectorAll('#nav [data-nav]')].map(b => b.dataset.nav)"):
            pg.locator(f'#nav [data-nav="{tab}"]').first.click()
            pg.wait_for_timeout(250)
            visited.append(tab)
            for sub in pg.evaluate("[...document.querySelectorAll('.ux-tabs button')].map((b, i) => i)"):
                pg.locator('.ux-tabs button').nth(sub).click()
                pg.wait_for_timeout(120)
        if pg.locator('#rankBtn').count():
            pg.locator('#rankBtn').first.click(); pg.wait_for_timeout(200); visited.append('progress')
        check(f'screens opened after the hostile import ({", ".join(visited)})', len(visited) >= 3, visited)
        check('no payload ran', pg.evaluate('window.__xss') is None, pg.evaluate('window.__xss'))
        injected = pg.evaluate("document.querySelectorAll('#app img[src=x], #app svg[onload], #app iframe[srcdoc], #app [onerror], #app [onload]').length")
        check('no element from a payload in the page', injected == 0, injected)
        check('no page errors', not errors, errors[:3])
        touched = set(pg.evaluate('[...window.__touched]'))
        allowed = {'readProgress', 'writeProgress', 'setCanGoBack', 'exportProgress', 'importProgress', 'appVersion', 'appReady', 'openDocument', 'openDocumentAt', 'saveDocument'}
        check('the page touches only the audited bridge methods', touched <= allowed | {'then', 'toJSON'}, touched - allowed)
        b.close()
    print(f'SUMMARY security import: {"FAIL " + str(len(failures)) if failures else "PASS"}')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main(sys.argv[1])
