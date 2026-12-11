  // ---------------------------------------------------------------- 0.7 navigation: Home / Learn / Practice
  //
  // Five tabs: Головна (start page), Навчання (learning path), Практика, Прогрес, Ігри; settings
  // sit behind ⚙ in the header. The start page answers "what do I do now?" with one big
  // Continue button; the learning path shows every module as a coloured unit with three steps
  // (theory → training → control) laid out as a winding path of round buttons.

  function firstOpenModule() {
    for (let m = 0; m < DATA.modules.length; m++) if (!P.controls[controlKey(m)]) return m;
    return 0;
  }

  function continueTarget() {
    const last = P.last;
    if (last && ['module', 'theory', 'gameMenu'].includes(last.screen) && Number.isInteger(last.mod) && P.visits > 1)
      return { screen: last.screen, mod: last.mod };
    return { screen: 'theory', mod: firstOpenModule() };
  }

  function stepLabel(screen) {
    const uk = S.lang === 'uk';
    return { theory: uk ? 'Теорія' : 'Theory', gameMenu: uk ? 'Тренування' : 'Training', module: uk ? 'Модуль' : 'Module' }[
      screen
    ];
  }

  /** How many of a module's 5 training activities are done at the current level. */
  function trainingDone(m) {
    return ['quiz', 'tf', 'matching', 'words', 'crossword'].filter(g => P.games[`${g}:${S.level}:${m}`]).length;
  }

  function todayActivity() {
    return P.daily?.last === localDay();
  }

  // ------------------------------------------------------------ start page
  function pageStart(){
    const n=continueTarget(),done=controlsDone(),due=dueMistakes().length,streak=P.daily?.last===localDay()||P.daily?.last===localDay(-1)?P.daily.streak:0;
    const tile=(attr,ico,label,sub)=>`<button class="ux-tile" ${attr}>${uxImg(ico)}<b>${esc(label)}</b><small>${esc(sub)}</small></button>`;
    return `<div class="ux-welcome"><div><div class="ux-kicker">${uxL('АКАДЕМІЯ МГП','IHL ACADEMY')}</div><h1>${uxL('Привіт','Hi')}, ${esc(P.nickAuto || /^(Курсант|Cadet|Гравець|Player)$/i.test(displayNick()) ? uxL('друже','friend') : displayNick())}!</h1><p>${uxL('Рівень','Level')} ${uxLevel()} · ${esc(levels[S.lang][S.level-1])}</p></div><button class="ux-rank" data-nav="career">${rankBadge('rank-badge')}<small>${esc(rankName())}</small><small class="ux-rank-link">${uxL('Мій прогрес ›','My progress ›')}</small></button></div><div class="ux-stats">${[['streak',streak,uxL('Серія днів','Day streak')],['xp',P.xp,'XP'],['control',done+'/8',uxL('Контролі','Assessments')]].map(([i,v,l])=>`<div>${uxImg(i)}<strong>${v}</strong><small>${l}</small></div>`).join('')}</div><button class="ux-continue" data-hero-module="${n.mod}" data-act="continue"><div class="ux-continue-copy"><small>${uxL('МОДУЛЬ','MODULE')} ${n.mod+1} · ${esc(stepLabel(n.screen))}</small><h2>${esc(DATA.modules[n.mod].title[S.lang])}</h2><span class="ux-cta">${esc(t('continue'))} ${uxImg('next')}</span></div><img src="${moduleArt(n.mod)}" alt=""></button><div class="ux-subline"><b>${uxL('Швидкі дії','Quick actions')}</b><small>${uxL('Твій темп','Your pace')}</small></div><div class="ux-tiles">${tile('data-nav="daily"','daily',uxL('Питання дня','Daily question'),todayActivity()?uxL('Виконано ✓','Done ✓'):uxL('1 питання','1 question'))}${tile('data-act="startReview"','review',uxL('Мої помилки','My mistakes'),due?countQuestions(due):uxL('Немає на сьогодні','None today'))}${tile('data-nav="trials"','exam',uxL('Іспит','Exam'),done>=8||S.teacher?uxL('Доступний','Available'):done+'/8')}${tile('data-nav="glossary"','glossary',uxL('Енцикло\u00adпедія','Encyclo\u00adpedia'),uxL('Терміни · МГП в Україні','Terms · IHL in Ukraine'))}</div>`;
  }

  // ------------------------------------------------------------ learning path
  function pageLearn(){const next=continueTarget(),done=controlsDone();const short=uxL(['Основи МГП','Принципи МГП','Комбатанти і цивільні','Полон і захист','Медичний захист','Цілі та об’єкти','Засоби й методи війни','Порушення МГП'],['IHL foundations','IHL principles','Combatants and civilians','Prisoners of war','Medical protection','Military objectives and objects','Means and methods','IHL violations']);return `${uxTitle(uxL('Навчання','Learning'),levels[S.lang][S.level-1])}${uxLevels()}<div class="ux-subline"><b>${uxL('Модулі курсу','Course modules')}</b><strong>${done}/8</strong></div><div class="ux-module-grid">${DATA.modules.slice(uxPage*4,uxPage*4+4).map((m,j)=>{const i=uxPage*4+j,passed=!!P.controls[controlKey(i)],train=trainingDone(i);return `<button class="ux-module ${i===next.mod?'current':''}" data-module="${i}" title="${esc(m.title[S.lang])}" aria-label="${esc(m.title[S.lang])}" style="--accent:${MODULE_COLORS[i]}"><span class="ux-module-art"><img src="${moduleArt(i)}" alt=""><small>${String(i+1).padStart(2,'0')}</small></span><span class="ux-module-copy"><b>${esc(short[i])}</b><small>${passed?uxL('✓ Контроль складено','✓ Assessment passed'):uxL('Вправи','Activities')+' '+train+'/5'}</small></span></button>`}).join('')}</div>${uxPager(DATA.modules.length,4)}${uxRow('data-nav="trials"','exam',uxL('Підсумковий іспит','Final exam'),done>=8||S.teacher?uxL('Доступний','Available'):done+'/8',done>=8||S.teacher?'›':'•')}`;}

  function pagePractice(){const due=dueMistakes().length,m=mod();return `${uxTitle(uxL('Практика','Practice'),uxL('Закріплюй знання у власному темпі.','Reinforce your knowledge at your own pace.'))}<div class="ux-list">${uxRow('data-act="startReview"','review',uxL('Повторення помилок','Review mistakes'),due?countQuestions(due):uxL('Немає на сьогодні','None today'))}${uxRow('data-nav="daily"','daily',t('missions'),uxL('Одне питання на сьогодні','One question today'))}${uxRow('data-nav="gameMenu"','train',uxL('Тренування: модуль ','Training: module ')+(S.mod+1),m.title[S.lang])}${uxRow('data-act="caseList"','cases',uxL('Ситуаційний практикум','Scenario practice'),wowCaseProgress(uxReal())+'/15')}</div>`;}
