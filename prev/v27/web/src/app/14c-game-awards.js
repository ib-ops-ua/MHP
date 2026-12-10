  // ---------------------------------------------------------------- awards for chess and durak wins
  //
  // Cosmetic only: no XP and no effect on rank, so rank keeps measuring IHL competence.
  // The summary lives in progress under `wowGameAwardsV1` and is updated by the match ledger in
  // the same write that records the result, so a reload or a repeated finish call can never
  // award twice. No "don't lose your streak" pressure: only the best streak is shown.

  const CHESS_LEVELS = 4;
  const DURAK_LEVELS = ['easy', 'normal', 'hard'];

  function emptyGameAwards() {
    return {
      v: 1,
      chess: { wins: 0, levels: 0, clean: false, streak: 0, best: 0 },
      durak: { wins: 0, levels: 0, clean: false, streak: 0, best: 0, trio: false },
    };
  }

  /** Reads the summary from a profile without trusting its shape. Never mutates `p`. */
  function gameAwardsOf(p) {
    const base = emptyGameAwards(),
      src = p?.wowGameAwardsV1;
    if (!src || typeof src !== 'object' || src.v !== 1) return base;
    const n = (v, max) => (Number.isSafeInteger(v) && v >= 0 ? Math.min(v, max) : 0);
    for (const g of ['chess', 'durak']) {
      const s = src[g] && typeof src[g] === 'object' ? src[g] : {};
      base[g].wins = n(s.wins, 1e6);
      base[g].levels = n(s.levels, g === 'chess' ? 15 : 7);
      base[g].clean = s.clean === true;
      base[g].streak = n(s.streak, 1e6);
      base[g].best = Math.max(n(s.best, 1e6), base[g].streak);
    }
    base.durak.trio = src.durak?.trio === true;
    return base;
  }

  /** Validates the details a game sends with its result; unknown values become null. */
  function gameResultDetails(game, details) {
    const d = details && typeof details === 'object' ? details : {};
    const int = (v, lo, hi) => (Number.isSafeInteger(v) && v >= lo && v <= hi ? v : null);
    if (game === 'chess')
      return {
        level: int(d.level, 1, CHESS_LEVELS),
        undos: int(d.undos, 0, 1e6),
        hints: int(d.hints, 0, 1e6),
        reason: typeof d.reason === 'string' ? d.reason.slice(0, 16) : null,
      };
    return {
      level: DURAK_LEVELS.includes(d.level) ? d.level : null,
      players: d.players === 3 ? 3 : d.players === 2 ? 2 : null,
      taken: int(d.taken, 0, 1e6),
      reason: typeof d.reason === 'string' ? d.reason.slice(0, 16) : null,
    };
  }

  /** Pure: the summary after one recorded result. */
  function applyGameResult(summary, game, outcome, details) {
    const next = JSON.parse(JSON.stringify(summary)),
      s = next[game],
      d = gameResultDetails(game, details);
    if (outcome === 'win') {
      s.wins++;
      s.streak++;
      s.best = Math.max(s.best, s.streak);
      if (game === 'chess') {
        if (d.level) s.levels |= 1 << (d.level - 1);
        if (d.level >= 2 && d.undos === 0 && d.hints === 0) s.clean = true;
      } else {
        const li = DURAK_LEVELS.indexOf(d.level);
        if (li >= 0) s.levels |= 1 << li;
        if (li >= 1 && d.taken === 0) s.clean = true;
        if (d.players === 3) next.durak.trio = true;
      }
    } else if (outcome === 'loss') {
      s.streak = 0; // a resignation or an abandoned game ends the current streak, never the best one
    }
    return next;
  }

  /** Ledger hook: runs on the draft profile in the same write as the result itself. */
  function recordGameResult(draft, game, outcome, details) {
    if (game !== 'chess' && game !== 'durak') return;
    draft.wowGameAwardsV1 = applyGameResult(gameAwardsOf(draft), game, outcome, details);
  }

  function wowGameAwardCatalog(p) {
    const g = gameAwardsOf(p);
    const a = (id, game, icon, uk, en, reqUk, reqEn, value, target) => ({
      id,
      game,
      icon,
      uk,
      en,
      reqUk,
      reqEn,
      value: Math.min(value, target),
      target,
      earned: value >= target,
    });
    const bits = v => [0, 1, 2, 3].filter(i => v & (1 << i)).length;
    const chessLv = ['Новачок', 'Боєць', 'Тактик', 'Стратег'];
    const chessLvEn = ['Beginner', 'Fighter', 'Tactician', 'Strategist'];
    return [
      a('chessFirst', 'chess', '♞', 'Перший мат', 'First checkmate', 'Виграти партію в шахи', 'Win a chess game', g.chess.wins, 1),
      ...[0, 1, 2, 3].map(i =>
        a(
          'chessL' + (i + 1),
          'chess',
          '♜',
          `Шахи: ${chessLv[i]}`,
          `Chess: ${chessLvEn[i]}`,
          `Перемога на рівні ${i + 1}`,
          `Win at level ${i + 1}`,
          g.chess.levels & (1 << i) ? 1 : 0,
          1,
        ),
      ),
      a(
        'chessClean',
        'chess',
        '♛',
        'Чиста партія',
        'Clean game',
        'Перемога з рівня 2 без скасувань і підказок',
        'Win at level 2+ without undos or hints',
        g.chess.clean ? 1 : 0,
        1,
      ),
      a('chessStreak', 'chess', '♚', 'Шахова серія', 'Chess winning run', '3 перемоги поспіль', '3 wins in a row', g.chess.best, 3),
      a('durakFirst', 'durak', '🂡', 'Не дурень', 'Not the fool', 'Виграти партію в дурня', 'Win a durak game', g.durak.wins, 1),
      a(
        'durakAll',
        'durak',
        '🃏',
        'Усі суперники',
        'Every opponent',
        'Перемога на кожному рівні (3)',
        'Win at every level (3)',
        bits(g.durak.levels),
        3,
      ),
      a(
        'durakHard',
        'durak',
        '♠',
        'Перемога над Тактиком',
        'Beat the Tactician',
        'Перемога на складному рівні',
        'Win at the hard level',
        g.durak.levels & 4 ? 1 : 0,
        1,
      ),
      a(
        'durakClean',
        'durak',
        '♦',
        'Жодної взятки',
        'Never picked up',
        'Перемога з рівня «Боєць», жодного разу не взявши карти',
        'Win at Soldier level+ without picking up',
        g.durak.clean ? 1 : 0,
        1,
      ),
      a('durakTrio', 'durak', '♣', 'Утрьох', 'Three at the table', 'Перемога в грі на трьох', 'Win a 3-player game', g.durak.trio ? 1 : 0, 1),
      a('durakStreak', 'durak', '♥', 'Карткова серія', 'Card winning run', '3 перемоги поспіль', '3 wins in a row', g.durak.best, 3),
    ];
  }

  function wowDisplayGameAwards() {
    const awards = wowGameAwardCatalog(S.teacher && S.studentSnapshot ? S.studentSnapshot.progress : P);
    return S.teacher ? awards.map(x => ({ ...x, earned: true, value: x.target })) : awards;
  }

  function gameAwardsSection(only) {
    const uk = S.lang === 'uk',
      awards = wowDisplayGameAwards().filter(x => !only || x.game === only),
      done = awards.filter(x => x.earned).length;
    return `<section class="wow-award-hall wow-game-awards"><div class="wow-award-summary"><div class="wow-award-top"><span>${uk ? 'ІГРОВІ НАГОРОДИ' : 'GAME AWARDS'}</span><strong>${done}/${awards.length}</strong></div><p>${uk ? 'За перемоги в шахах і дурні. Не впливають на звання і XP.' : 'For chess and durak wins. They do not affect rank or XP.'}</p></div><div class="wow-awards-grid">${awards
      .map(
        x =>
          `<article class="wow-award ${x.earned ? 'earned' : ''}" data-award="${x.id}"><div class="wow-medal" aria-hidden="true"><span>${x.icon}</span></div><div><b>${esc(uk ? x.uk : x.en)}</b><small>${esc(uk ? x.reqUk : x.reqEn)}</small><small>${x.value}/${x.target}</small></div></article>`,
      )
      .join('')}</div></section>`;
  }

  /** Announces awards earned by the last write (learning or game awards). */
  function earnedAwardIds(p) {
    return new Set([...wowAwardCatalog(p), ...wowGameAwardCatalog(p)].filter(x => x.earned).map(x => x.id));
  }
  function announceNewAwards(before, p = P) {
    if (S.teacher) return;
    const all = [...wowAwardCatalog(p), ...wowGameAwardCatalog(p)];
    const fresh = all.filter(x => x.earned && !before.has(x.id));
    if (fresh.length)
      setToast(
        (S.lang === 'uk' ? '🏅 Нова нагорода: ' : '🏅 New award: ') +
          fresh.map(x => (S.lang === 'uk' ? x.uk : x.en)).join(', '),
        4500,
        'award',
      );
  }
  if (typeof module !== 'undefined' && module.exports)
    module.exports = { emptyGameAwards, gameAwardsOf, applyGameResult, gameResultDetails };
