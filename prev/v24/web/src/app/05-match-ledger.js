  // Single owner: host profile. Two bits per reserved match; no new storage key.
  function createMatchLedger({ store, getProfile, replaceProfile, isTeacher, notify = () => {}, onResult = () => {} }) {
    const modes = ['durak', 'chess'],
      outcomes = ['', 'win', 'loss', 'draw'],
      limit = 1000000,
      queue = new Map();
    const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k),
      copy = x => JSON.parse(JSON.stringify(x));
    const empty = () => ({ schemaVersion: 1, durak: 0, chess: 0 }),
      emptyIndex = () => ({ schemaVersion: 1, durak: '', chess: '' });
    function bytes(s, count) {
      if (
        typeof s !== 'string' ||
        s.length > 333336 ||
        !Number.isSafeInteger(count) ||
        count < 0 ||
        count > limit
      )
        throw Error('Invalid match ledger');
      const raw = atob(s);
      if (btoa(raw) !== s || raw.length > Math.ceil(count / 4)) throw Error('Invalid match index');
      const a = Uint8Array.from(raw, c => c.charCodeAt(0));
      if (count % 4 && a.length === Math.ceil(count / 4) && a[a.length - 1] >>> (2 * (count % 4)))
        throw Error('Unreserved result');
      return a;
    }
    function encode(a) {
      let end = a.length;
      while (end && a[end - 1] === 0) end--;
      let s = '';
      for (let i = 0; i < end; i += 8192) s += String.fromCharCode(...a.subarray(i, Math.min(i + 8192, end)));
      return btoa(s);
    }
    function ledger(p) {
      const r = own(p, 'wowMatchReservationsV1') ? p.wowMatchReservationsV1 : empty(),
        d = own(p, 'wowPackedMatchesV1') ? p.wowPackedMatchesV1 : emptyIndex();
      if (r?.schemaVersion !== 1 || d?.schemaVersion !== 1) throw Error('Unsupported match ledger');
      return { r, d, arrays: Object.fromEntries(modes.map(m => [m, bytes(d[m], r[m])])) };
    }
    function sync(draft, revision) {
      const result = store.save(draft, { expectedRevision: revision });
      if (result.ok) replaceProfile(store.load().progress);
      return result;
    }
    function begin(game) {
      if (!modes.includes(game)) throw Error('Invalid mode');
      const state = store.load();
      const ephemeral = () => ({ game, epoch: state.epoch, ephemeral: true });
      if (isTeacher()) return ephemeral();
      if (state.blocked || state.pending) {
        notify('blocked');
        return ephemeral();
      }
      try {
        const p = copy(state.progress),
          { r } = ledger(p);
        if (r[game] >= limit) return ephemeral();
        const seq = r[game];
        p.wowMatchReservationsV1 = { ...r, [game]: seq + 1 };
        const result = sync(p, state.revision);
        if (!result.ok || result.failed?.length) {
          notify('reservation');
          return ephemeral();
        }
        return { game, epoch: state.epoch, seq };
      } catch (e) {
        notify('invalid');
        return ephemeral();
      }
    }
    function validToken(t, state) {
      return (
        t &&
        !t.ephemeral &&
        modes.includes(t.game) &&
        t.epoch === state.epoch &&
        Number.isSafeInteger(t.seq) &&
        t.seq >= 0
      );
    }
    // `details` (optional) is passed to onResult, which may update award fields in the same write.
    function finish(t, outcome, details) {
      const state = store.load();
      if (isTeacher() || !validToken(t, state) || !outcomes.slice(1).includes(outcome)) return 'discarded';
      const id = t.game + ':' + t.epoch + ':' + t.seq;
      if (queue.has(id) && queue.get(id).outcome !== outcome) return 'conflict';
      try {
        const p = copy(state.progress),
          { r, d, arrays } = ledger(p);
        if (t.seq >= r[t.game]) return 'discarded';
        const pos = t.seq >> 2,
          shift = (t.seq % 4) * 2,
          old = ((arrays[t.game][pos] || 0) >> shift) & 3,
          code = outcomes.indexOf(outcome);
        if (old) {
          queue.delete(id);
          return old === code ? 'duplicate' : 'conflict';
        }
        if (state.blocked || state.pending) {
          notify('blocked');
          return 'blocked';
        }
        const a = new Uint8Array(Math.max(pos + 1, arrays[t.game].length));
        a.set(arrays[t.game]);
        a[pos] |= code << shift;
        p.wowPackedMatchesV1 = { ...d, [t.game]: encode(a) };
        try {
          onResult(p, t.game, outcome, details);
        } catch {
          /* awards are cosmetic; never block recording the result */
        }
        const result = sync(p, state.revision);
        if (result.ok) {
          queue.delete(id);
          if (result.failed?.length) notify('degraded');
          return result.failed?.length ? 'degraded' : 'committed';
        }
        if (result.reason !== 'write-failed') {
          notify('blocked');
          return 'blocked';
        }
        if (queue.size < 128 || queue.has(id)) {
          queue.set(id, { t: copy(t), outcome, details: details && copy(details) });
          notify('pending');
          return 'pending';
        }
        notify('queue-full');
        return 'queue-full';
      } catch (e) {
        notify('invalid');
        return 'invalid';
      }
    }
    function retry() {
      for (const [id, x] of [...queue]) {
        if (x.t.epoch !== store.load().epoch) {
          queue.delete(id);
          continue;
        }
        const result = finish(x.t, x.outcome, x.details);
        if (!['committed', 'degraded', 'duplicate', 'discarded', 'conflict'].includes(result)) break;
        queue.delete(id);
      }
      return queue.size;
    }
    function stats(p = store.load().progress) {
      const { arrays } = ledger(p),
        result = {};
      for (const m of modes) {
        const v = { win: 0, loss: 0, draw: 0, played: 0 };
        for (const b of arrays[m])
          for (let shift = 0; shift < 8; shift += 2) {
            const code = (b >> shift) & 3;
            if (code) {
              v[outcomes[code]]++;
              v.played++;
            }
          }
        result[m] = v;
      }
      return result;
    }
    function prune() {
      const epoch = store.load().epoch;
      for (const [id, x] of queue) if (x.t.epoch !== epoch) queue.delete(id);
    }
    return { begin, finish, retry, stats, prune, pending: () => queue.size, epoch: () => store.load().epoch };
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { createMatchLedger };

  const wowMatchLedger = createMatchLedger({
    store: progressStore,
    getProfile: () => P,
    replaceProfile: p => {
      P = wowProfileWriter.adopt();
    },
    isTeacher: () => S.teacher,
    onResult: recordGameResult,
    notify: kind =>
      setToast(
        S.lang === 'uk'
          ? 'Статистика партії: збереження потребує перевірки.'
          : 'Match statistics: storage needs attention.',
        5000,
      ),
  });
