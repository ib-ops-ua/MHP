  function answerQuestion(i) {
    let a = S.session;
    if (!a || S.screen !== 'play' || a.result || !['quiz', 'control', 'exam'].includes(a.type)) return;
    let cur = a.items[a.index];
    if (!cur || !cur.order.includes(i)) return;
    if (a.type !== 'exam' && a.locked[a.index]) return;
    a.answers[a.index] = i;
    if (a.type === 'exam') {
      render();
      return;
    }
    a.locked[a.index] = true;
    noteAnswer(cur.q, i === cur.q.a, a);
    setTimeout(() => announce(i === cur.q.a ? t('correct') : t('incorrect')), 0);
    if (i === cur.q.a) {
      a.score++;
      soundEffect(true);
      render();
    } else {
      soundEffect(false);
      render();
    }
  }
  function questionNext() {
    let a = S.session;
    if (!a || S.screen !== 'play' || a.result || !a.locked[a.index]) return;
    clearTimeout(S.timer);
    S.timer = null;
    if (a.index < a.items.length - 1) {
      a.index++;
      render();
    } else finishQuestionSet();
  }
  function finishQuestionSet() {
    let a = S.session;
    if (
      !a ||
      S.screen !== 'play' ||
      a.result ||
      !a.items?.length ||
      !a.items.every((item, i) => item.order.includes(a.answers[i]))
    )
      return;
    let count = a.items.length,
      correct = a.items.filter((item, i) => item.q.a === a.answers[i]).length,
      percent = Math.round((100 * correct) / count);
    let type = a.type;
    if (type === 'quiz') {
      const threshold = DATA.passPct[S.level - 1],
        passed = Number.isFinite(threshold) && threshold > 0 && percent >= threshold;
      // XP rewards mastery of a module's practice set; review and the daily question are free.
      const reward = passed && !a.isReview && !a.isDaily ? addXP(60, `quiz:${S.level}:${S.mod}`) : 0;
      if (a.isDaily) finishDaily();
      S.session.result = { passed, correct, total: count, percent, reward };
      if (!S.teacher) save();
      setScreen('result');
      return;
    }
    if (type === 'control') {
      let old = rankIndex(),
        threshold = DATA.passPct[S.level - 1],
        passed = Number.isFinite(threshold) && threshold > 0 && percent >= threshold;
      let reward = 0;
      if (passed && !S.teacher) {
        P.controls[controlKey()] = true;
        reward = addXP(250, `control:${S.level}:${S.mod}`);
        save();
      }
      a.result = { passed, correct, total: count, percent, reward };
      setScreen('result');
      if (passed) checkRank(old);
      return;
    }
    if (type === 'exam') {
      if (!S.teacher) P.examOpen = 0;
      let old = rankIndex(),
        threshold = DATA.examPass[S.level - 1],
        passed = Number.isSafeInteger(threshold) && threshold > 0 && correct >= threshold;
      let reward = 0;
      if (!S.teacher) {
        if (!passed) {
          P.examTries[S.level] = (P.examTries[S.level] || 0) + 1;
          P.review[S.level] = false;
          P.best['examLast' + S.level] = { passed: false, correct, percent };
          // Modules to re-read: those with a wrong answer. The answer key is not shown.
          P.examReview[S.level] = [
            ...new Set(a.items.filter((item, i) => item.q.a !== a.answers[i]).map(item => examItemModule(item.q))),
          ].sort((x, y) => x - y);
        } else {
          P.exams[String(S.level)] = { passed: true, correct, percent };
          P.best['examLast' + S.level] = { passed: true, correct, percent };
          P.examTries[S.level] = 0;
          P.examReview[S.level] = [];
          reward = addXP(500, `exam:${S.level}`);
        }
        save();
      }
      a.result = { passed, correct, total: count, percent, reward };
      setScreen('result');
      if (passed) checkRank(old);
      return;
    }
  }
  function submitExam() {
    let a = S.session;
    if (!a || a.type !== 'exam') return;
    if (Object.keys(a.answers).length < a.items.length) {
      setToast(t('examIncomplete'));
      return;
    }
    finishQuestionSet();
  }
  function answerTF(val) {
    let a = S.session;
    if (
      !a ||
      S.screen !== 'play' ||
      a.type !== 'tf' ||
      a.result ||
      typeof val !== 'boolean' ||
      a.locked[a.index]
    )
      return;
    let cur = a.items[a.index],
      right = cur.q.a === val;
    a.answers[a.index] = val;
    a.locked[a.index] = true;
    if (right) {
      a.score++;
      if (cur.second) a.retryCorrect++;
      else a.firstCorrect++;
      soundEffect(true);
    } else {
      soundEffect(false);
    }
    if (!right && !cur.second) {
      a.items.push({ q: cur.q, second: true });
      a.errors++;
    }
    render();
  }
  function matchPick(side, i) {
    let a = S.session;
    if (!a || a.type !== 'matching' || a.found.includes(i)) return;
    if (side === 'left') {
      a.selected = i;
      a.lastFound = null;
      render();
      return;
    }
    if (a.selected === null) {
      setToast(t('matchHelp'));
      return;
    }
    if (a.selected === i) {
      a.found.push(i);
      a.lastFound = i;
      a.selected = null;
      soundEffect(true);
      render();
    } else {
      a.wrong = a.selected;
      a.selected = null;
      soundEffect(false);
      render();
      S.timer = setTimeout(() => {
        a.wrong = null;
        render();
      }, 600);
    }
  }
  function doneMini() {
    let a = S.session,
      kind = a?.type;
    if (!a || S.screen !== 'play' || a.result || !['matching', 'words', 'crossword', 'tf'].includes(kind))
      return;
    if (
      (kind === 'matching' && a.found.length !== a.pairs.length) ||
      (kind === 'crossword' && !cwData().entries.every(e => cwWordState(e).state === 'good')) ||
      (kind === 'tf' && !a.items.every((_, i) => a.locked[i])) ||
      (kind === 'words' && (a.index !== a.words.length - 1 || (!a.solved && !a.skipped)))
    )
      return;
    let points = { matching: 100, words: 140, crossword: 120, tf: 70 }[kind] || 40;
    if (kind === 'words') points = Math.floor((points * a.correct) / 7);
    let actual =
      kind === 'matching' ? 6 : kind === 'words' ? a.correct : kind === 'crossword' ? 6 : a.firstCorrect;
    let total = kind === 'matching' ? 6 : kind === 'words' ? 7 : kind === 'crossword' ? 6 : lev().tf.length;
    const passed =
      kind === 'tf'
        ? Number.isFinite(DATA.passPct[S.level - 1]) &&
          DATA.passPct[S.level - 1] > 0 &&
          Math.round((actual / total) * 100) >= DATA.passPct[S.level - 1]
        : kind === 'words'
          ? actual >= 5 // 5 of 7 terms
          : actual > 0;
    let reward = passed ? addXP(points, `${kind}:${S.level}:${S.mod}`) : 0; // XP rewards mastery
    a.result = {
      passed,
      correct: actual,
      total,
      percent: Math.round((actual / total) * 100),
      reward,
      retryCorrect: a.retryCorrect,
    };
    setScreen('result');
  }
  function tfNext() {
    let a = S.session;
    if (!a || S.screen !== 'play' || a.type !== 'tf' || a.result || !a.locked[a.index]) return;
    if (a.index < a.items.length - 1) {
      a.index++;
      render();
    } else doneMini();
  }
  function checkWord() {
    let a = S.session,
      term = tr(a.words[a.index].term)
        .toUpperCase()
        .replace(/[^\p{L}]/gu, ''),
      text = a.selected.map(i => a.wheel[i]).join('');
    if (text === term) {
      a.solved = true;
      a.correct++;
      soundEffect(true);
      render();
      return;
    }
    a.wrong = true;
    soundEffect(false);
    render();
    clearTimeout(S.timer);
    S.timer = setTimeout(() => {
      a.selected = [];
      a.wrong = false;
      render();
    }, 650);
  }
  function wordSelect(i) {
    let a = S.session;
    if (!a || a.type !== 'words' || a.solved || a.selected.includes(i) || a.excluded.includes(i)) return;
    a.selected.push(i);
    if (a.selected.length >= Array.from(tr(a.words[a.index].term).replace(/[^\p{L}]/gu, '')).length)
      checkWord();
    else paintWheel();
  }
  function paintWheel() {
    let a = S.session;
    if (!a || a.type !== 'words') return;
    $('#wordSlot')
      .querySelectorAll('b')
      .forEach(
        (el, i) =>
          (el.textContent = a.selected[i] !== undefined ? a.wheel[a.selected[i]] : a.reveal[i] || ''),
      );
    document
      .querySelectorAll('[data-wletter]')
      .forEach(el => el.classList.toggle('sel', a.selected.includes(+el.dataset.wletter)));
    let svg = $('#wordPath');
    if (svg) {
      let rect = $('#wheel').getBoundingClientRect();
      let spots = a.selected
        .map(i => $(`[data-wletter="${i}"]`))
        .filter(Boolean)
        .map(el => {
          let r = el.getBoundingClientRect();
          return [
            ((r.left + r.width / 2 - rect.left) / rect.width) * 330,
            ((r.top + r.height / 2 - rect.top) / rect.height) * 298,
          ];
        });
      svg.innerHTML =
        spots.length >= 2
          ? `<polyline fill="none" stroke="#44ea99" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" points="${spots.map(p => p.map(v => v.toFixed(1)).join(',')).join(' ')}"/>`
          : '';
    }
  }
  function wordNext(skip = false) {
    let a = S.session;
    if (!a || S.screen !== 'play' || a.type !== 'words' || a.result || (!a.solved && !skip)) return;
    const now = performance.now();
    if (now - (a.lastAdvance || 0) < 400) return; // a double tap must not skip two words
    a.lastAdvance = now;
    clearTimeout(S.timer);
    S.timer = null;
    a.skipped = skip;
    if (a.index < a.words.length - 1) {
      a.index++;
      setupWord(a);
      render();
    } else doneMini();
  }
  function hintAction(kind) {
    let a = S.session;
    if (!a || a.type !== 'words' || a.solved) return;
    let word = tr(a.words[a.index].term)
        .replace(/[^\p{L}]/gu, '')
        .toUpperCase(),
      w = a.wheel;
    if (kind === 'shuffle') {
      a.wheel = shuffle(w);
      a.selected = [];
      a.excluded = [];
    } else if (kind === 'remove') {
      let needed = Array.from(word),
        spare = [];
      w.forEach((x, i) => {
        let j = needed.indexOf(x);
        if (j !== -1) needed.splice(j, 1);
        else spare.push(i);
      });
      if (spare.length) a.excluded.push(spare[0]);
      else setToast(t('empty'));
    } else if (kind === 'reveal') {
      a.reveal = word.substring(0, Math.min(word.length, a.reveal.length + 1));
    } else if (kind === 'skip') {
      wordNext(true);
      return;
    }
    render();
  }
  function crossPickWord(i, focus = true) {
    let a = S.session;
    if (!a || a.type !== 'crossword') return;
    a.chosen = i;
    render();
    if (focus) {
      let keys = cwKeys(cwSelected()),
        k = keys.find(k => !a.letters[k]) || keys[0];
      $(`[data-cw="${k}"]`)?.focus();
    }
  }
  function inputCross(input) {
    let a = S.session;
    if (!a || a.type !== 'crossword') return;
    let k = input.dataset.cw,
      entries = cwData().entries,
      cell = cwCells().get(k);
    if (!cell) return;
    let v =
      Array.from(
        input.value.toLocaleUpperCase(S.lang === 'uk' ? 'uk-UA' : 'en-US').replace(/[^\p{L}]/gu, ''),
      ).pop() || '';
    input.value = v;
    if (v) a.letters[k] = v;
    else delete a.letters[k];
    let active = cell.find(x => x.i === a.chosen);
    if (!active) {
      a.chosen = cell[0].i;
    }
    let e = cwSelected(),
      state = cwWordState(e),
      all = cwAll();
    paintCross();
    if (state.state === 'good') {
      soundEffect(true);
      input.blur();
      setToast(t('correct'), 900);
      if (all) {
        a.complete = true;
        render();
      }
      return;
    }
    if (state.state === 'bad') {
      soundEffect(false);
      setToast(t('wrongCross'), 1100);
      input.blur();
      return;
    }
    if (v && P.settings.autoCross) {
      let keys = cwKeys(e),
        ix = keys.indexOf(k),
        next = keys.slice(ix + 1).find(key => !a.letters[key]);
      if (next) $(`[data-cw="${next}"]`)?.focus();
    }
  }
  function paintCross() {
    let a = S.session;
    if (!a || a.type !== 'crossword') return;
    let d = cwData(),
      cellmap = cwCells();
    document.querySelectorAll('[data-cw]').forEach(el => {
      let k = el.dataset.cw,
        infos = cellmap.get(k) || [],
        correct = infos.some(({ i }) => cwWordState(d.entries[i]).state === 'good'),
        wrong = infos.some(({ i }) => cwWordState(d.entries[i]).wrong.includes(k));
      let parent = el.parentElement;
      parent.classList.toggle('good', correct);
      parent.classList.toggle('bad', !correct && wrong);
      parent.classList.toggle('selected', !correct && !wrong && infos.some(({ i }) => i === a.chosen));
    });
    document.querySelectorAll('[data-cwclue]').forEach(el => {
      let i = +el.dataset.cwclue;
      el.classList.toggle('sel', i === a.chosen);
      if(el.classList.contains('clue'))el.classList.toggle('ux-clue-hidden',i!==a.chosen);else el.classList.toggle('on',i===a.chosen);
      el.classList.toggle('good', cwWordState(d.entries[i]).state === 'good');
    });
    let cc = $('#crossCount');
    if (cc) cc.textContent = `${d.entries.filter(e => cwWordState(e).state === 'good').length}/6`;
  }
  function cwSelected() {
    return cwData().entries[S.session.chosen];
  }
  function selectCell(el) {
    let k = el.dataset.cw,
      infos = cwCells().get(k) || [];
    if (!infos.length) return;
    let a = S.session,
      ids = infos.map(x => x.i);
    if (!ids.includes(a.chosen)) a.chosen = ids[0];
    else if (ids.length > 1 && a.lastCell === k) {
      let j = ids.indexOf(a.chosen);
      a.chosen = ids[(j + 1) % ids.length];
    }
    a.lastCell = k;
    paintCross();
  }
  function cycleUI() {
    const el = $('#nick');
    const entered = el ? el.value.trim().slice(0, 24) : P.nick;
    P.nickAuto = !entered;
    P.nick = entered || (S.lang === 'uk' ? 'Курсант' : 'Cadet');
    save();
    setScreen('home');
  }
  /**
   * An exam that was opened but not submitted (left, app closed, reloaded) counts as a failed
   * attempt, otherwise the questions could be previewed for free. The modules to re-read are
   * the ones the attempt covered.
   */
  const REVIEW_SECONDS_PER_PAGE = 6; // about 1 minute of reading per module page set
  function abandonExam(level, questions) {
    if (S.teacher || !level) return;
    P.examOpen = 0;
    P.examTries[level] = (P.examTries[level] || 0) + 1;
    P.review[level] = false;
    const mods = questions.length ? questions.map(examItemModule) : DATA.modules.map((_, i) => i);
    P.examReview[level] = [...new Set([...(P.examReview[level] || []), ...mods])].sort((x, y) => x - y);
    P.best['examLast' + level] = { passed: false, correct: 0, percent: 0 };
    save();
    setToast(S.lang === 'uk' ? 'Іспит перервано — спробу зараховано.' : 'Exam interrupted — the attempt counts.', 5000);
  }
  /** After a failed exam: re-read the theory of the modules that had mistakes. */
  function reviewStart() {
    const queue = examReviewQueue();
    S.lesson = 0;
    S.mod = queue.length ? queue[0] : 0;
    S.reviewPendingLevel = S.level;
    setScreen('theory');
    setToast(t('reviewTheory'));
  }
  function examReviewQueue(level = S.level) {
    const q = P.examReview?.[level];
    return Array.isArray(q) ? q : [];
  }
  function examItemModule(q) {
    const m = Number(q.module) || Number(/-M(\d\d)-/.exec(q.id || '')?.[1]) || 1;
    return Math.min(7, Math.max(0, m - 1));
  }
  /**
   * Reading a module's theory to the last page ticks it off the review list. When the list is
   * empty after the 3rd failed attempt, the exam opens again with 3 fresh attempts.
   */
  function theoryFinished() {
    if (S.teacher) return;
    const queue = examReviewQueue();
    if (!queue.includes(S.mod)) return;
    const pages = lev().reading[S.lang].length,
      needed = pages * REVIEW_SECONDS_PER_PAGE * 1000;
    if ((S.reviewReadMs?.[S.mod] || 0) < needed) {
      setToast(
        S.lang === 'uk'
          ? 'Повтор зараховується після уважного читання. Прочитай модуль ще раз, не поспішаючи.'
          : 'Review counts after careful reading. Read the module again without rushing.',
        5000,
      );
      if (S.reviewReadMs) S.reviewReadMs[S.mod] = 0;
      return;
    }
    P.examReview[S.level] = queue.filter(m => m !== S.mod);
    const left = P.examReview[S.level];
    if (!left.length && (P.examTries[S.level] || 0) >= 3) {
      P.review[S.level] = true;
      P.examTries[S.level] = 0;
      setToast(t('examReviewDone'));
    } else if (left.length && S.reviewPendingLevel === S.level) {
      setToast((S.lang === 'uk' ? 'Далі повтори модуль ' : 'Next, review module ') + (left[0] + 1));
    }
    save();
  }
  function continueLast() {
    const target = continueTarget();
    S.mod = Math.min(7, Math.max(0, target.mod || 0));
    S.lesson = 0;
    setScreen(['module', 'gameMenu', 'theory'].includes(target.screen) ? target.screen : 'map');
  }
  function processAct(act) {
    const a = S.session;
    if (backupAction(act)) return;
    if (act === 'startDaily') return startDaily();
    if (act === 'startReview') return startMistakeReview();
    if (act === 'retryMatches') {
      if (!S.teacher && save()) wowMatchLedger.retry();
      render();
      return;
    }
    if (act === 'caseList') {
      wowCaseActive = null;
      setScreen('casePractice');
      return;
    }
    switch (act) {
      case 'back':
        back();
        return;
      case 'resetProgress':
        if (!S.teacher) {
          S.modal = { type: 'resetProgress' };
          renderOverlay();
        }
        return;
      case 'confirmProgressReset':
        if (S.modal?.type === 'resetProgress') resetStudentProgress();
        return;
      case 'launchChess':
        setScreen('chess');
        return;
      case 'launchDurak':
        setScreen('durak');
        return;
      case 'toggleLevel':
        S.langOpen = false;
        S.levelOpen = !S.levelOpen;
        window.scrollTo({ top: 0, behavior: 'smooth' });
        render();
        return;
      case 'gfx': {
        const order = ['auto', 'lite', 'full'];
        P.settings.gfx = order[(order.indexOf(P.settings.gfx) + 1) % order.length];
        save();
        render();
        return;
      }
      case 'timerLength': {
        let v = [45, 60, 90, 120],
          i = v.indexOf(P.settings.timerSeconds || 90);
        P.settings.timerSeconds = v[(i + 1) % v.length];
        save();
        render();
        return;
      }
      case 'continue':
        continueLast();
        return;
      case 'introNext':
        if (S.introStep < 2) {
          S.introStep++;
          render();
        } else cycleUI();
        return;
      case 'skipIntro':
        cycleUI();
        return;
      case 'lessonPrev':
        if (academyBook.part>0){academyBook.part--;academyShowPart();return;}
        academyBook.previous=S.lesson>0;
        if (S.lesson > 0) S.lesson--;
        render();
        window.scrollTo(0, 0);
        return;
      case 'theoryRestart':
        S.lesson = 0;
        setScreen('theory');
        return;
      case 'lessonNext':
        if(academyBook.part<academyBook.pages.length-1){academyBook.part++;academyShowPart();return;}
        // reading time on this page (capped, so leaving the phone on one page does not count)
        S.reviewReadMs = S.reviewReadMs || {};
        S.reviewReadMs[S.mod] =
          (S.reviewReadMs[S.mod] || 0) + Math.min(120_000, performance.now() - (S.pageShownAt || performance.now()));
        if (S.lesson < lev().reading[S.lang].length - 1) {
          S.lesson++;
          render();
          window.scrollTo(0, 0);
        } else {
          theoryFinished();
          const left = examReviewQueue();
          if (S.reviewPendingLevel === S.level && left.length && !S.teacher) {
            S.mod = left[0];
            S.lesson = 0;
            setScreen('theory');
          } else {
            S.reviewPendingLevel = null;
            setScreen('gameMenu');
          }
        }
        return;
      case 'control':
        startGame('control');
        return;
      case 'questionNext':
        if (a.type === 'tf') tfNext();
        else questionNext();
        return;
      case 'examPrev':
        if (a.index > 0) {
          a.index--;
          render();
        }
        return;
      case 'examNext':
        if (performance.now() - (a.lastNext || 0) < 350) return; // a double tap moves one question
        a.lastNext = performance.now();
        if (a.index < a.items.length - 1) {
          a.index++;
          render();
        }
        return;
      case 'submitExam':
        submitExam();
        return;
      case 'completeGame':
        doneMini();
        return;
      case 'wordNext':
        wordNext();
        return;
      case 'retryControl':
        startGame('control');
        return;
      case 'help':
        S.modal = { type: 'help', kind: a?.type || 'quiz' };
        renderOverlay();
        return;
      case 'dismissHelp':
        if (S.modal?.kind && !S.teacher) {
          P.shownHelp[S.modal.kind] = true;
          save();
        }
        S.modal = null;
        renderOverlay();
        return;
      case 'cancelModal':
        S.modal = null;
        renderOverlay();
        return;
      case 'confirmExit': {
        let { target, nextLevel, nextLang } = S.modal;
        S.modal = null;
        if (S.session?.type === 'exam' && !S.session.result) abandonExam(S.level, S.session.items.map(x => x.q));
        S.session = null;
        if (nextLevel !== undefined) {
          S.level = nextLevel;
          S.lesson = 0;
        }
        if (nextLang) S.lang = nextLang;
        setScreen(target);
        return;
      }
      case 'activateTeacher':
        if (teacherCodeOk($('#teacherField')?.value)) enterTeacher();
        else $('#codeResponse').textContent = t('codeWrong');
        return;
      case 'teacherAuto':
        S.teacherAuto = !S.teacherAuto;
        render();
        return;
      case 'teacherOff':
        exitTeacher();
        S.session = null;
        S.modal = null;
        clearTimeout(S.timer);
        clearInterval(S.clockTimer);
        S.timer = null;
        S.clockTimer = null;
        S.langOpen = false;
        S.levelOpen = false;
        S.screen = 'home';
        render();
        window.scrollTo(0, 0);
        setToast(S.lang === 'uk' ? 'Режим викладача вимкнено. Показано прогрес курсанта.' : 'Instructor mode is off. Showing the learner’s progress.');
        return;
      case 'reviewStart':
        reviewStart();
        return;
    }
  }
