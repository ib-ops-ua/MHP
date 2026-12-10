// National level of the course (approved by the IHL expert, 09.12.2026): what the international rule
// means in the Armed Forces of Ukraine, per the MoD Instruction approved by Order No. 164 of 23.03.2017
// (as amended by Order No. 119 of 16.05.2022). Sentences are appended to existing theory blocks and to
// four explanations; the number of blocks, questions, controls and exams does not change.
// Rule for differences (expert decision «обидві норми»): the Ukrainian text gives the treaty norm as
// binding (Constitution Art. 9) and quotes the Instruction's wording beside it; English gives the IHL norm.
// Idempotent: a text that already contains its addition is left as it is.
import fs from 'node:fs';
const P = 'web/src/data/mhp-data.js';
const src = fs.readFileSync(P, 'utf8');
const D = JSON.parse(src.slice('window.MHP_DATA='.length, -1));

const ALL = [1, 2, 3, 4];
// [module, levels, block index (0-based), uk, en]
const READING = [
  [1, ALL, 2,
    'У ЗСУ порядок виконання норм МГП визначає Інструкція, затверджена наказом Міністерства оборони України № 164 (розд. I, гл. 1). МГП вивчають і в мирний, і у воєнний час — у бойовій та індивідуальній підготовці (розд. V, гл. 1).',
    'In the Armed Forces of Ukraine, IHL is implemented under the Instruction approved by Ministry of Defence of Ukraine Order No. 164 (Section I, Chapter 1). IHL is studied in peacetime and wartime as part of combat and individual training (Section V, Chapter 1).'],
  [1, [3, 4], 4,
    'У ЗСУ командир залучає юридичних радників: ці функції виконують помічники командирів військових частин з правової роботи (юрисконсульти), а під час збройного конфлікту — також офіцери юридичної служби (Інструкція № 164, розд. I, гл. 5, п. 3; гл. 6).',
    'In the Armed Forces of Ukraine, commanders call on legal advisers: assistant commanders for legal affairs of military units and, during an armed conflict, officers of the legal service (Instruction No. 164, Section I, Chapter 5, para. 3; Chapter 6).'],
  [2, ALL, 0,
    'Інструкція № 164 (розд. II, гл. 1) називає шість принципів: законності, обмеження, розрізнення, сумірності, гуманності та військової необхідності; запобіжні заходи вона також вимагає.',
    'Instruction No. 164 of the Ministry of Defence of Ukraine (Section II, Chapter 1) lists six principles: legality, limitation, distinction, proportionality, humanity and military necessity; it also requires precautions.'],
  [2, ALL, 1,
    'В Україні обов’язковою є норма Додаткового протоколу I (ст. 51(5)(b), 57): мірилом є конкретна і безпосередня військова перевага (Конституція України, ст. 9). В Інструкції № 164 (розд. II, гл. 1, п. 8) цей принцип названо принципом сумірності й сформульовано так: втрати не повинні бути «надмірними для досягнення достатньої чисельної переваги над противником».',
    ''], // English already gives the AP I rule; the Instruction's wording is not repeated in English
  [2, ALL, 3,
    'У ЗСУ командир ураховує МГП на кожному етапі: вивчення завдання, оцінка обстановки, рекогносцировка, постановка завдань, організація взаємодії, контроль готовності (Інструкція № 164, розд. II, гл. 2).',
    'In the Armed Forces of Ukraine, commanders take IHL into account at every stage: studying the mission, assessing the situation, reconnaissance, issuing tasks, coordination and readiness checks (Instruction No. 164, Section II, Chapter 2).'],
  [3, ALL, 0,
    'Для ЗСУ основні терміни (комбатант, цивільна особа, особа, яка вибула з бою, тощо) визначає Інструкція № 164 (розд. I, гл. 2); поводження з цивільним населенням — розд. II, гл. 15.',
    'For the Armed Forces of Ukraine, the key terms (combatant, civilian, person hors de combat and others) are defined in Instruction No. 164 (Section I, Chapter 2); treatment of the civilian population is in Section II, Chapter 15.'],
  [4, ALL, 2,
    'В Україні з початком конфлікту і в усіх випадках окупації створюється Національне інформаційне бюро, яке збирає й передає відомості про полонених, поранених, загиблих і зниклих (Інструкція № 164, розд. II, гл. 11, у редакції наказу № 119 від 16.05.2022).',
    'In Ukraine, a National Information Bureau is set up at the outset of a conflict and in all cases of occupation; it collects and forwards information on prisoners, the wounded, the dead and the missing (Instruction No. 164, Section II, Chapter 11, as amended by Order No. 119 of 16.05.2022).'],
  [4, ALL, 3,
    'Інструкція № 164 (розд. II, гл. 14) визначає категорії осіб, свобода яких обмежена у зв’язку зі збройним конфліктом, і вимагає гуманного поводження з усіма ними.',
    'Instruction No. 164 (Section II, Chapter 14) sets out the categories of persons deprived of liberty in connection with an armed conflict and requires humane treatment of all of them.'],
  [5, ALL, 0,
    'У ЗСУ поховання загиблих організовує командир. Якщо при загиблому немає документів, особистого знака чи розпізнавального медальйона, наказом командира військової частини призначається комісія для встановлення особи (Інструкція № 164, розд. II, гл. 13).',
    'In the Armed Forces of Ukraine, burial of the dead is organised by the commander. If the dead person has no documents, identity tag or identity disc, the unit commander appoints a commission to establish identity (Instruction No. 164, Section II, Chapter 13).'],
  [5, ALL, 1,
    'Обов’язки військово-медичного персоналу ЗСУ щодо МГП визначає Інструкція № 164 (розд. I, гл. 7).',
    'The IHL duties of military medical personnel of the Armed Forces of Ukraine are set out in Instruction No. 164 (Section I, Chapter 7).'],
  [6, ALL, 1,
    'Для ЗСУ запобіжні заходи під час планування й вогневого ураження, ведення бою в населених пунктах, у горах і лісі описує Інструкція № 164 (розд. II, гл. 3–6, 10).',
    'For the Armed Forces of Ukraine, precautions in planning and in fire engagement, and fighting in built-up areas, mountains and forests are covered by Instruction No. 164 (Section II, Chapters 3–6 and 10).'],
  [7, ALL, 0,
    'Заборонені методи й засоби ведення воєнних дій для ЗСУ перелічує Інструкція № 164 (розд. I, гл. 3; розд. VII).',
    'Prohibited methods and means of warfare for the Armed Forces of Ukraine are listed in Instruction No. 164 (Section I, Chapter 3; Section VII).'],
  [8, ALL, 1,
    'Військовослужбовців ЗСУ за порушення МГП можуть притягнути до дисциплінарної та кримінальної відповідальності (Інструкція № 164, розд. I, гл. 8). Воєнні злочини передбачає ст. 438 Кримінального кодексу України.',
    'Service members of the Armed Forces of Ukraine may face disciplinary and criminal liability for IHL violations (Instruction No. 164, Section I, Chapter 8); war crimes are punishable under Article 438 of the Criminal Code of Ukraine.'],
];

const WHY = {
  'FIN-L3-M01-Q05': [' У ЗСУ — помічник командира з правової роботи (Інструкція МОУ № 164, розд. I, гл. 5–6).', ' In the Armed Forces of Ukraine: the assistant commander for legal affairs (MoD Instruction No. 164, Section I, Chapters 5–6).'],
  'FIN-L2-M07-Q06': [' У ЗСУ — помічник командира з правової роботи (Інструкція МОУ № 164, розд. I, гл. 6).', ' In the Armed Forces of Ukraine: the assistant commander for legal affairs (MoD Instruction No. 164, Section I, Chapter 6).'],
  'FIN-L1-M04-Q06': [' В Україні — Національне інформаційне бюро (Інструкція МОУ № 164, розд. II, гл. 11, у редакції наказу № 119).', ' In Ukraine: the National Information Bureau (MoD Instruction No. 164, Section II, Chapter 11, as amended by Order No. 119).'],
  'FIN-L4-M04-Q06': [' В Україні — Національне інформаційне бюро (Інструкція МОУ № 164, розд. II, гл. 11, у редакції наказу № 119).', ' In Ukraine: the National Information Bureau (MoD Instruction No. 164, Section II, Chapter 11, as amended by Order No. 119).'],
};

const add = (text, extra) => (text.includes(extra.trim().slice(0, 40)) ? text : text.replace(/\s*$/, '') + ' ' + extra.trim());
let blocks = 0;
for (const [m, levels, b, uk, en] of READING) {
  for (const l of levels) {
    const r = D.modules[m - 1].levels[l - 1].reading;
    if (r.uk.length !== 5 || r.en.length !== 5) throw new Error(`M${m} L${l}: expected 5 blocks`);
    r.uk[b].body = add(r.uk[b].body, uk);
    if (en) r.en[b].body = add(r.en[b].body, en);
    blocks++;
  }
}
let whys = 0;
const walk = o => {
  if (o && typeof o === 'object') {
    if (WHY[o.id] && o.why) {
      o.why.uk = add(o.why.uk, WHY[o.id][0]);
      o.why.en = add(o.why.en, WHY[o.id][1]);
      whys++;
    }
    for (const k in o) walk(o[k]);
  }
};
walk(D);
if (whys < 4) throw new Error('expected 4 explanations, found ' + whys);
fs.writeFileSync(P, 'window.MHP_DATA=' + JSON.stringify(D) + ';');
console.log('theory blocks', blocks, 'explanations', whys);
