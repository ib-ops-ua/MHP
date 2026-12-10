"""Teacher mode: 10 s tap window, code in both scripts, everything revealed, progress untouched.

Run: python3 tests/e2e/test_teacher.py <built index.html>
"""
import json
import sys
from playwright.sync_api import sync_playwright

failures = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond or not detail else ' — ' + str(detail)))
    if not cond:
        failures.append(name)


def main(path):
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 412, 'height': 915})
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.clock.install()
        pg.add_init_script("""window.__store=''; window.MHPAndroid={readProgress(){return window.__store},
          writeProgress(s){window.__store=s;return true}, setCanGoBack(){}};""")
        pg.goto('file://' + path)
        pg.clock.run_for(500)
        for _ in range(2):
            pg.locator('[data-act="introNext"]').first.click()
        pg.fill('#nick', 'Курсант')
        pg.locator('[data-act="introNext"]').first.click()
        pg.clock.run_for(300)
        before = pg.evaluate('window.__store')

        tap = lambda: pg.locator('#rankBtn').click()
        # 4 taps, wait more than 10 s, 1 tap → no prompt
        for _ in range(4):
            tap(); pg.clock.run_for(300)
        pg.clock.run_for(10_500)
        tap(); pg.clock.run_for(100)
        check('4 taps + 10 s pause + 1 tap: no code prompt', pg.locator('#teacherField').count() == 0)
        # taps 2.6 s apart: the 5th lands after 10.4 s, so the window has already expired
        pg.clock.run_for(11_000)
        for _ in range(6):
            tap(); pg.clock.run_for(2_600)
        check('slow taps (5th after 10.4 s): no code prompt', pg.locator('#teacherField').count() == 0)
        pg.clock.run_for(11_000)
        # 5 quick taps → prompt
        for _ in range(5):
            tap(); pg.clock.run_for(200)
        check('5 taps within 10 s: code prompt opens', pg.locator('#teacherField').count() == 1)
        pg.fill('#teacherField', 'wrong')
        pg.locator('[data-act="activateTeacher"]').click()
        check('wrong code refused', pg.evaluate('document.querySelector("#teacherField") !== null'))
        pg.fill('#teacherField', ' іск8102 ')  # Cyrillic, lower case, spaces
        pg.press('#teacherField', 'Enter')
        pg.clock.run_for(200)
        check('Cyrillic lower-case code + Enter opens teacher mode', 'Майор' in pg.get_attribute('#rankBtn', 'aria-label'))
        txt = pg.inner_text('#app')
        check('all 24 awards shown', '24/24' in txt, txt[:300])
        # Exam: answers revealed
        pg.evaluate("document.querySelector('#nav [data-nav=home]')?.click()"); pg.clock.run_for(100); pg.evaluate("document.querySelector('[data-nav=trials]')?.click()"); pg.clock.run_for(200)
        pg.locator('[data-game="exam"]').first.click(); pg.clock.run_for(200)
        check('exam: correct answer highlighted', pg.locator('.choice.good.reveal').count() == 1)
        check('exam: answer explanation shown', pg.locator('.wow-demo-answer').count() == 1)
        pg.screenshot(path='/tmp/claude-0/-home-claude/e85a86b7-f687-5cfc-8a0a-cab8f67b3cfe/scratchpad/teacher-exam.png')
        # The rank badge leads to Progress from anywhere; inside a test it asks first
        tap(); pg.clock.run_for(100)
        check('rank badge during a test asks before leaving', pg.locator('[data-act="confirmExit"]').count() == 1)
        pg.locator('[data-act="confirmExit"]').first.click(); pg.clock.run_for(200)
        check('confirming leaves the test for Progress', pg.evaluate('document.getElementById("app").dataset.screen') == 'career')
        pg.evaluate("document.querySelector('#nav [data-nav=practice]')?.click()"); pg.clock.run_for(200)
        # Re-entry is impossible while in teacher mode
        for _ in range(5):
            tap(); pg.clock.run_for(100)
        check('rank badge opens Progress from another tab', pg.evaluate('document.getElementById("app").dataset.screen') == 'career')
        check('no second code prompt inside teacher mode', pg.locator('#teacherField').count() == 0)
        check('learner storage untouched during teacher mode', pg.evaluate('window.__store') == before)
        # Leave teacher mode
        pg.evaluate("document.querySelector('#rankBtn')?.click()"); pg.clock.run_for(200)
        pg.evaluate("document.querySelector('[data-ux-section=\"details\"]')?.click()"); pg.clock.run_for(200)
        pg.locator('[data-act="teacherOff"]').first.click(); pg.clock.run_for(200)
        check('teacher mode off: rank back to the learner', 'Майор' not in pg.get_attribute('#rankBtn', 'aria-label'))
        check('learner progress identical after exit', pg.evaluate('window.__store') == before)
        txt = pg.inner_text('#app')
        check('learner awards back to normal', '24/24' not in txt)
        # A save after exit still works (writer re-bound to the learner profile)
        pg.locator('#nav [data-nav="learn"]').first.click(); pg.clock.run_for(200)
        pg.evaluate("document.querySelector('[data-module]')?.click()"); pg.clock.run_for(200)
        after = json.loads(pg.evaluate('window.__store'))
        check('saving works after exit', after.get('nick') == 'Курсант')
        check('no page errors', not errors, errors)
        b.close()
    print(f'\n{len(failures)} failed' if failures else '\nALL PASSED')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main(sys.argv[1])
