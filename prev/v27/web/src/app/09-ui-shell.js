  /**
   * Graphics profile. Lite only drops costly decoration (backdrop blur, image drop-shadows,
   * long transitions, game sparks); content, mechanics and AI strength are the same in both.
   * Auto picks Lite only when BOTH signals agree that the phone is weak: the browser reports
   * ≤2 GB (it rounds down, a 3 GB Redmi A1 reports 2) AND ≤4 processor cores. One signal alone,
   * an unknown value or a low screen resolution never turns Lite on: a mid-range or flagship phone
   * (Galaxy A34/A36, S20–S22) must get the full R2 graphics (owner/analyst, 08.12.2026).
   */
  function gfxAuto() {
    const mem = navigator.deviceMemory,
      cores = navigator.hardwareConcurrency;
    return mem > 0 && mem <= 2 && cores > 0 && cores <= 4 ? 'lite' : 'full';
  }
  function gfxMode() {
    const g = P.settings.gfx;
    return g === 'lite' || g === 'full' ? g : gfxAuto();
  }
  window.WOWGfx = { auto: gfxAuto, mode: () => gfxMode() };
  function setToast(msg, ms = 1600, kind = '') {
    S.toast = msg;
    let old = $('.toast');
    if (old) old.remove();
    let el = document.createElement('div');
    el.className = kind ? `toast ${kind}` : 'toast';
    el.textContent = msg;
    // An award banner sits at the top, over the brand bar, and a tap dismisses it.
    if (kind === 'award') el.addEventListener('click', () => el.remove());
    el.setAttribute('aria-hidden', 'true'); // announced once through #announce
    document.body.appendChild(el);
    const live = document.getElementById('announce');
    if (live) live.textContent = msg;
    clearTimeout(S.toastTimer);
    S.toastTimer = setTimeout(() => el.remove(), ms);
  }
  function epaulette(large = false) {
    const idx = rankIndex(),
      isMajor = S.teacher,
      star = (cx, cy, r = 8) => {
        let pts = [];
        for (let n = 0; n < 10; n++) {
          const a = -Math.PI / 2 + (n * Math.PI) / 5,
            rad = n % 2 ? r * 0.45 : r;
          pts.push(`${(cx + Math.cos(a) * rad).toFixed(1)},${(cy + Math.sin(a) * rad).toFixed(1)}`);
        }
        return `<polygon points="${pts.join(' ')}" fill="#151b19" stroke="#c4c0a2" stroke-width="1.3"/>`;
      };
    let marks = '';
    if (isMajor) {
      marks = `<rect x="15" y="57" width="34" height="8" rx="1.4" fill="#18201d" stroke="#d5b882" stroke-width="1"/><path d="M17 57l8 8 8-8 8 8 7-8" fill="none" stroke="#b9a17b" stroke-width="2"/>${star(32, 34, 10)}`;
    } else if (idx === 0) {
      marks = '';
    } else if (idx >= 10) {
      let ct = idx === 10 ? 2 : 3;
      marks = Array.from({ length: ct }, (_, i) => star(32, 54 - i * 13, 8)).join('');
    } else {
      let ct = idx === 1 ? 1 : idx === 2 ? 2 : idx === 3 ? 3 : idx <= 6 ? 3 : 4;
      marks = Array.from(
        { length: ct },
        (_, i) =>
          `<path d="M18 ${65 - i * 12}L32 ${54 - i * 12}L46 ${65 - i * 12}" stroke="#c5b181" stroke-width="4.5" fill="none" stroke-linecap="round"/>`,
      ).join('');
    }
    return `<span class="epaulette ${large ? 'large' : ''}" role="img" aria-label="${esc(rankName())}"><svg viewBox="0 0 64 84" aria-hidden="true"><defs><pattern id="cloth${large ? 'L' : 'S'}" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="#4f5942"/><path d="M0 7L7 0" stroke="#788267" stroke-width="1"/></pattern></defs><path d="M10 2H54L60 13V81H4V13Z" fill="url(#cloth${large ? 'L' : 'S'})" stroke="#bdaa7b" stroke-width="2.5"/>${marks}</svg></span>`;
  }
  function soundEffect(ok = true) {
    if (!P.settings.sound) return;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      const a = new AC(),
        o = a.createOscillator(),
        g = a.createGain();
      o.type = 'sine';
      o.frequency.value = ok ? 690 : 245;
      g.gain.value = 0.055;
      o.connect(g);
      g.connect(a.destination);
      o.start();
      setTimeout(() => {
        o.stop();
        a.close();
      }, 110);
    } catch (e) {}
  }
  function updateClock() {
    let label = $('#timerBadge');
    if (!label) return;
    const n = Math.max(0, S.clockRemain);
    label.textContent = `⏱ ${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')} · ${S.lang === 'uk' ? 'без штрафу' : 'no penalty'}`;
  }
  function manageClock() {
    let a = S.session,
      active = P.settings.timer && S.screen === 'play' && a && !['exam', 'control'].includes(a.type),
      id = active ? `${a.type}:${S.level}:${S.mod}:${a.index || 0}` : '';
    if (!active) {
      clearInterval(S.clockTimer);
      S.clockTimer = null;
      S.clockKey = '';
      return;
    }
    if (S.clockKey !== id) {
      clearInterval(S.clockTimer);
      S.clockKey = id;
      S.clockRemain = Math.max(45, Math.min(120, Number(P.settings.timerSeconds) || 90));
      S.clockTimer = setInterval(() => {
        if (S.clockRemain > 0) S.clockRemain--;
        updateClock();
        if (S.clockRemain === 0) {
          clearInterval(S.clockTimer);
          S.clockTimer = null;
        }
      }, 1000);
    }
    updateClock();
  }
  const icons = { home: '🏠', learn: '📘', practice: '🎯', career: '🏅', arcade: '🎮' };
  function awarded() {
    return wowDisplayAwards().filter(a => a.earned).length;
  }
  function addXP(pts, tag) {
    if (S.teacher || !Number.isSafeInteger(pts) || pts <= 0 || !Number.isSafeInteger(P.xp + pts)) return 0;
    if (tag && P.games[tag]) return 0;
    if (tag) P.games[tag] = true;
    P.xp += pts;
    let n = Object.keys(P.games).length;
    if (n > 0) P.achievements.first = true;
    if (P.controls['1-0']) P.achievements.scholar = true;
    if (controlsDone(1) >= 3) P.achievements.civilian = true;
    if (n >= 10) P.achievements.master = true;
    return save() ? pts : 0;
  }
  function topBar() {
    let levelName = levels[S.lang][S.level - 1],
      bar = `<div class="bar"><button id="brand" class="brand" aria-label="${esc(t('home'))}">${uxImg('brand','ux-brand-icon')}${S.lang === 'uk' ? 'МГП' : 'IHL'}</button><div class="topright"><button id="levelBtn" class="chip compact" aria-label="${esc(t('chooseLevel'))}" aria-haspopup="true" aria-expanded="${S.levelOpen ? 'true' : 'false'}"><span class="levelcompact"><span class="roman">${['I', 'II', 'III', 'IV'][S.level - 1]}</span><span class="meta"><small>${esc(t('level'))}</small><b>${esc(levelName)}</b></span></span><span class="arr nice"></span></button><button id="langBtn" class="switcher compact" aria-label="${esc(t('lang'))}" aria-haspopup="true" aria-expanded="${S.langOpen ? 'true' : 'false'}">${uxImg(S.lang==='uk'?'language_uk':'language_en')} <span class="arr nice"></span></button><button class="iconbtn" data-nav="settings" aria-label="${esc(t('settings'))}">${uxImg('settings')}</button><button id="rankBtn" class="rankchip compact" aria-label="${esc(uxL('Мій прогрес','My progress'))}: ${esc(rankName())}" title="${esc(uxL('Мій прогрес','My progress'))}">${rankBadge('rank-badge')}</button></div></div>`;
    if (S.langOpen)
      bar += `<div class="header-menu">${[
        ['uk', '🇺🇦 Українська'],
        ['en', '🇬🇧 English'],
      ]
        .map(([k, n]) => `<button data-lang="${k}" aria-selected="${k === S.lang}">${n}</button>`)
        .join('')}</div>`;
    if (S.levelOpen)
      bar += `<div class="header-menu" style="right:132px;min-width:220px">${[1, 2, 3, 4].map(i => `<button data-level="${i}" aria-selected="${i === S.level}">${['I', 'II', 'III', 'IV'][i - 1]} · ${esc(levels[S.lang][i - 1])}</button>`).join('')}</div>`;
    if (!['intro','home','learn','map','practice','library','arcade'].includes(S.screen))
      bar += `<div class="secondary-bar"><button class="back" data-act="back">← ${esc(t('back'))}</button><div class="tit">${esc(heading())}</div></div>`;
    return bar + teacherBadge();
  }
  function heading() {
    return (
      {
        map: t('map'),
        learn: S.lang === 'uk' ? 'Навчання' : 'Learning',
        practice: S.lang === 'uk' ? 'Практика' : 'Practice',
        module: mod().title[S.lang],
        theory: t('study'),
        gameMenu: t('trainer'),
        arcade: t('arcade'),
        chess: t('chess'),
        durak: t('durak'),
        play:
          {
            quiz: t('quiz'),
            tf: t('truth'),
            matching: t('matches'),
            words: t('words'),
            crossword: t('cross'),
            control: t('control'),
            exam: t('exam'),
          }[S.session?.type] || '',
        result: t('score'),
        trials: t('trials'),
        career: t('career'),
        settings: t('settings'),
        glossary: t('terms'),
        library: wowCaseText('Електронна бібліотека', 'Digital library'),
        daily: t('missions'),
        casePractice: wowCaseText('Практикум МГП', 'IHL scenario practice'),
      }[S.screen] || t('home')
    );
  }
  function bottomNav() {
    // No tab bar during onboarding, games and while answering: one task on screen at a time.
    if (['intro', 'chess', 'durak', 'play'].includes(S.screen)) return '';
    const uk = S.lang === 'uk';
    const items = [
      ['home', uk ? 'Головна' : 'Home', ['home']],
      ['learn', uk ? 'Навчання' : 'Learn', ['learn', 'map', 'module', 'theory', 'gameMenu', 'result', 'trials']],
      ['practice', uk ? 'Практика' : 'Practice', ['practice', 'daily', 'casePractice']],
      // Owner decision (09.12.2026): the library takes the Progress tab; progress opens from the rank badge.
      ['library', uk ? 'Бібліотека' : 'Library', ['library', 'glossary']],
      ['arcade', uk ? 'Ігри' : 'Games', ['arcade']],
    ];
    return items
      .map(([id, label, screens]) => {
        // A result belongs to where the task started: daily question and mistake review → Practice,
        // exam → Progress (trials), everything else → Learn (QA-012, 07.12.2026).
        const a = S.session,
          resultTab = a?.isDaily || a?.isReview ? 'practice' : 'learn';
        const active = S.screen === 'result' ? id === resultTab : screens.includes(S.screen);
        return `<button class="tab ${active ? 'active' : ''}" data-nav="${id}" ${active ? 'aria-current="page"' : ''}><span class="sym" aria-hidden="true">${uxImg(({home:'nav_home',learn:'nav_learn',practice:'nav_practice',library:'rules',arcade:'nav_games'})[id],'ux-nav-icon')}</span><span>${esc(label)}</span></button>`;
      })
      .join('');
  }

  function setScreen(screen, opt = {}) {
    if (screen === 'map') screen = 'learn'; // the learning path replaced the separate map
    const changed = screen !== S.screen;
    if (changed && S.screen === 'durak') {
      // Leaving a running durak game after its first bout counts as a loss, like "New game" does.
      try {
        document.querySelector('#stage iframe')?.contentWindow?.wowLeaveGame?.();
      } catch (e) {
        reportError(e, 'durak.leave');
      }
    }
    if (screen !== 'casePractice') wowCaseActive = null;
    if (screen !== 'library') S.lawDoc = null;
    clearTimeout(S.timer);
    S.timer = null;
    S.langOpen = false;
    S.levelOpen = false;
    S.screen = screen;
    if (opt.mod !== undefined) S.mod = opt.mod;
    if (opt.lesson !== undefined) S.lesson = opt.lesson;
    if (screen !== 'theory') S.reviewPendingLevel = null;
    if (!S.teacher && !opt.skipSave) {
      if (screen === 'module' || screen === 'theory') P.last = { screen, mod: S.mod };
      if (['gameMenu', 'play'].includes(screen)) P.last = { screen: 'gameMenu', mod: S.mod };
      if (save()) wowMatchLedger.retry();
    }
    render();
    if (changed && screen === 'result' && S.session?.result?.passed && !S.session.isReview) celebrate();
    if (changed) {
      // A new screen starts at the top, and screen readers land on its heading.
      window.scrollTo(0, 0);
      const h = document.querySelector('#stage h1, #stage h2');
      if (h) {
        h.setAttribute('tabindex', '-1');
        h.focus({ preventScroll: true });
      }
    }
  }
  function leaving(target) {
    if (
      S.screen === 'play' &&
      S.session &&
      S.session.type !== 'exam' &&
      S.session.type !== 'matching' &&
      S.session.type !== 'crossword' &&
      S.session.type !== 'words' &&
      S.session.index > 0
    ) {
      return confirmExit(target);
    }
    if (S.screen === 'play' && S.session) {
      return confirmExit(target);
    }
    setScreen(target);
  }
  function confirmExit(target) {
    S.modal = { type: 'confirm', target };
    renderOverlay();
  }
  /**
   * In-app Back (Android gesture, the "← Назад" button). Returns true when the app handled it,
   * false when Back should leave the app (home screen, first intro step).
   */
  /** Reads a short message to screen readers through the single live region. */
  function announce(msg) {
    const live = document.getElementById('announce');
    if (!live) return;
    live.textContent = '';
    setTimeout(() => (live.textContent = msg), 30);
  }
  function back() {
    if (S.modal) {
      if (S.modal.type === 'help' && !S.teacher) {
        P.shownHelp[S.modal.kind] = true; // closing the help any way counts as "seen"
        save();
      }
      S.modal = null;
      renderOverlay();
      return true;
    }
    if (S.screen === 'intro') {
      if (S.introStep > 0) {
        S.introStep--;
        render();
        return true;
      }
      return false;
    }
    if (S.screen === 'home') return false;
    if (lawBack()) return true;
    if (S.screen === 'casePractice' && wowCaseActive) {
      wowCaseActive = null;
      render();
      return true;
    }
    if (S.screen === 'chess' || S.screen === 'durak') {
      setScreen('arcade');
      return true;
    }
    if (S.screen === 'play' && S.session) {
      const a = S.session;
      confirmExit(
        a.isDaily || a.isReview ? 'practice' : a.type === 'exam' ? 'trials' : a.type === 'control' ? 'module' : 'gameMenu',
      );
      return true;
    }
    if (S.screen === 'result') {
      const a = S.session;
      setScreen(a?.isDaily || a?.isReview ? 'practice' : a?.type === 'exam' ? 'trials' : 'module');
      return true;
    }
    if (S.screen === 'theory') {
      if (S.lesson > 0) {
        S.lesson--;
        render();
        return true;
      }
      setScreen('module');
      return true;
    }
    const parent = {
      map: 'home',
      learn: 'home',
      module: 'learn',
      practice: 'home',
      casePractice: 'practice',
      gameMenu: 'module',
      trials: 'learn',
      career: 'home',
      settings: 'home',
      glossary: 'library', // reference material lives in the library tab (owner decision, 09.12.2026)
      daily: 'practice',
      arcade: 'home',
    };
    setScreen(parent[S.screen] || 'home');
    return true;
  }
  /** Whether a system Back gesture would be handled by back() (kept in sync with the wrapper). */
  function appCanGoBack() {
    if (S.modal) return true;
    if (S.screen === 'home') return false;
    if (S.screen === 'intro') return S.introStep > 0;
    return true;
  }
  /** A stable selector for the focused control, so keyboard focus survives a re-render. */
  function focusKey(el) {
    if (!el || el === document.body || !el.closest?.('#app')) return null;
    for (const attr of ['data-answer', 'data-act', 'data-nav', 'data-game', 'data-module', 'data-setting', 'data-lang'])
      if (el.hasAttribute(attr)) return `[${attr}="${CSS.escape(el.getAttribute(attr))}"]`;
    return el.id ? '#' + CSS.escape(el.id) : null;
  }
  const UX_ART = {"font":"@@WOW:datauri:image/png:assets/r2/e0551fca5a.png@@","hint":"@@WOW:datauri:image/png:assets/r2/77eb5a3aa3.png@@","sound":"@@WOW:datauri:image/png:assets/r2/fa9dcb0203.png@@","game_new":"@@WOW:datauri:image/png:assets/r2/0fa8461779.png@@","result_success":"@@WOW:datauri:image/png:assets/r2/688aa62612.png@@","game_view":"@@WOW:datauri:image/png:assets/r2/158f5d297c.png@@","result_retry":"@@WOW:datauri:image/png:assets/r2/0e0192b456.png@@","game_pass":"@@WOW:datauri:image/png:assets/r2/a3624ac08f.png@@","review":"@@WOW:datauri:image/png:assets/r2/0e0192b456.png@@","matching":"@@WOW:datauri:image/png:assets/r2/6b604fffb6.png@@","crossword":"@@WOW:datauri:image/png:assets/r2/1b0f073632.png@@","play":"@@WOW:datauri:image/png:assets/r2/53541e43d3.png@@","shuffle":"@@WOW:datauri:image/png:assets/r2/af13f6308f.png@@","game_resign":"@@WOW:datauri:image/png:assets/r2/8418c4860d.png@@","next":"@@WOW:datauri:image/png:assets/r2/c13a7f4ee4.png@@","teacher":"@@WOW:datauri:image/png:assets/r2/497947b8f4.png@@","info":"@@WOW:datauri:image/png:assets/r2/eed5a353a2.png@@","settings":"@@WOW:datauri:image/png:assets/r2/ad5d0aa9a5.png@@","timer":"@@WOW:datauri:image/png:assets/r2/674011b311.png@@","help":"@@WOW:datauri:image/png:assets/r2/cb0d9706c8.png@@","control":"@@WOW:datauri:image/png:assets/r2/4a150483b1.png@@","level_2":"@@WOW:datauri:image/png:assets/r2/fe5875eb49.png@@","level_4":"@@WOW:datauri:image/png:assets/r2/7a12ecd670.png@@","nav_practice":"@@WOW:datauri:image/png:assets/r2/3145858ba5.png@@","cases":"@@WOW:datauri:image/png:assets/r2/9a13df65e7.png@@","brand":"@@WOW:datauri:image/png:assets/r2/403e0a4b4d.png@@","language_uk":"@@WOW:datauri:image/png:assets/r2/a5a686dc52.png@@","nav_home":"@@WOW:datauri:image/png:assets/r2/7a1c23416b.png@@","contrast":"@@WOW:datauri:image/png:assets/r2/5cd6b2ee66.png@@","dropdown":"@@WOW:datauri:image/png:assets/r2/c5b54877bd.png@@","exam":"@@WOW:datauri:image/png:assets/r2/688aa62612.png@@","level_3":"@@WOW:datauri:image/png:assets/r2/476e996b6a.png@@","words":"@@WOW:datauri:image/png:assets/r2/6539088deb.png@@","nav_progress":"@@WOW:datauri:image/png:assets/r2/004bd624f0.png@@","chess":"@@WOW:datauri:image/png:assets/r2/c84d60525b.png@@","incorrect":"@@WOW:datauri:image/png:assets/r2/4979a2484a.png@@","search":"@@WOW:datauri:image/png:assets/r2/59c5680887.png@@","glossary":"@@WOW:datauri:image/png:assets/r2/799fe7e87b.png@@","cards":"@@WOW:datauri:image/png:assets/r2/0c21611def.png@@","nav_games":"@@WOW:datauri:image/png:assets/r2/c3d0e9151b.png@@","game_log":"@@WOW:datauri:image/png:assets/r2/da2462f738.png@@","quiz":"@@WOW:datauri:image/png:assets/r2/719dcd8963.png@@","tf":"@@WOW:datauri:image/png:assets/r2/392f55352a.png@@","exit":"@@WOW:datauri:image/png:assets/r2/502ae68bf9.png@@","theory":"@@WOW:datauri:image/png:assets/r2/799fe7e87b.png@@","streak":"@@WOW:datauri:image/png:assets/r2/641cf1ca20.png@@","game_menu":"@@WOW:datauri:image/png:assets/r2/1b0f073632.png@@","delete_letter":"@@WOW:datauri:image/png:assets/r2/6999def039.png@@","skip":"@@WOW:datauri:image/png:assets/r2/a3624ac08f.png@@","daily":"@@WOW:datauri:image/png:assets/r2/c9fc7896ca.png@@","back":"@@WOW:datauri:image/png:assets/r2/bc166672c9.png@@","complete":"@@WOW:datauri:image/png:assets/r2/00d8ff542e.png@@","game_undo":"@@WOW:datauri:image/png:assets/r2/052cc4f3c8.png@@","xp":"@@WOW:datauri:image/png:assets/r2/2b3f5b1343.png@@","language_en":"@@WOW:datauri:image/png:assets/r2/e6a7df10ab.png@@","pause":"@@WOW:datauri:image/png:assets/r2/730edccbc1.png@@","train":"@@WOW:datauri:image/png:assets/r2/445bfccd96.png@@","locked":"@@WOW:datauri:image/png:assets/r2/7c502e15c8.png@@","rules":"@@WOW:datauri:image/png:assets/r2/da2462f738.png@@","reduce":"@@WOW:datauri:image/png:assets/r2/2514fd44b3.png@@","nav_learn":"@@WOW:datauri:image/png:assets/r2/799fe7e87b.png@@","level_1":"@@WOW:datauri:image/png:assets/r2/e1a6165dd9.png@@","game_pieces":"@@WOW:datauri:image/png:assets/r2/c84d60525b.png@@","game_take":"@@WOW:datauri:image/png:assets/r2/73f4cd7e5c.png@@","rank_01_soldat":"@@WOW:datauri:image/png:assets/r2/5319045a7a.png@@","rank_02_senior_soldat":"@@WOW:datauri:image/png:assets/r2/c2f8f45310.png@@","rank_03_junior_sergeant":"@@WOW:datauri:image/png:assets/r2/d3a375d7b5.png@@","rank_04_sergeant":"@@WOW:datauri:image/png:assets/r2/c31a816e4e.png@@","rank_05_senior_sergeant":"@@WOW:datauri:image/png:assets/r2/c8d3d190a9.png@@","rank_06_chief_sergeant":"@@WOW:datauri:image/png:assets/r2/28ad428c73.png@@","rank_07_staff_sergeant":"@@WOW:datauri:image/png:assets/r2/039a65cf44.png@@","rank_08_master_sergeant":"@@WOW:datauri:image/png:assets/r2/f1a366c195.png@@","rank_09_senior_master_sergeant":"@@WOW:datauri:image/png:assets/r2/0dc6c27de2.png@@","rank_10_chief_master_sergeant":"@@WOW:datauri:image/png:assets/r2/224831f97b.png@@","rank_11_junior_lieutenant":"@@WOW:datauri:image/png:assets/r2/8bc379b2e6.png@@","rank_12_lieutenant":"@@WOW:datauri:image/png:assets/r2/2d7e69ce8f.png@@","rank_13_senior_lieutenant":"@@WOW:datauri:image/png:assets/r2/79e9befc71.png@@","rank_14_captain":"@@WOW:datauri:image/png:assets/r2/b221ec3421.png@@","rank_15_major":"@@WOW:datauri:image/png:assets/r2/45a26d610d.png@@","award_chessClean":"@@WOW:datauri:image/png:assets/r2/62eff97f8d.png@@","award_chessFirst":"@@WOW:datauri:image/png:assets/r2/5cf596a111.png@@","award_chessL1":"@@WOW:datauri:image/png:assets/r2/2e78d84b29.png@@","award_chessL2":"@@WOW:datauri:image/png:assets/r2/69b70e05c2.png@@","award_chessL3":"@@WOW:datauri:image/png:assets/r2/aabc028896.png@@","award_chessL4":"@@WOW:datauri:image/png:assets/r2/5a699dda8c.png@@","award_chessStreak":"@@WOW:datauri:image/png:assets/r2/5822e1efe0.png@@","award_civilian":"@@WOW:datauri:image/png:assets/r2/4cafee2942.png@@","award_complete":"@@WOW:datauri:image/png:assets/r2/7acf014512.png@@","award_controls12":"@@WOW:datauri:image/png:assets/r2/25f31223ce.png@@","award_controls20":"@@WOW:datauri:image/png:assets/r2/0884ca5d6d.png@@","award_controls32":"@@WOW:datauri:image/png:assets/r2/e74e99a695.png@@","award_controls4":"@@WOW:datauri:image/png:assets/r2/4585c99257.png@@","award_durakAll":"@@WOW:datauri:image/png:assets/r2/9239c9afd0.png@@","award_durakClean":"@@WOW:datauri:image/png:assets/r2/9925c5527e.png@@","award_durakFirst":"@@WOW:datauri:image/png:assets/r2/36698afc72.png@@","award_durakHard":"@@WOW:datauri:image/png:assets/r2/599f074bb9.png@@","award_durakStreak":"@@WOW:datauri:image/png:assets/r2/a5e83b9ba6.png@@","award_durakTrio":"@@WOW:datauri:image/png:assets/r2/a7d2f7f999.png@@","award_exam1":"@@WOW:datauri:image/png:assets/r2/6808092db7.png@@","award_exam2":"@@WOW:datauri:image/png:assets/r2/d1aae29b0f.png@@","award_exam3":"@@WOW:datauri:image/png:assets/r2/062c9feb80.png@@","award_exam4":"@@WOW:datauri:image/png:assets/r2/73a10b0d62.png@@","award_first":"@@WOW:datauri:image/png:assets/r2/d87d4942c0.png@@","award_level1":"@@WOW:datauri:image/png:assets/r2/b0642c92ad.png@@","award_level2":"@@WOW:datauri:image/png:assets/r2/6ae80bd0f7.png@@","award_level3":"@@WOW:datauri:image/png:assets/r2/99a5a9a347.png@@","award_level4":"@@WOW:datauri:image/png:assets/r2/2fb9506801.png@@","award_master":"@@WOW:datauri:image/png:assets/r2/b3e52ac242.png@@","award_modules12":"@@WOW:datauri:image/png:assets/r2/5a0dac10db.png@@","award_practice120":"@@WOW:datauri:image/png:assets/r2/e566a08506.png@@","award_practice25":"@@WOW:datauri:image/png:assets/r2/75a1dbc939.png@@","award_practice5":"@@WOW:datauri:image/png:assets/r2/3e37d6b7ec.png@@","award_practice60":"@@WOW:datauri:image/png:assets/r2/a1ddfbe5e5.png@@","award_scholar":"@@WOW:datauri:image/png:assets/r2/7e614e8381.png@@","award_variety":"@@WOW:datauri:image/png:assets/r2/0d746dfbaf.png@@","award_xp5k":"@@WOW:datauri:image/png:assets/r2/5517f66706.png@@","module_01":"@@WOW:datauri:image/jpeg:assets/r2/0324d090fd.jpg@@","module_02":"@@WOW:datauri:image/jpeg:assets/r2/4e206fb79d.jpg@@","module_03":"@@WOW:datauri:image/jpeg:assets/r2/3786f2a413.jpg@@","module_04":"@@WOW:datauri:image/jpeg:assets/r2/59ce28af69.jpg@@","module_05":"@@WOW:datauri:image/jpeg:assets/r2/f6efead44f.jpg@@","module_06":"@@WOW:datauri:image/jpeg:assets/r2/b5ec93fd25.jpg@@","module_07":"@@WOW:datauri:image/jpeg:assets/r2/44f4cb13d8.jpg@@","module_08":"@@WOW:datauri:image/jpeg:assets/r2/ef15f00822.jpg@@","game_chess_cover":"@@WOW:datauri:image/jpeg:assets/r2/2bc5383d55.jpg@@","game_durak_cover":"@@WOW:datauri:image/jpeg:assets/r2/becd6d5575.jpg@@","home_hero":"@@WOW:datauri:image/jpeg:assets/r2/3786f2a413.jpg@@"};
  let uxScreen='', uxTab=0, uxPage=0, uxAward='', uxClue=false;
  const uxL=(uk,en)=>S.lang==='uk'?uk:en;
  const uxImg=(id,cls='ux-icon')=>`<img class="${cls}" src="${UX_ART[id]||UX_ART.info}" alt="" aria-hidden="true">`;
  const uxTitle=(title,sub='')=>`<header class="ux-heading"><h1>${esc(title)}</h1>${sub?`<p>${esc(sub)}</p>`:''}</header>`;
  const uxTabs=(items)=>`<div class="ux-tabs" role="group">${items.map((x,i)=>`<button data-ux-tab="${i}" aria-pressed="${uxTab===i}" class="${uxTab===i?'on':''}">${esc(x)}</button>`).join('')}</div>`;
  const uxRow=(attr,icon,title,sub='',end='›')=>`<button class="ux-row" ${attr}>${uxImg(icon)}<span><b>${esc(title)}</b>${sub?`<small>${esc(sub)}</small>`:''}</span><span class="ux-end">${end}</span></button>`;
  const uxPager=(n,size)=>{const pages=Math.max(1,Math.ceil(n/size));return pages===1?'':`<div class="ux-pager"><button data-ux-page="${uxPage-1}" ${uxPage===0?'disabled':''}>‹</button><span>${uxPage+1} / ${pages}</span><button data-ux-page="${uxPage+1}" ${uxPage>=pages-1?'disabled':''}>›</button></div>`};
  const uxLevel=()=>['I','II','III','IV'][S.level-1];
  const uxLevels=()=>`<div class="ux-tabs ux-levels">${[1,2,3,4].map(i=>`<button class="${S.level===i?'on':''}" data-level="${i}" aria-pressed="${S.level===i}" title="${esc(levels[S.lang][i-1])}">${['I','II','III','IV'][i-1]}</button>`).join('')}</div>`;
  const uxReal=()=>S.teacher&&S.studentSnapshot?S.studentSnapshot.progress:P;
  function uxAwards(game=false){
    let all=game?wowDisplayGameAwards():wowDisplayAwards(), done=all.filter(a=>a.earned).length;
    const labels=game?[uxL('Шахи','Chess'),uxL('Дурень','Durak')]:[uxL('Бронза','Bronze'),uxL('Срібло','Silver'),uxL('Золото','Gold'),uxL('Платина','Platinum')];
    const subset=game?all.filter(a=>a.game===(uxTab===0?'chess':'durak')):all.filter(a=>a.tier===uxTab);
    const selected=subset.find(a=>a.id===uxAward);
    return `<div class="ux-subline"><b>${uxL('Колекція','Collection')}</b><strong>${done}/${all.length}</strong></div>${uxTabs(labels)}<div class="ux-awards">${subset.map(a=>`<button data-ux-award="${esc(a.id)}" class="ux-award ${a.earned?'earned':''} ${a.id===uxAward?'on':''}">${uxImg('award_'+a.id,'ux-medal')}<b>${esc(S.lang==='uk'?a.uk:a.en)}</b><small>${a.earned?'✓':`${Math.min(a.value,a.target)}/${a.target}`}</small></button>`).join('')}</div><div class="ux-award-detail">${selected?`<b>${esc(S.lang==='uk'?selected.uk:selected.en)}</b><p>${esc(S.lang==='uk'?selected.reqUk:selected.reqEn)}</p>`:uxL('Натисни нагороду, щоб побачити умови.','Select an award to see its requirements.')}</div>${S.teacher?`<small class="ux-demo-note">${uxL('Демонстрація · нагороди відкриті лише для показу','Demo · awards unlocked for display only')}</small>`:''}`;
  }
  document.addEventListener('click',e=>{const b=e.target.closest('[data-ux-tab],[data-ux-page],[data-ux-award],[data-ux-section],[data-ux-clue]');if(!b||b.disabled)return;e.stopPropagation();if(b.hasAttribute('data-ux-tab')){uxTab=+b.dataset.uxTab;uxPage=0;uxAward=''}if(b.hasAttribute('data-ux-page'))uxPage=Math.max(0,+b.dataset.uxPage);if(b.hasAttribute('data-ux-award'))uxAward=b.dataset.uxAward;if(b.hasAttribute('data-ux-section')){uxSection=b.dataset.uxSection;uxTab=0;uxPage=uxSection==='ranks'?Math.floor(rankIndex()/6):0;uxAward=''}if(b.hasAttribute('data-ux-clue'))uxClue=!uxClue;render();},true);
  let uxSection='overview';

  function render() {
    if(uxScreen!==S.screen){uxScreen=S.screen;uxTab=0;uxPage=0;uxAward="";uxSection="overview";uxClue=false;}
    $("#app").dataset.screen=S.screen; $("#app").dataset.exercise=S.session?.type||"";
    const hadFocus = document.activeElement && document.activeElement.closest?.('#app'),
      focusSel = focusKey(document.activeElement);
    document.documentElement.lang = S.lang;
    document.title = S.lang === 'uk' ? 'МГП — Академія · Battlefield' : 'IHL Academy · Battlefield';
    if (S.screen === 'theory') {
      const page = `${S.level}:${S.mod}:${S.lesson}`;
      if (page !== S.theoryPage) {
        S.theoryPage = page;
        S.pageShownAt = performance.now();
      }
    }
    const root = $('#app');
    root.classList.toggle('big', P.settings.big);
    root.classList.toggle('contrast', P.settings.contrast);
    root.classList.toggle('reduce', P.settings.reduce);
    document.documentElement.dataset.gfx = gfxMode();
    $('#top').innerHTML = ['intro', 'chess', 'durak'].includes(S.screen) ? '' : topBar();
    $('#top').style.display = ['intro', 'chess', 'durak'].includes(S.screen) ? 'none' : '';
    $('#stage').classList.toggle('nopad', S.screen === 'chess' || S.screen === 'durak');
    let body = '';
    switch (S.screen) {
      case 'intro':
        body = pageIntro();
        break;
      case 'home':
        body = pageStart();
        break;
      case 'learn':
      case 'map':
        body = pageLearn();
        break;
      case 'practice':
        body = pagePractice();
        break;
      case 'module':
        body = pageModule();
        break;
      case 'theory':
        body = pageTheory();
        break;
      case 'gameMenu':
        body = pageGameMenu();
        break;
      case 'arcade':
        body = pageArcade();
        break;
      case 'chess':
        body = pageChess();
        break;
      case 'durak':
        body = pageDurak();
        break;
      case 'play':
        body = pagePlay();
        break;
      case 'result':
        body = pageResult();
        break;
      case 'trials':
        body = pageTrials();
        break;
      case 'career':
        body = pageCareer();
        break;
      case 'settings':
        body = pageSettings();
        break;
      case 'glossary':
        body = pageGlossary();
        break;
      case 'library':
        body = pageLibrary();
        break;
      case 'daily':
        body = pageDaily();
        break;
      case 'casePractice':
        body = pageCasePractice();
        break;
      default:
        body = pageLearn();
    }
    $('#stage').innerHTML =
      (P.settings.timer && S.screen === 'play' && S.session && !['exam', 'control'].includes(S.session.type)
        ? '<div id="timerBadge" class="eyebrow" style="text-align:right;margin-bottom:7px"></div>'
        : '') +
      body;
    manageClock();
    const nav = bottomNav();
    $('#nav').innerHTML = nav; // hidden by CSS (#nav:empty) on screens without tabs
    $('#app').classList.toggle('has-nav', !!nav);
    academyPaginate();
    renderOverlay();
    if (S.screen === 'chess') hydrateChess();
    if (S.screen === 'durak') hydrateDurak();
    if (hadFocus && !S.modal) {
      const again = focusSel && document.querySelector('#app ' + focusSel);
      const target = again && !again.disabled ? again : document.querySelector('#stage h1, #stage h2, #stage button');
      if (target) {
        if (!target.matches('button, input, [tabindex]')) target.setAttribute('tabindex', '-1');
        target.focus({ preventScroll: true });
      }
    }
  }
