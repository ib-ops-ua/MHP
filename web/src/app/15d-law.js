  // ---------------------------------------------------------------- Digital library and «МГП в Україні»
  //
  // Owner request after the IHL expert's approval (09.12.2026): a separate encyclopedia section on
  // IHL in Ukraine and Ukrainian law, with the Instruction (MoD Order No. 164 of 23.03.2017) and the
  // amending Order No. 119 of 16.05.2022 inside the app — to read on screen, open and save as PDF.
  // The official PDFs are authoritative; the on-screen text is a readable copy made from them
  // (tools/law-to-json.py), with the changes of Order No. 119 applied and marked.

  // The digital library (owner decisions, 09.12.2026): a bottom tab with the encyclopedia and the
  // documents. Each document has a Ukrainian and/or an English file; the library shows the file in
  // the interface language and falls back to the other one, saying so. Files translated with AI say so
  // on their first page and are marked «Переклад ШІ» here. Orders No. 164 and No. 119 can also be read
  // on screen (text: the reader below). Small orders are embedded in the single-file build; everything
  // else ships as files in the APK and the web version only.
  const LIB = [
    { about: { en: "The Ministry of Defence instruction on how the Armed Forces of Ukraine implement IHL: definitions, prohibited methods and means, duties of commanders, legal advisers and medical staff, IHL in planning and combat, prisoners, the wounded and the dead, IHL training; Annex 9 is a checklist before an attack. Ukrainian only; the encyclopedia’s «IHL in Ukraine» tab summarises it in English." }, id: '164', group: 'orders', text: true,
      uk: ['Інструкція про порядок виконання норм МГП у ЗСУ', 'Наказ Міністерства оборони України від 23.03.2017 № 164 (зі змінами, внесеними наказом № 119)'],
      en: ['Instruction on implementing IHL in the Armed Forces of Ukraine', 'MoD of Ukraine Order No. 164 of 23.03.2017 (as amended by Order No. 119)'],
      files: { uk: '@@WOW:datauri:application/pdf:law/order-164-2017.pdf@@' } },
    { id: '119', group: 'orders', text: true,
      uk: ['Зміни до Інструкції', 'Наказ Міністерства оборони України від 16.05.2022 № 119'],
      en: ['Amendments to the Instruction', 'MoD of Ukraine Order No. 119 of 16.05.2022'],
      files: { uk: '@@WOW:datauri:application/pdf:law/order-119-2022.pdf@@', en: '@@WOW:fileonly:law/order-119-2022-en-ai.pdf@@' } },
    { id: 'gc2', group: 'treaties',
      uk: ['II Женевська конвенція', 'Про поліпшення долі поранених, хворих та осіб, які зазнали корабельної аварії, зі складу збройних сил на морі, 12.08.1949'],
      en: ['Geneva Convention II', 'Amelioration of the Condition of Wounded, Sick and Shipwrecked Members of Armed Forces at Sea, 12 August 1949'],
      files: { uk: '@@WOW:fileonly:law/gc-2-1949-uk.pdf@@', en: '@@WOW:fileonly:law/gc-2-1949.pdf@@' } },
    { about: { uk: "Визначає, хто має статус військовополоненого, і встановлює правила поводження з ним від захоплення до звільнення: гуманне поводження, утримання, праця, листування, покарання, репатріація. Захоплений має повідомити лише ім’я, звання, дату народження й особистий номер." }, id: 'gc3', group: 'treaties',
      uk: ['III Женевська конвенція', 'Про поводження з військовополоненими, 12.08.1949'],
      en: ['Geneva Convention III', 'Treatment of Prisoners of War, 12 August 1949'],
      files: { en: '@@WOW:fileonly:law/gc-3-1949.pdf@@' } },
    { about: { uk: "Захищає цивільних осіб, які опинилися під владою сторони конфлікту чи окупаційної держави: заборона насильства, взяття заручників, колективних покарань, депортацій; правила окупації та інтернування." }, id: 'gc4', group: 'treaties',
      uk: ['IV Женевська конвенція', 'Про захист цивільного населення під час війни, 12.08.1949'],
      en: ['Geneva Convention IV', 'Protection of Civilian Persons in Time of War, 12 August 1949'],
      files: { en: '@@WOW:fileonly:law/gc-4-1949.pdf@@' } },
    { about: { uk: "Доповнює Женевські конвенції для міжнародних конфліктів: принципи розрізнення, пропорційності й запобіжних заходів, захист цивільного населення та об’єктів, статус комбатантів, заборона віроломства, обов’язки командирів і юридичних радників." }, id: 'ap1', group: 'treaties',
      uk: ['Додатковий протокол I', 'Захист жертв міжнародних збройних конфліктів, 08.06.1977'],
      en: ['Additional Protocol I', 'Protection of Victims of International Armed Conflicts, 8 June 1977'],
      files: { en: '@@WOW:fileonly:law/ap-1-1977.pdf@@' } },
    { about: { uk: "Встановлює мінімальні гарантії для неміжнародних збройних конфліктів: гуманне поводження з усіма, хто не бере участі в бойових діях, захист поранених, медичного персоналу та цивільного населення." }, id: 'ap2', group: 'treaties',
      uk: ['Додатковий протокол II', 'Захист жертв збройних конфліктів неміжнародного характеру, 08.06.1977'],
      en: ['Additional Protocol II', 'Protection of Victims of Non-International Armed Conflicts, 8 June 1977'],
      files: { en: '@@WOW:fileonly:law/ap-2-1977.pdf@@' } },
    { about: { uk: "Запроваджує третю захисну емблему — червоний кристал — з тим самим статусом, що червоний хрест і червоний півмісяць." }, id: 'ap3', group: 'treaties',
      uk: ['Додатковий протокол III', 'Прийняття додаткової відмітної емблеми (червоний кристал), 08.12.2005'],
      en: ['Additional Protocol III', 'Adoption of an Additional Distinctive Emblem (red crystal), 8 December 2005'],
      files: { en: '@@WOW:fileonly:law/ap-3-2005.pdf@@' } },
    { about: { uk: "Засновує Міжнародний кримінальний суд і визначає злочини, за які він судить: геноцид, злочини проти людяності, воєнні злочини (ст. 8) і злочин агресії; принципи індивідуальної відповідальності та відповідальності командирів (ст. 28). Офіційний український переклад — на zakon.rada.gov.ua." }, id: 'rome', group: 'treaties',
      uk: ['Римський статут Міжнародного кримінального суду', '17.07.1998; для України чинний з 01.01.2025'],
      en: ['Rome Statute of the International Criminal Court', '17 July 1998'],
      files: { en: '@@WOW:fileonly:law/rome-statute-icc.pdf@@' } },
    { about: { uk: "Визначає геноцид як дії з наміром знищити повністю або частково національну, етнічну, расову чи релігійну групу і зобов’язує держави запобігати йому та карати за нього в мирний і воєнний час." }, id: 'genocide', group: 'treaties',
      uk: ['Конвенція про запобігання злочину геноциду та покарання за нього', '09.12.1948'],
      en: ['Convention on the Prevention and Punishment of the Crime of Genocide', '9 December 1948'],
      files: { en: '@@WOW:fileonly:law/genocide-convention-1948.pdf@@' } },
    { about: { uk: "Визначає, хто є біженцем, і закріплює його права; ключовий принцип — заборона висилати біженця туди, де його життю чи свободі загрожує небезпека (non-refoulement). Протокол 1967 року зняв часові й географічні обмеження Конвенції." }, id: 'refugees', group: 'treaties',
      uk: ['Конвенція і Протокол про статус біженців', '1951 і 1967; видання УВКБ ООН'],
      en: ['Convention and Protocol relating to the Status of Refugees', '1951 and 1967; UNHCR edition'],
      files: { en: '@@WOW:fileonly:law/refugee-convention-protocol.pdf@@' } },
    { about: { uk: "Перший міжнародний договір, що заборонив конкретний вид зброї — вибухові та запалювальні снаряди вагою менше 400 г. Сформулював ідею: єдина законна мета війни — ослабити військові сили противника, а зброя, що марно посилює страждання, суперечить законам людяності." }, id: 'stpete', group: 'treaties',
      uk: ['Санкт-Петербурзька декларація', 'Про скасування застосування під час війни вибухових снарядів вагою менше 400 грамів, 1868'],
      en: ['St Petersburg Declaration', 'Renouncing the Use, in Time of War, of Explosive Projectiles Under 400 Grammes Weight, 1868'],
      files: { en: '@@WOW:fileonly:law/st-petersburg-declaration-1868.pdf@@' } },
    { about: { uk: "Забороняє кулі, що легко розгортаються або сплющуються в тілі людини (так звані «дум-дум»). Сьогодні ця заборона є нормою звичаєвого МГП." }, id: 'hague1899', group: 'treaties',
      uk: ['Гаазька декларація (IV, 3)', 'Про кулі, що легко розгортаються або сплющуються в тілі людини, 29.07.1899'],
      en: ['Hague Declaration (IV, 3)', 'Concerning Expanding Bullets, 29 July 1899'],
      files: { en: '@@WOW:fileonly:law/hague-declaration-1899-expanding-bullets.pdf@@' } },
    { about: { uk: "Перший письмовий звід законів і звичаїв війни, виданий для армії США під час Громадянської війни. Вплинув на Гаазькі конвенції; містить ранні правила про військову необхідність, полонених, шпигунів і цивільних. Історичний документ, не чинний договір." }, id: 'lieber', group: 'treaties',
      uk: ['Кодекс Лібера', 'Інструкції для армій Сполучених Штатів у полі, 24.04.1863 — історичний документ'],
      en: ['Lieber Code', 'Instructions for the Government of Armies of the United States in the Field, 24 April 1863 (historical)'],
      files: { en: '@@WOW:fileonly:law/lieber-code-1863.pdf@@' } },
    { id: 'gloss', group: 'books',
      uk: ['Глосарій з міжнародного гуманітарного права', 'Міністерство оборони України, 2026 · 123 терміни українською, англійською, французькою та німецькою'],
      en: ['Glossary of International Humanitarian Law', 'Ministry of Defence of Ukraine, 2026 · 123 terms in Ukrainian, English, French and German'],
      files: { uk: '@@WOW:fileonly:law/glossary-ihl-mou-2026.pdf@@' }, multi: true },
    { about: { en: "The MoD’s ready-made lesson for basic military training: lecture notes, slides, five reasons to respect IHL even when the enemy does not, the procedure for taking prisoners, about 40 questions and answers from the Russia–Ukraine war, and the soldier’s IHL card. In Ukrainian; an English edition is published by the MoD (mil.gov.ua)." }, id: 'package', group: 'books',
      uk: ['Комплексний пакет навчальних матеріалів', 'МОУ, 2024 · заняття «МГП та його норми про захист жертв війни» базової загальновійськової підготовки'],
      en: ['IHL training package for basic military training', 'MoD of Ukraine, 2024'],
      files: { uk: '@@WOW:fileonly:law/mou-ihl-training-package-2024.pdf@@' } },
    { about: { en: "Ukrainian edition of the ICRC handbook “International Humanitarian Law: A Comprehensive Introduction” by Nils Melzer, a concise course on all areas of IHL." }, id: 'melzer', group: 'books',
      uk: ['Міжнародне гуманітарне право. Загальний курс', 'Н. Мельцер; МКЧХ · довідкове видання'],
      en: ['International Humanitarian Law: A Comprehensive Introduction', 'N. Melzer; ICRC'],
      files: { uk: '@@WOW:fileonly:law/melzer-ihl-general-course-ua.pdf@@' } },
    { id: 'parl', group: 'books',
      uk: ['Зміцнення поваги до МГП. Посібник для парламентарів', 'МКЧХ, 2021 · друге видання'],
      en: ['Promoting Respect for IHL: A Handbook for Parliamentarians', 'ICRC, 2021, 2nd edition (Ukraine)'],
      files: { uk: '@@WOW:fileonly:law/icrc-ihl-parliamentarians-2021.pdf@@', en: '@@WOW:fileonly:law/ipu-icrc-ihl-handbook-parliamentarians-2016-en.pdf@@' },
      enSub: 'English: IPU and ICRC Handbook for Parliamentarians No. 25, 2016 (the Ukrainian handbook of 2021 is a separate edition)' },
    { id: 'cihl', group: 'books',
      uk: ['Звичаєве міжнародне гуманітарне право. Том I: Норми', 'Ж.-М. Хенкертс, Л. Досвальд-Бек; МКЧХ, 2005'],
      en: ['Customary International Humanitarian Law. Volume I: Rules', 'J.-M. Henckaerts, L. Doswald-Beck; ICRC, 2005'],
      files: { uk: '@@WOW:fileonly:law/icrc-customary-ihl-rules-uk.pdf@@', en: '@@WOW:fileonly:law/icrc-customary-ihl-vol1.pdf@@' },
      ukSub: 'Українською — перелік 161 норми (переклад МКЧХ і Української асоціації міжнародного права); повний том із коментарями — англійською' },
    { about: { uk: "Дослідження міжнародної групи експертів на запрошення Центру передового досвіду НАТО з кібероборони: як чинне міжнародне право, зокрема МГП, застосовується до кібероперацій. Не є договором і не обов’язкове для держав." }, id: 'tallinn', group: 'books',
      uk: ['Таллінське керівництво з міжнародного права, що застосовується до кібервійни', '2013 · експертне дослідження, не договір; українського перекладу немає'],
      en: ['Tallinn Manual on the International Law Applicable to Cyber Warfare', '2013 · expert study, not a treaty'],
      files: { en: '@@WOW:fileonly:law/tallinn-manual-2013.pdf@@' } },
    { about: { en: "A memorandum between the defence ministries of Ukraine and Slovenia on mutual government quality assurance (GQA) of defence goods, works and services, following NATO AQAP standards. Not about IHL." }, id: 'memo', group: 'other',
      uk: ['Меморандум про взаєморозуміння між МО України та МО Республіки Словенія', 'Взаємне державне гарантування якості товарів, робіт і послуг оборонного призначення (GQA MoU), 17.09.2026'],
      en: ['Memorandum of Understanding between the MoD of Ukraine and the MoD of Slovenia', 'Mutual government quality assurance of defence goods, works and services (GQA MoU), 17.09.2026'],
      files: { uk: '@@WOW:fileonly:law/memorandum-ua-si-gqa.pdf@@' } },
    { about: { uk: "Концептуальний документ Міноборони про патронаж держав — членів НАТО над військовими вишами України: мета, напрями допомоги (освіта, підготовка персоналу, матеріальна допомога), механізми співпраці та перелік закладів. До МГП не стосується." }, id: 'nato', group: 'other',
      uk: ['Vision Document: система патронажу держав — членів НАТО над закладами вищої військової освіти МОУ', 'Затверджено першим заступником Міністра оборони України 30.03.2023'],
      en: ['Vision Document: Patronage System — NATO Member States Supporting Higher Military Education Institutions', 'Approved by the First Deputy Minister of Defence of Ukraine, 30.03.2023'],
      files: { en: '@@WOW:fileonly:law/nato-patronage-vision-2023.pdf@@' } },
  ];
  /** Files translated with AI (their first page says «Текст перекладено за допомогою ШІ»). */
  const LIB_AI = new Set(['119.en']);
  const LIB_GROUPS = [
    ['orders', 'Накази Міністерства оборони України', 'Orders of the Ministry of Defence of Ukraine'],
    ['treaties', 'Міжнародні договори', 'International treaties'],
    ['books', 'Посібники та довідкові видання', 'Handbooks and reference works'],
    ['other', 'Інші документи — до курсу не входять', 'Other documents (not part of the course)'],
  ];
  const LAW_DOCS = Object.fromEntries(LIB.map(d => [d.id, d]));
  /** The served path of a file ('law/x.pdf' or a data URI) → its id for the Android bridge ('x'). */
  const libStem = src => (src.startsWith('data:') ? '' : src.replace(/^law\//, '').replace(/\.pdf$/, ''));
  const LIB_FILES = {};
  LIB.forEach(d => ['uk', 'en'].forEach(l => {
    const src = d.files[l];
    if (src === undefined) return;
    const key = `${d.id}.${l}`;
    LIB_FILES[key] = { src, stem: libStem(src) || { '164': 'order-164-2017', '119': 'order-119-2022' }[d.id], ai: LIB_AI.has(key) };
  }));
  const LAW_TEXT_NODE = { 164: 'law164Text', 119: 'law119Text' };
  const LAW_DEF = /^(\d{1,3}\.\s+)([^–—.;:]{2,90}?)(?=\s[–—]\s|:)/;
  /** Ukrainian plural: 1 стаття, 2–4 статті, 5+ статей (11–14 → статей). */
  function uaPlural(n, one, few, many) {
    const d = n % 10, h = n % 100;
    return d === 1 && h !== 11 ? one : d >= 2 && d <= 4 && (h < 12 || h > 14) ? few : many;
  }
  const lawEntries = n => `${n} ${uxL(uaPlural(n, 'стаття', 'статті', 'статей'), n === 1 ? 'entry' : 'entries')}`;
  const lawCache = {};
  let lawLoading = null;

  /** The readable copy: a lazy file in the APK and the web version, base64 in the single file. */
  async function lawLoad(id) {
    if (lawCache[id]) return lawCache[id];
    const node = document.getElementById(LAW_TEXT_NODE[id]);
    if (!node) throw Error('law text missing');
    const encoded = node.textContent.trim();
    let text;
    if (encoded.startsWith('@src:')) {
      const r = await fetch(encoded.slice(5));
      if (!r.ok) throw Error('law text ' + r.status);
      text = await r.text();
    } else {
      const bin = atob(encoded),
        bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      text = new TextDecoder('utf-8').decode(bytes);
    }
    const doc = JSON.parse(text),
      chapters = [];
    doc.parts.forEach(p => p.chapters.forEach(c => chapters.push({ part: p.title, title: c.title, paras: c.paras })));
    return (lawCache[id] = { title: doc.title, parts: doc.parts, chapters });
  }

  function lawArticles() {
    const k = S.lang === 'uk' ? 'uk' : 'en';
    return (window.MHP_GLOSSARY_UA || []).map(g => ({ term: g[k][0], text: g[k][1], meta: k === 'uk' ? g.src : g.srcEn || g.src }));
  }


  /** One document card: the file in the interface language, else the other one (labelled). */
  function libCard(d) {
    const k = S.lang === 'uk' ? 'uk' : 'en',
      other = k === 'uk' ? 'en' : 'uk',
      has = l => d.files[l] !== undefined,
      // Prefer the interface language; in the single-file build a file may be absent (empty src).
      main = has(k) && (LIB_FILES[`${d.id}.${k}`].src || !has(other) || !LIB_FILES[`${d.id}.${other}`].src) ? k : has(other) ? other : k,
      f = LIB_FILES[`${d.id}.${main}`],
      alt = main === k && d.files[other] !== undefined ? LIB_FILES[`${d.id}.${other}`] : null;
    const langNote =
      main !== k && !d.multi ? `<span class="law-badge">${esc(main === 'en' ? 'англійською' : 'in Ukrainian')}</span>` : '';
    const aiNote = f.ai ? `<span class="law-badge ai">${esc(uxL('Переклад ШІ', 'AI translation'))}</span>` : '';
    const read = d.text ? `<button class="outline" data-act="lawRead" data-doc="${d.id}">${esc(uxL('Читати', 'Read'))}</button>` : '';
    const pdf = f.src
      ? `<button class="outline" data-act="lawPdf" data-file="${d.id}.${main}">${esc(uxL('Відкрити PDF', 'Open PDF'))}</button><button class="outline" data-act="lawSave" data-file="${d.id}.${main}">${esc(uxL('Зберегти PDF', 'Save PDF'))}</button>`
      : `<small class="muted">${esc(uxL('PDF є в застосунку Android і у веб-версії.', 'The PDF is in the Android app and the web version.'))}</small>`;
    const altBtn = alt && alt.src
      ? `<button class="law-alt" data-act="lawPdf" data-file="${d.id}.${other}">${esc(other === 'en' ? 'Англійський оригінал (PDF)' : 'Ukrainian version (PDF)')}${alt.ai ? ' · ' + esc(uxL('переклад ШІ', 'AI translation')) : ''}</button>`
      : '';
    const sub = (k === 'uk' ? d.ukSub : d.enSub) || d[k][1];
    // A document shown in the other language gets a short summary in the interface language.
    const about = main !== k && d.about?.[k] ? `<p class="law-about"><b>${esc(uxL('Про документ: ', 'About: '))}</b>${esc(d.about[k])}</p>` : '';
    return `<div class="panel law-doc"><h3>${esc(d[k][0])}</h3><p class="muted tiny">${esc(sub)}</p>${about}${langNote || aiNote ? `<p class="law-badges">${langNote}${aiNote}</p>` : ''}<div class="buttons">${read}${pdf}</div>${altBtn}</div>`;
  }
  /** The MoD Glossary (2026): official definitions with their sources, Ukrainian and English. */
  function lawGlossary() {
    const k = S.lang === 'uk' ? 'uk' : 'en';
    return (window.MHP_GLOSSARY_MOU || []).map(g => ({
      term: g[k][0],
      text: g[k][1].map(p => p[0]).join(' '),
      html: g[k][1].map(([d, src]) => `<p class="lead">${esc(d)}</p><small class="muted">${esc(src)}</small>`).join(''),
    }));
  }
  const LAW_SETS = [
    ['articles', 'Статті', 'Articles'],
    ['glossary', 'Глосарій МОУ', 'MoD glossary'],
  ];
  /** The «МГП в Україні» tab of the encyclopedia: national articles or the MoD glossary. */
  function lawTab(q) {
    const set = S.lawSet === 'glossary' ? 'glossary' : 'articles',
      counts = { articles: lawArticles().length, glossary: (window.MHP_GLOSSARY_MOU || []).length };
    const sw = `<div class="ux-clue-tabs law-sets" role="group">${LAW_SETS.map(([id, uk, en]) => `<button data-act="lawSet" data-set="${id}" class="${set === id ? 'on' : ''}" aria-pressed="${set === id}">${esc(uxL(uk, en))} · ${counts[id]}</button>`).join('')}</div>`;
    const all = set === 'glossary' ? lawGlossary() : lawArticles();
    return { head: sw, list: all.filter(x => !q || normQ(`${x.term} ${x.text} ${x.meta || ''}`).includes(q)) };
  }

  /** Under the library search box: the document groups, or the search results (2+ characters). */
  function libResultsHtml() {
    const k = S.lang === 'uk' ? 'uk' : 'en',
      q = String(S.libQ || '').trim().toLowerCase(),
      hit = d => !q || (d[k][0] + ' ' + d[k][1] + ' ' + d.uk[0] + ' ' + d.en[0]).toLowerCase().includes(q);
    const groups = normQ(S.libQ).length >= 2 ? libSearchResults(S.libQ) : LIB_GROUPS.map(([g, uk, en]) => {
      const docs = LIB.filter(d => d.group === g && hit(d));
      return docs.length ? `<div class="ux-subline"><b>${esc(uxL(uk, en))}</b><small>${docs.length}</small></div>${docs.map(libCard).join('')}` : '';
    }).join('');
    return groups || `<p class="lead">${esc(uxL('Нічого не знайдено. Спробуй інше слово.', 'Nothing found. Try another word.'))}</p>`;
  }

  /** «Бібліотека» (bottom tab): the documents by group, with a search (the encyclopedia has its own tab). */
  function pageLibrary() {
    if (S.lawDoc === 'page') return pageDocText();
    if (S.lawDoc) return pageLaw();
    return `${uxTitle(uxL('Електронна бібліотека', 'Digital library'), uxL('Накази, міжнародні договори й посібники', 'Orders, treaties and handbooks'))}<label class="ux-search"><span aria-hidden="true">⌕</span><input id="libSearch" type="search" value="${esc(S.libQ || '')}" placeholder="${esc(uxL('Слово, термін, стаття, № наказу', 'Word, term, article, order No.'))}" aria-label="${esc(uxL('Пошук у бібліотеці', 'Search the library'))}" autocomplete="off" spellcheck="false"></label><div id="libResults">${libResultsHtml()}</div><p class="muted tiny law-note">${esc(uxL('Юридичну силу мають офіційні тексти. Документи з позначкою «Переклад ШІ» перекладено за допомогою штучного інтелекту — це неофіційний переклад.', 'Only official texts are authoritative. Documents marked «AI translation» were translated with artificial intelligence and are unofficial.'))}</p>`;
  }

  /** The reader (inside the encyclopedia screen): contents, then one chapter at a time. */
  function pageLaw() {
    const id = S.lawDoc,
      d = LAW_DOCS[id],
      k = S.lang === 'uk' ? 'uk' : 'en',
      doc = lawCache[id];
    const head = `${uxTitle(d[k][0], d[k][1])}`;
    if (!doc) {
      if (lawLoading !== id) {
        lawLoading = id;
        lawLoad(id)
          .then(() => {
            lawLoading = null;
            if (S.screen === 'library' && S.lawDoc === id) render();
          })
          .catch(e => {
            lawLoading = null;
            reportError(e, 'law.load');
            S.lawError = true;
            if (S.screen === 'library' && S.lawDoc === id) render();
          });
      }
      return head + (S.lawError ? `<p class="lead">${esc(uxL('Не вдалося відкрити текст. Скористайся PDF.', 'Could not open the text. Use the PDF.'))}</p><div class="buttons"><button class="outline" data-act="lawPdf" data-file="${id}.uk">${esc(uxL('Відкрити PDF', 'Open PDF'))}</button></div>` : `<p class="lead" aria-busy="true">${esc(uxL('Завантаження…', 'Loading…'))}</p>`);
    }
    const note = `<p class="muted tiny law-note">${esc(
      uxL(
        'Текст для читання підготовлено з офіційного PDF; зміни, внесені наказом № 119, позначено. Таблиці та форми додатків — у PDF. Юридичну силу має офіційний текст.',
        'Reading copy in Ukrainian, made from the official PDF; the changes made by Order No. 119 are marked. Annex tables and forms are in the PDF. Only the official text is authoritative.',
      ),
    )}</p>`;
    if (S.lawCh == null) {
      let part = '',
        list = '';
      doc.chapters.forEach((c, i) => {
        // A part with one chapter (the order itself, sections VI–VII, each annex) is one row.
        if (c.part !== part) {
          part = c.part;
          if (doc.chapters.filter(x => x.part === part).length > 1) list += `<h3 class="law-part" lang="uk">${esc(part)}</h3>`;
        }
        list +=`<button class="ux-row law-ch" data-act="lawCh" data-ch="${i}" lang="uk"><span><b>${esc(c.title)}</b><small>${c.paras.length} ${esc(uxL('абз.', 'paras'))}</small></span><span class="ux-end">›</span></button>`;
      });
      return `${head}${note}<div class="ux-list law-toc">${list}</div>`;
    }
    const i = Math.min(doc.chapters.length - 1, Math.max(0, S.lawCh)),
      c = doc.chapters[i];
    const amended = uxL('Редакція наказу № 119 від 16.05.2022', 'As amended by Order No. 119 of 16.05.2022');
    // In a list of definitions («1. Анексія – …») the defined term is set in bold (owner request).
    const defs = c.paras.filter(p => LAW_DEF.test(p.t)).length >= 10; // only the chapters of definitions
    const text = t => {
      const m = defs && t.match(LAW_DEF);
      return m ? `${esc(m[1])}<b class="law-term">${esc(m[2])}</b>${esc(t.slice(m[1].length + m[2].length))}` : esc(t);
    };
    // Opened from the library search: the found words are marked.
    const hq = S.lawFrom === 'search' ? normQ(S.libQ) : '';
    const show = t => (hq && normQ(t).includes(hq) ? markHits(t, hq) : text(t));
    const body = c.paras.map((p, pi) => (p.a ? `<p class="law-p law-amended" data-i="${pi}"><small class="law-tag" lang="${S.lang}">${esc(amended)}</small>${show(p.t)}</p>` : `<p class="law-p" data-i="${pi}">${show(p.t)}</p>`)).join('');
    const pager = `<div class="ux-pager"><button data-act="lawCh" data-ch="${i - 1}" ${i === 0 ? 'disabled' : ''} aria-label="${esc(uxL('Попередня глава', 'Previous chapter'))}">‹</button><span>${i + 1} / ${doc.chapters.length}</span><button data-act="lawCh" data-ch="${i + 1}" ${i >= doc.chapters.length - 1 ? 'disabled' : ''} aria-label="${esc(uxL('Наступна глава', 'Next chapter'))}">›</button></div>`;
    return `<header class="ux-heading"><p lang="uk">${esc(c.part)}</p><h1 lang="uk">${esc(c.title)}</h1></header><div class="law-text" lang="uk">${body}</div>${pager}<div class="buttons"><button class="outline" data-act="lawToc">${esc(uxL('Зміст', 'Contents'))}</button><button class="outline" data-act="lawPdf" data-file="${id}.uk">${esc(uxL('Відкрити PDF', 'Open PDF'))}</button></div>`;
  }

  /** A PDF inside the single-file build is a data URI; browsers open such links only as blobs. */
  function lawPdfUrl(src) {
    if (!src.startsWith('data:')) return { url: src, temp: false };
    const bin = atob(src.slice(src.indexOf(',') + 1)),
      bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return { url: URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' })), temp: true };
  }
  function lawPdf(key, save, page) {
    const f = LIB_FILES[key];
    if (!f || !f.src) return;
    // Android: the app's own PDF reader (11.12.2026), at the page of a search hit
    if (!save && hostHas('openDocumentAt')) {
      hostCall('openDocumentAt', f.stem, Math.max(0, Number(page) || 0), S.lang === 'en' ? 'en' : 'uk');
      return;
    }
    if (hostHas(save ? 'saveDocument' : 'openDocument')) {
      hostCall(save ? 'saveDocument' : 'openDocument', f.stem); // answers via 'doc'
      return;
    }
    try {
      const { url, temp } = lawPdfUrl(f.src),
        a = document.createElement('a');
      a.href = url;
      if (save) a.download = f.stem + '.pdf';
      else {
        a.target = '_blank';
        a.rel = 'noopener';
      }
      document.body.append(a);
      a.click();
      a.remove();
      if (temp) setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (e) {
      reportError(e, 'law.pdf');
      setToast(uxL('Не вдалося відкрити PDF.', 'Could not open the PDF.'));
    }
  }
  onHostEvent('doc', status => {
    if (status === 'saved') setToast(uxL('PDF збережено.', 'PDF saved.'));
    else if (status === 'noviewer') setToast(uxL('Немає програми для перегляду PDF. Збережи файл і відкрий його пізніше.', 'No PDF viewer found. Save the file and open it later.'), 4000);
    else if (status !== 'cancelled' && status !== 'opened') setToast(uxL('Не вдалося відкрити PDF.', 'Could not open the PDF.'));
  });

  /** Back inside the reader: chapter → contents → encyclopedia tab. */
  function lawBack() {
    if (S.screen !== 'library' || !S.lawDoc) return false;
    if (S.lawFrom === 'search') {
      // back to the search results, where the learner was
      const y = S.lawRetY || 0;
      lawClose();
      render();
      window.scrollTo(0, y);
      return true;
    }
    if (S.lawCh != null) S.lawCh = null;
    else lawClose();
    render();
    window.scrollTo(0, 0);
    return true;
  }
  function lawClose() {
    S.lawDoc = null;
    S.lawCh = null;
    S.lawFile = null;
    S.lawPage = null;
    S.lawFrom = null;
    S.lawError = false;
    uxPage = S.lawRetPage || 0;
  }

  /** Actions for 16-actions.js; returns true when handled. */
  function lawAction(act, ds) {
    switch (act) {
      case 'lawRead':
        if (!LAW_DOCS[ds.doc]?.text) return true;
        S.lawRetPage = uxPage;
        S.lawDoc = ds.doc;
        S.lawFrom = null;
        S.lawCh = null;
        S.lawError = false;
        render();
        window.scrollTo(0, 0);
        return true;
      case 'lawCh':
        S.lawCh = Math.max(0, +ds.ch || 0);
        render();
        window.scrollTo(0, 0);
        document.querySelector('#stage h1')?.focus?.({ preventScroll: true });
        return true;
      case 'lawSet':
        S.lawSet = ds.set;
        uxPage = 0;
        render();
        return true;
      case 'lawToc':
        S.lawCh = null;
        render();
        window.scrollTo(0, 0);
        return true;
      case 'lawPdf':
      case 'lawSave':
        lawPdf(ds.file || `${ds.doc}.uk`, act === 'lawSave', ds.page);
        return true;
    }
    return false;
  }
