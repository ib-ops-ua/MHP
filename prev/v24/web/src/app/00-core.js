(() => {
  'use strict';
  const DATA = window.MHP_DATA;
  if (!DATA) {
    document.getElementById('stage').textContent =
      'Не вдалося відкрити навчальні дані / Learning data unavailable';
    return;
  }
  const $ = q => document.querySelector(q),
    esc = t =>
      String(t ?? '').replace(
        /[&<>"']/g,
        ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch],
      );
  const rand = n => Math.floor(Math.random() * n),
    shuffle = x => {
      let a = x.slice();
      for (let i = a.length - 1; i > 0; i--) {
        let j = rand(i + 1);
        [a[i], a[j]] = [a[j], a[i]];
      }
      return a;
    };
  let bridgePresent = false;
  try {
    bridgePresent = Boolean(window.MHPAndroid);
  } catch {
    bridgePresent = true;
  }
  const key = bridgePresent ? 'mhp_alpha_v01_progress' : 'mhp_alpha_v01_visual_preview2_progress';
  const defaults = () => ({
    lang: 'uk',
    nick: '',
    nickAuto: null,
    level: 1,
    xp: 0,
    controls: {},
    best: {},
    games: {},
    exams: {},
    examTries: {},
    review: {},
    examReview: {}, // level → modules (0-based) to re-read after a failed exam
    examSeen: {}, // level → question ids of the last exam attempt
    mistakes: {}, // question id → { box, due } for spaced review (15c-review.js)
    daily: {}, // { last, streak, best } for the question of the day
    examOpen: 0, // level of an exam attempt in progress (0 = none)
    shownHelp: {},
    settings: {
      sound: false,
      reduce: false,
      contrast: false,
      big: false,
      autoCross: true,
      timer: false,
      timerSeconds: 90,
      gfx: 'auto', // graphics profile: auto | lite | full (manager decision 07.12.2026)
    },
    last: { screen: 'map', mod: 0 },
    achievements: {},
    visits: 0,
  });
