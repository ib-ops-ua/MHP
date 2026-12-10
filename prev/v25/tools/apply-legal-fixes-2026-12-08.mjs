// Legal corrections confirmed by the audit of 08.12.2026 (to be agreed with the IHL expert).
// Options stay short so the right answer is not given away by its length; the full rule is in "why".
import fs from 'node:fs';
const P = 'web/src/data/mhp-data.js';
const src = fs.readFileSync(P, 'utf8');
const D = JSON.parse(src.slice('window.MHP_DATA='.length, -1));
const FIX = {
  'FIN-L4-M07-Q03': q => {
    q.o[3] = { uk: 'Ст. 37 — вбивство, поранення чи захоплення віроломством', en: 'Art. 37: killing, injuring or capturing by perfidy' };
    q.why = {
      uk: 'ДП I ст. 37(1) забороняє вбивство, поранення або захоплення противника шляхом віроломства — дій, що викликають довіру до захисту за МГП з наміром цю довіру зрадити. Ст. 38 забороняє будь-яке неналежне використання емблем незалежно від такого результату.',
      en: 'AP I Article 37(1) prohibits killing, injuring or capturing an adversary by resort to perfidy — acts inviting confidence in protection under IHL with intent to betray that confidence. Article 38 prohibits any improper use of emblems irrespective of such an outcome.',
    };
  },
  'FIN-L2-M03-Q06': q => {
    q.o[0] = { uk: 'Бере безпосередню участь: на цей час не захищений від нападу', en: 'Directly participating: not protected from attack for that time' };
    q.why = {
      uk: 'Коригування вогню на конкретну ціль є безпосередньою участю у воєнних діях. Цивільна особа втрачає захист від безпосереднього нападу лише на час такої участі (ДП I ст. 51(3); Тлумачні рекомендації МКЧХ, 2009); статусу комбатанта вона не набуває (ст. 43(2)).',
      en: 'Directing fire onto a specific target is direct participation in hostilities. A civilian loses protection against direct attack only for such time as they take a direct part in hostilities (AP I Article 51(3); ICRC Interpretive Guidance, 2009); they do not become a combatant (Article 43(2)).',
    };
  },
  'FIN-L3-M03-Q06': q => {
    q.o[1] = { uk: 'Не атакувати: захист від нападу втрачався лише на час участі', en: 'Do not attack: protection from attack was lost only during it' };
    q.why = {
      uk: 'ДП I ст. 51(3): цивільна особа втрачає захист від безпосереднього нападу лише на час безпосередньої участі у воєнних діях. Після цього можливі затримання й розслідування, але не напад (Тлумачні рекомендації МКЧХ, 2009).',
      en: 'AP I Article 51(3): a civilian loses protection against direct attack only for such time as they take a direct part in hostilities. Afterwards detention and investigation are possible, but not attack (ICRC Interpretive Guidance, 2009).',
    };
  },
};
let n = 0;
const walk = o => { if (o && typeof o === 'object') { if (FIX[o.id] && o.o) { FIX[o.id](o); n++; } for (const k in o) walk(o[k]); } };
walk(D);
if (n !== 3) throw new Error('expected 3 records, fixed ' + n);
fs.writeFileSync(P, 'window.MHP_DATA=' + JSON.stringify(D) + ';');
console.log('fixed', n);
