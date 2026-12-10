// Course data integrity (release check): every bilingual text is present in both languages,
// every question has a valid key, crossword words match their grids, reading sections line up.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const ctx = { window: {} };
vm.runInNewContext(readFileSync(new URL('../../web/src/data/mhp-data.js', import.meta.url), 'utf8'), ctx);
vm.runInNewContext(readFileSync(new URL('../../web/src/data/glossary-core.js', import.meta.url), 'utf8'), ctx);
const D = ctx.window.MHP_DATA;
const G = ctx.window.MHP_GLOSSARY;

function* pairs(x, path = '') {
  if (Array.isArray(x)) for (let i = 0; i < x.length; i++) yield* pairs(x[i], `${path}[${i}]`);
  else if (x && typeof x === 'object') {
    if (typeof x.uk === 'string' || typeof x.en === 'string') yield [path, x];
    for (const [k, v] of Object.entries(x)) if (k !== 'uk' && k !== 'en') yield* pairs(v, `${path}.${k}`);
  }
}

test('every bilingual string exists in both languages', () => {
  const empty = [];
  for (const [path, x] of pairs(D)) {
    if (typeof x.uk !== 'string' || typeof x.en !== 'string') continue;
    if (path.endsWith('.takeaway')) continue; // optional field, may be empty in both
    if (!x.uk.trim() || !x.en.trim()) empty.push(path);
  }
  assert.deepEqual(empty, []);
});

test('questions: 2–6 options, valid key, same option count in both languages', () => {
  const bad = [];
  const all = [];
  for (const m of D.modules) for (const L of m.levels) for (const k of ['quizzes', 'control', 'checkpoint']) all.push(...L[k]);
  for (const l of Object.keys(D.exams)) all.push(...D.exams[l]);
  for (const q of all) {
    if (!Array.isArray(q.o) || q.o.length < 2 || q.o.length > 6) bad.push(q.id + ' options');
    if (!Number.isInteger(q.a) || q.a < 0 || q.a >= q.o.length) bad.push(q.id + ' key');
    for (const o of q.o) if (!o.uk?.trim() || !o.en?.trim()) bad.push(q.id + ' empty option');
    const uk = q.o.map(o => o.uk.trim()), en = q.o.map(o => o.en.trim());
    if (new Set(uk).size !== uk.length || new Set(en).size !== en.length) bad.push(q.id + ' duplicate option');
  }
  assert.deepEqual(bad, []);
  assert.ok(all.length > 600, `only ${all.length} questions`);
});

test('true/false statements have a boolean key and an explanation', () => {
  const bad = [];
  for (const m of D.modules) for (const L of m.levels) for (const t of L.tf) {
    if (typeof t.a !== 'boolean') bad.push(t.id);
    if (!t.why?.uk || !t.why?.en) bad.push(t.id + ' why');
  }
  assert.deepEqual(bad, []);
});

test('words: terms are letters only', () => {
  const bad = [];
  for (const m of D.modules) for (const L of m.levels) for (const w of L.words)
    for (const k of ['uk', 'en']) if (!/^[\p{L}]{3,18}$/u.test(w.term[k].replace(/[\s’'-]/g, ''))) bad.push(`${w.id} ${k} ${w.term[k]}`);
  assert.deepEqual(bad, []);
});

test('crosswords: every entry is written in its grid, every clue present', () => {
  const bad = [];
  D.modules.forEach((m, mi) =>
    m.levels.forEach((L, li) => {
      for (const k of ['uk', 'en']) {
        const c = L.crossword[k];
        const grid = c.grid.map(r => Array.from(r));
        for (const e of c.entries) {
          const w = Array.from(e.word);
          w.forEach((ch, j) => {
            const r = e.row + (e.dir === 'd' ? j : 0), col = e.col + (e.dir === 'd' ? 0 : j);
            if (grid[r]?.[col] !== ch) bad.push(`m${mi + 1} l${li + 1} ${k} ${e.word}`);
          });
          if (!String(e.clue || '').trim()) bad.push(`m${mi + 1} l${li + 1} ${k} ${e.word} clue`);
        }
      }
    }),
  );
  assert.deepEqual([...new Set(bad)], []);
});

test('reading: same number of sections in both languages', () => {
  const bad = [];
  D.modules.forEach((m, mi) => m.levels.forEach((L, li) => {
    if (L.reading.uk.length !== L.reading.en.length) bad.push(`m${mi + 1} l${li + 1}`);
  }));
  assert.deepEqual(bad, []);
});

test('encyclopedia: 65 concepts, both languages, a source each', () => {
  assert.equal(G.length, 65);
  for (const g of G) {
    assert.ok(g.uk[0] && g.uk[1] && g.en[0] && g.en[1] && g.src, JSON.stringify(g).slice(0, 80));
  }
});
