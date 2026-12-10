  function mod() {
    return DATA.modules[S.mod];
  }
  function lev() {
    return mod().levels[S.level - 1];
  }
  function controlKey(m = S.mod, l = S.level) {
    return `${l}-${m}`;
  }
  function controlsDone(l = S.level) {
    return DATA.modules.reduce((n, m) => n + (P.controls[controlKey(m.id - 1, l)] ? 1 : 0), 0);
  }
  /**
   * Ranks (owner decision 07.12.2026): 15 steps. Rank i needs at least RANK_REQ[i] = [controls, exams]
   * (controls of all levels together, level exams counted). Both columns only grow, so a higher
   * rank always includes every lower requirement and the usual path through the course —
   * level I controls, exam I, level II controls, exam II … — passes every rank in order:
   * exam III gives Junior Lieutenant, 28 and 32 controls give Lieutenant and Senior Lieutenant,
   * exam IV (the whole course) gives Captain. Major (14) is shown only in instructor mode.
   */
  const RANK_REQ = [
    [0, 0],
    [1, 0],
    [3, 0],
    [6, 0],
    [8, 1],
    [12, 1],
    [16, 1],
    [16, 2],
    [20, 2],
    [24, 2],
    [24, 3],
    [28, 3],
    [32, 3],
    [32, 4],
  ];
  const RANK_MAJOR = 14;
  function rankIndex(p = P) {
    if (S.teacher) return RANK_MAJOR;
    let controls = 0;
    for (let l = 1; l <= 4; l++) for (let m = 0; m < 8; m++) if (p.controls[`${l}-${m}`] === true) controls++;
    const exams = [1, 2, 3, 4].filter(l => p.exams[String(l)]?.passed === true).length;
    let r = 0;
    RANK_REQ.forEach(([c, e], i) => {
      if (controls >= c && exams >= e) r = i;
    });
    return r;
  }
  /** What each rank needs, shown in the rank gallery. */
  function rankRequirement(i) {
    const uk = S.lang === 'uk';
    if (i === RANK_MAJOR) return uk ? 'Режим викладача' : 'Instructor mode';
    if (!i) return uk ? 'Початок' : 'Start';
    const [c, e] = RANK_REQ[i];
    const cs = uk ? `${c} контр.` : `${c} assess.`,
      es = uk ? `${e} ісп.` : `${e} exam${e > 1 ? 's' : ''}`;
    return e ? `${cs} + ${es}` : cs;
  }

  function rankName() {
    return ranks[S.lang][rankIndex()];
  }
  function save() {
    if (S.teacher) return false;
    P.level = S.level;
    P.lang = S.lang;
    const r = wowProfileWriter.save(P);
    if (!r.ok) {
      P = wowProfileWriter.adopt();
      S.level = P.level;
      S.lang = P.lang;
      showProgressWarning();
    } else if (r.failed?.length) showProgressWarning();
    if (r.ok) {
      if (S.awardIds) announceNewAwards(S.awardIds);
      S.awardIds = earnedAwardIds(P);
    }
    return r.ok;
  }
  function showProgressWarning() {
    setToast(
      S.lang === 'uk'
        ? 'Прогрес не підтверджено всіма сховищами. Не закривай гру до відновлення запису.'
        : 'Progress not confirmed by all stores. Do not close the game until saving recovers.',
      6000,
    );
  }
  function resetStudentProgress() {
    if (S.teacher) return;
    const before = progressStore.load();
    if (!before.pending && !wowProfileWriter.check(P)) {
      P = wowProfileWriter.adopt(before);
      showProgressWarning();
      return;
    }
    const result = progressStore.reset(before.pending ? before.progress : P),
      state = progressStore.load();
    if (!result.ok && !result.clearingStarted) {
      showProgressWarning();
      return;
    }
    clearTimeout(S.timer);
    clearInterval(S.clockTimer);
    S.timer = null;
    S.clockTimer = null;
    P = wowProfileWriter.adopt(state);
    wowMatchLedger.prune();
    S.session = null;
    S.modal = null;
    S.reviewPendingLevel = null;
    S.level = P.level;
    S.lang = P.lang;
    S.mod = 0;
    S.lesson = 0;
    S.introStep = 0;
    S.screen = state.pending ? 'settings' : 'home';
    render();
    if (state.pending)
      setToast(
        S.lang === 'uk'
          ? 'Скидання ще не завершено. Повтори скидання в налаштуваннях.'
          : 'Reset incomplete. Retry in Settings.',
        6000,
      );
    else if (!result.ok)
      setToast(
        S.lang === 'uk'
          ? 'Прогрес очищено. Резервну копію ще не підтверджено.'
          : 'Progress cleared. Backup confirmation is incomplete.',
        6000,
      );
  }

