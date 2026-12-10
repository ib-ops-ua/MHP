  function wowFrameMatches(frame, game) {
    return (
      ['durak', 'chess'].includes(game) &&
      S.screen === game &&
      document.getElementById(game + 'Frame')?.contentWindow === frame
    );
  }
  ('use strict');
  // Bind callbacks to one issued token per live iframe. Only checkpoint read can resume chess.
  ('use strict');
  // Structural validation of the actual Military Chess state, not a proof of legal move history.
  // v2 (chess 0.6+): start FEN + UCI move list; the game replays the moves through its engine on load.
  // Older saves (full state snapshots) are still accepted below so they can be migrated.
  function isValidChessCheckpoint(data) {
    const record = v => v !== null && typeof v === 'object' && !Array.isArray(v);
    const integer = (v, min, max) => Number.isSafeInteger(v) && v >= min && v <= max;
    if (record(data) && data.v === 2) {
      const num = (v, min, max) => typeof v === 'number' && Number.isFinite(v) && v >= min && v <= max;
      const bool = v => typeof v === 'boolean';
      const tcs = [0, 300, 600, 900];
      const color2 = v => v === 'w' || v === 'b';
      const s = data.settings;
      return (
        typeof data.fen === 'string' &&
        data.fen.length <= 100 &&
        /^[pnbrqkPNBRQK1-8/]+ [wb] (?:-|K?Q?k?q?) (?:-|[a-h][36])(?: \d{1,4} \d{1,4})?$/.test(data.fen) &&
        Array.isArray(data.moves) &&
        data.moves.length <= 12000 &&
        data.moves.every(u => typeof u === 'string' && /^[a-h][1-8][a-h][1-8][qrbn]?$/.test(u)) &&
        record(data.time) &&
        num(data.time.w, 0, 3600) &&
        num(data.time.b, 0, 3600) &&
        tcs.includes(data.tc) &&
        (data.timeout === null || data.timeout === 'w' || data.timeout === 'b') &&
        bool(data.resigned) &&
        integer(data.level, 1, 4) &&
        integer(data.undos, 0, 1e6) &&
        integer(data.hints, 0, 1e6) &&
        (data.reported === undefined || bool(data.reported)) &&
        (data.claimed === undefined ||
          data.claimed === null ||
          (record(data.claimed) &&
            ['fifty', 'repetition'].includes(data.claimed.r) &&
            color2(data.claimed.by))) &&
        record(s) &&
        integer(s.level, 1, 4) &&
        tcs.includes(s.tc) &&
        ['uk', 'en'].includes(s.lang) &&
        ['sound', 'animations', 'confirm', 'flat'].every(k => bool(s[k])) &&
        ['military', 'stone'].includes(s.style)
      );
    }
    const color = v => v === 'w' || v === 'b',
      piece = v => typeof v === 'string' && /^[kqrbnp]$/.test(v);
    const square = v => integer(v, 0, 63),
      promotion = v => v === null || ['q', 'r', 'b', 'n'].includes(v);
    const move = m =>
      record(m) &&
      square(m.from) &&
      square(m.to) &&
      m.from !== m.to &&
      ['', 'double', 'capture', 'prom', 'capture prom', 'ep capture', 'castleK', 'castleQ'].includes(
        m.flags,
      ) &&
      promotion(m.promotion);
    const historyMove = m =>
      move(m) && color(m.color) && piece(m.piece) && (m.captured === null || piece(m.captured));
    function state(st) {
      if (!record(st) || !Array.isArray(st.board) || st.board.length !== 64 || !color(st.turn)) return false;
      let wk = 0,
        bk = 0;
      for (const c of st.board) {
        if (c === null) continue;
        if (!record(c) || !color(c.c) || !piece(c.t)) return false;
        if (c.t === 'k') {
          if (c.c === 'w') wk++;
          else bk++;
        }
      }
      if (wk !== 1 || bk !== 1) return false;
      if (
        !record(st.castle) ||
        !['w', 'b'].every(
          c =>
            record(st.castle[c]) &&
            typeof st.castle[c].k === 'boolean' &&
            typeof st.castle[c].q === 'boolean',
        )
      )
        return false;
      if (st.ep !== -1 && (!square(st.ep) || ![2, 5].includes(st.ep >> 3))) return false;
      if (
        !integer(st.halfmove, 0, Number.MAX_SAFE_INTEGER) ||
        !integer(st.fullmove, 1, Number.MAX_SAFE_INTEGER) ||
        !(st.last === null || move(st.last))
      )
        return false;
      if (
        !Array.isArray(st.history) ||
        st.history.length > 2048 ||
        !st.history.every(historyMove) ||
        !record(st.rep)
      )
        return false;
      const keys = Object.keys(st.rep);
      if (keys.length > 2049 || !keys.length) return false;
      return keys.every(
        k =>
          k.length <= 128 &&
          /^[prnbqkPRNBQK1-8/]+ [wb] (?:-|K?Q?k?q?) (?:-|[a-h][36])$/.test(k) &&
          integer(st.rep[k], 1, 2049),
      );
    }
    if (
      !record(data) ||
      !state(data.state) ||
      !Array.isArray(data.states) ||
      !data.states.length ||
      data.states.length > 2049
    )
      return false;
    if (
      !data.states.every(state) ||
      JSON.stringify(data.states[data.states.length - 1]) !== JSON.stringify(data.state)
    )
      return false;
    if (
      !record(data.time) ||
      !['w', 'b'].every(
        c =>
          typeof data.time[c] === 'number' &&
          Number.isFinite(data.time[c]) &&
          data.time[c] >= 0 &&
          data.time[c] <= 900,
      )
    )
      return false;
    if (data.timeout !== null && !color(data.timeout)) return false;
    const s = data.settings;
    return (
      record(s) &&
      integer(s.level, 1, 4) &&
      ['uk', 'en'].includes(s.lang) &&
      ['sound', 'animations', 'confirm', 'flat'].every(k => typeof s[k] === 'boolean')
    );
  }
  function createMatchGateway({
    ledger,
    store,
    frameMatches,
    isTeacher,
    flushProfile,
    readRaw,
    writeRaw,
    clearRaw = () => false,
  }) {
    const sessions = new WeakMap(),
      modes = ['durak', 'chess'];
    const valid = (f, g) => f && typeof f === 'object' && modes.includes(g) && frameMatches(f, g);
    const epoch = () => ledger.epoch();
    const same = (a, b) =>
      !!a &&
      !!b &&
      a.game === b.game &&
      a.epoch === b.epoch &&
      a.seq === b.seq &&
      Boolean(a.ephemeral) === Boolean(b.ephemeral);
    const active = (f, t) =>
      valid(f, t?.game) &&
      sessions.get(f)?.token === t &&
      sessions.get(f).teacher === isTeacher() &&
      t.epoch === epoch();
    function begin(f, g) {
      if (!valid(f, g)) return null;
      // Invalidate the old session even if reservation cannot be persisted.
      sessions.set(f, { teacher: isTeacher(), token: null });
      if (!isTeacher() && !flushProfile()) return null;
      const t = Object.freeze(ledger.begin(g));
      sessions.set(f, { teacher: isTeacher(), token: t });
      return t;
    }
    function readCheckpoint(f, g) {
      if (g !== 'chess' || !valid(f, g) || isTeacher() || sessions.has(f)) return null;
      sessions.set(f, { teacher: false, token: null });
      try {
        const raw = readRaw();
        if (raw == null || raw === '') return null;
        let data;
        try {
          if (typeof raw !== 'string' || raw.length > 4 * 1024 * 1024) throw Error('checkpoint size');
          data = JSON.parse(raw);
          if (!isValidChessCheckpoint(data)) throw Error('checkpoint shape');
        } catch {
          try {
            clearRaw();
          } catch {}
          return null;
        }
        const t = data.wowMatchToken,
          state = store.load();
        if (
          !t ||
          t.ephemeral ||
          t.game !== g ||
          t.epoch !== epoch() ||
          !Number.isSafeInteger(t.seq) ||
          t.seq < 0 ||
          t.seq !== state.progress.wowMatchReservationsV1?.chess - 1 ||
          state.blocked ||
          state.pending
        )
          return null;
        sessions.set(f, { teacher: false, token: null, resume: Object.freeze({ ...t }) });
        return raw;
      } catch {
        return null;
      }
    }
    function resume(f, g, t) {
      const s = sessions.get(f);
      if (
        g !== 'chess' ||
        !valid(f, g) ||
        isTeacher() ||
        !s?.resume ||
        !same(s.resume, t) ||
        t.epoch !== epoch()
      )
        return null;
      const state = store.load();
      if (state.blocked || state.pending || t.seq !== state.progress.wowMatchReservationsV1?.chess - 1)
        return null;
      const token = s.resume;
      sessions.set(f, { teacher: false, token });
      return token;
    }
    function writeCheckpoint(f, g, raw, t) {
      if (
        g !== 'chess' ||
        !active(f, t) ||
        isTeacher() ||
        t.ephemeral ||
        typeof raw !== 'string' ||
        raw.length > 4 * 1024 * 1024
      )
        return false;
      try {
        const data = JSON.parse(raw);
        if (!isValidChessCheckpoint(data) || !same(data.wowMatchToken, t)) return false;
        return writeRaw(raw);
      } catch {
        return false;
      }
    }
    return Object.freeze({
      begin,
      resume,
      readCheckpoint,
      writeCheckpoint,
      finish(f, t, result, details) {
        return active(f, t) && !isTeacher() ? ledger.finish(t, result, details) : 'discarded';
      },
      epoch(f, g) {
        return valid(f, g) ? epoch() : null;
      },
      stats(f, g) {
        if (!valid(f, g) || isTeacher()) return null;
        try {
          return ledger.stats()[g];
        } catch {
          return null;
        }
      },
    });
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { createMatchGateway };

  function wowCheckpointKey() {
    const epoch = wowMatchLedger.epoch();
    return 'frontlineChessV051VisualPreview' + (epoch ? ':epoch:' + epoch : '');
  }
  window.WOWMatchBridge = createMatchGateway({
    ledger: {
      ...wowMatchLedger,
      finish(t, result, details) {
        const before = earnedAwardIds(P);
        const r = wowMatchLedger.finish(t, result, details);
        if (r === 'committed' || r === 'degraded') {
          announceNewAwards(before);
          S.awardIds = earnedAwardIds(P);
        }
        return r;
      },
    },
    store: progressStore,
    frameMatches: wowFrameMatches,
    isTeacher: () => S.teacher,
    flushProfile: save,
    readRaw: () => localStorage.getItem(wowCheckpointKey()),
    clearRaw: () => {
      localStorage.removeItem(wowCheckpointKey());
      return localStorage.getItem(wowCheckpointKey()) == null;
    },
    writeRaw: raw => {
      const key = wowCheckpointKey();
      localStorage.setItem(key, raw);
      return localStorage.getItem(key) === raw;
    },
  });

  function wowMatchPanel() {
    const uk = S.lang === 'uk';
    let stats;
    try {
      stats = wowMatchLedger.stats(S.teacher && S.studentSnapshot ? S.studentSnapshot.progress : P);
    } catch (e) {
      return (
        '<div class="notice">' +
        (uk ? 'Статистика партій пошкоджена.' : 'Match statistics are invalid.') +
        '</div>'
      );
    }
    return (
      '<div class="panel"><h2>' +
      (uk ? 'Партії у мінііграх' : 'Arcade matches') +
      '</h2>' +
      ['durak', 'chess']
        .map(g => {
          const v = stats[g];
          return (
            '<p><b>' +
            esc(t(g)) +
            '</b><br>' +
            (uk ? 'Зіграно' : 'Played') +
            ': ' +
            v.played +
            ' · ' +
            (uk ? 'Перемоги' : 'Wins') +
            ': ' +
            v.win +
            ' · ' +
            (uk ? 'Поразки' : 'Losses') +
            ': ' +
            v.loss +
            ' · ' +
            (uk ? 'Нічиї' : 'Draws') +
            ': ' +
            v.draw +
            '</p>'
          );
        })
        .join('') +
      '<p class="muted tiny">' +
      (uk
        ? 'Облік нових завершених партій з версії 0.6.2. Старі локальні результати не імпортовано. XP не нараховується.'
        : 'Counts new completed matches since version 0.6.2. Old local results are not imported. No XP awarded.') +
      '</p>' +
      (wowMatchLedger.pending()
        ? '<button class="outline full" data-act="retryMatches">' +
          (uk ? 'Повторити запис результатів' : 'Retry saving results') +
          ' (' +
          wowMatchLedger.pending() +
          ')</button>'
        : '') +
      '</div>'
    );
  }

