  function pageIntro() {
    let v = S.introStep;
    return `<div class="intro"><div class="eyebrow">${esc(S.lang === 'uk' ? 'МГП' : 'IHL')}</div><h1>${esc(v === 0 ? t('introWelcome') : v === 1 ? t('introGuide') : t('introPlay'))}</h1><p class="lead">${esc(v === 0 ? t('introText') : v === 1 ? t('introGuideText') : t('levelSub'))}</p>${v === 2 ? `<label class="tiny" for="nick">${esc(t('nickname'))}</label><input id="nick" class="fname" maxlength="24" value="${esc(S.introNick ?? P.nick ?? '')}" aria-label="${esc(t('nicknamePlaceholder'))}" placeholder="${esc(t('nicknamePlaceholder'))}"><div class="chooser">${[1, 2, 3, 4].map(i => `<button data-onlevel="${i}" class="${S.level === i ? 'selected' : ''}">${['I', 'II', 'III', 'IV'][i - 1]} · ${esc(levels[S.lang][i - 1])}</button>`).join('')}</div>` : ''}<div class="intro-dots">${[0, 1, 2].map(i => `<span class="${v === i ? 'active' : ''}"></span>`).join('')}</div><div class="buttons"><button class="outline" data-act="skipIntro">${esc(t('skip'))}</button><button class="bigbutton" data-act="introNext">${esc(v === 2 ? t('begin') : t('next'))} →</button></div></div>`;
  }
  function pageHome() {
    let done = controlsDone(),
      rank = rankName();
    return `<div class="hero"><div class="overline">${esc(S.lang === 'uk' ? 'МГП' : 'IHL')} · ${esc(S.lang === 'uk' ? 'Навчальна пригода' : 'Learning adventure')}</div><h1>${esc(t('hero'))}</h1><p class="subtitle">${esc(t('hello'))}, ${esc(displayNick())}! ${esc(t('currentRank'))}: ${esc(rank)}</p><div class="hero-kpi"><span>★ ${P.xp} XP</span><span>✦ ${done}/32 ${esc(t('modules'))}</span><span>🏅 ${awarded()}</span></div></div><button class="bigbutton full" data-act="continue">▶ ${esc(t('continue'))} →</button><div class="shortcut home-grid"><button class="tile" data-nav="map"><span class="icon">🗺</span><b>${esc(t('map'))}</b></button><button class="tile" data-nav="games"><span class="icon">🎯</span><b>${esc(t('games'))}</b></button><button class="tile" data-nav="glossary"><span class="icon">📖</span><b>${esc(t('encyclopedia'))}</b></button><button class="tile" data-nav="trials"><span class="icon">🏆</span><b>${esc(t('trials'))}</b></button><button class="tile" data-nav="career"><span class="icon">◈</span><b>${esc(t('career'))}</b></button><div class="tile level-tile"><span class="level-badge"><strong>${['I', 'II', 'III', 'IV'][S.level - 1]}</strong> ${esc(t('level'))}</span><b>${esc(t('levelsTile'))}</b><div class="level-picks">${[1, 2, 3, 4].map(i => `<button type="button" data-level="${i}" class="${i === S.level ? 'active' : ''}" aria-label="${esc(t('level'))} ${['I', 'II', 'III', 'IV'][i - 1]}: ${esc(levels[S.lang][i - 1])}" aria-pressed="${i === S.level}">${['I', 'II', 'III', 'IV'][i - 1]}</button>`).join('')}</div><span class="tilesmall">${esc(levels[S.lang][S.level - 1])}</span></div></div><button class="cardbtn" data-act="caseList"><div class="cardrow"><span class="pic">§</span><span class="grow"><b>${wowCaseText('Ситуаційний практикум МГП', 'IHL scenario practice')}</b><br><small>${wowCaseProgress(uxReal())}/15</small></span></div></button><div class="buttons quick-links"><button class="outline" data-nav="glossary">📖 ${esc(t('terms'))}</button><button class="outline" data-nav="daily">✦ ${esc(t('missions'))}</button><button class="outline" data-nav="settings">⚙</button></div>`;
  }
  function pageMap() {
    let completed = controlsDone();
    return `<h1>${esc(t('map'))}</h1><div class="steps"><span class="eyebrow">${esc(t('level'))} ${['I', 'II', 'III', 'IV'][S.level - 1]}</span><div class="progress"><span style="width:${(completed / 8) * 100}%"></span></div><b>${completed}/8</b></div><p class="lead">${esc(S.lang === 'uk' ? 'Від першого модуля внизу до восьмого вгорі. Навчання доступне завжди.' : 'From Module 1 at the bottom to Module 8 at the top. Learning is always available.')}</p><div class="mapback"><div class="map-title">↟ ${esc(S.lang === 'uk' ? 'Шлях від 1 до 8 · знизу вгору' : 'From 1 to 8 · bottom to top')} ↟</div><div class="map-route">${DATA.modules
      .slice()
      .reverse()
      .map((m, ri) => {
        let i = 7 - ri,
          done = P.controls[controlKey(i)],
          unlocked = i === 0 || !!P.controls[controlKey(i - 1)];
        return `<button class="module-node ${done ? 'done' : unlocked ? 'active' : 'lock'}" data-module="${i}"><span class="orb">${i + 1}</span><span class="nodetxt"><b>${esc(S.lang === 'uk' ? 'Модуль' : 'Module')} ${i + 1}</b><small>${esc(m.title[S.lang])}</small></span><span class="status">${done ? '✓' : unlocked ? '➜' : '🔒'}</span></button>`;
      })
      .join(
        '',
      )}</div></div><p class="footnote">${esc(S.lang === 'uk' ? 'Замок обмежує лише доступ до контрольного завдання, а не до теорії чи ігор.' : 'The lock applies only to assessments, not to theory or games.')}</p>`;
  }
  function pageModule(){const m=mod(),done=!!P.controls[controlKey()],open=S.teacher||S.mod===0||!!P.controls[controlKey(S.mod-1)];return `<div class="ux-module-hero"><img src="${moduleArt(S.mod)}" alt=""><div><small>${uxL('МОДУЛЬ','MODULE')} ${m.id}/8</small><h1>${esc(m.title[S.lang])}</h1></div></div><div class="ux-list">${uxRow('data-nav="theory"','theory',t('study'),lev().reading[S.lang].length+' '+uxL('розділів','sections'))}${uxRow('data-nav="gameMenu"','train',t('practice'),trainingDone(S.mod)+'/5')}${uxRow('data-act="control"',open?'control':'locked',t('control'),done?t('done'):open?countQuestions(lev().control.length):t('controlsUnlock'))}</div>`;}
  let academyBook={key:'',part:0,pages:[],text:'',previous:false};
  function pageTheory() {
    const secs=lev().reading[S.lang],sect=secs[Math.min(S.lesson,secs.length-1)]||{heading:t('study'),body:''};
    const key=`${S.lang}:${S.level}:${S.mod}:${S.lesson}`;
    if(academyBook.key!==key){academyBook.key=key;academyBook.part=0;academyBook.pages=[];}
    academyBook.text=String(sect.body||'');
    return `<div class="academy-book"><div class="steps"><span class="eyebrow">${esc(t('study'))}</span><div class="progress"><span style="width:${((S.lesson+1)/secs.length)*100}%"></span></div><b>${S.lesson+1}/${secs.length}</b></div><article class="academy-leaf"><h2>${esc(sect.heading)}</h2><div class="academy-illustration"><img src="${moduleArt(S.mod)}" alt=""></div><div class="academy-reading"><p class="lesson" id="academy-text">${esc(sect.body)}</p></div></article><div class="academy-book-footer"><div class="academy-page-count" id="academy-page-count" aria-live="polite"></div><div class="buttons"><button class="outline" data-act="lessonPrev">← ${esc(t('back'))}</button><button class="bigbutton" data-act="lessonNext">${esc(t('next'))} →</button></div><button class="outline full academy-train" data-nav="gameMenu">${esc(t('practice'))} →</button></div></div>`;
  }
  function academyPaginate(){
    if(S.screen!=='theory'){academyBook.key='';academyBook.previous=false;return;}
    const el=document.getElementById('academy-text'),area=el?.parentElement;if(!area)return;
    const text=academyBook.text, words=text.match(/\S+\s*|\s+/g)||[''];
    const available=Math.max(40,area.clientHeight-2),pages=[];
    let current='';
    const fits=x=>{el.textContent=x;return el.scrollHeight<=available;};
    for(let token of words){
      if(current&&!fits(current+token)){pages.push(current);current='';}
      // exceptionally long unbroken terms must not be clipped
      while(token&&!fits(token)){let n=token.length;while(n>1&&!fits(token.slice(0,n)))n=Math.max(1,Math.floor(n*.85));pages.push(token.slice(0,n));token=token.slice(n);}
      current+=token;
    }
    if(current||!pages.length)pages.push(current);
    academyBook.pages=pages;
    if(academyBook.previous){academyBook.part=pages.length-1;academyBook.previous=false;}
    academyBook.part=Math.min(academyBook.part,pages.length-1);
    academyShowPart();
  }
  function academyShowPart(){
    const el=document.getElementById('academy-text');if(!el)return;
    const p=academyBook.part,n=academyBook.pages.length;
    el.textContent=academyBook.pages[p]??academyBook.text;
    document.getElementById('academy-page-count').textContent=uxL('Сторінка ','Page ')+(p+1)+' / '+n;
    const prev=document.querySelector('#stage [data-act="lessonPrev"]'),next=document.querySelector('#stage [data-act="lessonNext"]');
    prev.disabled=S.lesson===0&&p===0;
    next.textContent=(S.lesson===lev().reading[S.lang].length-1&&p===n-1?t('toGames'):t('next'))+' →';
  }
  window.addEventListener('resize',()=>{if(S.screen==='theory')academyPaginate();});
  const choices = [
    ['quiz', '📋'],
    ['tf', '✓'],
    ['matching', '⇄'],
    ['words', '◯'],
    ['crossword', '▦'],
  ];
