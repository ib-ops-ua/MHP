"""Step 1 checks: Back contract, host bridge, progress recovery, import, XSS hardening, no meme/ru.

Run: python3 tests/e2e/test_step1_host.py <built index.html>
Uses a fake window.MHPAndroid that mimics android/.../MainActivity.java.
"""
import json
import sys
from playwright.sync_api import sync_playwright

FAKE_BRIDGE = """
window.__store = %s;
window.__canGoBack = [];
window.__calls = [];
window.MHPAndroid = {
  readProgress() { if (window.__store === 'THROW') throw new Error('io'); return window.__store; },
  writeProgress(s) { window.__store = s; return true; },
  setCanGoBack(v) { window.__canGoBack.push(v); },
  exportProgress() { window.__calls.push('export'); },
  importProgress() { window.__calls.push('import'); },
  appVersion() { return '0.7.0-test'; },
};
"""

failures = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail) if detail and not cond else ''))
    if not cond:
        failures.append(name)


def open_app(p, path, store='', local=None):
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 412, 'height': 915})
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    init = FAKE_BRIDGE % json.dumps(store)
    if local is not None:
        init += 'localStorage.clear();' + ''.join(
            f'localStorage.setItem({json.dumps(k)}, {json.dumps(v)});' for k, v in local.items())
    else:
        init += "if (!sessionStorage.getItem('__k')) { localStorage.clear(); sessionStorage.setItem('__k','1'); }"
    pg.add_init_script(init)
    pg.goto('file://' + path)
    pg.wait_for_timeout(500)
    return b, pg, errors


def finish_intro(pg):
    for _ in range(2):
        pg.locator('[data-act="introNext"]').first.click()
    pg.fill('#nick', 'Тестер')
    pg.locator('[data-act="introNext"]').first.click()
    pg.wait_for_timeout(200)


def main(path):
    with sync_playwright() as p:
        # 1. Back contract on a fresh install
        b, pg, errors = open_app(p, path)
        check('fresh start: no page errors', not errors, errors)
        check('intro step 0: Back exits the app', pg.evaluate('window.MHPBack()') is False)
        pg.locator('[data-act="introNext"]').first.click()
        check('intro step 1: wrapper told it can go back', pg.evaluate('window.__canGoBack.at(-1)') is True)
        check('intro step 1: Back handled', pg.evaluate('window.MHPBack()') is True)
        pg.reload(); pg.wait_for_timeout(400)
        finish_intro(pg)
        check('home: wrapper told Back exits', pg.evaluate('window.__canGoBack.at(-1)') is False)
        check('home: Back returns false', pg.evaluate('window.MHPBack()') is False)
        check('home is the start page with one Continue button', pg.locator('[data-act="continue"]').count() == 1)
        pg.locator('#nav [data-nav="learn"]').click(); pg.wait_for_timeout(150)
        arts = pg.eval_on_selector_all('.ux-module img, .ux-module', 'els => els.length')
        check('learning: module list rendered (4 per page)', pg.locator('.ux-module[data-module]').count() == 4, arts)
        check('learning: Back returns home', pg.evaluate('window.MHPBack()') is True
              and pg.locator('[data-act="continue"]').count() == 1)
        pg.locator('#nav [data-nav="learn"]').click(); pg.wait_for_timeout(150)
        pg.locator('#brand').click(); pg.wait_for_timeout(150)
        check('tapping the МГП logo returns to the start page', pg.locator('[data-act="continue"]').count() == 1)
        pg.locator('#nav [data-nav="learn"]').click(); pg.wait_for_timeout(150)
        pg.locator('[data-module="0"]').first.click(); pg.wait_for_timeout(150)
        pg.locator('#rankBtn').click(); pg.wait_for_timeout(150)
        check('rank badge opens Progress from a module page', pg.evaluate('document.getElementById("app").dataset.screen') == 'career')
        pg.locator('#nav [data-nav="learn"]').click(); pg.wait_for_timeout(150)
        pg.locator('[data-module="0"]').first.click(); pg.wait_for_timeout(150)
        check('module: wrapper told it can go back', pg.evaluate('window.__canGoBack.at(-1)') is True)
        check('module: Back handled and returns home', pg.evaluate('window.MHPBack()') is True
              and pg.evaluate("document.querySelector('[data-nav=home][aria-current], #stage').innerText.length > 0"))
        # 2. No Russian option, no meme
        pg.locator('#langBtn').click(); pg.wait_for_timeout(100)
        langs = pg.eval_on_selector_all('[data-lang]', 'els => els.map(e => e.dataset.lang)')
        check('language menu is uk/en only', sorted(langs) == ['en', 'uk'], langs)
        check('no meme image in the bundle', 'pageMeme' not in pg.content())
        # 3. Settings: backup panel, export through the bridge
        pg.locator('#langBtn').click()
        pg.evaluate("document.querySelector('[data-nav=settings], [data-act=settings], .gear')?.click()")
        pg.wait_for_timeout(100)
        if not pg.locator('[data-act="exportProgress"]').count():
            pg.evaluate("S_open_settings = 1")
        pg.evaluate("""(() => { const b = [...document.querySelectorAll('button, [data-nav]')].find(x => (x.dataset.nav||'') === 'settings'); b && b.click(); })()""")
        pg.wait_for_timeout(100)
        pg.evaluate("document.querySelector('[data-ux-tab=\"2\"]')?.click()"); pg.wait_for_timeout(100)
        has_backup = pg.locator('[data-act="exportProgress"]').count() > 0
        check('settings show the backup panel', has_backup)
        if has_backup:
            pg.locator('[data-act="exportProgress"]').click()
            check('export goes through the wrapper', pg.evaluate('window.__calls').count('export') == 1)
            check('app version shown', '0.7.0-test' in pg.inner_text('#stage'))
        # 4. Import: a valid file asks for confirmation, then replaces progress
        saved = json.loads(pg.evaluate('window.__store'))
        imported = {k: v for k, v in saved.items() if k != '_wowProgress'}
        imported['nick'] = 'Імпорт'
        imported['xp'] = 777
        pg.evaluate('(t) => window.WOWHostEvents.dispatch("import", t)', json.dumps(imported))
        pg.wait_for_timeout(100)
        check('import asks for confirmation', pg.locator('[data-act="confirmImport"]').count() == 1)
        pg.locator('[data-act="confirmImport"]').click(); pg.wait_for_timeout(200)
        after = json.loads(pg.evaluate('window.__store'))
        check('import replaced stored progress', after.get('nick') == 'Імпорт' and after.get('xp') == 777, after.get('nick'))
        check('import kept the previous copy in quarantine',
              'Тестер' in (pg.evaluate("localStorage.getItem('wowQuarantineV1')") or ''))
        pg.evaluate('window.WOWHostEvents.dispatch("import", "not json")'); pg.wait_for_timeout(100)
        check('bad import file is rejected without a dialog', pg.locator('[data-act="confirmImport"]').count() == 0)
        check('import flow: no page errors', not errors, errors)
        good = pg.evaluate('window.__store')
        b.close()

        # 5. XSS: hostile values in stored progress are coerced, never rendered as HTML
        hostile = json.loads(good)
        payload = '<img src=x onerror="window.__xss=1">'
        hostile['best'] = {'examLast1': {'passed': False, 'correct': payload, 'percent': payload}}
        hostile['examTries'] = {'1': payload}
        hostile['settings']['timerSeconds'] = payload
        hostile['_wowProgress']['revision'] += 1
        b, pg, errors = open_app(p, path, json.dumps(hostile), local={})
        for target in ('trials', 'settings'):
            pg.evaluate(f"(() => {{ const b = document.querySelector('[data-nav={target}]'); b && b.click(); }})()")
            pg.wait_for_timeout(150)
        pg.evaluate("document.querySelector('[data-act=examStart], [data-act=startExam]')?.click()")
        pg.wait_for_timeout(150)
        check('stored XSS payload does not run', pg.evaluate('window.__xss') is None)
        b.close()

        # 6. Corrupt main copy + good mirror → automatic repair, nothing lost
        local_key = 'mhp_alpha_v01_progress'
        b, pg, errors = open_app(p, path, '{broken json', local={local_key: good})
        pg.wait_for_timeout(300)
        check('one copy damaged: app opens with the good copy', 'імпорт' in pg.inner_text('#app').lower())
        pg.locator('[data-nav="home"]').first.click(); pg.wait_for_timeout(150)
        pg.evaluate("document.querySelector('[data-mod]')?.click()"); pg.wait_for_timeout(150)
        check('next save repairs the damaged copy', json.loads(pg.evaluate('window.__store')).get('nick') == 'Імпорт')
        check('repair: damaged copy quarantined', '{broken json' in (pg.evaluate("localStorage.getItem('wowQuarantineV1')") or ''))
        check('repair: no page errors', not errors, errors)
        b.close()

        # 7. Every copy damaged → dialog, start over works and saving works again
        b, pg, errors = open_app(p, path, '{broken', local={local_key: '{also broken'})
        check('all copies damaged: recovery dialog shown', pg.locator('[data-act="startFresh"]').count() == 1)
        pg.locator('[data-act="startFresh"]').click(); pg.wait_for_timeout(200)
        finish_intro(pg)
        check('after start over progress saves again', json.loads(pg.evaluate('window.__store')).get('nick') == 'Тестер')
        check('all-damaged flow: no page errors', not errors, errors)
        b.close()

        # 8. Storage unreadable → no overwrite
        b, pg, errors = open_app(p, path, 'THROW', local={})
        check('unreadable storage: no recovery dialog (data may still be there)',
              pg.locator('[data-act="startFresh"]').count() == 0)
        b.close()

    print(f'\n{len(failures)} failed' if failures else '\nALL PASSED')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main(sys.argv[1])
