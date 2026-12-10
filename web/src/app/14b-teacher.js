  // ---------------------------------------------------------------- teacher (instructor) mode
  //
  // Opened by 5 taps on the rank badge within 10 seconds, then the code ІСК8102 (ICK8102).
  // The window stops learners from opening the code prompt by accident; it is not a security
  // boundary (the code ships in the app). Teacher mode is read-only: it works on a demo copy
  // in which every module, control, exam and award is open, every answer is shown, and the
  // learner's stored progress is never written (save() refuses while S.teacher is set).

  const TEACHER_TAPS = 5;
  const TEACHER_WINDOW_MS = 10_000;
  let rankTaps = 0;
  let rankTapStart = 0;

  function onRankTap(now = performance.now()) {
    if (S.teacher) {
      openProgressOverview();
      return;
    }
    if (!rankTaps || now - rankTapStart > TEACHER_WINDOW_MS) {
      rankTaps = 0;
      rankTapStart = now;
    }
    rankTaps++;
    if (rankTaps >= TEACHER_TAPS) {
      rankTaps = 0;
      S.modal = { type: 'teacher' };
      renderOverlay();
      setTimeout(() => $('#teacherField')?.focus(), 0);
      return;
    }
    // Owner rule (R2 feedback): the rank badge always leads to «Мій прогрес → Огляд», from any
    // screen. A running test asks first (confirmExit), so an attempt is never lost silently.
    openProgressOverview();
  }
  function openProgressOverview() {
    if (S.modal) return;
    if (S.screen === 'play') {
      confirmExit('career');
      return;
    }
    if (S.screen === 'career') {
      uxTab = 0;
      uxPage = 0;
      uxAward = '';
      uxSection = 'overview';
      render();
      return;
    }
    setScreen('career');
  }

  /** Accepts the code typed in Cyrillic or Latin letters, any case, with stray spaces. */
  function teacherCodeOk(input) {
    const lookalike = { І: 'I', С: 'C', К: 'K', і: 'I', с: 'C', к: 'K' };
    const norm = String(input || '')
      .replace(/\s+/g, '')
      .replace(/[ІСКіск]/g, c => lookalike[c])
      .toUpperCase();
    return norm === 'ICK8102';
  }

  /** A copy of the learner's progress with everything completed, for demonstration only. */
  function teacherDemoView(p) {
    const demo = JSON.parse(JSON.stringify(p));
    for (let l = 1; l <= 4; l++) {
      for (let m = 0; m < DATA.modules.length; m++) demo.controls[`${l}-${m}`] = true;
      demo.exams[String(l)] = { passed: true, correct: 16, percent: 100 };
      demo.review[l] = true;
      demo.examTries[l] = 0;
    }
    demo.wowCasePracticeV1 = Object.fromEntries(wowCaseRefs.map(c => [c.id, true]));
    return demo;
  }

  function enterTeacher() {
    if (S.teacher) return; // never overwrite the saved learner snapshot
    S.studentSnapshot = Object.freeze({
      progress: P,
      reviewPendingLevel: S.reviewPendingLevel,
      level: S.level,
      lang: S.lang,
    });
    P = teacherDemoView(P);
    S.reviewPendingLevel = null;
    S.session = null;
    S.teacher = true;
    S.teacherAuto = true; // answers are shown automatically on every entry
    S.modal = null;
    setScreen('career');
  }

  function exitTeacher() {
    S.teacher = false;
    const snap = S.studentSnapshot;
    S.studentSnapshot = null;
    if (!snap) return;
    P = snap.progress;
    if (!wowProfileWriter.check(P)) P = wowProfileWriter.adopt();
    S.reviewPendingLevel = snap.reviewPendingLevel;
    S.level = snap.level;
    S.lang = snap.lang;
  }

  /** No permanent marker: only instructors know the code (owner decision, 0.7). */
  function teacherBadge() {
    return S.teacher ? `<div class="ux-teacher">${uxL('Режим викладача · демонстрація','Instructor mode · demo')}</div>` : '';
  }
