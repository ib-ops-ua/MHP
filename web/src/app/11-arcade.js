  /**
   * Games fill the space below the toolbar exactly, so they can lay themselves out for the
   * viewport (portrait or landscape, 6–12") instead of making the page scroll.
   */
  function gameFrameHeight(f) {
    const top = f.getBoundingClientRect().top + window.scrollY;
    const nav = document.getElementById('nav')?.offsetHeight || 0;
    const pad = parseFloat(getComputedStyle(document.getElementById('stage')).paddingBottom) || 0;
    return Math.max(260, Math.floor(window.innerHeight - f.getBoundingClientRect().top - nav - pad - 2));
  }
  window.addEventListener('resize', () => {
    for (const f of document.querySelectorAll('#stage iframe')) f.style.height = gameFrameHeight(f) + 'px';
  });
  function pageArcade(){if(uxSection==='gameAwards')return `${uxTitle(uxL('Ігрові нагороди','Game awards'))}<button class="outline full" data-ux-section="overview">${uxL('← До ігор','← Back to games')}</button>${uxAwards(true)}`;return `${uxTitle(uxL('Ігровий центр','Game centre'),uxL('Дві гри · офлайн · без навчальних XP','Two games · offline · no learning XP'))}<div class="ux-arcade">${[['launchChess','game_chess_cover',uxL('Військові шахи','Military Chess'),uxL('4 рівні складності','4 difficulty levels')],['launchDurak','game_durak_cover',uxL('Військовий дурень','War Durak'),uxL('2–3 гравці','2–3 players')]].map(([act,img,title,sub])=>`<button class="ux-game" data-act="${act}"><img src="${UX_ART[img]}" alt=""><div><h2>${title}</h2><small>${sub}</small><span class="ux-cta">${uxL('Грати','Play')} →</span></div></button>`).join('')}</div>${uxSection==='gameAwards'?`<button class="outline full" data-ux-section="overview">${uxL('← До ігор','← Back to games')}</button>${uxAwards(true)}`:uxRow('data-ux-section="gameAwards"','exam',uxL('Ігрові нагороди','Game awards'),wowDisplayGameAwards().filter(x=>x.earned).length+'/13')}`;}
  function pageChess() {
    return `<div class="chess-toolbar"><button class="outline game-back" data-nav="arcade" aria-label="${esc(t('chessBack'))}">← <span class="gb-full">${esc(t('chessBack'))}</span><span class="gb-short" aria-hidden="true">${esc(uxL('До ігор', 'Games'))}</span></button><div><b>${esc(t('chess'))}</b><small>${esc(S.lang === 'uk' ? 'Військові шахи' : 'Military chess')}</small></div><button class="game-rank" data-act="rankTap" aria-label="${esc(rankName())}">${rankBadge('rank-badge')}</button></div><div class="game-frame-wrap"><iframe id="chessFrame" title="${esc(t('chess'))}" loading="eager" allow="autoplay" referrerpolicy="no-referrer"></iframe></div>`;
  }
  let originalChessHtml = null;
  /** The APK ships the game as its own page ("@src:<path>"); the desktop file embeds it in base64. */
  async function decodeChess() {
    if (originalChessHtml) return originalChessHtml;
    const node = document.getElementById('chessOriginalBase64');
    if (!node) throw Error('Chess asset missing');
    const encoded = node.textContent.trim();
    if (encoded.startsWith('@src:')) {
      const r = await fetch(encoded.slice(5));
      if (!r.ok) throw Error('Chess page ' + r.status);
      return (originalChessHtml = await r.text());
    }
    const binary = atob(encoded),
      bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    originalChessHtml = new TextDecoder('utf-8').decode(bytes);
    return originalChessHtml;
  }
  async function hydrateChess() {
    const f = document.getElementById('chessFrame');
    if (!f) return;
    try {
      f.addEventListener(
        'load',
        () => {
          try {
            const d = f.contentDocument;
            if (!d) return;
            const id = S.lang === 'en' ? 'langEn' : 'langUk';
            d.getElementById(id)?.click();
            let box = d.getElementById('game') || d.body;
            function resize() {
              f.style.height = gameFrameHeight(f) + 'px';
            }
            resize();
            if (typeof ResizeObserver !== 'undefined') {
              const ro = new ResizeObserver(resize);
              ro.observe(box);
              f._chessResizeObserver = ro;
            }
            f._chessResizeInterval = setInterval(() => {
              if (!f.isConnected) {
                clearInterval(f._chessResizeInterval);
                f._chessResizeObserver?.disconnect();
              } else resize();
            }, 2500);
          } catch (err) {
            console.warn('Chess sizing', err);
          }
        },
        { once: true },
      );
      const page = await decodeChess();
      if (!f.isConnected) return; // the player left before the page arrived
      f.srcdoc = page.replace(
        /<head[^>]*>/i,
        m => m + '<script>window.WOW_DEMO=' + JSON.stringify(S.teacher) + ';<\/script>' + '<style id="bf-game-visual">' + " :root{--gold:#ffad66;--edge:#6d8593;--ink:#f0f5f8;--panel1:#263c4b;--panel2:#12232e} body{background:#0b1923!important;color:#f1f6f8} button:focus-visible{outline:2px solid #8dd9ff!important} button:active:not(:disabled){filter:brightness(.88)} .player,.score-grid>div,.end-stats div{background:linear-gradient(#2b4352,#142833)!important} .modal-box,.toolpanel,dialog,.result-dialog{background:linear-gradient(#253d4a,#112430)!important;border-color:#75909e!important;color:#f4f9fc} .modal-actions button.primary,.setup-done{background:linear-gradient(#ffad6b,#ff711c)!important;color:#101b22!important;border-color:#ffae71!important} .game{background:radial-gradient(ellipse at 50% 45%,#2a424f,#0b1a24 78%)!important}.board-shell{background:linear-gradient(130deg,#82949a,#22343e 40%,#687d87)!important;border-color:#8399a3!important}.controls button,.secondary button,.wow-board-options button,.difficulty{background:linear-gradient(#334f60,#152935)!important;border-color:#718894!important;color:#f0f7fa!important;border-radius:5px!important;box-shadow:0 2px #08151d!important}.controls .confirm{background:linear-gradient(#ffac65,#ff761e)!important;color:#14212a!important}.gamebar>div{border-color:#627f90!important}.file-ruler,.rank-ruler{color:#e0e9ee!important}.controls button>span:first-child{height:25px;width:25px;display:block;margin:auto;font-size:0!important;background-size:contain;background-position:center;background-repeat:no-repeat}#newBtn>span:first-child{background-image:url(\"@@WOW:datauri:image/png:assets/r2/0fa8461779.png@@\")}#undoBtn>span:first-child{background-image:url(\"@@WOW:datauri:image/png:assets/r2/052cc4f3c8.png@@\")}#resignBtn>span:first-child{background-image:url(\"@@WOW:datauri:image/png:assets/r2/8418c4860d.png@@\")}#hintBtn>span:first-child{background-image:url(\"@@WOW:datauri:image/png:assets/r2/77eb5a3aa3.png@@\")}#journalBtn>span:first-child{background-image:url(\"@@WOW:datauri:image/png:assets/r2/da2462f738.png@@\")}#confirmBtn>span:first-child{background-image:url(\"@@WOW:datauri:image/png:assets/r2/00d8ff542e.png@@\")}" + '</style>',
      );
    } catch (err) {
      const wrap = f.closest('.game-frame-wrap');
      if (wrap)
        wrap.innerHTML =
          '<p role="alert">' +
          esc(S.lang === 'uk' ? 'Не вдалося відкрити шахи:' : 'Chess could not load:') +
          ' ' +
          esc(err.message) +
          '</p>';
    }
  }
  function pageDurak() {
    return `<div class="chess-toolbar"><button class="outline game-back" data-nav="arcade" aria-label="${esc(t('durakBack'))}">← <span class="gb-full">${esc(t('durakBack'))}</span><span class="gb-short" aria-hidden="true">${esc(uxL('До ігор', 'Games'))}</span></button><div><b>${esc(t('durak'))}</b><small>${esc(S.lang === 'uk' ? 'Смарагдовий стіл' : 'Emerald table')}</small></div><button class="game-rank" data-act="rankTap" aria-label="${esc(rankName())}">${rankBadge('rank-badge')}</button></div><div class="game-frame-wrap"><iframe id="durakFrame" title="${esc(t('durak'))}" loading="eager" allow="autoplay" referrerpolicy="no-referrer"></iframe></div>`;
  }
  let originalDurakHtml = null;
  /** The APK ships the game as its own page ("@src:<path>"); the desktop file embeds it in base64. */
  async function decodeDurak() {
    if (originalDurakHtml) return originalDurakHtml;
    const node = document.getElementById('durakOriginalBase64');
    if (!node) throw Error('Durak asset missing');
    const encoded = node.textContent.trim();
    if (encoded.startsWith('@src:')) {
      const r = await fetch(encoded.slice(5));
      if (!r.ok) throw Error('Durak page ' + r.status);
      return (originalDurakHtml = await r.text());
    }
    const binary = atob(encoded),
      bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    originalDurakHtml = new TextDecoder('utf-8').decode(bytes);
    return originalDurakHtml;
  }
  async function hydrateDurak() {
    const f = document.getElementById('durakFrame');
    if (!f) return;
    try {
      f.addEventListener(
        'load',
        () => {
          try {
            const d = f.contentDocument;
            if (!d) return;
            const languageButton = d.getElementById(S.lang === 'en' ? 'langEn' : 'langUk');
            if (languageButton) languageButton.click();
            let box = d.getElementById('game') || d.body;
            function resize() {
              f.style.height = gameFrameHeight(f) + 'px';
            }
            resize();
            if (typeof ResizeObserver !== 'undefined') {
              const ro = new ResizeObserver(resize);
              ro.observe(box);
              f._durakResizeObserver = ro;
            }
            f._durakResizeInterval = setInterval(() => {
              if (!f.isConnected) {
                clearInterval(f._durakResizeInterval);
                f._durakResizeObserver?.disconnect();
              } else resize();
            }, 2500);
          } catch (err) {
            console.warn('Durak sizing', err);
          }
        },
        { once: true },
      );
      const page = await decodeDurak();
      if (!f.isConnected) return; // the player left before the page arrived
      f.srcdoc = page.replace(
        /<head[^>]*>/i,
        m => m + '<script>window.WOW_DEMO=' + JSON.stringify(S.teacher) + ';<\/script>' + '<style id="bf-game-visual">' + " :root{--gold:#ffad66;--edge:#6d8593;--ink:#f0f5f8;--panel1:#263c4b;--panel2:#12232e} body{background:#0b1923!important;color:#f1f6f8} button:focus-visible{outline:2px solid #8dd9ff!important} button:active:not(:disabled){filter:brightness(.88)} .player,.score-grid>div,.end-stats div{background:linear-gradient(#2b4352,#142833)!important} .modal-box,.toolpanel,dialog,.result-dialog{background:linear-gradient(#253d4a,#112430)!important;border-color:#75909e!important;color:#f4f9fc} .modal-actions button.primary,.setup-done{background:linear-gradient(#ffad6b,#ff711c)!important;color:#101b22!important;border-color:#ffae71!important} .nav button,.action,.choice{background:linear-gradient(#304a5b,#142b38)!important;border-color:#6b8595!important;border-radius:5px!important;color:#f3f8fa!important;box-shadow:0 2px #07131c!important}.choice.picked{border-color:#ff9a4d!important;box-shadow:inset 0 0 0 1px #ff9a4d!important}.navico{width:25px!important;height:25px!important;display:block!important;margin:auto;font-size:0!important;background-size:contain;background-position:center;background-repeat:no-repeat}.arena,.handpanel{border-color:#607b89!important}.modal-box h2,.score-grid b,.end-stats b{color:#ffb36d!important}#navNew .navico{background-image:url(\"@@WOW:datauri:image/png:assets/r2/0fa8461779.png@@\")}#navSettings .navico{background-image:url(\"@@WOW:datauri:image/png:assets/r2/ad5d0aa9a5.png@@\")}#navRules .navico{background-image:url(\"@@WOW:datauri:image/png:assets/r2/da2462f738.png@@\")}#navHistory .navico{background-image:url(\"@@WOW:datauri:image/png:assets/r2/da2462f738.png@@\")}#navStats .navico{background-image:url(\"@@WOW:datauri:image/png:assets/r2/004bd624f0.png@@\")}" + '</style>',
      );
    } catch (err) {
      const wrap = f.closest('.game-frame-wrap');
      if (wrap)
        wrap.innerHTML =
          '<p role="alert">' +
          esc(S.lang === 'uk' ? 'Не вдалося відкрити гру:' : 'Game could not load:') +
          ' ' +
          esc(err.message) +
          '</p>';
    }
  }
