  const GAME_PROGRESS_KEYS = ['wowMatchReservationsV1', 'wowPackedMatchesV1', 'wowGameAwardsV1'];
  const initialProgress = progressStore.load();
  let P = initialProgress.progress;
  const wowProfileWriter = createProfileWriter(progressStore, initialProgress);

  P.settings = { ...defaults().settings, ...P.settings };
  P.exams = P.exams || {};
  P.examTries = P.examTries || {};
  P.review = P.review || {};
  P.controls = P.controls || {};
  P.games = P.games || {};
  P.best = P.best || {};
  P.achievements = P.achievements || {};
  P.shownHelp = P.shownHelp || {};
  P.nick = typeof P.nick === 'string' ? P.nick.slice(0, 24) : '';
  if (P.nickAuto === null || typeof P.nickAuto === 'undefined')
    P.nickAuto = ['Курсант', 'Cadet'].includes(P.nick);
  P.xp = Number.isFinite(Number(P.xp)) ? Math.max(0, Number(P.xp)) : 0;
  sanitizeProgress(P);
  try {
    // the games kept their own saves and settings in localStorage
    for (const k of Object.keys(localStorage)) if (/^(frontlineChess|war_durak)/.test(k)) localStorage.removeItem(k);
  } catch {
    /* storage unavailable: nothing to clean */
  }
  /**
   * Coerces stored fields to the types the screens expect. Progress can come from older versions,
   * from a hand-edited or imported file, so nothing read from storage is trusted to be safe HTML:
   * numbers become numbers, flags become booleans, unknown shapes are dropped.
   */
  function sanitizeProgress(p) {
    // Chess and durak were removed (owner decision 11.12.2026): their statistics and awards are
    // dropped from progress (also from an imported file); learning progress is untouched.
    for (const k of GAME_PROGRESS_KEYS) delete p[k];
    const int = (v, lo, hi, d) => (Number.isFinite(Number(v)) ? Math.min(hi, Math.max(lo, Math.round(Number(v)))) : d);
    const flags = o => {
      for (const k of Object.keys(o)) o[k] = o[k] === true;
    };
    for (const k of ['sound', 'reduce', 'contrast', 'big', 'autoCross', 'timer'])
      p.settings[k] = Boolean(p.settings[k]);
    p.settings.timerSeconds = [45, 60, 90, 120].includes(Number(p.settings.timerSeconds))
      ? Number(p.settings.timerSeconds)
      : 90;
    p.settings.gfx = ['auto', 'lite', 'full'].includes(p.settings.gfx) ? p.settings.gfx : 'auto';
    flags(p.controls);
    flags(p.games);
    flags(p.review);
    flags(p.shownHelp);
    for (const k of Object.keys(p.examTries)) p.examTries[k] = int(p.examTries[k], 0, 99, 0);
    if (!p.examSeen || typeof p.examSeen !== 'object' || Array.isArray(p.examSeen)) p.examSeen = {};
    for (const k of Object.keys(p.examSeen))
      p.examSeen[k] = (Array.isArray(p.examSeen[k]) ? p.examSeen[k] : []).filter(x => typeof x === 'string').slice(0, 64);
    if (!p.examReview || typeof p.examReview !== 'object' || Array.isArray(p.examReview)) p.examReview = {};
    for (const k of Object.keys(p.examReview)) {
      const list = Array.isArray(p.examReview[k]) ? p.examReview[k] : [];
      p.examReview[k] = [...new Set(list.map(Number).filter(m => Number.isInteger(m) && m >= 0 && m <= 7))];
    }
    const result = r =>
      r && typeof r === 'object'
        ? { passed: r.passed === true, correct: int(r.correct, 0, 999, 0), percent: int(r.percent, 0, 100, 0) }
        : null;
    for (const map of [p.exams, p.best]) {
      for (const k of Object.keys(map)) {
        const r = result(map[k]);
        if (r) map[k] = r;
        else delete map[k];
      }
    }
    const last = p.last && typeof p.last === 'object' ? p.last : {};
    p.last = {
      screen: ['map', 'module', 'theory', 'gameMenu'].includes(last.screen) ? last.screen : 'map',
      mod: int(last.mod, 0, 7, 0),
    };
    sanitizeReviewState(p);
    p.examOpen = int(p.examOpen, 0, 4, 0);
    p.visits = int(p.visits, 0, Number.MAX_SAFE_INTEGER, 0);
    p.xp = int(p.xp, 0, Number.MAX_SAFE_INTEGER, 0);
  }
  let S = {
    screen: P.nick ? 'home' : 'intro',
    lang: P.lang === 'en' ? 'en' : 'uk',
    level: Math.min(4, Math.max(1, Number(P.level) || 1)),
    mod: 0,
    lesson: 0,
    introStep: 0,
    langOpen: false,
    levelOpen: false,
    tapRank: 0,
    teacher: false,
    teacherAuto: true,
    studentSnapshot: null,
    session: null,
    modal: null,
    clockTimer: null,
    clockKey: '',
    clockRemain: 90,
    toast: '',
    timer: null,
    toastTimer: null,
    afterAction: null,
  };
  ('use strict');
