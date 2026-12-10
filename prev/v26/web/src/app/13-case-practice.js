  // Practice selections are indexed against the unmodified MHP_DATA v0.1.
  // Content is methodological draft, not independent legal certification.
  const wowCaseRefs = Object.freeze(
    [
      [1, 0],
      [1, 5],
      [2, 4],
      [2, 6],
      [3, 0],
      [3, 5],
      [4, 0],
      [4, 1],
      [4, 5],
      [5, 0],
      [5, 2],
      [6, 5],
      [8, 0],
      [8, 2],
      [8, 6],
    ].map(([module, index]) => Object.freeze({ id: `m${module}-q${index}`, module, index })),
  );
  let wowCaseActive = null;
  function wowCaseProgress(p) {
    return wowCaseRefs.filter(c => p.wowCasePracticeV1?.[c.id] === true).length;
  }
  function wowCaseText(uk, en) {
    return S.lang === 'uk' ? uk : en;
  }
  function pageCasePractice() {
    const label = (uk, en) => esc(wowCaseText(uk, en));
    const student = S.teacher && S.studentSnapshot ? S.studentSnapshot.progress : P;
    const solved = wowCaseProgress(student);
    const warning = ''; // owner decision (R2 feedback): no «needs legal review» notice in scenario practice
    if (!wowCaseActive)
      return `<div class="battle"><h1>${label('Ситуаційний практикум МГП', 'IHL scenario practice')}</h1><p>${label('Опрацьовано', 'Completed')}: ${solved}/${wowCaseRefs.length}</p></div>${warning}${wowCaseRefs.map((c,n)=>({c,n})).slice(uxPage*3,(uxPage+1)*3).map(({c,n}) => `<button class="cardbtn" data-case-start="${n}" title="${esc(tr(DATA.modules[c.module - 1].levels[0].control[c.index].q))}"><div class="cardrow"><span class="pic">${student.wowCasePracticeV1?.[c.id] === true ? '✓' : n + 1}</span><span class="grow"><b>${esc(tr(DATA.modules[c.module - 1].title))}</b><br><small>${esc(tr(DATA.modules[c.module - 1].levels[0].control[c.index].q))}</small></span></div></button>`).join('')}${uxPager(wowCaseRefs.length,3)}`;
    const c = wowCaseRefs[wowCaseActive.index],
      q = DATA.modules[c.module - 1].levels[0].control[c.index],
      answer = wowCaseActive.answer;
    const order = wowCaseActive.order || q.o.map((o, n) => n);
    const next = wowCaseActive.index + 1 < wowCaseRefs.length ? wowCaseActive.index + 1 : null;
    return `<div class="battle"><p class="eyebrow">${label('Ситуація', 'Scenario')} ${wowCaseActive.index + 1}/${wowCaseRefs.length}</p><h2>${esc(tr(q.q))}</h2></div>${order.map((n, pos) => `<button class="choice ${(answer !== null || wowDemoAnswer()) && n === q.a ? 'good' : answer === n ? 'bad' : ''}" data-case-answer="${n}" ${answer !== null ? 'disabled' : ''}><span class="letter">${String.fromCharCode(65 + pos)}</span><span>${esc(tr(q.o[n]))}</span></button>`).join('')}${answer === null ? wowDemoHint(tr(q.o[q.a]) + ' — ' + tr(q.why)) : ''}${answer !== null ? `<div class="notice ${answer === q.a ? 'good' : 'bad'}"><b>${label(answer === q.a ? 'Правильно' : 'Неправильно', answer === q.a ? 'Correct' : 'Incorrect')}</b><p>${esc(tr(q.why))}</p><small>${label('Джерело: матеріали курсу WOW, рівень I, модуль', 'Source: WOW course, level I, module')} ${c.module}, ${label('питання', 'question')} ${c.index + 1}. ${label('XP не нараховується.', 'No XP awarded.')}</small></div><div class="result-actions">${next !== null ? `<button class="bigbutton full" data-case-start="${next}">${label('Наступна ситуація', 'Next scenario')} →</button>` : ''}<button class="${next !== null ? 'outline' : 'bigbutton full'}" data-act="caseList">${label('До переліку ситуацій', 'Back to scenarios')}</button></div>` : ''}`;
  }
  /**
   * Answer order is shuffled every time a scenario is opened (owner request after the R2 audit):
   * the learner must recognise the rule, not remember a letter. Correctness is checked by the
   * option's own index, never by its position; a new order differs from the previous one.
   */
  const wowCaseLastOrder = {};
  function wowCaseShuffle(id, n) {
    const base = Array.from({ length: n }, (_, i) => i);
    let order = base;
    for (let tries = 0; tries < 6; tries++) {
      order = shuffle(base);
      if (order.join() !== (wowCaseLastOrder[id] || base.join())) break;
    }
    wowCaseLastOrder[id] = order.join();
    return order;
  }
  function wowCaseStart(index) {
    if (S.screen !== 'casePractice' || !Number.isInteger(index) || !wowCaseRefs[index]) return;
    const c = wowCaseRefs[index],
      q = DATA.modules[c.module - 1].levels[0].control[c.index];
    wowCaseActive = { index, answer: null, order: wowCaseShuffle(c.id, q.o.length) };
    render();
    window.scrollTo(0, 0);
  }
  function wowCaseAnswer(answer) {
    if (S.screen !== 'casePractice' || !wowCaseActive || wowCaseActive.answer !== null) return;
    const c = wowCaseRefs[wowCaseActive.index],
      q = DATA.modules[c.module - 1].levels[0].control[c.index];
    if (!Number.isInteger(answer) || answer < 0 || answer >= q.o.length) return;
    wowCaseActive.answer = answer;
    if (answer === q.a && !S.teacher) {
      const state = progressStore.load();
      if (!state.blocked && !state.pending) {
        P.wowCasePracticeV1 = { ...(P.wowCasePracticeV1 || {}), [c.id]: true };
        save();
      }
    }
    render();
  }

