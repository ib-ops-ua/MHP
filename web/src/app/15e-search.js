  // ---------------------------------------------------------------- Library search (owner request 09.12.2026)
  //
  // One search box in «Бібліотека» finds a word, a term, an article or an order number in:
  //  1) the encyclopedia (every tab, definitions and sources),
  //  2) the reading copies of Orders No. 164 and No. 119 (chapter and paragraph),
  //  3) the text of every library PDF, page by page (law/search/*.json, built by
  //     tools/build-search-index.py; loaded only when a search starts; not in the single-file build),
  //  4) document titles.
  // Results open the right place: the chapter of the Instruction, or the page of a document as text
  // (with the PDF a tap away). Nothing here touches the course, its modules, scores or ranks.

  const SEARCH_DIR = '@@WOW:dironly:law/search@@';
  const SEARCH = { files: null, loading: null, failed: false, results: {}, pending: null, orders: {}, ready: false, counts: null, pageText: {} };
  const normQ = s =>
    String(s || '')
      .toLowerCase()
      .replace(/[’ʼ'`]/g, "'")
      .replace(/­/g, '')
      .replace(/\s+/g, ' ')
      .trim();

  /** law/x.pdf → its LIB entry and language, to label results and open the PDF. */
  function libFileOf(stem) {
    for (const [key, f] of Object.entries(LIB_FILES)) if (f.stem === stem) return { key, id: key.split('.')[0], lang: key.split('.')[1] };
    return null;
  }

  /** The full-text index lives in a background worker where the browser allows one: loading 6 MB and
   *  scanning it never touches the thread that handles taps and the keyboard (Android «not responding»
   *  was seen on the CI emulators while typing). The worker is built from this function's source, so
   *  the folder build needs no extra file; it is self-contained on purpose (no outer names). */
  function searchWorkerMain() {
    const norm = s =>
      String(s || '').toLowerCase().replace(/[’ʼ'`]/g, "'").replace(/­/g, '').replace(/\s+/g, ' ').trim();
    const same = t => t.toLowerCase().replace(/[’ʼ'`]/g, "'").replace(/\s/g, ' ');
    const files = new Map();
    let ready = false;
    // The page that owns the worker fetches the parts (requests from a worker do not reach the app's
    // asset loader on every Android WebView) and hands over the raw bytes; decoding and parsing are here.
    const dec = new TextDecoder('utf-8');
    function part(buf) {
      const d = JSON.parse(dec.decode(buf));
      let f = files.get(d.s);
      if (!f) files.set(d.s, (f = { pages: [], low: [] }));
      d.p.forEach((t, i) => (f.pages[d.o + i] = t));
    }
    function done() {
      ready = true;
      const counts = {};
      for (const [stem, f] of files) counts[stem] = f.pages.length;
      postMessage({ type: 'ready', counts });
    }
    function excerpt(page, q, words) {
      const ls = same(page);
      let j = ls.indexOf(q);
      if (j < 0) j = ls.indexOf(words[0] || q);
      if (j < 0) j = 0;
      return page.slice(Math.max(0, j - 160), j + q.length + 240);
    }
    function search(q) {
      const words = q.split(' ').filter(w => w.length > 1),
        hits = [];
      for (const [stem, f] of files) {
        const pages = [],
          ex = {};
        let count = 0;
        for (let i = 0; i < f.pages.length; i++) {
          const p = f.low[i] || (f.low[i] = norm(f.pages[i]));
          let n = 0,
            j = p.indexOf(q);
          while (j >= 0 && n < 99) {
            n++;
            j = p.indexOf(q, j + q.length);
          }
          if (!n && words.length > 1 && words.every(w => p.includes(w))) n = 1;
          if (n) {
            pages.push(i);
            count += n;
            ex[i] = excerpt(f.pages[i], q, words);
          }
        }
        if (pages.length) hits.push({ stem, pages, count, ex });
      }
      hits.sort((x, y) => y.count - x.count);
      postMessage({ type: 'result', q, hits });
    }
    let want = null;
    onmessage = e => {
      const m = e.data;
      if (m.type === 'part') {
        try {
          part(m.buf);
        } catch (err) {
          postMessage({ type: 'failed', error: String(err) });
        }
      } else if (m.type === 'done') done();
      else if (m.type === 'search') {
        // only the newest query is worth scanning: older ones queued behind it are skipped
        want = m.q;
        setTimeout(() => ready && want === m.q && search(m.q), 0);
      } else if (m.type === 'page') {
        const f = files.get(m.stem);
        postMessage({ type: 'page', stem: m.stem, i: m.i, text: f ? f.pages[m.i] || '' : '' });
      }
    };
  }

  /** The worker, started on the first search; false where workers are not available (then the
   *  slower in-page path below is used). */
  let SW = null;
  function searchWorker() {
    if (SW !== null || !SEARCH_DIR) return SW;
    try {
      const url = URL.createObjectURL(new Blob([`(${searchWorkerMain.toString()})()`], { type: 'text/javascript' }));
      SW = new Worker(url);
      SW.onmessage = e => {
        const m = e.data;
        if (m.type === 'ready') {
          SEARCH.counts = m.counts;
          SEARCH.ready = true;
        } else if (m.type === 'failed') {
          // the worker could not read the index: the in-page search takes over
          reportError(Error(m.error), 'search.worker');
          SW.terminate();
          SW = false;
          SEARCH.ready = false;
          SEARCH.pending = null;
        } else if (m.type === 'result') {
          const keep = Object.keys(SEARCH.results);
          if (keep.length > 8) delete SEARCH.results[keep[0]];
          SEARCH.results[m.q] = m.hits;
          if (SEARCH.pending === m.q) SEARCH.pending = null;
        } else if (m.type === 'page') {
          SEARCH.pageText[`${m.stem}:${m.i}`] = m.text;
          if (S.screen === 'library' && S.lawDoc === 'page') render();
          return;
        }
        if (S.screen === 'library' && !S.lawDoc && normQ(S.libQ).length >= 2) libRefresh();
        else if (S.screen === 'library' && S.lawDoc === 'page') render();
      };
      SW.onerror = e => {
        // e.g. a browser that refuses blob: workers: fall back to the in-page search
        if (e && e.preventDefault) e.preventDefault();
        if (SW) SW.terminate();
        SW = false;
        SEARCH.ready = false;
        SEARCH.pending = null;
        if (S.screen === 'library') libRefresh();
      };
      const w = SW;
      (async () => {
        const names = await (await fetch(`${SEARCH_DIR}/_files.json`)).json();
        for (const n of names) {
          const r = await fetch(`${SEARCH_DIR}/${n}`);
          if (!r.ok) throw Error(`search part ${n}: ${r.status}`);
          const buf = await r.arrayBuffer();
          if (SW !== w) return;
          w.postMessage({ type: 'part', buf }, [buf]);
        }
        w.postMessage({ type: 'done' });
      })().catch(e => {
        SEARCH.failed = true;
        reportError(e, 'search.load');
        if (S.screen === 'library') libRefresh();
      });
    } catch (e) {
      SW = false;
    }
    return SW;
  }

  /** Loads the page texts of every indexed PDF once (6 MB); keeps lower-cased copies for matching.
   *  In-page fallback when no worker can be started. */
  function searchLoad() {
    if (SEARCH.files || SEARCH.loading || !SEARCH_DIR) return SEARCH.loading;
    SEARCH.loading = (async () => {
      // ~120 KB parts, one at a time with a pause after each: one big JSON.parse froze the WebView
      // long enough for Android «not responding» on a 2 GB phone (CI emulator, Android 15).
      const names = await (await fetch(`${SEARCH_DIR}/_files.json`)).json(),
        byStem = new Map();
      for (const n of names) {
        const d = await (await fetch(`${SEARCH_DIR}/${n}`)).json();
        let f = byStem.get(d.s);
        if (!f) byStem.set(d.s, (f = { stem: d.s, pages: [], low: [] }));
        d.p.forEach((t, i) => (f.pages[d.o + i] = t));
        await new Promise(r => setTimeout(r, 0));
      }
      // lower-cased copies are made page by page during the first search (no long pause here)
      const files = [...byStem.values()];
      SEARCH.files = files;
    })()
      .catch(e => {
        SEARCH.failed = true;
        reportError(e, 'search.load');
      })
      .finally(() => {
        SEARCH.loading = null;
        if (S.screen === 'library' && normQ(S.libQ).length >= 2) libRefresh();
      });
    return SEARCH.loading;
  }

  /** Lower case with the same length as the text (apostrophes and spaces unified), for match positions. */
  const lowSame = t => t.toLowerCase().replace(/[’ʼ'`]/g, "'").replace(/\s/g, ' ');
  /** Text with every match of q marked; both escaped. */
  function markHits(text, q) {
    const t = String(text || ''),
      low = lowSame(t);
    if (!q || low.length !== t.length) return esc(t);
    let out = '',
      i = 0;
    for (;;) {
      const j = low.indexOf(q, i);
      if (j < 0) break;
      out += esc(t.slice(i, j)) + `<mark>${esc(t.slice(j, j + q.length))}</mark>`;
      i = j + q.length;
    }
    return out + esc(t.slice(i));
  }
  /** ~170 characters around the first match. */
  function snippet(text, q) {
    const t = String(text || ''),
      j = lowSame(t).indexOf(q);
    if (j < 0) return esc(t.slice(0, 170)) + (t.length > 170 ? '…' : '');
    const a = Math.max(0, j - 70),
      b = Math.min(t.length, j + q.length + 100);
    return (a ? '…' : '') + markHits(t.slice(a, b), q) + (b < t.length ? '…' : '');
  }

  /** Matches in the PDFs: per file, the pages that contain the query (or, for several words, all of them).
   *  Returns the finished result, or null while the scan runs. The scan works in slices of ~12 ms and
   *  yields between them, so typing and taps stay responsive on weak phones (Android «not responding»
   *  was seen on the CI emulator when the whole 6 MB were scanned in one go). A newer query stops it. */
  function searchPdfs(q) {
    if (SEARCH.results[q]) return SEARCH.results[q];
    if (searchWorker()) {
      if (SEARCH.ready && SEARCH.pending !== q) {
        SEARCH.pending = q;
        SW.postMessage({ type: 'search', q });
      }
      return null;
    }
    if (!SEARCH.files) return null;
    if (SEARCH.pending === q) return null;
    SEARCH.pending = q;
    const words = q.split(' ').filter(w => w.length > 1),
      files = SEARCH.files,
      hits = [];
    let fi = 0,
      pi = 0,
      cur = null;
    const step = () => {
      if (SEARCH.pending !== q) return; // the learner typed on: this query is no longer wanted
      const t0 = performance.now();
      while (fi < files.length) {
        const f = files[fi];
        if (!cur) cur = { stem: f.stem, pages: [], count: 0, file: f };
        while (pi < f.pages.length) {
          const p = f.low[pi] || (f.low[pi] = normQ(f.pages[pi]));
          let n = 0,
            j = p.indexOf(q);
          while (j >= 0 && n < 99) {
            n++;
            j = p.indexOf(q, j + q.length);
          }
          if (!n && words.length > 1 && words.every(w => p.includes(w))) n = 1;
          if (n) {
            cur.pages.push(pi);
            cur.count += n;
          }
          pi++;
          if (performance.now() - t0 > 12) return void setTimeout(step, 0);
        }
        if (cur.pages.length) hits.push(cur);
        cur = null;
        fi++;
        pi = 0;
      }
      const keep = Object.keys(SEARCH.results);
      if (keep.length > 8) delete SEARCH.results[keep[0]];
      SEARCH.results[q] = hits.sort((x, y) => y.count - x.count);
      SEARCH.pending = null;
      if (S.screen === 'library' && normQ(S.libQ) === q) libRefresh();
    };
    setTimeout(step, 0);
    return null;
  }

  /** Matches in the reading copies of the orders: chapter index and paragraph. */
  function searchOrders(q) {
    const out = [];
    for (const id of ['164', '119']) {
      const doc = lawCache[id];
      if (!doc) continue;
      doc.chapters.forEach((c, ci) =>
        c.paras.forEach((p, pi) => {
          if ((p._n || (p._n = normQ(p.t))).includes(q)) out.push({ id, ci, pi, chapter: c.title, part: c.part, text: p.t });
        }),
      );
    }
    return out;
  }

  let TERMS_N = null;
  /** Encyclopedia entries (all tabs) whose term, definition or source contains the query. */
  function searchTerms(q) {
    const sets = [
      [0, glossaryConcepts()],
      [1, glossaryCourseTerms()],
      [2, lawArticles()],
      [3, lawGlossary()],
    ];
    if (!TERMS_N || TERMS_N.lang !== S.lang) {
      TERMS_N = { lang: S.lang, list: [] };
      for (const [tab, list] of sets) for (const x of list) TERMS_N.list.push({ tab, x, n: normQ(`${x.term} ${x.text} ${x.meta || ''}`), t: normQ(x.term) });
    }
    const out = [];
    for (const e of TERMS_N.list) if (e.n.includes(q)) out.push({ tab: e.tab, ...e.x, inTerm: e.t.includes(q) });
    return out.sort((a, b) => b.inTerm - a.inTerm);
  }

  const TERM_TAB = [
    ['Ключові поняття', 'Key concepts'],
    ['Терміни курсу', 'Course terms'],
    ['МГП в Україні', 'IHL in Ukraine'],
    ['Глосарій МОУ', 'MoD glossary'],
  ];

  /** The results page under the search box (query of 2+ characters). */
  function libSearchResults(raw) {
    const q = normQ(raw),
      k = S.lang === 'uk' ? 'uk' : 'en',
      open = S.libOpen || {};
    // the orders' reading copies are needed for paragraph hits
    for (const id of ['164', '119'])
      if (!lawCache[id] && !SEARCH.orders[id])
        SEARCH.orders[id] = lawLoad(id)
          .then(() => S.screen === 'library' && normQ(S.libQ).length >= 2 && libRefresh())
          .catch(e => reportError(e, 'search.orders'));
    if (SEARCH_DIR && !searchWorker() && !SEARCH.files && !SEARCH.failed) searchLoad();

    const titles = LIB.filter(d => normQ(`${d.uk[0]} ${d.uk[1]} ${d.en[0]} ${d.en[1]} ${d.ukSub || ''} ${d.enSub || ''}`).includes(q));
    const terms = searchTerms(q);
    const orders = searchOrders(q);
    const pdfs = searchPdfs(q);
    const head = (uk, en, n) => `<div class="ux-subline"><b>${esc(uxL(uk, en))}</b><small>${n}</small></div>`;
    let html = '';

    if (terms.length) {
      // The encyclopedia is its own tab since 11.12.2026: the library lists documents and only
      // points to where the same word is found in the encyclopedia.
      const byTab = [0, 1, 2, 3].map(tab => terms.filter(x => x.tab === tab).length);
      html += head('Також в Енциклопедії', 'Also in the encyclopedia', terms.length);
      html += byTab
        .map((n, tab) => (n ? `<button class="ux-row lib-hit-row" data-act="libToEnc" data-tab="${tab}"><span><b>${esc(uxL(...TERM_TAB[tab]))}</b><small>${n}</small></span><span class="ux-end">›</span></button>` : ''))
        .join('');
    }

    const ordersReady = lawCache['164'] && lawCache['119'];
    if (orders.length) {
      const show = open.orders ? orders : orders.slice(0, 5);
      html += head('Інструкція № 164 і наказ № 119', 'Instruction No. 164 and Order No. 119', orders.length);
      html += show
        .map(
          o =>
            `<button class="ux-row lib-hit-row" data-act="libOpenPara" data-doc="${o.id}" data-ch="${o.ci}" data-para="${o.pi}"><span><small class="lib-where" lang="uk">${esc(o.id === '164' ? 'Інструкція' : 'Наказ № 119')} · ${esc(o.chapter)}</small><span class="lib-snip" lang="uk">${snippet(o.text, q)}</span></span><span class="ux-end">›</span></button>`,
        )
        .join('');
      if (orders.length > show.length) html += `<button class="law-alt" data-act="libMore" data-what="orders">${esc(uxL(`Показати всі (${orders.length})`, `Show all (${orders.length})`))}</button>`;
    }

    if (pdfs && pdfs.length) {
      html += head('У текстах документів', 'In the documents', pdfs.reduce((n, h) => n + h.pages.length, 0) + ' ' + uxL('стор.', 'pp.'));
      html += pdfs
        .map(h => {
          const lf = libFileOf(h.stem);
          if (!lf) return '';
          const d = LAW_DOCS[lf.id],
            shown = open[h.stem] ? h.pages : h.pages.slice(0, 3);
          const rows = shown
            .map(
              pi =>
                `<button class="ux-row lib-hit-row" data-act="libOpenPage" data-file="${lf.key}" data-page="${pi}"><span><small class="lib-where">${esc(uxL('Сторінка', 'Page'))} ${pi + 1}</small><span class="lib-snip">${snippet(h.ex ? h.ex[pi] : h.file.pages[pi], q)}</span></span><span class="ux-end">›</span></button>`,
            )
            .join('');
          const more = h.pages.length > shown.length ? `<button class="law-alt" data-act="libMore" data-what="${h.stem}">${esc(uxL(`Ще сторінки (${h.pages.length - shown.length})`, `More pages (${h.pages.length - shown.length})`))}</button>` : '';
          const lang = lf.lang !== k ? ` · ${lf.lang === 'en' ? 'англійською' : 'in Ukrainian'}` : '';
          return `<div class="panel lib-doc-hits"><h3>${esc(d[k][0])}</h3><p class="muted tiny">${h.count} ${esc(uxL('збігів', 'matches'))}${esc(lang)}</p>${rows}${more}</div>`;
        })
        .join('');
    }

    if (titles.length) html += head('Документи за назвою', 'Documents by title', titles.length) + titles.map(libCard).join('');

    const waiting = (SEARCH_DIR && !SEARCH.failed && !pdfs) || !ordersReady;
    if (waiting) html += `<p class="muted tiny" aria-busy="true">${esc(uxL('Шукаю в текстах документів…', 'Searching the documents…'))}</p>`;
    if (!SEARCH_DIR) html += `<p class="muted tiny">${esc(uxL('Пошук у текстах PDF є в застосунку Android і у веб-версії.', 'Full-text search of the PDFs is in the Android app and the web version.'))}</p>`;
    if (SEARCH.failed) html += `<p class="muted tiny">${esc(uxL('Не вдалося відкрити пошуковий індекс документів.', 'Could not open the document search index.'))}</p>`;
    if (!html.replace(/<p class="muted tiny"[^>]*>.*?<\/p>/g, '') && !waiting)
      html += `<p class="lead">${esc(uxL('Нічого не знайдено. Спробуй інше слово або номер статті.', 'Nothing found. Try another word or an article number.'))}</p>`;
    return html;
  }

  /** Updates only the results under the search box: the box itself is not rebuilt, so the keyboard,
   *  the caret and the letters being typed stay where they are. Elsewhere it is a normal render. */
  function libRefresh() {
    const box = document.getElementById('libResults');
    if (S.screen === 'library' && !S.lawDoc && box) box.innerHTML = libResultsHtml();
    else render();
  }

  /** A document page as text, with the query marked (Back returns to the results). */
  function pageDocText() {
    const f = LIB_FILES[S.lawFile],
      lf = f && libFileOf(f.stem),
      d = lf && LAW_DOCS[lf.id],
      k = S.lang === 'uk' ? 'uk' : 'en',
      loading = `<p class="lead" aria-busy="true">${esc(uxL('Завантаження…', 'Loading…'))}</p>`;
    let n, i, text;
    if (searchWorker()) {
      // the page text comes from the worker (asked once per page, kept here)
      if (!SEARCH.ready || !SEARCH.counts) return loading;
      n = SEARCH.counts[f.stem] || 1;
      i = Math.min(n - 1, Math.max(0, S.lawPage | 0));
      text = SEARCH.pageText[`${f.stem}:${i}`];
      if (text == null) {
        SW.postMessage({ type: 'page', stem: f.stem, i });
        return loading;
      }
    } else {
      const file = SEARCH.files && SEARCH.files.find(x => x.stem === f.stem);
      if (!file) {
        searchLoad();
        return loading;
      }
      n = file.pages.length;
      i = Math.min(n - 1, Math.max(0, S.lawPage | 0));
      text = file.pages[i];
    }
    const q = normQ(S.libQ);
    const pager = `<div class="ux-pager"><button data-act="libOpenPage" data-file="${S.lawFile}" data-page="${i - 1}" ${i === 0 ? 'disabled' : ''} aria-label="${esc(uxL('Попередня сторінка', 'Previous page'))}">‹</button><span>${i + 1} / ${n}</span><button data-act="libOpenPage" data-file="${S.lawFile}" data-page="${i + 1}" ${i >= n - 1 ? 'disabled' : ''} aria-label="${esc(uxL('Наступна сторінка', 'Next page'))}">›</button></div>`;
    const pdf = f.src ? `<button class="outline" data-act="lawPdf" data-file="${S.lawFile}" data-page="${i}">${esc(uxL(`Відкрити PDF (с. ${i + 1})`, `Open PDF (p. ${i + 1})`))}</button>` : '';
    return `<header class="ux-heading"><p>${esc(d ? d[k][0] : '')}</p><h1>${esc(uxL('Сторінка', 'Page'))} ${i + 1}</h1></header><p class="muted tiny law-note">${esc(uxL('Текст сторінки з PDF для пошуку; таблиці, виноски й оформлення — у PDF.', 'Page text taken from the PDF for search; tables, footnotes and layout are in the PDF.'))}</p><div class="law-text lib-page" lang="${lf.lang}"><p class="law-p">${markHits(text, q)}</p></div>${pager}<div class="buttons">${pdf}</div>`;
  }

  /** Search actions; returns true when handled. */
  function libSearchAction(act, ds) {
    switch (act) {
      case 'libToEnc': {
        const tab = Math.max(0, Math.min(3, +ds.tab || 0));
        S.glossQ = String(S.libQ || '').slice(0, 60);
        if (tab >= 2) S.lawSet = tab === 3 ? 'glossary' : 'articles';
        setScreen('glossary');
        uxTab = Math.min(tab, 2);
        uxPage = 0;
        render();
        return true;
      }
      case 'libMore':
        S.libOpen = { ...(S.libOpen || {}), [ds.what]: true };
        libRefresh();
        return true;
      case 'libOpenPara':
        S.lawRetY = window.scrollY;
        S.lawDoc = ds.doc;
        S.lawCh = +ds.ch;
        S.lawFrom = 'search';
        S.lawPara = +ds.para;
        render();
        requestAnimationFrame(() => {
          const el = document.querySelector(`.law-text .law-p[data-i="${S.lawPara}"]`);
          if (el) el.scrollIntoView({ block: 'center' });
        });
        return true;
      case 'libOpenPage':
        if (S.lawFile !== ds.file || S.lawDoc == null) S.lawRetY = window.scrollY;
        S.lawDoc = 'page';
        S.lawFile = ds.file;
        S.lawPage = Math.max(0, +ds.page || 0);
        S.lawFrom = 'search';
        render();
        window.scrollTo(0, 0);
        return true;
    }
    return false;
  }
