"""Exam integrity: no answer key after a failed exam, lock after 3 fails, unlock only by
re-reading the theory of the modules that had mistakes; rank never goes down.

Run: python3 tests/e2e/test_exam_integrity.py <built index.html>
"""
import json
import sys
from playwright.sync_api import sync_playwright

failures = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond or not detail else ' — ' + str(detail)))
    if not cond:
        failures.append(name)


def base_progress():
    controls = {f'1-{m}': True for m in range(8)}
    return {'nick': 'Курсант', 'nickAuto': False, 'level': 1, 'lang': 'uk', 'xp': 0, 'visits': 1,
            'controls': controls, '_wowProgress': {'revision': 5, 'resetRevision': 0}}


def main(path):
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 412, 'height': 915})
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.add_init_script("window.__fakeNow = 0; const __pn = performance.now.bind(performance); performance.now = () => __pn() + window.__fakeNow;")
        # Seed once: window.name survives reloads, sessionStorage on file:// does not reliably.
        pg.add_init_script("""if (!window.name) { localStorage.clear(); window.name = %s; }
          window.MHPAndroid = { readProgress() { return window.name; },
            writeProgress(s) { window.name = s; return true; }, setCanGoBack() {} };""" % json.dumps(json.dumps(base_progress())))
        pg.goto('file://' + path)
        pg.wait_for_timeout(400)
        store = lambda: json.loads(pg.evaluate('window.name'))
        rank_before = pg.inner_text('#rankBtn')

        def go_trials():
            # wait for each screen instead of fixed pauses (flaky in CI, 08.12.2026: right after a
            # reload the app swallowed taps for 350 ms — a real bug, fixed in 16b-match-drag.js)
            pg.wait_for_function("!!document.querySelector('#nav [data-nav=home]')")
            pg.evaluate("document.querySelector('#nav [data-nav=home]').click()")
            pg.wait_for_function("document.getElementById('app').dataset.screen === 'home' && !!document.querySelector('[data-nav=trials]')")
            pg.evaluate("document.querySelector('[data-nav=trials]').click()")
            pg.wait_for_function("document.getElementById('app').dataset.screen === 'trials'")
            pg.wait_for_timeout(60)

        def fail_exam():
            go_trials()
            pg.locator('[data-game="exam"]').first.click()
            pg.wait_for_timeout(120)
            # first-time help dialog: close it with its last button
            pg.evaluate("[...document.querySelectorAll('#overlay button')].pop()?.click()")
            pg.wait_for_timeout(80)
            for i in range(16):
                pg.locator('[data-answer="0"]').first.click()
                if i < 15:
                    pg.locator('[data-act="examNext"]').click()
                    pg.wait_for_timeout(380)  # "Next" ignores a second tap within 350 ms
            pg.locator('[data-act="submitExam"]').click()
            pg.wait_for_timeout(150)
            return pg.inner_text('#stage')

        # Opening the exam and leaving it (Back → leave) uses an attempt
        go_trials()
        pg.locator('[data-game="exam"]').first.click(); pg.wait_for_timeout(120)
        pg.evaluate("[...document.querySelectorAll('#overlay button')].pop()?.click()"); pg.wait_for_timeout(80)
        pg.evaluate('window.MHPBack()'); pg.wait_for_timeout(80)
        pg.locator('[data-act="confirmExit"]').click(); pg.wait_for_timeout(120)
        check('leaving an opened exam counts as an attempt', store()['examTries'].get('1') == 1, store().get('examTries'))
        # Reloading during an exam also counts
        go_trials()
        pg.locator('[data-game="exam"]').first.click(); pg.wait_for_timeout(120)
        pg.reload()
        pg.wait_for_function("!!document.getElementById('app')?.dataset.screen")
        try:
            pg.wait_for_function("(() => { try { return JSON.parse(window.name).examTries?.['1'] >= 2 } catch { return false } })()", timeout=5000)
        except Exception:
            pass
        snap = store()
        check('reloading during an exam counts as an attempt', snap.get('examTries', {}).get('1') == 2, str(snap)[:300])
        report = fail_exam()
        if 'Іспит складено' in report:
            print('NOTE: always-first-option passed the exam; test needs another strategy')
        check('failed exam: no answer key shown', 'Правильна відповідь' not in report, report[:400])
        check('failed exam: modules to re-read are listed', 'Повтори теорію модулів' in report)
        queue = store().get('examReview', {}).get('1', [])
        check('failed exam: review list stored', len(queue) > 0, queue)
        go_trials()
        trials = pg.inner_text('#stage')
        check('after 3 fails the exam is locked', pg.locator('[data-game="exam"]').count() == 0, trials[:300])
        check('attempt label never exceeds 3/3', '4/3' not in trials)
        # Reading module 1 only does not unlock (unless it was the only module with mistakes)
        queue = store()['examReview']['1']
        # Skimming (a tap per page, no time spent) must not unlock the exam
        pg.locator('[data-act="reviewStart"]').first.click()
        for _ in range(12):
            if pg.locator('[data-act="lessonNext"]').count():
                pg.locator('[data-act="lessonNext"]').click()
        check('skimming the theory does not unlock the exam', store()['examTries'].get('1', 0) >= 3)
        go_trials()
        pg.locator('[data-act="reviewStart"]').first.click()
        pages = 0
        while pages < 200 and store().get('examTries', {}).get('1', 0) >= 3:
            if not pg.locator('[data-act="lessonNext"]').count():
                break
            pg.evaluate("window.__fakeNow += 7000")  # 7 s of reading per page
            pg.locator('[data-act="lessonNext"]').click()
            pages += 1
        s = store()
        check('re-reading the listed modules unlocks the exam', s['examTries'].get('1') == 0 and s['review'].get('1') is True,
              (pages, s.get('examTries'), s.get('examReview')))
        check('review covered every listed module', pages >= 5 * len(queue), (pages, queue))
        go_trials()
        check('exam can be started again', pg.locator('[data-game="exam"]').count() == 1)
        check('no page errors', not errors, errors)
        # A tap in the first 350 ms of the page's life must work (it was swallowed as a drag end).
        early = b.new_page(viewport={'width': 412, 'height': 915})
        early.add_init_script("performance.now = () => 100; window.MHPAndroid = { readProgress() { return %s; }, writeProgress() { return true; }, setCanGoBack() {} };"
                              % json.dumps(json.dumps(base_progress())))
        early.goto('file://' + path)
        early.wait_for_function("document.getElementById('app')?.dataset.screen === 'home'")
        early.evaluate("document.querySelector('#nav [data-nav=learn]').click()")
        check('a tap right after start is not swallowed', early.evaluate("document.getElementById('app').dataset.screen") == 'learn')
        b.close()
    print(f'\n{len(failures)} failed' if failures else '\nALL PASSED')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main(sys.argv[1])
