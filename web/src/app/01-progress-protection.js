  ('use strict');
  // Preview integration: one profile, existing bridge/local keys, read-back verification.
  ('use strict');
  // Revision 0 represents an empty verified genesis or valid legacy data. No stores is not genesis.
  function checkExpectedRevision(expected, activeRevision, entries) {
    if (expected === undefined) return true; // legacy API compatibility; controlled writers must supply it
    if (!Number.isSafeInteger(expected) || expected < 0 || !entries.length) return false;
    if (activeRevision === null) return expected === 0 && entries.every(e => e.kind === 'empty');
    return Number.isSafeInteger(activeRevision) && activeRevision >= 0 && expected === activeRevision;
  }
  function createProgressProtection({ defaults, stores }) {
    const meta = '_wowProgress',
      maps = [
        'controls',
        'best',
        'games',
        'exams',
        'examTries',
        'review',
        'shownHelp',
        'settings',
        'last',
        'achievements',
        'wowCasePracticeV1',
      ];
    const clone = v => JSON.parse(JSON.stringify(v)),
      record = v => v !== null && typeof v === 'object' && !Array.isArray(v),
      own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
    const canonical = v =>
      Array.isArray(v)
        ? '[' + v.map(canonical).join(',') + ']'
        : record(v)
          ? '{' +
            Object.keys(v)
              .sort()
              .map(k => JSON.stringify(k) + ':' + canonical(v[k]))
              .join(',') +
            '}'
          : JSON.stringify(v);
    const valid = p =>
      record(p) &&
      maps.every(k => !own(p, k) || record(p[k])) &&
      ['xp', 'visits', 'level'].every(
        k =>
          !own(p, k) ||
          (Number.isSafeInteger(p[k]) && p[k] >= (k === 'level' ? 1 : 0) && (k !== 'level' || p[k] <= 4)),
      ) &&
      (!own(p, 'nick') || typeof p.nick === 'string');
    function read(store) {
      let raw;
      try {
        raw = store.read();
      } catch {
        return { store, kind: 'unavailable' };
      }
      if (raw == null || raw === '') return { store, kind: 'empty' };
      try {
        const p = JSON.parse(raw);
        if (!record(p)) throw Error();
        if (!Object.keys(p).length) return { store, kind: 'empty' };
        const m = own(p, meta) ? p[meta] : { revision: 0, resetRevision: 0 };
        if (
          !record(m) ||
          !Number.isSafeInteger(m.revision) ||
          !Number.isSafeInteger(m.resetRevision) ||
          m.revision < (own(p, meta) ? 1 : 0) ||
          m.resetRevision < 0 ||
          m.resetRevision > m.revision ||
          (own(m, 'confirmedResetRevision') &&
            (m.confirmedResetRevision !== m.resetRevision ||
              m.resetRevision <= 0 ||
              m.revision <= m.resetRevision))
        )
          return { store, kind: 'unsupported' };
        if (!valid(p) || !Object.keys(defaults()).some(k => own(p, k))) throw Error();
        return { store, kind: 'valid', p, m, sig: canonical(p) };
      } catch {
        return { store, kind: 'corrupt' };
      }
    }
    const scan = () => stores.map(read),
      sorted = e => e.filter(x => x.kind === 'valid').sort((a, b) => b.m.revision - a.m.revision);
    const initial = scan();
    let active = sorted(initial)[0] || null;
    let initialBlocked =
      initial.some(x => x.kind === 'unsupported') ||
      (!active && initial.some(x => x.kind !== 'empty')) ||
      !!(
        active &&
        initial.some(x => x.kind === 'valid' && x.m.revision === active.m.revision && x.sig !== active.sig)
      );
    function hydrate() {
      const d = defaults(),
        p = clone(active?.p || {});
      delete p[meta];
      return { ...d, ...p, settings: { ...d.settings, ...p.settings }, last: { ...d.last, ...p.last } };
    }
    function conflict(entries) {
      return (
        initialBlocked ||
        entries.some(
          x =>
            x.kind === 'unsupported' ||
            (x.kind === 'valid' &&
              (!active ||
                x.m.revision > active.m.revision ||
                (x.m.revision === active.m.revision && x.sig !== active.sig))),
        )
      );
    }
    function pending(entries) {
      return !!(active && active.m.resetRevision > 0 && active.m.resetRevision === active.m.revision);
    }
    function save(p, reset = false, expectedRevision) {
      const entries = scan();
      if (!checkExpectedRevision(expectedRevision, active?.m?.revision ?? null, entries))
        return { ok: false, reason: 'stale-revision' };
      if (conflict(entries)) return { ok: false, reason: 'conflict' };
      if (pending(entries) && !reset) return { ok: false, reason: 'reset-pending' };
      if (reset && entries.some(x => x.kind === 'unavailable')) return { ok: false, reason: 'unavailable' };
      let next;
      try {
        next = clone(p);
      } catch {
        return { ok: false, reason: 'invalid' };
      }
      if (!valid(next)) return { ok: false, reason: 'invalid' };
      delete next[meta];
      const confirmRetry =
        reset &&
        active?.m.confirmedResetRevision === active?.m.resetRevision &&
        active?.m.resetRevision > 0 &&
        active.m.revision === active.m.resetRevision + 1 &&
        entries.some(x => x.sig !== active.sig);
      const same =
        confirmRetry ||
        (reset && pending(entries)) ||
        (!reset && active?.m.revision > 0 && canonical(hydrate()) === canonical(next));
      const rev = same ? active.m.revision : (active?.m.revision || 0) + 1;
      if (!Number.isSafeInteger(rev) || (reset && !confirmRetry && rev >= Number.MAX_SAFE_INTEGER))
        return { ok: false, reason: 'revision-limit' };
      const data = same
        ? active.p
        : {
            ...next,
            [meta]: {
              revision: rev,
              resetRevision: reset ? rev : active?.m.resetRevision || 0,
              ...(!reset && active?.m.confirmedResetRevision
                ? { confirmedResetRevision: active.m.confirmedResetRevision }
                : {}),
            },
          };
      function writeCopies(data, entries) {
        const raw = JSON.stringify(data),
          sig = canonical(data),
          saved = [],
          failed = [];
        for (const e of entries) {
          try {
            if (e.kind === 'unavailable') throw Error();
            if (e.sig !== sig) e.store.write(raw);
            if (read(e.store).sig !== sig) throw Error();
            saved.push(e.store.name);
          } catch {
            failed.push(e.store.name);
          }
        }
        if (saved.length) active = { p: data, m: data[meta], sig };
        return { saved, failed };
      }
      const priorEpoch = active?.m.resetRevision || 0;
      let result = writeCopies(data, entries);
      if (reset && !confirmRetry && result.saved.length === stores.length && stores.length > 0) {
        const verified = scan();
        if (!verified.every(e => e.sig === active.sig))
          return {
            ...result,
            ok: false,
            pending: true,
            clearingStarted: true,
            resetApplied: false,
            reason: 'reset-pending',
          };
        const certified = {
          ...active.p,
          [meta]: {
            ...active.m,
            revision: active.m.revision + 1,
            confirmedResetRevision: active.m.resetRevision,
          },
        };
        result = writeCopies(certified, verified);
      }
      const complete = result.saved.length === stores.length && stores.length > 0;
      const clearingStarted = Boolean(
        reset && (confirmRetry || pending(entries) || (active?.m.resetRevision || 0) > priorEpoch),
      );
      const resetApplied = clearingStarted && !pending(entries);
      return {
        ...result,
        ok: reset ? complete : result.saved.length > 0,
        pending: clearingStarted && !resetApplied,
        clearingStarted,
        resetApplied,
        replicationPending: resetApplied && !complete,
        revision: active?.m.revision,
        reason:
          complete || (!reset && result.saved.length)
            ? undefined
            : resetApplied
              ? 'reset-replica-degraded'
              : clearingStarted
                ? 'reset-pending'
                : 'write-failed',
      };
    }
    // Explicit, user-confirmed overwrite of every copy: progress import and recovery from damaged
    // or diverged copies. Every non-empty copy is handed to `quarantine` first, so nothing the
    // learner had is destroyed without a recoverable copy. Data from a newer app version is
    // never overwritten.
    function replaceAll(p, quarantine) {
      const entries = scan();
      if (!entries.length) return { ok: false, reason: 'no-stores' };
      if (entries.some(x => x.kind === 'unsupported')) return { ok: false, reason: 'unsupported' };
      if (entries.some(x => x.kind === 'unavailable')) return { ok: false, reason: 'unavailable' };
      let next;
      try {
        next = clone(p);
      } catch {
        return { ok: false, reason: 'invalid' };
      }
      if (!record(next)) return { ok: false, reason: 'invalid' };
      delete next[meta];
      if (!valid(next)) return { ok: false, reason: 'invalid' };
      const top = Math.max(0, ...entries.map(x => x.m?.revision || 0));
      if (!Number.isSafeInteger(top + 1)) return { ok: false, reason: 'revision-limit' };
      const data = { ...next, [meta]: { revision: top + 1, resetRevision: 0 } },
        raw = JSON.stringify(data),
        sig = canonical(data);
      for (const x of entries) {
        if (x.kind === 'empty' || typeof quarantine !== 'function') continue;
        try {
          quarantine(x.store.name, x.store.read());
        } catch {
          /* quarantine is best effort; the overwrite was confirmed by the learner */
        }
      }
      const failed = [];
      for (const x of entries) {
        try {
          x.store.write(raw);
          if (read(x.store).sig !== sig) throw Error('read-back mismatch');
        } catch {
          failed.push(x.store.name);
        }
      }
      if (failed.length === entries.length) return { ok: false, reason: 'write-failed', failed };
      active = { p: data, m: data[meta], sig };
      initialBlocked = false;
      return { ok: true, revision: top + 1, failed };
    }
    // What a blocked start-up can be recovered from (see 17-events.js).
    function diagnose(entries = scan()) {
      return {
        corrupt: entries.filter(x => x.kind === 'corrupt').length,
        unsupported: entries.some(x => x.kind === 'unsupported'),
        unavailable: entries.some(x => x.kind === 'unavailable'),
        hasValid: entries.some(x => x.kind === 'valid'),
      };
    }
    return {
      replaceAll,
      diagnose,
      // Raw text of copies that cannot be parsed, so they can be kept before a save overwrites them.
      damagedCopies() {
        return scan()
          .filter(x => x.kind === 'corrupt')
          .map(x => {
            try {
              return { name: x.store.name, raw: x.store.read() };
            } catch {
              return null;
            }
          })
          .filter(Boolean);
      },
      validate(p) {
        return record(p) && valid(p);
      },
      load() {
        const entries = scan();
        return {
          progress: hydrate(),
          blocked: conflict(entries),
          pending: pending(entries),
          epoch: active?.m.resetRevision || 0,
          revision: active?.m.revision || 0,
        };
      },
      save(p, opt = {}) {
        return save(p, false, opt?.expectedRevision);
      },
      reset(p = hydrate()) {
        const next = clone(p),
          fresh = defaults();
        for (const k of [
          'level',
          'xp',
          'controls',
          'best',
          'games',
          'exams',
          'examTries',
          'review',
          'shownHelp',
          'last',
          'achievements',
          'visits',
        ])
          next[k] = fresh[k];
        for (const k of ['wowDomainV1', 'wowMatchReservationsV1', 'wowPackedMatchesV1', 'wowCasePracticeV1'])
          delete next[k];
        return save(next, true);
      },
    };
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { createProgressProtection };

