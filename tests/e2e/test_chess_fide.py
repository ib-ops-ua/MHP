"""FIDE draw rules (manager decision 07.12.2026), checked against the real chess page:
threefold repetition and 50 moves give a right to claim («Заявити нічию»); fivefold repetition
and 75 moves end the game automatically; a mate on the last move takes priority; a stored claim
is honoured on reload only when the replayed position really gives that right."""
import json, os, subprocess, sys, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
RESULTS = []

def check(name, cond, detail=''):
    RESULTS.append(bool(cond))
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{detail}]'), flush=True)

SHUFFLE = ['g1f3', 'g8f6', 'f3g1', 'f6g8']

def main(_html=None):
    out = tempfile.mkdtemp(prefix='wow-chess-')
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-web.mjs'), '--dir', out], check=True, capture_output=True)
    page_url = 'file://' + os.path.join(out, 'games', 'chess', 'index.html')
    with sync_playwright() as p:
        pg = p.chromium.launch().new_page(viewport={'width': 390, 'height': 844})
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.add_init_script('window.WOW_CHESS_NO_WORKER = true')
        pg.goto(page_url)
        pg.wait_for_function('typeof claimable === "function" && typeof g === "object"')
        pg.evaluate('stopAI()')
        st = lambda moves, fen='INITIAL_FEN': pg.evaluate(f'''(() => {{ const ss = replay({fen}, {json.dumps(moves)});
            const s = ss[ss.length - 1], o = status(s); return {{over: o.over, reason: o.reason, winner: o.winner, claim: claimable(s)}}; }})()''')

        r = st(SHUFFLE)
        check('position twice → no claim yet', not r['over'] and r['claim'] is None, r)
        r = st(SHUFFLE * 2 + ['g1f3'])
        check('threefold → game continues, draw may be claimed', not r['over'] and r['claim'] == 'repetition', r)
        r = st(SHUFFLE * 4)
        check('fivefold → automatic draw', r['over'] and r['reason'] == 'fivefold', r)

        q = "'7k/8/8/8/8/8/R7/K7 w - - 99 120'"
        r = st(['a2b2'], q)
        check('50 moves → game continues, draw may be claimed', not r['over'] and r['claim'] == 'fifty', r)
        q = "'7k/8/8/8/8/8/R7/K7 w - - 149 140'"
        r = st(['a2b2'], q)
        check('75 moves → automatic draw', r['over'] and r['reason'] == 'seventyfive', r)
        q = "'6k1/5ppp/8/8/8/8/8/R5K1 w - - 149 140'"
        r = st(['a1a8'], q)
        check('mate on the 75th move → mate takes priority', r['over'] and r['reason'] == 'checkmate' and r['winner'] == 'w', r)

        # The button, end to end: Ukraine (black) to move in a threefold position.
        moves = SHUFFLE * 2 + ['g1f3']
        pg.evaluate(f'''(() => {{ stopAI(); g.gen++; g.states = replay(INITIAL_FEN, {json.dumps(moves)});
            g.state = g.states[g.states.length - 1]; g.claimed = null; g.claimBy = null; render(); }})()''')
        btn = pg.locator('#drawBtn')
        check('«Заявити нічию» shown on the player\'s turn', btn.is_visible() and btn.inner_text().strip() == 'Заявити нічию', btn.inner_text())
        btn.click()
        pg.locator('#okClaim').click()
        o = pg.evaluate('outcome()')
        check('claim ends the game as a draw', o['over'] and o['result'] == 'draw' and o['reason'] == 'repetition' and o['by'] == 'b', o)
        check('result text names the claim', 'заявили нічию' in pg.evaluate('resultCopy(outcome()).text'), pg.evaluate('resultCopy(outcome()).text'))
        cp = pg.evaluate('checkpoint()')
        check('claim is saved in the checkpoint', cp.get('claimed') == {'r': 'repetition', 'by': 'b'} and pg.evaluate('validCheckpointV2(checkpoint())'), cp.get('claimed'))

        # A forged claim in a position without that right is dropped on reload.
        forged = dict(cp, moves=SHUFFLE, claimed={'r': 'fifty', 'by': 'b'})
        pg.evaluate(f'localStorage.setItem(SKEY, {json.dumps(json.dumps(forged))})')
        ok = pg.evaluate('restore()')
        check('forged claim ignored on reload', ok and pg.evaluate('g.claimed') is None and not pg.evaluate('finished()'), pg.evaluate('g.claimed'))
        pg.evaluate(f'localStorage.setItem(SKEY, {json.dumps(json.dumps(cp))})')
        check('real claim survives reload', pg.evaluate('restore()') and pg.evaluate('outcome().reason') == 'repetition')

        # No claim button when there is no right to claim.
        pg.evaluate('(() => { stopAI(); g.gen++; g.states = replay(INITIAL_FEN, ["e2e4"]); g.state = g.states[1]; g.claimed = null; render(); })()')
        check('no button without the right to claim', not pg.locator('#drawBtn').is_visible())

        # FIDE 9.2.1.1: the right by the move about to be made (audit QA-016).
        setup = lambda mv: pg.evaluate(f'''(() => {{ stopAI(); g.gen++; g.states = replay(INITIAL_FEN, {json.dumps(mv)});
            g.state = g.states[g.states.length - 1]; g.claimed = null; g.claimBy = null; g.claimIntent = false; g.busy = false; closeAllDialogs(); render(); }})()''')
        pre = SHUFFLE + ['g1f3', 'g8f6', 'f3g1']
        setup(pre)
        check('by move: no right yet in the position itself', pg.evaluate('claimable(g.state)') is None)
        check('by move: the button is offered (f6–g8 repeats the position a third time)', pg.locator('#drawBtn').is_visible())
        pg.locator('#drawBtn').click(); pg.locator('#okClaim').click()
        check('by move: button armed until the move', 'зробіть хід' in pg.locator('#drawBtn').inner_text(), pg.locator('#drawBtn').inner_text())
        pg.evaluate("onSquare(sqIndex('f6'))"); pg.evaluate("onSquare(sqIndex('g8'))")
        pg.wait_for_function('finished()', timeout=5000)
        o = pg.evaluate('outcome()')
        check('by move: the move is made and the draw claimed with it', o['result'] == 'draw' and o['reason'] == 'repetition' and o['by'] == 'b'
              and pg.evaluate('g.state.history.length') == len(pre) + 1, o)
        setup(pre)
        pg.locator('#drawBtn').click(); pg.locator('#okClaim').click()
        pg.evaluate("onSquare(sqIndex('e7'))"); pg.evaluate("onSquare(sqIndex('e6'))")
        pg.wait_for_function('g.state.history.length > %d' % len(pre), timeout=5000); pg.wait_for_timeout(300)
        check('by move: another move gives no right — the game goes on', not pg.evaluate('g.claimed') and not pg.evaluate('g.claimIntent'), pg.evaluate('outcome()'))
        pg.evaluate('stopAI()')

        # The board keeps its 64 squares; a move replaces only the pieces on the squares it touches (QA-014).
        setup(['e2e4'])
        pg.wait_for_timeout(600)  # let every piece picture finish loading (or fall back) before the snapshot
        pg.evaluate("window.__sq = [...document.getElementById('board').children]; window.__img = window.__sq.map(b => b.firstElementChild)")
        pg.evaluate("(() => { g.states = replay(INITIAL_FEN, ['e2e4', 'e7e5']); g.state = g.states[2]; render(); })()")
        same = pg.evaluate("[...document.getElementById('board').children].every((b, i) => b === window.__sq[i])")
        changed = pg.evaluate("[...document.getElementById('board').children].filter((b, i) => b.firstElementChild !== window.__img[i]).map(b => sqName(+b.dataset.i)).sort()")
        check('board: the same 64 squares after a move', same)
        check('board: only the moved piece\'s squares change their picture', changed == ['e5', 'e7'], changed)
        check('board: the picture matches the position', pg.evaluate("(() => { const b = [...document.getElementById('board').children]; return b.every(q => !!q.firstElementChild === !!g.state.board[+q.dataset.i]); })()"))
        check('no page errors', not errors, errors)
    print('ALL PASSED' if all(RESULTS) else 'SOME FAILED')
    sys.exit(0 if all(RESULTS) else 1)

if __name__ == '__main__':
    main(*sys.argv[1:])
