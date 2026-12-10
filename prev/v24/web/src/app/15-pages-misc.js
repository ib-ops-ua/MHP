  function bfRankGallery(){const ids=Object.keys(UX_ART).filter(k=>k.startsWith('rank_')).sort();const uk=['Солдат','Старший солдат','Молодший сержант','Сержант','Старший сержант','Головний сержант','Штаб-сержант','Майстер-сержант','Старший майстер-сержант','Головний майстер-сержант','Молодший лейтенант','Лейтенант','Старший лейтенант','Капітан','Майор'],en=['Soldier','Senior Soldier','Junior Sergeant','Sergeant','Senior Sergeant','Chief Sergeant','Staff Sergeant','Master Sergeant','Senior Master Sergeant','Chief Master Sergeant','Junior Lieutenant','Lieutenant','Senior Lieutenant','Captain','Major'];const current=rankIndex();return `<div class="ux-rank-catalog">${ids.slice(uxPage*6,uxPage*6+6).map((k,j)=>{let i=uxPage*6+j;return `<div class="${i===current?'current':''}">${uxImg(k)}<b>${esc((S.lang==='uk'?uk:en)[i])}</b><small>${esc(rankRequirement(i))}</small></div>`}).join('')}</div>${uxPager(ids.length,6)}`;}
  function pageCareer(){const p=uxReal(),total=Object.values(p.controls||{}).filter(x=>x===true).length,exams=[1,2,3,4].filter(l=>p.exams[String(l)]?.passed===true).length,train=Object.keys(p.games||{}).length;const sections=[['overview',uxL('Огляд','Overview')],['awards',uxL('Нагороди','Awards')],['gameAwards',uxL('Ігри','Games')],['details',uxL('Деталі','Details')],['ranks',uxL('Звання','Ranks')]];const nav=`<div class="ux-tabs">${sections.map(([id,label])=>`<button data-ux-section="${id}" class="${uxSection===id?'on':''}">${label}</button>`).join('')}</div>`;let body=uxSection==='ranks'?bfRankGallery():uxSection==='awards'?uxAwards(false):uxSection==='gameAwards'?uxAwards(true):uxSection==='details'?`${wowMatchPanel()}<div class="panel"><b>${esc(t('personalRank'))}</b><p>${p.xp} XP</p><small>${esc(t('noGlobal'))}</small></div>${S.teacher?`<div class="panel"><b>${esc(t('teacherCode'))}</b><p>${esc(t('teacherNote'))}</p><div class="buttons"><button class="outline" data-act="teacherAuto">${esc(t('teacherAuto'))}: ${S.teacherAuto?'✓':'—'}</button><button class="outline" data-act="teacherOff">${esc(t('leaveTeacher'))}</button></div></div>`:''}`:`<div class="ux-profile">${rankBadge('rank-badge huge')}<div><small>${uxL('ПОТОЧНЕ ЗВАННЯ','CURRENT RANK')}</small><h2>${esc(rankName())}</h2><p>${esc(displayNick())} · ${p.xp} XP</p><div class="progress"><span style="width:${Math.min(100,total/32*100)}%"></span></div><small>${total}/32 ${uxL('контролів','assessments')}</small></div></div><div class="ux-score-grid">${[['control',total+'/32',uxL('Контролі','Assessments')],['exam',exams+'/4',uxL('Іспити','Exams')],['xp',p.xp,'XP'],['train',train,uxL('Тренування','Training')]].map(([i,v,l])=>`<div>${uxImg(i)}<strong>${v}</strong><small>${l}</small></div>`).join('')}</div>${uxRow('data-act="caseList"','cases',uxL('Ситуаційний практикум','Scenario practice'),wowCaseProgress(p)+'/15')}${uxRow('data-ux-section="awards"','exam',uxL('Мої нагороди','My awards'),wowDisplayAwards().filter(a=>a.earned).length+'/24')}${S.teacher?uxRow('data-ux-section="details"','settings',uxL('Режим викладача','Instructor mode'),uxL('Керування демонстрацією','Demo controls')):''}`;return `${uxTitle(t('careerTitle'))}${nav}${body}`;}
  function pageSettings(){const settings=[['sound','sound','sound'],['reduce','animations','reduce'],['contrast','contrast','contrast'],['big','font','font'],['timer','timer','timer']];return `${uxTabs([uxL('Вигляд','Display'),uxL('Рівень','Level'),uxL('Дані','Data')])}${uxTab===0?`<div class="ux-list">${settings.map(([id,label,icon])=>`<button class="ux-row ux-switch" data-setting="${id}" role="switch" aria-checked="${!!P.settings[id]}">${uxImg(icon)}<span><b>${esc(t(label))}</b></span><span class="ux-toggle ${P.settings[id]?'on':''}"></span></button>`).join('')}</div><p class="muted tiny">${esc(t('timerNote'))}</p>${uxRow('data-act="timerLength"','timer',`${P.settings.timerSeconds||90} ${uxL('секунд','seconds')}`)}${uxRow('data-act="gfx" id="gfxRow"','reduce',uxL('Графіка','Graphics'),P.settings.gfx==='auto'?uxL('Авто','Auto')+' · '+(gfxMode()==='lite'?'Lite':uxL('Повний','Full')):uxL('Вибрано вручну','Chosen manually'),P.settings.gfx==='auto'?uxL('Авто','Auto'):P.settings.gfx==='lite'?'Lite':uxL('Повний','Full'))}<p class="muted tiny">${esc(uxL('Lite вимикає дорогі ефекти на слабких телефонах. Зміст, правила й сила суперника не змінюються.','Lite turns off costly effects on budget phones. Content, rules and opponent strength stay the same.'))}</p>`:uxTab===1?`<div class="ux-list">${[1,2,3,4].map(i=>uxRow(`data-onlevel="${i}"`,'level_'+i,levels[S.lang][i-1],['I','II','III','IV'][i-1],i===S.level?'✓':'›')).join('')}</div>`:`${S.teacher?'':backupPanel()+`<button class="outline full" data-act="resetProgress">${uxL('Скинути навчальний прогрес','Reset learning progress')}</button>`}`}`;}
  // Encyclopedia (owner request, R2 feedback: «розшир енциклопедію»): two collections —
  // core IHL concepts with their treaty source, and every course term of all modules and levels.
  const GLOSS_CATS = {
    basics: ['Основи', 'Basics'],
    principles: ['Принципи', 'Principles'],
    persons: ['Особи', 'Persons'],
    objects: ['Об’єкти', 'Objects'],
    emblems: ['Емблеми', 'Emblems'],
    methods: ['Методи', 'Methods'],
    weapons: ['Зброя', 'Weapons'],
    responsibility: ['Відповідальність', 'Responsibility'],
  };
  /** Source references are written in Ukrainian abbreviations; the English view spells them out. */
  const GLOSS_SRC_EN = [
    ['Конвенція про хімічну зброю', 'Chemical Weapons Convention'],
    ['Конвенція про біологічну зброю', 'Biological Weapons Convention'],
    ['Женевський протокол', 'Geneva Protocol'],
    ['Оттавська конвенція', 'Ottawa Convention'],
    ['Гаазька конвенція', 'Hague Convention'],
    ['Дослідження МКЧХ', 'ICRC study'],
    ['Римський статут', 'Rome Statute'],
    ['Протокол II до КНЗ', 'CCW Protocol II'],
    ['Протокол IV до КНЗ', 'CCW Protocol IV'],
    ['спільна ст.', 'Common Art.'],
    ['ГП', 'Hague Regulations'],
    ['ЖК', 'GC'],
    ['ДП', 'AP'],
    ['ст.', 'Art.'],
  ];
  function glossarySrcEn(src) {
    return GLOSS_SRC_EN.reduce((t, [uk, en]) => t.split(uk).join(en), String(src || ''));
  }
  function glossaryConcepts() {
    const k = S.lang === 'uk' ? 'uk' : 'en';
    return (window.MHP_GLOSSARY || []).map(g => ({ term: g[k][0], text: g[k][1], meta: `${GLOSS_CATS[g.cat]?.[k === 'uk' ? 0 : 1] || ''} · ${k === 'uk' ? g.src : glossarySrcEn(g.src)}` }));
  }
  function glossaryCourseTerms() {
    const seen = new Map();
    DATA.modules.forEach((m, mi) =>
      m.levels.forEach((L, li) =>
        (L.words || []).forEach(w => {
          let term = String(tr(w.term) || '').trim();
          if (!term) return;
          if (term === term.toUpperCase()) term = term.charAt(0) + term.slice(1).toLowerCase();
          const key = term.toLowerCase();
          if (!seen.has(key)) seen.set(key, { term, text: tr(w.hint), meta: `${uxL('Модуль', 'Module')} ${mi + 1} · ${uxL('рівень', 'level')} ${['I', 'II', 'III', 'IV'][li]}` });
        }),
      ),
    );
    return [...seen.values()].sort((a, b) => a.term.localeCompare(b.term, S.lang));
  }
  function pageGlossary() {
    if (S.lawDoc) return pageLaw();
    const size = 5,
      q = String(S.glossQ || '').trim().toLowerCase(),
      concepts = glossaryConcepts(),
      course = glossaryCourseTerms(),
      uaCount = lawArticles().length + (window.MHP_GLOSSARY_MOU || []).length,
      // Third tab (owner request, 09.12.2026): IHL in Ukraine — national articles and the MoD glossary.
      ua = uxTab === 2 ? lawTab(q, size) : null,
      list = ua ? ua.list : (uxTab === 1 ? course : concepts).filter(x => !q || x.term.toLowerCase().includes(q) || x.text.toLowerCase().includes(q));
    const head = `${uxTitle(t('terms'), `${concepts.length + course.length + uaCount} ${uxL('статей', 'entries')}`)}${uxTabs([`${uxL('Ключові поняття', 'Key concepts')} · ${concepts.length}`, `${uxL('Терміни курсу', 'Course terms')} · ${course.length}`, `${uxL('МГП в Україні', 'IHL in Ukraine')} · ${uaCount}`])}${ua ? ua.head : ''}`;
    if (!list) return head;
    const pages = Math.max(1, Math.ceil(list.length / size));
    if (uxPage > pages - 1) uxPage = pages - 1;
    const items = list
      .slice(uxPage * size, (uxPage + 1) * size)
      .map(x => `<div class="panel"><h3>${esc(x.term)}</h3>${x.html || `<p class="lead">${esc(x.text)}</p><small class="muted">${esc(x.meta)}</small>`}</div>`)
      .join('');
    return `${head}<label class="ux-search"><span aria-hidden="true">⌕</span><input id="glossSearch" type="search" value="${esc(S.glossQ || '')}" placeholder="${uxL('Пошук у енциклопедії', 'Search the encyclopedia')}" aria-label="${uxL('Пошук у енциклопедії', 'Search the encyclopedia')}" autocomplete="off" spellcheck="false"></label><div class="ux-list">${items || `<p class="lead">${uxL('Нічого не знайдено. Спробуй інше слово.', 'Nothing found. Try another word.')}</p>`}</div>${uxPager(list.length, size)}`;
  }
  function renderOverlay() {
    hostSetCanGoBack(appCanGoBack());
    let O = $('#overlay');
    if (!S.modal) {
      O.innerHTML = '';
      return;
    }
    let m = S.modal;
    const backupHtml = overlayBackup(m);
    if (backupHtml) {
      O.innerHTML = backupHtml;
      return;
    }
    if (m.type === 'resetProgress') {
      O.innerHTML =
        '<div class="modal" role="dialog" aria-modal="true"><h2>' +
        (S.lang === 'uk' ? 'Скинути навчальний прогрес?' : 'Reset learning progress?') +
        '</h2><p>' +
        (S.lang === 'uk'
          ? 'XP і навчальні результати буде очищено. Позивний, мова і налаштування залишаться. Окремі збереження мініігор не видаляються.'
          : 'XP and learning results will be cleared. Call sign, language and settings remain. Separate minigame saves are not deleted.') +
        '</p><div class="buttons"><button class="outline" data-act="cancelModal">' +
        t('back') +
        '</button><button class="bigbutton" data-act="confirmProgressReset">' +
        (S.lang === 'uk' ? 'Підтвердити' : 'Confirm') +
        '</button></div></div>';
      return;
    }
    if (m.type === 'help')
      O.innerHTML = `<div class="modal" role="dialog" aria-modal="true"><h2>${esc(t('help'))}</h2><p>${esc(t(m.kind === 'quiz' ? 'quizHelp' : m.kind === 'tf' ? 'trueHelp' : m.kind === 'matching' ? 'matchHelp' : m.kind === 'words' ? 'wordHelp' : m.kind === 'crossword' ? 'crossHelp' : m.kind === 'exam' ? 'examRules' : 'quizHelp'))}</p><button class="bigbutton full" data-act="dismissHelp">${esc(t('dontShow'))}</button></div>`;
    else if (m.type === 'confirm')
      O.innerHTML = `<div class="modal" role="dialog" aria-modal="true"><h2>${esc(t('exitConfirm'))}</h2><p>${esc(t('exitDetail'))}</p><div class="buttons"><button class="outline" data-act="cancelModal">${esc(t('stay'))}</button><button class="bigbutton" data-act="confirmExit">${esc(t('exit'))}</button></div></div>`;
    else if (m.type === 'teacher')
      O.innerHTML = `<div class="modal" role="dialog" aria-modal="true"><h2>${esc(t('teacherCode'))}</h2><p>${esc(t('code'))}</p><input type="text" id="teacherField" aria-label="${esc(t('code'))}" spellcheck="false" autocomplete="off" autocapitalize="characters"><p id="codeResponse" class="tiny muted"></p><div class="buttons"><button class="outline" data-act="cancelModal">${esc(t('close'))}</button><button class="bigbutton" data-act="activateTeacher">${esc(t('activate'))}</button></div></div>`;
    else if (m.type === 'rank')
      O.innerHTML = `<div class="modal" role="dialog" aria-modal="true" style="text-align:center">${rankBadge('rank-badge huge')}<h2>${esc(t('rankUp'))}</h2><button class="bigbutton full" data-act="cancelModal">${esc(t('continue'))}</button></div>`;
  }
  function checkRank(oldIdx) {
    if (!S.teacher && rankIndex() > oldIdx) {
      S.modal = { type: 'rank' };
      renderOverlay();
    }
  }
