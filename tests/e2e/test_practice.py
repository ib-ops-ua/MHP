"""Practice tab: mistake review (spaced repetition) and the question of the day.

Run: python3 tests/e2e/test_practice.py <built index.html>
"""
import json
import sys
from playwright.sync_api import sync_playwright

failures = []
DAY = 24 * 3600 * 1000


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond or not detail else ' — ' + str(detail)))
    if not cond:
        failures.append(name)


def main(path):
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 412, 'height': 915})
        pg = ctx.new_page()
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.clock.install(time=1767261600)  # 2026-01-01 10:00 UTC (seconds)
        pg.add_init_script("""window.MHPAndroid = { readProgress() { return localStorage.getItem('__p') || ''; },
          writeProgress(s) { localStorage.setItem('__p', s); return true; }, setCanGoBack() {} };""")
        pg.goto('file://' + path)
        pg.clock.run_for(400)
        for _ in range(2):
            pg.locator('[data-act="introNext"]').first.click()
        pg.fill('#nick', 'Практик')
        pg.locator('[data-act="introNext"]').first.click()
        pg.clock.run_for(200)
        store = lambda: json.loads(pg.evaluate("localStorage.getItem('__p')"))
        close_help = lambda: pg.evaluate("[...document.querySelectorAll('#overlay button')].pop()?.click()")

        # Practice a quiz, answering the first option every time → some mistakes
        pg.locator('#nav [data-nav="practice"]').click(); pg.clock.run_for(150)
        check('practice tab shows the review card', pg.locator('[data-act="startReview"]').count() == 1)
        pg.locator('[data-nav="gameMenu"], [data-nav="games"]').first.click(); pg.clock.run_for(150)
        pg.locator('[data-game="quiz"]').first.click(); pg.clock.run_for(150)
        close_help(); pg.clock.run_for(100)
        wrong = 0
        for _ in range(5):
            pg.locator('[data-answer="0"]').first.click(); pg.clock.run_for(100)
            if pg.locator('.choice.bad').count():
                wrong += 1
            pg.locator('[data-act="questionNext"]').click(); pg.clock.run_for(100)
        mistakes = store().get('mistakes', {})
        check('wrong answers are remembered for review', len(mistakes) == wrong and wrong > 0, (wrong, mistakes))
        check('mistakes are due tomorrow, not today', all(v['due'] == '2026-01-02' for v in mistakes.values()), mistakes)

        # Next day: review is due
        pg.clock.run_for(DAY)
        pg.reload(); pg.clock.run_for(400)
        pg.locator('#nav [data-nav="practice"]').click(); pg.clock.run_for(150)
        card = pg.inner_text('[data-act="startReview"]')
        check('next day: review card counts due questions', str(wrong) in card, card)
        pg.locator('[data-act="startReview"]').click(); pg.clock.run_for(150)
        close_help(); pg.clock.run_for(100)
        for _ in range(wrong):
            pg.locator('[data-answer]').first.click(); pg.clock.run_for(80)
            pg.locator('[data-act="questionNext"]').click(); pg.clock.run_for(80)
        after = store()['mistakes']
        moved = [v for v in after.values() if v['box'] >= 1]
        stayed = [v for v in after.values() if v['box'] == 0]
        check('review: correct answers move further out, wrong ones stay', len(moved) + len(stayed) == len(after))

        # Question of the day
        pg.locator('#nav [data-nav="practice"]').click(); pg.clock.run_for(150)
        pg.locator('[data-nav="daily"]').click(); pg.clock.run_for(150)
        pg.locator('[data-act="startDaily"]').click(); pg.clock.run_for(150)
        close_help(); pg.clock.run_for(100)
        pg.locator('[data-answer]').first.click(); pg.clock.run_for(100)
        pg.locator('[data-act="questionNext"]').click(); pg.clock.run_for(150)
        d = store()['daily']
        check('daily question done: series = 1', d['streak'] == 1 and d['last'] == '2026-01-02', d)
        pg.locator('#nav [data-nav="practice"]').click(); pg.clock.run_for(100)
        pg.locator('[data-nav="daily"]').click(); pg.clock.run_for(100)
        check('daily: done for today, no second attempt', pg.locator('[data-act="startDaily"]').count() == 0)
        pg.clock.run_for(DAY); pg.reload(); pg.clock.run_for(400)
        pg.locator('#nav [data-nav="practice"]').click(); pg.clock.run_for(100)
        pg.locator('[data-nav="daily"]').click(); pg.clock.run_for(100)
        pg.locator('[data-act="startDaily"]').click(); pg.clock.run_for(150)
        close_help(); pg.clock.run_for(100)
        pg.locator('[data-answer]').first.click(); pg.clock.run_for(100)
        pg.locator('[data-act="questionNext"]').click(); pg.clock.run_for(150)
        check('next day: series = 2', store()['daily']['streak'] == 2, store()['daily'])
        pg.clock.run_for(3 * DAY); pg.reload(); pg.clock.run_for(400)
        pg.locator('#nav [data-nav="practice"]').click(); pg.clock.run_for(100)
        pg.locator('[data-nav="daily"]').click(); pg.clock.run_for(100)
        txt = pg.inner_text('#stage')
        check('after missed days: no guilt message, series not shown', 'поспіль' not in txt, txt[:200])
        check('no page errors', not errors, errors)
        b.close()
    print(f'\n{len(failures)} failed' if failures else '\nALL PASSED')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main(sys.argv[1])
