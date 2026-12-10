  // A profile object is a working copy bound to a confirmed revision. Clones are not writers.
  function createProfileWriter(store, initial) {
    let current = initial.progress,
      revision = initial.revision;
    function adopt(state = store.load()) {
      current = state.progress;
      revision = state.revision;
      return current;
    }
    function check(p) {
      const state = store.load();
      return p === current && revision === state.revision && !state.blocked && !state.pending;
    }
    function save(p) {
      if (!check(p)) return { ok: false, reason: 'stale-profile' };
      // Match fields belong exclusively to ledger transactions, not ordinary UI saves.
      const verified = store.load().progress;
      for (const k of ['wowMatchReservationsV1', 'wowPackedMatchesV1', 'wowGameAwardsV1']) {
        if (JSON.stringify(p[k]) !== JSON.stringify(verified[k]))
          return { ok: false, reason: 'stale-match-fields' };
      }
      const r = store.save(p, { expectedRevision: revision });
      if (r.ok) revision = store.load().revision;
      return r;
    }
    return { adopt, check, save };
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { createProfileWriter };

