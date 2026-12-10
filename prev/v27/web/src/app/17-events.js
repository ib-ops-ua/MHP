  /** After an answer, bring the explanation into view above the docked «Далі» button. */
  function showFeedback() {
    const n = document.querySelector('#stage .notice.good, #stage .notice.bad');
    if (n && n.scrollIntoView) n.scrollIntoView({ block: 'nearest', behavior: P.settings.reduce ? 'auto' : 'smooth' });
  }
  const app = $('#app');
  app.addEventListener('input', ev => {
    if (ev.target.id === 'libSearch') {
      // Full-text search runs over 6 MB of text: wait until typing pauses (weak phones stay smooth).
      S.libQ = ev.target.value.slice(0, 80);
      S.libOpen = {};
      clearTimeout(window.__libSearchT);
      window.__libSearchT = setTimeout(() => S.screen === 'library' && libRefresh(), normQ(S.libQ).length >= 2 ? 250 : 0);
      return;
    }
    if (ev.target.id !== 'glossSearch') return;
    S.glossQ = ev.target.value.slice(0, 60);
    uxPage = 0;
    render();
  });
  app.addEventListener('click', ev => {
    if (matchDragJustEnded()) {
      ev.preventDefault();
      return;
    }
    let b = ev.target.closest('button');
    if (!b || b.disabled) return;
    let ds = b.dataset;
    if (b.id === 'brand') {
      if (S.screen === 'play') confirmExit('home');
      else setScreen('home');
      return;
    }
    if (b.id === 'langBtn') {
      S.levelOpen = false;
      S.langOpen = !S.langOpen;
      render();
      return;
    }
    if (b.id === 'levelBtn') {
      S.langOpen = false;
      S.levelOpen = !S.levelOpen;
      render();
      return;
    }
    if (b.id === 'rankBtn' || ds.act === 'rankTap') {
      onRankTap();
      return;
    }
    if (ds.lang) {
      S.langOpen = false;
      if (!['uk', 'en'].includes(ds.lang)) return;
      if (S.screen === 'play') {
        S.modal = { type: 'confirm', target: 'map', nextLang: ds.lang };
        renderOverlay();
        return;
      }
      S.lang = ds.lang;
      save();
      render();
      return;
    }
    if (ds.level) {
      let nextLevel = Math.max(1, Math.min(4, +ds.level));
      S.levelOpen = false;
      if (S.screen === 'play') {
        S.modal = { type: 'confirm', target: 'map', nextLevel };
        renderOverlay();
        return;
      }
      S.level = nextLevel;
      S.lesson = 0;
      save();
      render();
      return;
    }
    if (ds.onlevel) {
      S.level = +ds.onlevel;
      save();
      render();
      return;
    }
    if (ds.module !== undefined) {
      S.mod = +ds.module;
      S.lesson = 0;
      setScreen('module');
      return;
    }
    if (ds.nav) {
      let target = ds.nav === 'games' ? 'gameMenu' : ds.nav;
      if (ds.nav === 'games' && S.mod < 0) S.mod = 0;
      if (S.screen === 'play') confirmExit(target);
      else setScreen(target);
      return;
    }
    if (ds.caseStart !== undefined) {
      wowCaseStart(+ds.caseStart);
      return;
    }
    if (ds.caseAnswer !== undefined) {
      wowCaseAnswer(+ds.caseAnswer);
      return;
    }
    if (ds.game) {
      startGame(ds.game);
      return;
    }
    if (ds.moduleTarget !== undefined && ['openTheory', 'openTraining', 'openControl'].includes(ds.act)) {
      // learning-path nodes: open a step of a module directly
      S.mod = +ds.moduleTarget;
      S.lesson = 0;
      if (ds.act === 'openTheory') setScreen('theory');
      else if (ds.act === 'openTraining') setScreen('gameMenu');
      else startGame('control');
      return;
    }
    if (ds.act) {
      if (libSearchAction(ds.act, ds) || lawAction(ds.act, ds)) return;
      processAct(ds.act);
      return;
    }
    if (ds.answer !== undefined) {
      answerQuestion(+ds.answer);
      showFeedback();
      return;
    }
    if (ds.tf !== undefined) {
      answerTF(ds.tf === 'true');
      showFeedback();
      return;
    }
    if (ds.matchleft !== undefined) {
      matchPick('left', +ds.matchleft);
      return;
    }
    if (ds.matchright !== undefined) {
      matchPick('right', +ds.matchright);
      return;
    }
    if (ds.wletter !== undefined) {
      if (!S.wheelDragging) wordSelect(+ds.wletter);
      return;
    }
    if (ds.hint) {
      hintAction(ds.hint);
      return;
    }
    if (ds.cwclue !== undefined) {
      crossPickWord(+ds.cwclue);
      return;
    }
    if (ds.crossmode) {
      P.settings.autoCross = ds.crossmode === 'auto';
      save();
      render();
      return;
    }
    if (ds.qjump !== undefined && S.session?.type === 'exam') {
      S.session.index = +ds.qjump;
      render();
      return;
    }
    if (ds.setting) {
      P.settings[ds.setting] = !P.settings[ds.setting];
      save();
      render();
      return;
    }
  });
  app.addEventListener('input', ev => {
    if (ev.target.id === 'nick') S.introNick = ev.target.value; // survives re-renders (e.g. level pick)
    if (ev.target.matches('[data-cw]')) inputCross(ev.target);
  });
  app.addEventListener(
    'focusin',
    ev => {
      if (ev.target.matches('[data-cw]')) {
        selectCell(ev.target);
      }
    },
    true,
  );
  app.addEventListener('keydown', ev => {
    if (ev.key === 'Escape' && S.modal) {
      S.modal = null;
      renderOverlay();
      return;
    }
    if (ev.target.matches('[data-cw]') && ev.key === 'Backspace' && !ev.target.value) {
      let keys = cwKeys(cwSelected()),
        i = keys.indexOf(ev.target.dataset.cw);
      if (i > 0) {
        let prev = $(`[data-cw="${keys[i - 1]}"]`);
        prev?.focus();
        prev?.select();
      }
    }
  });
  // Tap and pointer swipe both work: dragging across letter buttons selects them in order.
  let drag = null;
  app.addEventListener('pointerdown', ev => {
    let target = ev.target.closest('[data-wletter]');
    if (target && S.session?.type === 'words') {
      drag = { pointer: ev.pointerId, moved: false, visited: [], start: +target.dataset.wletter };
      target.parentElement.setPointerCapture?.(ev.pointerId);
      const a = S.session;
      if (!a.selected.length) {
        wordSelect(+target.dataset.wletter);
      } else if (!a.selected.includes(+target.dataset.wletter)) wordSelect(+target.dataset.wletter);
    }
  });
  app.addEventListener('pointermove', ev => {
    if (!drag || ev.pointerId !== drag.pointer || S.session?.type !== 'words') return;
    drag.moved = true;
    S.wheelDragging = true;
    let hit = document.elementFromPoint(ev.clientX, ev.clientY)?.closest('[data-wletter]');
    if (hit && S.session?.type === 'words') wordSelect(+hit.dataset.wletter);
  });
  app.addEventListener('pointerup', ev => {
    if (drag && drag.pointer === ev.pointerId) {
      S.wheelDragging = false;
      drag = null;
    }
  });
  app.addEventListener('pointercancel', () => {
    drag = null;
    S.wheelDragging = false;
  });
  // Called by the Android wrapper for every system Back; true = handled inside the app.
  document.addEventListener('keydown', ev => {
    if (ev.key === 'Enter' && ev.target?.id === 'teacherField') {
      ev.preventDefault();
      processAct('activateTeacher');
    }
  });
  // Dialogs: Escape closes, Tab stays inside, focus moves into a dialog when it opens.
  document.addEventListener('keydown', ev => {
    if (!S.modal) return;
    if (ev.key === 'Escape') {
      ev.preventDefault();
      back();
      return;
    }
    if (ev.key !== 'Tab') return;
    const f = [...document.querySelectorAll('#overlay button, #overlay input, #overlay [tabindex]')].filter(e => !e.disabled);
    if (!f.length) return;
    const i = f.indexOf(document.activeElement);
    if (i < 0 || (ev.shiftKey && i === 0) || (!ev.shiftKey && i === f.length - 1)) {
      ev.preventDefault();
      (ev.shiftKey ? f[f.length - 1] : f[0]).focus();
    }
  });
  new MutationObserver(() => {
    if (!S.modal || document.activeElement?.closest('#overlay')) return;
    const first = document.querySelector('#overlay input, #overlay button');
    if (first) first.focus({ preventScroll: true });
  }).observe(document.getElementById('overlay'), { childList: true, subtree: true });
  window.MHPBack = () => back() === true;
  if (!initialProgress.blocked && !initialProgress.pending) P.visits++;
  render();
  // The Android launch screen stays until this first screen has been painted.
  requestAnimationFrame(() => requestAnimationFrame(() => hostCall('appReady')));
  S.awardIds = earnedAwardIds(P); // awards earned from now on are announced once
  if (!initialProgress.blocked && Number(P.examOpen) >= 1 && Number(P.examOpen) <= 4) {
    // the app was closed or reloaded during an exam
    abandonExam(Number(P.examOpen), (P.examSeen[P.examOpen] || []).map(id => (DATA.exams[String(P.examOpen)] || []).find(q => q.id === id)).filter(Boolean));
  }
  if (initialProgress.blocked) handleBlockedStart();
  else {
    if (initialProgress.pending) showProgressWarning();
    // Keep unreadable copies before the next save repairs them from the good one.
    for (const c of progressStore.damagedCopies()) quarantineProgress(c.name, c.raw);
  }
})();
