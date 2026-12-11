  function wowAwardCatalog(p) {
    const levels = [1, 2, 3, 4],
      controlCounts = levels.map(l =>
        Array.from({ length: 8 }, (_, m) => (p.controls?.[`${l}-${m}`] === true ? 1 : 0)).reduce(
          (a, b) => a + b,
          0,
        ),
      );
    const controls = controlCounts.reduce((a, b) => a + b, 0),
      exams = levels.filter(l => p.exams?.[String(l)]?.passed === true).length;
    const practices = Object.keys(p.games || {}).filter(
      k => p.games[k] === true && /^(quiz|tf|matching|words|crossword):[1-4]:[0-7]$/.test(k),
    );
    const kinds = new Set(practices.map(k => k.split(':')[0])).size,
      modules = new Set(practices.map(k => k.split(':').slice(1).join(':'))).size;
    const xp = Number.isSafeInteger(p.xp) && p.xp >= 0 ? p.xp : 0;
    const a = (id, tier, icon, uk, en, reqUk, reqEn, value, target) => ({
      id,
      tier,
      icon,
      uk,
      en,
      reqUk,
      reqEn,
      value,
      target,
      earned: value >= target,
    });
    return [
      a(
        'first',
        0,
        '✦',
        'Перший крок',
        'First step',
        '1 пройдене тренування',
        '1 completed practice activity',
        practices.length,
        1,
      ),
      a(
        'scholar',
        0,
        '§',
        'Знавець основ',
        'Foundations expert',
        '1 складений контроль',
        '1 module assessment passed',
        controls,
        1,
      ),
      a(
        'civilian',
        0,
        '⬟',
        'Захисник цивільних',
        'Civilian protector',
        '3 контролі рівня I',
        '3 level I assessments',
        controlCounts[0],
        3,
      ),
      a(
        'practice5',
        0,
        '⚙',
        'Польова практика',
        'Field practice',
        '5 різних тренувань',
        '5 distinct practice activities',
        practices.length,
        5,
      ),
      a(
        'variety',
        0,
        '◇',
        'Універсал',
        'Versatile learner',
        'Усі 5 типів тренувань',
        'All 5 practice types',
        kinds,
        5,
      ),
      a(
        'controls4',
        0,
        '★',
        'Півдороги',
        'Halfway there',
        '4 складені контролі',
        '4 assessments passed',
        controls,
        4,
      ),
      a(
        'master',
        1,
        '✥',
        'Майстер практики',
        'Practice master',
        '10 різних тренувань',
        '10 distinct practice activities',
        practices.length,
        10,
      ),
      a(
        'level1',
        1,
        'Ⅰ',
        'Школа права',
        'School of law',
        '8/8 контролів рівня I',
        '8/8 level I assessments',
        controlCounts[0],
        8,
      ),
      a(
        'exam1',
        1,
        '✚',
        'Сертифікований курсант',
        'Certified cadet',
        'Скласти 1 підсумковий іспит',
        'Pass 1 final exam',
        exams,
        1,
      ),
      a(
        'controls12',
        1,
        '⬢',
        'Випробуваний',
        'Proven learner',
        '12 складених контролів',
        '12 assessments passed',
        controls,
        12,
      ),
      a(
        'practice25',
        1,
        '✣',
        'Наполегливість',
        'Perseverance',
        '25 різних тренувань',
        '25 distinct practice activities',
        practices.length,
        25,
      ),
      a(
        'modules12',
        1,
        '◎',
        'Широкий кругозір',
        'Broad knowledge',
        'Тренування у 12 парах рівень/модуль',
        'Practice in 12 level/module pairs',
        modules,
        12,
      ),
      a(
        'level2',
        2,
        'Ⅱ',
        'Оперативний рівень',
        'Operational level',
        '8/8 контролів рівня II',
        '8/8 level II assessments',
        controlCounts[1],
        8,
      ),
      a(
        'level3',
        2,
        'Ⅲ',
        'Професіонал',
        'Professional',
        '8/8 контролів рівня III',
        '8/8 level III assessments',
        controlCounts[2],
        8,
      ),
      a('exam2', 2, '✪', 'Експерт', 'Expert', '2 складені іспити', '2 passed exams', exams, 2),
      a(
        'controls20',
        2,
        '⬟',
        'Служба знань',
        'Service of knowledge',
        '20 складених контролів',
        '20 assessments passed',
        controls,
        20,
      ),
      a(
        'practice60',
        2,
        '✥',
        'Ветеран тренувань',
        'Practice veteran',
        '60 різних тренувань',
        '60 distinct practice activities',
        practices.length,
        60,
      ),
      a(
        'xp5k',
        2,
        '✦',
        'Золотий стандарт',
        'Gold standard',
        '5000 XP + 16 контролів',
        '5000 XP + 16 assessments',
        Math.min(xp / 5000, controls / 16, 1) * 100,
        100,
      ),
      a(
        'level4',
        3,
        'Ⅳ',
        'Стратег права',
        'Legal strategist',
        '8/8 контролів рівня IV',
        '8/8 level IV assessments',
        controlCounts[3],
        8,
      ),
      a(
        'exam3',
        3,
        '✯',
        'Вища кваліфікація',
        'Advanced qualification',
        '3 складені іспити',
        '3 passed exams',
        exams,
        3,
      ),
      a(
        'controls32',
        3,
        '♜',
        'Бастіон знань',
        'Bastion of knowledge',
        'Усі 32 контролі',
        'All 32 assessments',
        controls,
        32,
      ),
      a(
        'practice120',
        3,
        '✵',
        'Легенда практики',
        'Practice legend',
        '120 різних тренувань',
        '120 distinct practice activities',
        practices.length,
        120,
      ),
      a('exam4', 3, '♛', 'Орден МГП', 'Order of IHL', 'Усі 4 іспити', 'All 4 exams', exams, 4),
      a(
        'complete',
        3,
        '◆',
        'Великий магістр',
        'Grand master',
        '32 контролі + 4 іспити + 160 тренувань',
        '32 assessments + 4 exams + 160 activities',
        Math.min(controls / 32, exams / 4, practices.length / 160, 1) * 100,
        100,
      ),
    ];
  }
  function wowDisplayAwards() {
    const p = S.teacher && S.studentSnapshot ? S.studentSnapshot.progress : P;
    const awards = wowAwardCatalog(p);
    return S.teacher ? awards.map(a => ({ ...a, earned: true, value: a.target })) : awards;
  }
  function wowDemoAnswer() {
    return S.teacher && S.teacherAuto;
  }
  function wowDemoHint(value) {
    return wowDemoAnswer()
      ? `<div class="notice good wow-demo-answer"><b>${esc(S.lang === 'uk' ? 'ДЕМОНСТРАЦІЯ · Правильна відповідь' : 'DEMO · Correct answer')}</b><br>${esc(value)}</div>`
      : '';
  }
  function wowAwardHall() {
    const uk = S.lang === 'uk';
    const awards = wowDisplayAwards(),
      done = awards.filter(a => a.earned).length,
      tiers = uk
        ? ['Бронза · початкові', 'Срібло · досвідчені', 'Золото · складні', 'Платина · елітні']
        : ['Bronze · beginner', 'Silver · advanced', 'Gold · difficult', 'Platinum · elite'];
    return `<section class="wow-award-hall"><div class="wow-award-summary"><div class="wow-award-top"><span>${uk ? 'КОЛЕКЦІЯ НАГОРОД' : 'AWARD COLLECTION'}</span><strong>${done}/${awards.length}</strong></div><div class="wow-award-bar"><span style="width:${(done / awards.length) * 100}%"></span></div><p>${S.teacher ? (uk ? 'ДЕМОНСТРАЦІЯ · усі 24 нагороди відкриті лише для показу. Прогрес курсанта не змінено.' : 'DEMO · all 24 awards are shown for demonstration only. Student progress is unchanged.') : uk ? 'Нагороди залежать від зафіксованих результатів навчання. Вільні ігри не дають XP.' : 'Awards reflect recorded learning progress. Free-play games grant no XP.'}</p></div>${tiers
      .map(
        (name, tier) =>
          `<div class="wow-award-group"><div class="wow-award-heading">${name}</div><div class="wow-awards-grid">${awards
            .filter(a => a.tier === tier)
            .map(
              a =>
                `<article class="wow-award ${a.earned ? 'earned' : ''}" data-tier="${tier}" data-award="${a.id}"><div class="wow-medal" aria-hidden="true"><span>${a.icon}</span></div><div><b>${esc(uk ? a.uk : a.en)}</b><small>${esc(uk ? a.reqUk : a.reqEn)}</small></div><div class="wow-award-progress"><div class="wow-award-bar"><span style="width:${Math.min(100, Math.max(0, (a.value / a.target) * 100))}%"></span></div><span>${a.earned ? '✓' : a.target === 100 ? `${Math.floor(a.value)}%` : `${Math.min(a.target, a.value)}/${a.target}`}</span></div></article>`,
            )
            .join('')}</div></div>`,
      )
      .join('')}</section>`;
  }

  /** Announces learning awards earned by the last write (game awards were removed 11.12.2026). */
  function earnedAwardIds(p) {
    return new Set(wowAwardCatalog(p).filter(x => x.earned).map(x => x.id));
  }
  function announceNewAwards(before, p = P) {
    if (S.teacher) return;
    const fresh = wowAwardCatalog(p).filter(x => x.earned && !before.has(x.id));
    if (fresh.length)
      setToast(
        (S.lang === 'uk' ? '🏅 Нова нагорода: ' : '🏅 New award: ') +
          fresh.map(x => (S.lang === 'uk' ? x.uk : x.en)).join(', '),
        4500,
        'award',
      );
  }
