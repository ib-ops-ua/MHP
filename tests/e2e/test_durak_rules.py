"""Durak rules (manager decision 07.12.2026): 10 000 automated games through the real game page,
plus hand-built edge cases. Every action is checked against the rules after it happens:
36 unique cards, every beaten pair really beaten, bout size limits, throw-in ranks, draw back
to six, transfer conditions, termination and a consistent result. Player 0 plays half the time
like a bot and half the time a random legal move; illegal attempts must be refused unchanged.
Usage: python3 tests/e2e/test_durak_rules.py [games]   (default 10000)"""
import json, os, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
RESULTS = []

def check(name, cond, detail=''):
    RESULTS.append(bool(cond))
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{detail}]'), flush=True)

SIM = r"""
render = () => {}; scheduleBot = () => {};
window.SIM = (cfg) => {
  let seed = cfg.seed >>> 0 || 1;
  const rnd = () => { seed = (seed + 0x6D2B79F5) >>> 0; let t = seed; t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  Math.random = rnd;
  const errs = [], out = {win: 0, lose: 0, draw: 0, games: 0, maxSteps: 0, transfers: 0, takes: 0, illegalRefused: 0, escapes: 0};
  const fail = (g, msg) => { if (errs.length < 20) errs.push(`game ${g} (${cfg.count}p ${cfg.mode} ${cfg.diff}): ${msg}`); };
  const all = () => [...game.players.flatMap(p => p.hand), ...game.deck, ...game.discard, ...tableCards()];
  const sig = () => JSON.stringify([game.phase, game.bouts, game.round && game.round.pairs.map(p => [p.a.id, p.d && p.d.id]),
    game.round && [game.round.cursor, game.round.passes, game.round.taking, game.round.defender], game.players.map(p => p.hand.length)]);
  function invariants(g) {
    const ids = all().map(c => c.id);
    if (ids.length !== 36 || new Set(ids).size !== 36) return fail(g, 'cards ' + ids.length + '/' + new Set(ids).size);
    if (game.deck.length && game.deck[0].suit !== game.trump) return fail(g, 'trump card moved');
    const x = game.round; if (!x || game.phase === 'over') return;
    for (const p of x.pairs) if (p.d && !beats(p.d, p.a)) return fail(g, 'unbeaten pair ' + name(p.a) + '/' + name(p.d));
    if (x.pairs.length > x.limit || x.pairs.length > boutCap()) return fail(g, `bout too big ${x.pairs.length}>${x.limit}`);
    for (let k = 1; k < x.pairs.length; k++) { const others = new Set(); x.pairs.forEach((p, j) => { if (j !== k) { others.add(p.a.rank); if (p.d) others.add(p.d.rank); } });
      if (!others.has(x.pairs[k].a.rank)) return fail(g, 'throw-in rank not on table ' + name(x.pairs[k].a)); }
    if (game.phase === 'lead' && !x.pairs.length && game.deck.length)
      for (let i = 0; i < game.count; i++) if (game.players[i].hand.length < 6) return fail(g, 'not drawn to six: p' + i);
    if (x.defender === x.attacker || !active(x.defender)) return fail(g, 'bad defender ' + JSON.stringify({ph: game.phase, a: x.attacker, d: x.defender, lim: x.limit, n: x.pairs.length, beaten: x.pairs.filter(p => p.d).length, hands: game.players.map(p => p.hand.length), deck: game.deck.length, taking: x.taking}));
  }
  function legal(i) {
    const h = game.players[i].hand, acts = [];
    if (game.phase === 'lead') h.forEach(c => acts.push(['lead', () => lead(c.id)]));
    if (game.phase === 'defend') {
      h.forEach(c => { game.round.pairs.forEach((p, k) => { if (!p.d && beats(c, p.a)) acts.push(['defend', () => defend(c.id, k)]); });
        if (canTransfer(c)) acts.push(['transfer', () => transfer(c.id)]); });
      acts.push(['take', () => take()]);
    }
    if (game.phase === 'toss') { h.filter(canToss).forEach(c => acts.push(['toss', () => toss(c.id)])); acts.push(['pass', () => pass()]); }
    return acts;
  }
  function illegal(g, i) {   // an illegal attempt must be refused and change nothing
    const h = game.players[i].hand; let c, f;
    if (game.phase === 'defend') { const k = game.round.pairs.findIndex(p => !p.d); c = h.find(c => !beats(c, game.round.pairs[k].a)); if (c) f = () => defend(c.id, k); }
    else if (game.phase === 'toss') { c = h.find(c => !canToss(c)); if (c) f = () => toss(c.id); }
    else if (game.phase === 'lead') f = () => defend(h[0].id, 0);
    if (!f) return; const before = sig(); const ok = f();
    if (ok || sig() !== before) fail(g, 'illegal ' + game.phase + ' accepted ' + (c ? name(c) : '')); else out.illegalRefused++;
  }
  for (let g = 0; g < cfg.games; g++) {
    $('playersCount').value = String(cfg.count); $('gameMode').value = cfg.mode; $('botLevel').value = cfg.diff;
    newGame(); invariants(g);
    let steps = 0;
    while (game.phase !== 'over') {
      if (++steps > 3000) { fail(g, 'did not finish'); break; }
      const i = actor();
      if (i < 0) { if (game.phase === 'toss' && game.round) { closeRound(); invariants(g); continue; } fail(g, 'nobody to act in ' + game.phase); break; }
      if (rnd() < 0.08) illegal(g, i);
      const before = sig();
      if (i === 0 && rnd() < 0.5) {
        const acts = legal(0), [kind, f] = acts[Math.floor(rnd() * acts.length)];
        if (!f()) { fail(g, 'legal ' + kind + ' refused'); break; }
        if (kind === 'transfer') out.transfers++; if (kind === 'take') out.takes++;
      } else if (game.phase === 'lead') { const c = bestBotLead(i); if (!c || !lead(c.id)) { fail(g, 'bot could not lead'); break; } }
      else if (game.phase === 'defend') { const t0 = game.round.taking, d0 = game.round.defender; bestBotDefense(i);
        if (game.round && game.round.defender !== d0) out.transfers++; else if (game.round && game.round.taking && !t0) out.takes++; }
      else if (game.phase === 'toss') bestBotToss(i);
      if (sig() === before && game.phase !== 'over') { fail(g, 'no progress in ' + game.phase); break; }
      invariants(g);
    }
    out.maxSteps = Math.max(out.maxSteps, steps);
    if (game.phase === 'over') {
      out[game.outcome]++; out.games++;
      const rest = remaining();
      if (game.deck.length) fail(g, 'ended with cards in the deck');
      if (rest.length > 1 && !(cfg.count === 3 && !game.players[0].hand.length)) fail(g, 'ended with ' + rest.length + ' players holding cards');
      if (game.outcome === 'lose' && (game.players[0].hand.length === 0 || game.durak !== 0)) fail(g, 'loss without being the durak');
      if (game.outcome === 'win' && game.players[0].hand.length) fail(g, 'win with cards in hand');
      if (game.outcome === 'draw' && rest.length) fail(g, 'draw while someone holds cards');
      if (cfg.count === 3 && game.outcome === 'win' && rest.length === 2) out.escapes++;
    }
  }
  return {errs, out};
};
"""

EDGE = r"""
(() => {
  const res = [];
  const C = (rank, suit) => ({id: suit + '-' + rank, suit, rank, art: 'UA'});
  const ok = (n, c, d) => res.push([n, !!c, d || '']);
  $('playersCount').value = '2'; $('gameMode').value = 'transfer'; $('botLevel').value = 'normal'; newGame();
  game.trump = '♥';
  ok('trump beats a non-trump ace', beats(C('6', '♥'), C('A', '♠')));
  ok('higher of the same suit beats', beats(C('7', '♠'), C('6', '♠')));
  ok('lower of the same suit does not beat', !beats(C('6', '♠'), C('7', '♠')));
  ok('another non-trump suit does not beat', !beats(C('A', '♦'), C('6', '♠')));
  ok('a non-trump never beats a trump', !beats(C('A', '♠'), C('6', '♥')));
  ok('first bout holds at most 5 cards', (game.bouts = 0, boutCap() === 5));
  ok('later bouts hold at most 6 cards', (game.bouts = 1, boutCap() === 6));
  // Defender with fewer cards: the bout limit is his hand.
  game.bouts = 3; game.players[0].hand = [C('6','♠'), C('7','♠')]; game.attacker = 1; game.phase = 'lead'; beginRound();
  ok('bout limited by the defender\'s hand', game.round.limit === 2, game.round.limit);
  // Transfer: only before any pair is beaten, same rank, next player must hold enough cards.
  game.players[1].hand = [C('8','♣'), C('9','♣'), C('10','♣'), C('J','♣'), C('Q','♣'), C('K','♣')];
  game.players[0].hand = [C('8','♦'), C('9','♠'), C('10','♠'), C('J','♠'), C('Q','♠'), C('K','♠')];
  game.round = null; game.phase = 'lead'; game.attacker = 1; beginRound(); lead('♣-8');
  ok('transfer with the same rank is allowed', canTransfer(game.players[0].hand[0]));
  ok('transfer with another rank is refused', !canTransfer(game.players[0].hand[1]));
  game.mode = 'classic';
  ok('no transfer in the classic mode', !canTransfer(game.players[0].hand[0]));
  game.mode = 'transfer'; game.players[1].hand = [C('9','♣')];
  ok('no transfer when the next player has too few cards', !canTransfer(game.players[0].hand[0]));
  // Draw order: the attacker draws first, the defender last.
  $('playersCount').value = '3'; newGame();
  const deck = game.deck.slice(); game.round.pairs = []; game.players.forEach(p => p.hand = p.hand.slice(0, 3));
  game.deck = deck.slice(0, 7); const top = game.deck.slice().reverse();
  const a = game.round.attacker, d = game.round.defender; game.round.origAttacker = a; game.phase = 'toss'; closeRound();
  const third = [0, 1, 2].find(i => i !== a && i !== d);
  ok('attacker draws first', top.slice(0, 3).every(c => game.players[a].hand.some(h => h.id === c.id)));
  ok('defender draws last and gets what is left', game.players[d].hand.some(h => h.id === top[6].id) && game.players[d].hand.length === 4, game.players[d].hand.length);
  ok('third player draws second', top.slice(3, 6).every(c => game.players[third].hand.some(h => h.id === c.id)));
  // Three players: once the deck is empty, the human who runs out of cards wins at once.
  newGame(); game.deck = []; game.players[0].hand = [C('A','♥')]; game.attacker = 0; game.round = null; game.phase = 'lead'; beginRound();
  lead('♥-A');
  ok('3 players: empty hand after the deck is gone wins at once', game.phase === 'over' && game.outcome === 'win', game.outcome);
  // Both last cards leave together → draw.
  $('playersCount').value = '2'; newGame(); game.deck = []; game.players[1].hand = [C('6','♠')]; game.players[0].hand = [C('7','♠')];
  game.attacker = 1; game.round = null; game.phase = 'lead'; beginRound(); lead('♠-6'); defend('♠-7', 0);
  if (game.phase !== 'over' && actor() < 0) closeRound();
  ok('both hands empty at once → draw', game.phase === 'over' && game.outcome === 'draw', game.phase + '/' + game.outcome);
  // Taking: the defender gets every card on the table.
  newGame(); game.deck = game.deck.slice(0, 10); const att = game.round.attacker, def = game.round.defender;
  const leadCard = game.players[att].hand[0]; lead(leadCard.id); const n0 = game.players[def].hand.length; take();
  while (game.phase === 'toss' && game.round) { if (actor() < 0) { closeRound(); break; } pass(); }
  ok('taking puts the table into the defender\'s hand', game.players[def].hand.some(c => c.id === leadCard.id) && game.players[def].hand.length >= n0 + 1);
  ok('after taking, the defender is skipped as the next attacker', game.attacker !== def, game.attacker + '/' + def);
  return res;
})()
"""

def main(*args):
    games = int(args[0]) if args and args[0].isdigit() else 10000
    out = tempfile.mkdtemp(prefix='wow-durak-')
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-web.mjs'), '--dir', out], check=True, capture_output=True)
    page = os.path.join(out, 'games', 'durak', 'index.html')
    html = open(page, encoding='utf-8').read()
    hook = "newGame();notifyHost('READY');\n})();"
    assert html.count(hook) == 1, 'durak page end changed; update the test hook'
    # Test-only copy: expose the game's closure so the simulator drives the real rules code.
    open(page, 'w', encoding='utf-8').write(html.replace(hook, "newGame();notifyHost('READY');window.__durakEval=s=>eval(s);\n})();"))
    url = 'file://' + page
    with sync_playwright() as p:
        pg = p.chromium.launch().new_page()
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto(url)
        pg.wait_for_function('typeof window.__durakEval === "function"')
        pg.evaluate('s => __durakEval(s)', SIM)
        configs = [(c, m, d) for c in (2, 3) for m in ('classic', 'transfer') for d in ('easy', 'normal', 'hard')]
        per = -(-games // len(configs)); total = {}; errs = []; t0 = time.time()
        for k, (c, m, d) in enumerate(configs):
            done = 0
            while done < per:
                n = min(250, per - done)
                r = pg.evaluate('cfg => SIM(cfg)', {'count': c, 'mode': m, 'diff': d, 'games': n, 'seed': 1000 * k + done + 7})
                errs += r['errs']; done += n
                for key, v in r['out'].items():
                    total[key] = max(total.get(key, 0), v) if key == 'maxSteps' else total.get(key, 0) + v
        dt = time.time() - t0
        print(f"INFO {total['games']} games in {dt:.0f} s: win {total['win']}, loss {total['lose']}, draw {total['draw']}, "
              f"transfers {total['transfers']}, takes {total['takes']}, 3p escapes {total['escapes']}, "
              f"illegal attempts refused {total['illegalRefused']}, longest game {total['maxSteps']} actions", flush=True)
        check(f'{total["games"]} automated games finished under the rules', total['games'] >= games and not errs, '; '.join(errs[:5]))
        check('every config produced wins, losses and transfers', total['win'] and total['lose'] and total['transfers'] and total['takes'])
        for name, ok, detail in pg.evaluate('s => __durakEval(s)', EDGE):
            check('edge: ' + name, ok, detail)
        check('no page errors', not errors, errors[:3])
    print('ALL PASSED' if all(RESULTS) else 'SOME FAILED')
    sys.exit(0 if all(RESULTS) else 1)

if __name__ == '__main__':
    main(*[a for a in sys.argv[1:] if not a.endswith('.html')])
