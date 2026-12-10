  // ---------------------------------------------------------------- daily question & mistake review
  //
  // Mistake review uses simple spaced repetition: a question answered wrongly comes back the next
  // day; each correct review pushes it further out (1 → 3 → 7 → 21 days) until it is retired.
  // The daily question is chosen by date from the current level. The day series is shown only as
  // a positive count: missing a day resets it quietly, with no warnings or penalties.

  const REVIEW_STEPS = [1, 3, 7, 21];
  const REVIEW_MAX = 120;

  function localDay(offsetDays = 0) {
    const d = new Date();
    d.setDate(d.getDate() + offsetDays);
    return d.toLocaleDateString('sv'); // YYYY-MM-DD in local time
  }

  let mcqIndex = null;
  /** All multiple-choice items (quiz, checkpoint, control) by id, with their module and level. */
  function mcqById(id) {
    if (!mcqIndex) {
      mcqIndex = new Map();
      DATA.modules.forEach((m, mi) =>
        m.levels.forEach((L, li) => {
          for (const key of ['quizzes', 'checkpoint', 'control'])
            for (const q of L[key] || []) if (q?.id && !mcqIndex.has(q.id)) mcqIndex.set(q.id, { q, mod: mi, level: li + 1 });
        }),
      );
    }
    return mcqIndex.get(id);
  }

  function sanitizeReviewState(p) {
    const mistakes = p.mistakes && typeof p.mistakes === 'object' && !Array.isArray(p.mistakes) ? p.mistakes : {};
    const clean = {};
    // runs while progress is loaded (04-state.js), before this file's constants exist
    for (const [id, v] of Object.entries(mistakes).slice(0, 120)) {
      if (typeof id !== 'string' || !v || typeof v !== 'object') continue;
      const box = Number.isInteger(v.box) ? Math.min(3, Math.max(0, v.box)) : 0;
      const due = typeof v.due === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v.due) ? v.due : localDay();
      clean[id] = { box, due };
    }
    p.mistakes = clean;
    const d = p.daily && typeof p.daily === 'object' ? p.daily : {};
    const day = s => (typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s) ? s : '');
    p.daily = {
      last: day(d.last),
      streak: Number.isSafeInteger(d.streak) && d.streak > 0 ? Math.min(d.streak, 100000) : 0,
      best: Number.isSafeInteger(d.best) && d.best > 0 ? Math.min(d.best, 100000) : 0,
    };
  }

  /** Called for every answered practice/control question (not exams, not teacher mode). */
  function noteAnswer(q, correct, session) {
    if (S.teacher || !q?.id || session.type === 'exam') return;
    const m = P.mistakes;
    if (!correct) {
      if (!m[q.id] && Object.keys(m).length >= REVIEW_MAX) {
        // forget the item that is due last, to keep the list bounded
        const latest = Object.entries(m).sort((x, y) => (x[1].due < y[1].due ? 1 : -1))[0];
        if (latest) delete m[latest[0]];
      }
      m[q.id] = { box: 0, due: localDay(1) };
    } else if (session.isReview && m[q.id]) {
      const box = m[q.id].box + 1;
      if (box >= REVIEW_STEPS.length) delete m[q.id];
      else m[q.id] = { box, due: localDay(REVIEW_STEPS[box]) };
    }
  }

  function dueMistakes() {
    const today = localDay();
    return Object.entries(P.mistakes || {})
      .filter(([id, v]) => v.due <= today && mcqById(id))
      .map(([id]) => id);
  }

  function startMistakeReview() {
    const ids = dueMistakes().slice(0, 10);
    if (!ids.length) {
      setToast(S.lang === 'uk' ? 'Сьогодні повторювати нічого.' : 'Nothing to review today.');
      return;
    }
    const a = createQuestionSession(
      'quiz',
      ids.map(id => mcqById(id).q),
    );
    a.isReview = true;
    S.session = a;
    setScreen('play');
  }

  function dailyQuestion() {
    const pool = DATA.modules.flatMap(m => m.levels[S.level - 1]?.quizzes || []);
    let h = 0;
    for (const c of localDay() + ':' + S.level) h = (h * 31 + c.charCodeAt(0)) >>> 0;
    return pool[h % pool.length];
  }

  function startDaily() {
    const a = createQuestionSession('quiz', [dailyQuestion()]);
    a.isDaily = true;
    S.session = a;
    setScreen('play');
  }

  /** Marks today's daily question as done and updates the day series. */
  function finishDaily() {
    if (S.teacher) return;
    const today = localDay(),
      d = P.daily;
    if (d.last === today) return;
    d.streak = d.last === localDay(-1) ? d.streak + 1 : 1;
    d.best = Math.max(d.best, d.streak);
    d.last = today;
  }

  function pageDaily() {
    const uk = S.lang === 'uk',
      q = dailyQuestion(),
      doneToday = P.daily.last === localDay(),
      series =
        P.daily.streak > 0 && (doneToday || P.daily.last === localDay(-1))
          ? `<p class="notice good">${uk ? 'Днів поспіль' : 'Days in a row'}: <b>${P.daily.streak}</b>${P.daily.best > P.daily.streak ? ` · ${uk ? 'рекорд' : 'best'} ${P.daily.best}` : ''}</p>`
          : '';
    return `<h1>${esc(t('missions'))}</h1><div class="battle"><p class="overline">${uk ? 'Питання дня' : 'Question of the day'}</p><p class="lead">${esc(tr(q.q))}</p></div>${series}${doneToday ? `<p class="notice">${uk ? 'Сьогодні вже виконано. Нове питання — завтра.' : 'Done for today. A new question comes tomorrow.'}</p>` : `<button class="bigbutton full" data-act="startDaily">${esc(t('start'))} →</button>`}`;
  }

  function reviewCard() {
    const uk = S.lang === 'uk',
      due = dueMistakes().length,
      total = Object.keys(P.mistakes || {}).length;
    const sub = due
      ? uk
        ? `${countQuestions(due)} на сьогодні`
        : `${due} due today`
      : total
        ? uk
          ? `Наступні повернуться пізніше (${total} у списку)`
          : `More will come back later (${total} in the list)`
        : uk
          ? 'Помилки з тренувань з’являтимуться тут'
          : 'Mistakes from practice will appear here';
    return `<button class="cardbtn ${due ? '' : 'quiet'}" data-act="startReview"><div class="cardrow"><span class="pic" aria-hidden="true">↻</span><span class="grow"><b>${uk ? 'Повторення помилок' : 'Review mistakes'}</b><br><small class="muted">${sub}</small></span><span class="arrow" aria-hidden="true">›</span></div></button>`;
  }
