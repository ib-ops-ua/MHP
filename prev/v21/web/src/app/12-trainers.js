  function pageGameMenu(){return `${uxTitle(t('trainer'),mod().title[S.lang])}<div class="ux-list">${choices.map(([kind])=>uxRow(`data-game="${kind}"`,({quiz:'quiz',tf:'tf',matching:'matching',words:'words',crossword:'crossword'})[kind],t(gameType[kind]),kind==='quiz'?countQuestions(lev().quizzes.length):kind==='tf'?countQuestions(lev().tf.length):kind==='matching'?`6 ${t('pairs')}`:kind==='words'?uxL('7 термінів','7 terms'):uxL('6 слів','6 words'),P.games[`${kind}:${S.level}:${S.mod}`]?'✓':'›')).join('')}${uxRow('data-act="control"','control',t('control'),countQuestions(lev().control.length))}</div>`;}
  /**
   * An exam attempt: 2 questions per module (16 in total). When the bank has more, questions
   * from the previous attempt are used only if there are not enough fresh ones.
   */
  function drawExam(level) {
    const bank = DATA.exams[String(level)] || [],
      seen = new Set(P.examSeen?.[level] || []),
      byModule = new Map();
    for (const q of bank) {
      const m = examItemModule(q);
      if (!byModule.has(m)) byModule.set(m, []);
      byModule.get(m).push(q);
    }
    const picked = [];
    for (const [, items] of [...byModule].sort((x, y) => x[0] - y[0])) {
      const fresh = shuffle(items.filter(q => !seen.has(q.id))),
        old = shuffle(items.filter(q => seen.has(q.id)));
      picked.push(...fresh.concat(old).slice(0, 2));
    }
    return picked;
  }
  function createQuestionSession(type, qs) {
    return {
      type,
      items: shuffle(qs).map(q => {
        let order = shuffle(q.o.map((x, i) => i));
        return { q, order };
      }),
      index: 0,
      answers: {},
      locked: {},
      result: null,
      score: 0,
      attempt: 1,
    };
  }
  function startGame(kind, options = {}) {
    clearTimeout(S.timer);
    S.timer = null;
    if (kind === 'control' && !(S.teacher || S.mod === 0 || P.controls[controlKey(S.mod - 1)])) {
      setToast(t('controlsUnlock'));
      return;
    }
    if (kind === 'exam' && !S.teacher && controlsDone() < 8) {
      setToast(t('examUnlock'));
      return;
    }
    if (kind === 'exam' && !S.teacher && (P.examTries[S.level] || 0) >= 3 && !P.review[S.level]) {
      setToast(t('examLockedAfter'));
      return;
    }
    const L = lev();
    let a;
    if (['quiz', 'control', 'exam'].includes(kind)) {
      a = createQuestionSession(
        kind,
        kind === 'quiz' ? L.quizzes : kind === 'control' ? L.control : drawExam(S.level),
      );
      if (kind === 'exam' && !S.teacher) {
        P.examSeen[S.level] = a.items.map(x => x.q.id).filter(Boolean);
        P.examOpen = S.level; // an attempt is used once the questions have been seen
        save();
      }
      a.attempt = kind === 'exam' ? (P.examTries[S.level] || 0) + 1 : 1;
    } else if (kind === 'tf') {
      a = {
        type: 'tf',
        index: 0,
        items: shuffle(L.tf).map(x => ({ q: x, second: false })),
        answers: {},
        locked: {},
        score: 0,
        errors: 0,
        firstCorrect: 0,
        retryCorrect: 0,
      };
    } else if (kind === 'matching') {
      a = {
        type: 'matching',
        pairs: shuffle(L.matching.map((x, i) => ({ ...x, i }))),
        rightOrder: [],
        selected: null,
        found: [],
        wrong: null,
      };
      a.rightOrder = shuffle(a.pairs.map(p => p.i));
    } else if (kind === 'words') {
      a = {
        type: 'words',
        index: 0,
        words: shuffle(L.words).slice(0, 7),
        selected: [],
        wheel: [],
        excluded: [],
        reveal: '',
        solved: false,
        correct: 0,
        wrong: false,
      };
      setupWord(a);
    } else if (kind === 'crossword') {
      a = { type: 'crossword', chosen: 0, letters: {}, complete: false };
    } else return;
    S.session = a;
    setScreen('play');
    if (!S.teacher && !P.shownHelp[kind]) {
      S.modal = { type: 'help', kind };
      renderOverlay();
    }
  }
  function questionSession() {
    const a = S.session,
      cur = a.items[a.index],
      q = cur.q,
      order = cur.order || [];
    const choice = a.answers[a.index],
      locked = !!a.locked[a.index],
      correct = q.a;
    const good = choice === correct;
    let opts = order
      .map((orig, i) => {
        let state =
          locked && choice === orig
            ? good
              ? 'good'
              : 'bad'
            : locked && !good && correct === orig && (a.type !== 'control' || S.teacher)
              ? 'reveal' // a control is a test: the right answer is not shown after a mistake
              : wowDemoAnswer() && correct === orig
                ? 'good reveal'
                : '';
        if (!locked && choice === orig) state += ' picked';
        let val = q.o[orig];
        return `<button data-answer="${orig}" class="choice ${state}" ${locked ? 'disabled' : ''}><span class="letter">${String.fromCharCode(65 + i)}</span><span>${esc(tr(val))}</span></button>`;
      })
      .join('');
    let explanation = locked
      ? good
        ? `<div class="notice good"><b>✓ ${esc(t('correct'))}</b><div>${esc(tr(q.why))}</div></div>`
        : a.type === 'control' && !S.teacher
          ? `<div class="notice bad"><b>✕ ${esc(t('incorrect'))}</b><br>${S.lang === 'uk' ? 'Пояснення — у теорії модуля.' : 'The explanation is in the module theory.'}</div>`
          : `<div class="notice bad"><b>✕ ${esc(t('incorrect'))}</b><br>${esc(tr(q.why))}</div>`
      : '';
    let toolbar =
      a.type === 'exam'
        ? `<div class="exam-nav">${a.items.map((_, i) => `<button data-qjump="${i}" class="${i === a.index ? 'active' : ''} ${a.answers[i] !== undefined ? 'done' : ''}">${i + 1}</button>`).join('')}</div>`
        : '';
    let next =
      locked && a.type !== 'exam'
        ? `<div class="next-dock"><button class="bigbutton full" data-act="questionNext">${esc(a.index === a.items.length - 1 ? t('finish') : t('next'))} →</button></div>`
        : '';
    return `<div class="steps"><span class="eyebrow">${esc(a.isDaily ? (S.lang === 'uk' ? 'Питання дня' : 'Question of the day') : a.isReview ? (S.lang === 'uk' ? 'Повторення помилок' : 'Mistake review') : t(a.type === 'control' ? 'control' : a.type === 'exam' ? 'exam' : 'quiz'))}</span><div class="progress"><span style="width:${((a.index + 1) / a.items.length) * 100}%"></span></div><b>${a.index + 1}/${a.items.length}</b></div>${toolbar}<div class="panel goldline"><div class="overline">${esc(t('question'))} ${a.index + 1}</div><p class="question">${esc(tr(q.q))}</p>${opts}${explanation}${!locked ? wowDemoHint(tr(q.o[q.a]) + ' — ' + tr(q.why)) : ''}</div>${a.type === 'exam' ? `<div class="notice">${esc(t('examRules'))}</div><div class="buttons"><button class="outline" data-act="examPrev" ${a.index === 0 ? 'disabled' : ''}>← ${esc(t('back'))}</button><button class="outline" data-act="examNext" ${a.index === a.items.length - 1 ? 'disabled' : ''}>${esc(t('next'))} →</button></div><button class="bigbutton full" style="margin-top:13px" data-act="submitExam">🏆 ${esc(t('examSubmit'))}</button>` : next}`;
  }
  function tfPage() {
    let a = S.session,
      cur = a.items[a.index],
      choice = a.answers[a.index],
      locked = a.locked[a.index],
      correct = choice === cur.q.a;
    return `<div class="steps"><span class="eyebrow">${esc(t('truth'))}</span><div class="progress"><span style="width:${((a.index + 1) / a.items.length) * 100}%"></span></div><b>${a.index + 1}/${a.items.length}</b></div><div class="battle">${cur.second ? `<span class="requeue-tag">↻ ${S.lang === 'uk' ? 'Друга спроба' : 'Second try'}</span>` : ''}<p class="question">${esc(tr(cur.q.q))}</p></div><div class="truth-row"><button data-tf="true" class="true ${locked && choice === true ? (correct ? 'correct' : 'incorrect') : S.teacher && S.teacherAuto && cur.q.a === true ? 'correct' : ''}" ${locked ? 'disabled' : ''}>✓ ${esc(t('true'))}</button><button data-tf="false" class="false ${locked && choice === false ? (correct ? 'correct' : 'incorrect') : S.teacher && S.teacherAuto && cur.q.a === false ? 'correct' : ''}" ${locked ? 'disabled' : ''}>✕ ${esc(t('false'))}</button></div>${wowDemoHint((cur.q.a ? t('true') : t('false')) + ' — ' + tr(cur.q.why))}${locked ? `<div class="notice ${correct ? 'good' : 'bad'}">${correct ? '✓' : '✕'} ${esc(correct ? t('correct') : t('incorrect'))}<br>${esc(tr(cur.q.why))}${!correct && !cur.second ? `<span class="requeue">↻ ${S.lang === 'uk' ? '+1 на повтор: це твердження повернеться в кінці раунду' : '+1 to review: this statement comes back at the end of the round'}</span>` : ''}</div><div class="next-dock"><button class="bigbutton full" data-act="questionNext">${esc(t('next'))} →</button></div>` : ''}`;
  }
  function matchingPage() {
    let a = S.session,
      correct = a.found.length,
      byId = new Map(a.pairs.map(p => [p.i, p])),
      demo = i => (wowDemoAnswer() ? `<b class="wow-pair-label">${i + 1}</b> ` : ''),
      auto = S.teacher && S.teacherAuto;
    // A found pair becomes one card (term + meaning) at the top; the open cards stay in two
    // columns below, so what is left to match is always together (tester 07.12.2026).
    const done = a.found.filter(i => byId.has(i)).map(i => {
      const p = byId.get(i);
      return `<div class="match-pair${i === a.lastFound ? ' fresh' : ''}"><button class="match-card good" data-matchleft="${i}" disabled>${demo(i)}${esc(tr(p.a))}</button><span class="match-link" aria-hidden="true">⟷</span><button class="match-card good" data-matchright="${i}" disabled>${demo(i)}${esc(tr(p.b))}</button></div>`;
    });
    const left = a.pairs.filter(p => !a.found.includes(p.i)),
      right = a.rightOrder.filter(i => !a.found.includes(i));
    return `<h2>${esc(t('matches'))}</h2><p class="lead">${esc(t('matchHelp'))}</p><div class="steps"><span class="eyebrow">${esc(t('shown'))}</span><div class="progress"><span style="width:${(correct / 6) * 100}%"></span></div><b>${correct}/6</b></div><div class="match-board">${done.length ? `<div class="match-done">${done.join('')}</div>` : ''}${left.length ? `<div class="match-area" style="--match-rows:${left.length}"><div class="match-col">${left.map(p => `<button class="match-card ${auto ? 'good' : a.selected === p.i ? 'active' : ''} ${a.wrong === p.i ? 'bad' : ''}" data-matchleft="${p.i}">${demo(p.i)}${esc(tr(p.a))}</button>`).join('')}</div><div class="match-col">${right
      .map(i => `<button class="match-card ${auto ? 'good' : ''}" data-matchright="${i}">${demo(i)}${esc(tr(byId.get(i).b))}</button>`)
      .join('')}</div></div>` : ''}</div>${correct === 6 ? `<div class="notice good">✓ ${esc(t('complete'))}</div><div class="next-dock"><button class="bigbutton full" data-act="completeGame">${esc(t('next'))} →</button></div>` : ''}`;
  }
  const ukAbc = 'АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩИІЇЄЮЯ';
  const enabc = 'ABCDEGHIJKLMNOPRSTUVWXYZ';
  function setupWord(a) {
    let term = tr(a.words[a.index].term)
      .toUpperCase()
      .replace(/[^\p{L}]/gu, '');
    let chars = Array.from(term),
      extra = 2 + S.level,
      alpha = S.lang === 'uk' ? ukAbc : enabc;
    let pool = shuffle(chars.concat(Array.from({ length: extra }, () => alpha[rand(alpha.length)])));
    a.wheel = pool;
    a.selected = [];
    a.excluded = [];
    a.reveal = '';
    a.solved = false;
    a.skipped = false;
    a.wrong = false;
  }
  function wordPage() {
    let a = S.session,
      word = a.words[a.index],
      term = tr(word.term)
        .toUpperCase()
        .replace(/[^\p{L}]/gu, ''),
      count = a.wheel.length,
      sel = a.selected.map(i => a.wheel[i]),
      size = Math.min(47, Math.max(31, Math.floor(600 / count))),
      radius = count >= 15 ? 113 : 105;
    return `<div class="steps"><span class="eyebrow">${esc(t('words'))}</span><div class="progress"><span style="width:${(a.index / 7) * 100}%"></span></div><b>${a.index + 1}/7</b></div><div class="panel goldline"><b>${esc(t('wordClue'))}</b><p class="lead">${esc(tr(word.hint))}</p>${wowDemoHint(tr(word.term))}</div><div id="wordSlot" class="word-slot ${a.solved ? 'good' : a.wrong ? 'bad' : ''}" style="--n:${Array.from(term).length}">${Array.from({ length: Array.from(term).length }, (_, i) => `<b>${esc(sel[i] || a.reveal[i] || '')}</b>`).join('')}</div><div class="wheel-wrap"><div class="wheel" id="wheel"><svg class="path" id="wordPath" viewBox="0 0 330 298"></svg>${a.wheel
      .map((letter, i) => {
        let theta = (2 * Math.PI * i) / count - Math.PI / 2;
        let x = 50 + ((Math.cos(theta) * radius) / 330) * 100,
          y = 50 + ((Math.sin(theta) * radius) / 298) * 100;
        return `<button data-wletter="${i}" type="button" class="wletter ${a.selected.includes(i) ? 'sel' : ''} ${a.excluded.includes(i) ? 'off' : ''}" style="left:${x}%;top:${y}%;width:${size}px;height:${size}px;margin-left:-${size / 2}px;margin-top:-${size / 2}px;font-size:${Math.round(size * 0.53)}px">${esc(letter)}</button>`;
      })
      .join(
        '',
      )}</div></div><div class="hintbar"><button aria-label="${esc(t('shuffle'))}" title="${esc(t('shuffle'))}" data-hint="shuffle">⤨</button><button aria-label="${esc(t('remove'))}" title="${esc(t('remove'))}" data-hint="remove">−</button><button aria-label="${esc(t('hint'))}" title="${esc(t('hint'))}" data-hint="reveal">💡</button><button aria-label="${esc(t('skipWord'))}" title="${esc(t('skipWord'))}" data-hint="skip">⇥</button></div><p class="tiny muted" style="text-align:center;margin:12px 0">${esc(t('wordReminder'))}</p>${a.solved ? `<div class="notice good">✓ ${esc(t('correct'))}<br>${esc(tr(word.hint))}</div><button class="bigbutton full" data-act="wordNext">${esc(a.index === 6 ? t('finish') : t('next'))} →</button>` : ''}${a.wrong ? `<div class="notice bad">✕ ${esc(t('wrongWord'))}</div>` : ''}`;
  }
  function cwData() {
    return lev().crossword[S.lang];
  }
  function cwKeys(e) {
    return Array.from(e.word).map(
      (_, i) => `${e.row + (e.dir === 'd' ? i : 0)}_${e.col + (e.dir === 'a' ? i : 0)}`,
    );
  }
  function cwWordState(e) {
    let a = S.session,
      keys = cwKeys(e),
      letters = keys.map(k => a.letters[k] || '');
    if (letters.some(x => !x)) return { state: 'typing', wrong: [] };
    let ans = Array.from(e.word),
      wrong = keys.filter((k, i) => letters[i] !== ans[i]);
    return { state: wrong.length ? 'bad' : 'good', wrong };
  }
  function cwAll() {
    return cwData().entries.every(e => cwWordState(e).state === 'good');
  }
  function cwSelected() {
    return cwData().entries[S.session.chosen];
  }
  function cwCells() {
    let d = cwData(),
      cells = new Map();
    d.entries.forEach((entry, i) =>
      cwKeys(entry).forEach((k, j) => {
        if (!cells.has(k)) cells.set(k, []);
        cells.get(k).push({ i, j });
      }),
    );
    return cells;
  }
  function cwNumber(e) {
    const seen = new Map();
    for (const x of cwData().entries) {
      const k = `${x.row}_${x.col}`;
      if (!seen.has(k)) seen.set(k, seen.size + 1);
    }
    return seen.get(`${e.row}_${e.col}`);
  }
  function crosswordPage() {
    let d = cwData(),
      a = S.session,
      cells = cwCells(),
      cols = Math.max(...d.grid.map(row => Array.from(row).length)),
      rows = d.grid.length,
      starts = new Map();
    // One number per start cell; an across and a down word starting together share it.
    d.entries.forEach(e => {
      const k = `${e.row}_${e.col}`;
      if (!starts.has(k)) starts.set(k, starts.size + 1);
    });
    let solved = d.entries.filter(e => cwWordState(e).state === 'good').length;
    let html = `<div class="steps"><span class="eyebrow">${esc(t('cross'))}</span><div class="progress"><span style="width:${(solved / 6) * 100}%"></span></div><b id="crossCount">${solved}/6</b></div>@@CWHEAD@@<div class="cross-scroll"><div class="cw-grid" style="--cols:${cols};grid-template-columns:repeat(${cols},var(--cw));grid-template-rows:repeat(${rows},var(--cw))">`;
    for (let r = 0; r < rows; r++)
      for (let c = 0; c < cols; c++) {
        let k = `${r}_${c}`;
        if (!cells.has(k)) {
          html += '<div class="cw-blank"></div>';
          continue;
        }
        let entries = cells.get(k),
          correct = entries.some(({ i }) => cwWordState(d.entries[i]).state === 'good'),
          wrong = entries.some(({ i }) => cwWordState(d.entries[i]).wrong.includes(k));
        let cls = correct ? 'good' : wrong ? 'bad' : entries.some(x => x.i === a.chosen) ? 'selected' : '';
        html += `<div class="cw-cell ${cls}">${starts.has(k) ? `<span class="num">${starts.get(k)}</span>` : ''}<input type="text" maxlength="1" data-cw="${k}" inputmode="text" autocomplete="off" autocapitalize="characters" spellcheck="false" value="${esc(a.letters[k] || '')}"${wowDemoAnswer() ? ` placeholder="${esc(Array.from(d.grid[r])[c] || '')}"` : ''} aria-label="${esc(t('cross'))} ${r + 1}:${c + 1}"></div>`;
      }
    const head = `<div class="cw-head"><div class="ux-clue-tabs">${d.entries.map((e,i)=>`<button class="${a.chosen===i?'on':''}" data-cwclue="${i}">${cwNumber(e)} ${e.dir==='a'?'→':'↓'}</button>`).join('')}</div><div class="ux-clues">${d.entries
      .map((e, i) => {
        let st = cwWordState(e).state;
        return `<button data-cwclue="${i}" class="clue ${a.chosen === i ? 'sel' : 'ux-clue-hidden'} ${st === 'good' ? 'good' : ''}"><span class="id">${cwNumber(e)} ${e.dir === 'a' ? '→' : '↓'}</span><span>${esc(e.clue)}${wowDemoAnswer() ? `<br><b class="wow-demo-word">${esc(e.word)}</b>` : ''}</span></button>`;
      })
      .join('')}</div></div>`;
    html = html.replace('@@CWHEAD@@', () => head);
    html += `</div></div><div id="crossFeedback"></div>${solved === 6 ? `<div class="notice good">✓ ${esc(t('crossComplete'))}</div><div class="next-dock"><button class="bigbutton full" data-act="completeGame">${esc(t('next'))} →</button></div>` : ''}<details class="cw-settings"><summary>${S.lang === 'uk' ? 'Як заповнювати' : 'How to fill in'}</summary><p class="tiny muted">${esc(t('crossPick'))}</p><div class="buttons"><button class="outline" data-crossmode="auto" ${P.settings.autoCross ? 'disabled' : ''}>${esc(t('auto'))}</button><button class="outline" data-crossmode="manual" ${!P.settings.autoCross ? 'disabled' : ''}>${esc(t('manual'))}</button></div></details>`;
    return html;
  }
  function pagePlay() {
    if (!S.session) return `<p>${esc(t('empty'))}</p>`;
    let a = S.session;
    let body = ['quiz', 'control', 'exam'].includes(a.type)
      ? questionSession()
      : a.type === 'tf'
        ? tfPage()
        : a.type === 'matching'
          ? matchingPage()
          : a.type === 'words'
            ? wordPage()
            : a.type === 'crossword'
              ? crosswordPage()
              : '';
    return `<div class="ux-help"><button class="outline ghost" data-act="help">${uxImg('help')} ${esc(t('help'))}</button></div>${body}`;
  }
  function pageTrials() {
    let passed = controlsDone();
    let best = P.best['examLast' + S.level] || P.exams[String(S.level)];
    return `<div class="battle"><div class="overline">${esc(t('trials'))} · ${esc(t('level'))} ${['I', 'II', 'III', 'IV'][S.level - 1]}</div><h1>🏆 ${esc(t('exam'))}</h1><p class="lead">${esc(t('examStart'))}</p></div><div class="panel goldline"><div class="steps"><b>${esc(t('passNext'))}</b><div class="progress"><span style="width:${(passed / 8) * 100}%"></span></div><b>${passed}/8</b></div><p class="lead">${esc(t('examRules'))}</p><p class="muted">${esc(t('minRequired'))}: ${DATA.examPass[S.level - 1]}/16</p><p class="muted">${esc(t('attempt'))}: ${Math.min(3, (P.examTries[S.level] || 0) + 1)}/3</p>${best ? `<div class="notice ${best.passed ? 'good' : 'bad'}">${esc(t('score'))}: ${best.correct}/16 — ${best.percent}%</div>` : ''}</div>${passed < 8 && !S.teacher ? `<div class="notice gold">🔒 ${esc(t('examUnlock'))}</div><button class="outline full" data-nav="map">${esc(t('map'))}</button>` : (P.examTries[S.level] || 0) >= 3 && !P.review[S.level] && !S.teacher ? `<div class="notice bad">${esc(t('examLockedAfter'))}${examReviewQueue().length ? `<br><b>${examReviewQueue().map(m => m + 1).join(', ')}</b>` : ''}</div><button class="bigbutton full" data-act="reviewStart">${esc(t('reviewTheory'))}</button>` : `<button class="bigbutton full" data-game="exam">${esc(t('start'))} →</button>`}<p class="footnote">${esc(t('sourceLimited'))}</p>`;
  }
  /**
   * Exam report. After a pass (or in teacher mode) it shows every answer with the explanation.
   * After a fail it shows only which questions were right and which modules to re-read: the
   * answer key would let the next attempt be passed by memory instead of knowledge.
   */
  function examReport(a, passed) {
    const full = passed || S.teacher;
    const rows = a.items
      .map((item, i) => {
        const ans = a.answers[i],
          ok = item.q.a === ans,
          modNo = examItemModule(item.q) + 1;
        const detail = full
          ? `<p class="tiny muted">${esc(t('yourAnswer'))}: ${esc(tr(item.q.o[ans] || ''))}</p>${!ok ? `<p class="tiny">✓ ${esc(t('rightAnswer'))}: ${esc(tr(item.q.o[item.q.a]))}</p>` : ''}<p class="tiny muted">${esc(tr(item.q.why))}</p>`
          : `<p class="tiny muted">${S.lang === 'uk' ? 'Модуль' : 'Module'} ${modNo}</p>`;
        return `<div class="reportline"><div><b>${i + 1}. ${esc(tr(item.q.q))}</b>${detail}</div><span class="mark ${ok ? 'ok' : 'no'}" aria-label="${esc(ok ? t('correct') : t('incorrect'))}">${ok ? '✓' : '✕'}</span></div>`;
      })
      .join('');
    const queue = full ? [] : examReviewQueue();
    const review = queue.length
      ? `<div class="notice gold"><b>${S.lang === 'uk' ? 'Повтори теорію модулів' : 'Review the theory of these modules'}:</b> ${queue
          .map(m => `${m + 1}. ${esc(DATA.modules[m].title[S.lang])}`)
          .join('; ')}</div>`
      : '';
    const wrong = a.items.filter((item, i) => item.q.a !== a.answers[i]).length;
    return `${review}<details class="panel review-fold"><summary><b>${esc(t('reviewAnswers'))}</b><small>${S.lang === 'uk' ? `${a.items.length} питань, помилок: ${wrong}` : `${a.items.length} questions, mistakes: ${wrong}`}</small></summary>${rows}</details>`;
  }
  function pageResult() {
    let a = S.session,
      res = a.result || {};
    let isExam = a.type === 'exam',
      passed = res.passed;
    const art = passed ? artIcon('result_success', 'result-ico') : artIcon('review', 'result-ico');
    return `<div class="battle result-card ${passed ? 'is-pass' : 'is-retry'}" style="text-align:center"><div class="result-burst">${art}</div><h1>${esc(passed ? (isExam ? t('examPassed') : a.type === 'control' ? t('pass') : t('practicePass')) : isExam ? t('examFailed') : a.type === 'control' ? t('fail') : t('practiceFail'))}</h1><div class="rank-name" style="margin:10px">${res.percent ?? 0}%</div><p class="lead">${esc(t('score'))}: ${res.correct ?? 0}/${res.total ?? 0}</p></div>${res.reward > 0 ? `<div class="notice good">+ ${res.reward} XP</div>` : a.isReview || a.isDaily ? `<p class="muted tiny">${S.lang === 'uk' ? 'Повторення і питання дня — без XP: вони для пам’яті, не для рахунку.' : 'Mistake review and the daily question give no XP: they build memory, not score.'}</p>` : ''}${a.type === 'tf' && res.retryCorrect ? `<p class="notice">${S.lang === 'uk' ? 'Виправлено з другої спроби' : 'Corrected on the second try'}: ${res.retryCorrect}</p>` : ''}${resultActions(a, passed, isExam)}${isExam ? examReport(a, passed) : ''}`;
  }
  /** A short burst of colour when something is passed (CSS hides it with reduced motion). */
  function celebrate() {
    if (S.teacher || document.querySelector('.confetti')) return;
    const box = document.createElement('div');
    box.className = 'confetti';
    box.setAttribute('aria-hidden', 'true');
    const colors = ['#FFC531', '#2E8BFF', '#3CCB6E', '#FF5D8F', '#8C6BFF', '#FFFFFF'];
    for (let i = 0; i < 70; i++) {
      const c = document.createElement('i');
      c.style.left = Math.random() * 100 + 'vw';
      c.style.background = colors[i % colors.length];
      c.style.animationDelay = Math.random() * 0.4 + 's';
      c.style.animationDuration = 1.2 + Math.random() * 0.9 + 's';
      box.append(c);
    }
    document.body.append(box);
    setTimeout(() => box.remove(), 2600);
  }
  /** One obvious next step on every result screen, plus a quieter way back. */
  function resultActions(a, passed, isExam) {
    const uk = S.lang === 'uk';
    const primary = (attrs, label) => `<button class="bigbutton full" ${attrs}>${label} →</button>`;
    const secondary = (attrs, label) => `<button class="outline" ${attrs}>${label}</button>`;
    let main = '',
      alt = [];
    if (a.isDaily || a.isReview) {
      main = primary('data-nav="practice"', uk ? 'До практики' : 'Back to practice');
    } else if (isExam) {
      if (passed) main = primary('data-nav="career"', esc(t('viewCareer')));
      else
        main = `<div class="buttons"><button class="bigbutton" data-act="reviewStart">${esc(t('reviewTheory'))}</button><button class="outline" data-game="exam" ${(P.examTries[S.level] || 0) >= 3 ? 'disabled' : ''}>${esc(t('retry'))}</button></div>`;
    } else if (a.type === 'control') {
      if (passed) {
        const next = S.mod + 1;
        main =
          next < DATA.modules.length
            ? primary(`data-module="${next}"`, (uk ? 'Модуль ' : 'Module ') + (next + 1))
            : primary('data-nav="trials"', uk ? 'Підсумковий іспит' : 'Final exam');
        alt.push(secondary('data-nav="career"', esc(t('viewCareer'))));
      } else {
        main = primary('data-act="theoryRestart"', uk ? 'Повторити теорію модуля' : 'Review the module theory');
        alt.push(secondary('data-act="retryControl"', esc(t('again'))));
      }
    } else {
      const order = ['quiz', 'tf', 'matching', 'words', 'crossword'];
      if (!passed) main = primary(`data-game="${a.type}"`, uk ? 'Спробувати ще раз' : 'Try again');
      else {
        const nextGame = order.find(g => g !== a.type && !P.games[`${g}:${S.level}:${S.mod}`]);
        main = nextGame
          ? primary(`data-game="${nextGame}"`, (uk ? 'Далі: ' : 'Next: ') + esc(gameTitle(nextGame)))
          : primary('data-act="control"', uk ? 'Контроль модуля' : 'Module assessment');
      }
      alt.push(secondary('data-nav="games"', '← ' + (uk ? 'До тренувань' : 'Back to practice')));
    }
    if (!a.isDaily && !a.isReview && !isExam) alt.push(secondary('data-nav="module"', '← ' + esc(t('toModule'))));
    return `<div class="result-actions">${main}${alt.length ? `<div class="buttons">${alt.join('')}</div>` : ''}</div>`;
  }

