// Pure award logic for chess/durak wins (web/src/app/14c-game-awards.js).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const src = readFileSync(new URL('../../web/src/app/14c-game-awards.js', import.meta.url), 'utf8');
const ctx = { module: { exports: {} } };
vm.createContext(ctx);
vm.runInContext(src, ctx);
const { emptyGameAwards, gameAwardsOf, applyGameResult } = ctx.module.exports;

test('a chess win sets the level bit and the streak', () => {
  let s = applyGameResult(emptyGameAwards(), 'chess', 'win', { level: 3, undos: 0, hints: 0 });
  assert.equal(s.chess.wins, 1);
  assert.equal(s.chess.levels, 4);
  assert.equal(s.chess.clean, true);
  s = applyGameResult(s, 'chess', 'win', { level: 1, undos: 2, hints: 0 });
  assert.equal(s.chess.best, 2);
});

test('a loss ends the current streak but never the best one', () => {
  let s = emptyGameAwards();
  for (let i = 0; i < 3; i++) s = applyGameResult(s, 'durak', 'win', { level: 'easy', taken: 2, players: 2 });
  s = applyGameResult(s, 'durak', 'loss', { reason: 'abandon' });
  assert.equal(s.durak.streak, 0);
  assert.equal(s.durak.best, 3);
});

test('a draw keeps the streak', () => {
  let s = applyGameResult(emptyGameAwards(), 'chess', 'win', { level: 1 });
  s = applyGameResult(s, 'chess', 'draw', {});
  assert.equal(s.chess.streak, 1);
});

test('durak clean win needs normal+ and no pick-ups; 3 players sets trio', () => {
  let s = applyGameResult(emptyGameAwards(), 'durak', 'win', { level: 'easy', taken: 0, players: 3 });
  assert.equal(s.durak.clean, false);
  assert.equal(s.durak.trio, true);
  s = applyGameResult(s, 'durak', 'win', { level: 'hard', taken: 0, players: 2 });
  assert.equal(s.durak.clean, true);
  assert.equal(s.durak.levels, 0b101);
});

test('hostile or missing details never award a level', () => {
  const s = applyGameResult(emptyGameAwards(), 'chess', 'win', { level: '4<img>', undos: -1 });
  assert.equal(s.chess.levels, 0);
  assert.equal(s.chess.clean, false);
  assert.equal(applyGameResult(emptyGameAwards(), 'chess', 'win', null).chess.wins, 1);
});

test('gameAwardsOf repairs damaged summaries without mutating input', () => {
  const p = { wowGameAwardsV1: { v: 1, chess: { wins: -5, levels: 999, streak: 'x', best: 2 } } };
  const copy = JSON.stringify(p);
  const s = gameAwardsOf(p);
  assert.equal(s.chess.wins, 0);
  assert.equal(s.chess.levels, 15);
  assert.equal(s.chess.best, 2);
  assert.equal(JSON.stringify(p), copy);
  assert.deepEqual(gameAwardsOf({}), emptyGameAwards());
});
